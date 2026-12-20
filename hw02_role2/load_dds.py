"""Transactional microbatch from immutable Raw to dimensional DDS."""
import argparse,json,os,time,uuid,pathlib
import yaml,psycopg2
from psycopg2.extras import execute_values
ROOT=pathlib.Path(__file__).resolve().parent
MODELS=yaml.safe_load((ROOT/'models.yaml').read_text())
TYPES={'int':'bigint','numeric':'numeric(18,4)','text':'text','boolean':'boolean','date':'date','timestamptz':'timestamptz'}

def expression(k,t):
    x=f"body->>'{k}'"
    if t=='date': return f"CASE WHEN {x} ~ '^-?[0-9]+$' THEN DATE '1970-01-01' + ({x})::integer ELSE ({x})::date END"
    if t=='timestamptz': return f"CASE WHEN {x} ~ '^-?[0-9]+$' THEN to_timestamp(({x})::double precision/1000) ELSE ({x})::timestamptz END"
    return f'({x})::{TYPES[t]}'

def refresh_hw03_readiness(cur, batch_id):
    """Publish exact daily DDS counts for HW03 sensors in the same loader transaction."""
    # Keep previously registered dates (including dates that became empty after deletes),
    # and add every date currently represented in the physical DDS.
    datasets = {
        'purchases': """
            SELECT (ordered_at AT TIME ZONE 'Europe/Moscow')::date AS d,
                   count(*)::bigint AS n
            FROM dwh_detailed.fact_purchase_line
            GROUP BY 1
        """,
        'deliveries': """
            SELECT (moved_at AT TIME ZONE 'Europe/Moscow')::date AS d,
                   count(*)::bigint AS n
            FROM dwh_detailed.fact_movement
            WHERE movement_type='transfer' AND lower(src_type)='dc'
              AND lower(dst_type)='pharmacy'
            GROUP BY 1
        """,
        'sales': """
            SELECT (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date AS d,
                   count(*)::bigint AS n
            FROM dwh_detailed.fact_sale_line l
            JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
            WHERE r.doc_type IN ('sale','refund')
            GROUP BY 1
        """
    }
    for dataset, source_sql in datasets.items():
        cur.execute(f"""
            CREATE TEMP TABLE hw03_counts ON COMMIT DROP AS
            WITH source AS ({source_sql}),
            bounds AS (SELECT min(d) AS lo,max(d) AS hi FROM source),
            dates AS (
                SELECT business_date AS d FROM datamart.dds_readiness
                WHERE dataset=%s
                UNION SELECT d FROM source
                UNION
                SELECT gs::date FROM bounds,
                  generate_series(lo::timestamp,hi::timestamp,interval '1 day') AS gs
            )
            SELECT dates.d, coalesce(src.n,0)::bigint AS n
            FROM dates LEFT JOIN source src ON src.d=dates.d
            DISTRIBUTED BY(d)
        """, (dataset,))
        cur.execute("""
            DELETE FROM datamart.dds_readiness r USING hw03_counts c
            WHERE r.dataset=%s AND r.business_date=c.d
        """, (dataset,))
        cur.execute("""
            INSERT INTO datamart.dds_readiness(dataset,business_date,status,row_count,loader_batch)
            SELECT %s,d,'loading',n,%s FROM hw03_counts
        """, (dataset,batch_id))
        cur.execute("""
            UPDATE datamart.dds_readiness SET status='ready'
            WHERE dataset=%s AND loader_batch=%s AND status='loading'
        """, (dataset,batch_id))
        cur.execute('DROP TABLE hw03_counts')

def load(batch_id,replay=False):
    start=time.monotonic()
    with psycopg2.connect(os.environ['HW02_DWH_DSN']) as conn, conn.cursor() as cur:
        cur.execute("SET TIME ZONE 'UTC'")
        # One loader at a time; raw ingestion continues independently.
        cur.execute('LOCK TABLE dwh_detailed.load_batches IN EXCLUSIVE MODE')
        cur.execute('SELECT offsets_json FROM dwh_detailed.load_batches WHERE batch_id=%s',(batch_id,)); old=cur.fetchone()
        if replay and not old: raise ValueError('Unknown batch_id for replay')
        if old and not replay: raise ValueError('Batch already exists; use --replay')
        if old: ranges=json.loads(old[0])
        else:
            cur.execute('''SELECT r.topic,r.partition_id, min(r.kafka_offset),max(r.kafka_offset)+1 FROM raw.cdc_events r LEFT JOIN dwh_detailed.watermarks w USING(topic,partition_id) WHERE r.kafka_offset>=coalesce(w.next_offset,0) GROUP BY r.topic,r.partition_id ORDER BY 1,2''')
            ranges=[dict(topic=t,partition=p,start_offset=a,end_offset=b) for t,p,a,b in cur.fetchall()]
        if not ranges:
            print(json.dumps({'batch_id':batch_id,'status':'no_new_events'})); return
        cur.execute('CREATE TEMP TABLE bounds(topic text, partition_id int, lo bigint, hi bigint) ON COMMIT DROP DISTRIBUTED BY(topic,partition_id)')
        execute_values(cur,'INSERT INTO bounds VALUES %s',[(r['topic'],r['partition'],r['start_offset'],r['end_offset']) for r in ranges])
        cur.execute('''CREATE TEMP TABLE selected_events AS SELECT r.*,coalesce(r.payload->'payload',r.payload) AS env FROM raw.cdc_events r JOIN bounds b ON r.topic=b.topic AND r.partition_id=b.partition_id AND r.kafka_offset>=b.lo AND r.kafka_offset<b.hi DISTRIBUTED BY(topic,partition_id)''')
        cur.execute('SELECT count(*) FROM selected_events'); count=cur.fetchone()[0]
        # Replay reads the original range, then uses the same committed watermark guard.
        # The transaction that applied the event also advanced the watermark.
        cur.execute('''CREATE TEMP TABLE delta AS SELECT e.*,CASE WHEN op='d' THEN env->'before' ELSE env->'after' END AS body FROM selected_events e LEFT JOIN dwh_detailed.watermarks w USING(topic,partition_id) WHERE e.kafka_offset>=coalesce(w.next_offset,0) DISTRIBUTED BY(topic,partition_id)''')
        cur.execute('SELECT count(*) FROM delta'); applied=cur.fetchone()[0]
        # Preserve every distinct SKU version in the batch, not just the last event.
        cur.execute('''CREATE TEMP TABLE sku_changes AS
        SELECT body->>'sku' AS sku,body->>'sku_name' AS sku_name,body->>'category' AS category,(body->>'is_rx')::boolean AS is_rx,
        (body->>'updated_at')::timestamptz AS valid_from,kafka_offset
        FROM delta WHERE topic='catalog.app.sku' AND op<>'d' DISTRIBUTED BY(sku)''')
        cur.execute('''CREATE TEMP TABLE sku_versions AS
        WITH combined AS (
          SELECT h.sku,h.sku_name,h.category,h.is_rx,h.valid_from,-1::bigint AS kafka_offset
          FROM dwh_detailed.dim_sku_history h WHERE h.valid_to IS NULL AND h.sku IN (SELECT sku FROM sku_changes)
          UNION ALL SELECT sku,sku_name,category,is_rx,valid_from,kafka_offset FROM sku_changes
        ), ranked AS (SELECT *,row_number() OVER(PARTITION BY sku,valid_from ORDER BY kafka_offset DESC) AS rn FROM combined),
        ordered AS (SELECT *,lag(sku_name) OVER w AS prev_name,lag(category) OVER w AS prev_category,lag(is_rx) OVER w AS prev_rx FROM ranked WHERE rn=1 WINDOW w AS(PARTITION BY sku ORDER BY valid_from)),
        changes AS (SELECT * FROM ordered WHERE sku_name IS DISTINCT FROM prev_name OR category IS DISTINCT FROM prev_category OR is_rx IS DISTINCT FROM prev_rx)
        SELECT sku,sku_name,category,is_rx,valid_from,lead(valid_from) OVER(PARTITION BY sku ORDER BY valid_from) AS valid_to FROM changes DISTRIBUTED BY(sku)''')
        cur.execute('DELETE FROM dwh_detailed.dim_sku_history WHERE valid_to IS NULL AND sku IN (SELECT sku FROM sku_changes)')
        cur.execute('INSERT INTO dwh_detailed.dim_sku_history SELECT * FROM sku_versions')
        metrics={}
        for table,m in MODELS.items():
            cols=list(m['columns']); keys=m['key']; fields=', '.join(expression(k,t)+' AS '+k for k,t in m['columns'].items())
            # Kafka key is the source PK (price_id for prices), not the contract key.
            cur.execute(f'''CREATE TEMP TABLE current_delta AS SELECT {fields},op,body FROM (SELECT *,row_number() OVER(PARTITION BY event_key::text ORDER BY kafka_offset DESC) rn FROM delta WHERE topic=%s) s WHERE rn=1 DISTRIBUTED BY({keys[0]})''',(m['source'],))
            cond=' AND '.join(f't.{k}=d.{k}' for k in keys)
            # Price DELETE before may only contain price_id; source uses REPLICA IDENTITY FULL.
            cur.execute(f'DELETE FROM dwh_detailed.{table} t USING current_delta d WHERE {cond}')
            deleted=cur.rowcount
            privacy=" AND body->>'deleted_at' IS NULL" if table=='dim_customer' else ''
            cur.execute(f'INSERT INTO dwh_detailed.{table} ({", ".join(cols)}) SELECT {", ".join(cols)} FROM current_delta WHERE op<>\'d\'{privacy}')
            metrics[table]={'removed_or_replaced':deleted,'inserted':cur.rowcount}
            # All input events, including intermediate SKU versions, remain traceable.
            key_expr=" || '|' || ".join(f"coalesce(body->>'{k}','')" for k in keys)
            cur.execute(f'''INSERT INTO dwh_detailed.event_lineage SELECT topic,partition_id,kafka_offset,event_key::text,{key_expr},%s,op FROM delta WHERE topic=%s''',(batch_id,m['source']))
            cur.execute('DROP TABLE current_delta')
        if not replay:
            cur.execute('DELETE FROM dwh_detailed.watermarks w USING bounds b WHERE w.topic=b.topic AND w.partition_id=b.partition_id')
            cur.execute('INSERT INTO dwh_detailed.watermarks SELECT topic,partition_id,hi FROM bounds')
            cur.execute('INSERT INTO dwh_detailed.load_batches(batch_id,offsets_json,status,event_count,elapsed_seconds) VALUES (%s,%s,\'success\',%s,%s)',(batch_id,json.dumps(ranges),count,time.monotonic()-start))
        refresh_hw03_readiness(cur, batch_id)
    result=json.dumps({'batch_id':batch_id,'status':'success','replay':replay,'read_events':count,'new_events':applied,'elapsed_seconds':round(time.monotonic()-start,3),'offsets':ranges,'dds_changes':metrics})
    print(result,flush=True)
    if os.getenv('HW02_LOAD_LOG'):
        with open(os.environ['HW02_LOAD_LOG'],'a',encoding='utf-8') as out: out.write(result+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--batch-id'); parser.add_argument('--replay',action='store_true'); args=parser.parse_args()
    if args.replay and not args.batch_id: parser.error('--replay requires --batch-id')
    load(args.batch_id or str(uuid.uuid4()),args.replay)

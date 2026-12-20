import os, json
from datetime import date, timedelta
from pathlib import Path
import pendulum, psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.python import PythonSensor

DAG_ID='dm_pharmacy_sales_incremental'
def conn():
    return psycopg2.connect(os.environ['GP_DSN'], options='-c timezone=Europe/Moscow')
def business_date(ctx):
    v=(ctx['dag_run'].conf or {}).get('business_date')
    return date.fromisoformat(v) if v else ctx['data_interval_start'].in_timezone('Europe/Moscow').date()
def ready(**ctx):
    dt=business_date(ctx)
    with conn() as c, c.cursor() as q:
        q.execute("""SELECT r.row_count,
          (SELECT count(*) FROM dwh_detailed.fact_sale_line l
           JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
           WHERE r.doc_type IN ('sale','refund')
             AND (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date=%s)
          FROM datamart.dds_readiness r JOIN dwh_detailed.load_batches b
            ON b.batch_id=r.loader_batch AND b.status='success'
          WHERE r.dataset='sales' AND r.business_date=%s AND r.status='ready'""",(dt,dt))
        x=q.fetchone()
        return x is not None and x[0]==x[1]
def publish(**ctx):
    dt=business_date(ctx); run=ctx['dag_run']; conf=run.conf or {}
    with conn() as c, c.cursor() as q:
        q.execute("SET application_name = %s",('hw03:'+run.run_id,))
        q.execute("""CREATE TEMP TABLE current_sl ON COMMIT DROP AS
          SELECT l.receipt_bk,l.line_no,r.pharmacy_bk,
                 (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date AS d,
                 r.currency,r.doc_type,l.quantity,l.line_amount,l.is_rx_snapshot,
                 p.pharmacy_name,p.region,p.city
          FROM dwh_detailed.fact_sale_line l
          JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
          JOIN dwh_detailed.dim_pharmacy p USING(pharmacy_bk)
          WHERE r.doc_type IN ('sale','refund')""")
        q.execute("""SELECT DISTINCT d,pharmacy_bk,currency FROM (
          SELECT o.d,o.pharmacy_bk,o.currency,
                 n.receipt_bk AS new_key,
                 o.receipt_bk AS old_key
          FROM datamart.sales_source_snapshot o
          FULL JOIN current_sl n USING(receipt_bk,line_no)
          WHERE o.receipt_bk IS NULL OR n.receipt_bk IS NULL OR
            (o.d,o.pharmacy_bk,o.currency,o.doc_type,o.quantity,o.line_amount,o.is_rx_snapshot,o.pharmacy_name,o.region,o.city)
            IS DISTINCT FROM
            (n.d,n.pharmacy_bk,n.currency,n.doc_type,n.quantity,n.line_amount,n.is_rx_snapshot,n.pharmacy_name,n.region,n.city)
          UNION ALL
          SELECT n.d,n.pharmacy_bk,n.currency,n.receipt_bk,o.receipt_bk
          FROM datamart.sales_source_snapshot o
          FULL JOIN current_sl n USING(receipt_bk,line_no)
          WHERE o.receipt_bk IS NULL OR n.receipt_bk IS NULL OR
            (o.d,o.pharmacy_bk,o.currency,o.doc_type,o.quantity,o.line_amount,o.is_rx_snapshot,o.pharmacy_name,o.region,o.city)
            IS DISTINCT FROM
            (n.d,n.pharmacy_bk,n.currency,n.doc_type,n.quantity,n.line_amount,n.is_rx_snapshot,n.pharmacy_name,n.region,n.city)
        ) changed WHERE d IS NOT NULL""")
        keys={(r[0],r[1],r[2]) for r in q.fetchall()}
        q.execute('SELECT count(*) FROM datamart.sales_source_snapshot')
        if q.fetchone()[0]==0:
            q.execute("SELECT DISTINCT (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date,r.pharmacy_bk,r.currency FROM dwh_detailed.fact_sale_line l JOIN dwh_detailed.fact_receipt r USING(receipt_bk) WHERE r.doc_type IN ('sale','refund') AND (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date <= %s",(dt,))
            keys.update(q.fetchall())
        if not keys:
            # Empty, confirmed day: no rows to insert; still record an empty scope.
            pass
        q.execute('TRUNCATE datamart.sales_stage')
        # Recompute each changed key from the complete current DDS, not only the delta.
        for day,pharmacy,currency in sorted(keys):
            q.execute(Path('/opt/airflow/sql/sales.sql').read_text().replace('AND (r.receipt_dt AT TIME ZONE \'Europe/Moscow\')::date=%s::date',
                "AND (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date=%s::date AND r.pharmacy_bk=%s AND r.currency=%s"),(day,pharmacy,currency))
        for day,pharmacy,currency in sorted(keys):
            q.execute('DELETE FROM datamart.pharmacy_sales_daily WHERE sales_date=%s AND pharmacy_bk=%s AND currency=%s',(day,pharmacy,currency))
        q.execute('INSERT INTO datamart.pharmacy_sales_daily SELECT * FROM datamart.sales_stage')
        rows=q.rowcount
    # The publish transaction is committed before the injected failure.
    if conf.get('test_fail_once')=='after_publish' and ctx['ti'].try_number==1:
        raise RuntimeError('after_publish')
    with conn() as c, c.cursor() as q:
        q.execute("SET application_name = %s",('hw03:'+run.run_id,))
        q.execute('TRUNCATE datamart.sales_source_snapshot')
        q.execute("""INSERT INTO datamart.sales_source_snapshot
          SELECT l.receipt_bk,l.line_no,(r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date,
                 r.pharmacy_bk,r.currency,r.doc_type,l.quantity,l.line_amount,l.is_rx_snapshot,
                 p.pharmacy_name,p.region,p.city
          FROM dwh_detailed.fact_sale_line l JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
          JOIN dwh_detailed.dim_pharmacy p USING(pharmacy_bk)
          WHERE r.doc_type IN ('sale','refund')""")
        scope=[[d.isoformat(),p,currency] for d,p,currency in sorted(keys)]
        q.execute('DELETE FROM datamart.refresh_log WHERE dag_id=%s AND run_id=%s',(run.dag_id,run.run_id))
        q.execute("""INSERT INTO datamart.refresh_log
          (dag_id,run_id,batch_id,status,strategy,scope_json,rows_written,business_date)
          VALUES (%s,%s,%s,'success','delete_insert',%s,%s,%s)""",
          (run.dag_id,run.run_id,conf.get('batch_id') or run.run_id,json.dumps(scope),rows,dt))
with DAG(DAG_ID,start_date=pendulum.datetime(2025,1,1,tz='Europe/Moscow'),
         schedule='@daily',catchup=False,max_active_runs=1) as dag:
    PythonSensor(task_id='wait_for_dds',python_callable=ready,mode='reschedule',poke_interval=10,timeout=300) >> PythonOperator(
      task_id='publish',python_callable=publish,retries=1,retry_delay=timedelta(seconds=5))

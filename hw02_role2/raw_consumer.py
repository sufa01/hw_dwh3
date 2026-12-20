"""Kafka -> Greenplum Raw. Commit Kafka only after durable SQL commit."""
import os,json,time,sys
import psycopg2
from psycopg2.extras import execute_values
from confluent_kafka import Consumer

def main():
    conn=psycopg2.connect(os.environ['HW02_DWH_DSN'])
    consumer=Consumer({'bootstrap.servers':os.getenv('KAFKA_BOOTSTRAP','kafka:29092'),'group.id':'hw02-greenplum-raw-v1','auto.offset.reset':'earliest','enable.auto.commit':False,'enable.auto.offset.store':False})
    consumer.subscribe(['^(crm|catalog|pos|wms)\\.app\\..+$'])
    try:
        with conn.cursor() as cur:
            cur.execute('CREATE TEMP TABLE incoming (LIKE raw.cdc_events INCLUDING DEFAULTS) DISTRIBUTED BY(topic,partition_id,kafka_offset)')
        conn.commit()
        while True:
            messages=consumer.consume(num_messages=2000,timeout=2)
            rows=[]; offsets={}
            for msg in messages:
                if msg.error(): raise RuntimeError(str(msg.error()))
                offsets[(msg.topic(),msg.partition())]=msg.offset()+1
                if msg.value() is None: continue
                envelope=json.loads(msg.value()); payload=envelope.get('payload',envelope)
                key=json.loads(msg.key()); key=key.get('payload',key) if isinstance(key,dict) else key
                src=payload['source']; system=msg.topic().split('.')[0]
                rows.append((system,src['schema'],src['table'],json.dumps(key),payload['op'],json.dumps(envelope),msg.topic(),msg.partition(),msg.offset()))
            if rows:
                with conn.cursor() as cur:
                    cur.execute('TRUNCATE incoming')
                    execute_values(cur,'INSERT INTO incoming(source_system,source_schema,source_table,event_key,op,payload,topic,partition_id,kafka_offset) VALUES %s',rows,template='(%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s,%s,%s)',page_size=1000)
                    cur.execute('''INSERT INTO raw.cdc_events SELECT DISTINCT ON (i.topic,i.partition_id,i.kafka_offset) i.* FROM incoming i WHERE NOT EXISTS (SELECT 1 FROM raw.cdc_events r WHERE r.topic=i.topic AND r.partition_id=i.partition_id AND r.kafka_offset=i.kafka_offset) ORDER BY i.topic,i.partition_id,i.kafka_offset''')
                conn.commit()
                print(f'Raw received {len(rows)} messages',flush=True)
            if offsets:
                from confluent_kafka import TopicPartition
                consumer.commit(offsets=[TopicPartition(t,p,o) for (t,p),o in offsets.items()],asynchronous=False)
    finally:
        consumer.close(); conn.close()
if __name__=='__main__': main()

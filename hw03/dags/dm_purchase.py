import os
from datetime import date, timedelta
from pathlib import Path
import pendulum
import psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.python import PythonSensor

def day(ctx):
    value = (ctx['dag_run'].conf or {}).get('business_date')
    if value is not None:
        return date.fromisoformat(value)
    return ctx['data_interval_start'].in_timezone('Europe/Moscow').date()

def connect():
    return psycopg2.connect(os.environ['GP_DSN'], options='-c timezone=Europe/Moscow')

def ready(**ctx):
    dt = day(ctx)
    with connect() as db, db.cursor() as q:
        q.execute("""SELECT r.row_count,(SELECT count(*) FROM dwh_detailed.fact_purchase_line
                   WHERE ordered_at >= %s::date AND ordered_at < %s::date + 1)
                   FROM datamart.dds_readiness r JOIN dwh_detailed.load_batches b
                   ON b.batch_id=r.loader_batch AND b.status='success'
                   WHERE r.dataset='purchases' AND r.business_date=%s AND r.status='ready'""",(dt,dt,dt))
        row = q.fetchone()
        return row is not None and row[0] == row[1]

def publish(**ctx):
    dt = day(ctx)
    run = ctx['dag_run']
    conf = run.conf or {}
    sql = Path('/opt/airflow/sql/purchase.sql').read_text()
    with connect() as db, db.cursor() as q:
        q.execute("SET application_name = %s", ('hw03:' + run.run_id,))
        q.execute('TRUNCATE datamart.purchase_stage')
        q.execute(sql,(dt,))
        q.execute('TRUNCATE datamart.purchase_daily')
        q.execute('INSERT INTO datamart.purchase_daily SELECT * FROM datamart.purchase_stage')
        n = q.rowcount
    if conf.get('test_fail_once') == 'after_publish' and ctx['ti'].try_number == 1:
        raise RuntimeError('after_publish')
    with connect() as db, db.cursor() as q:
        q.execute("SET application_name = %s", ('hw03:' + run.run_id,))
        q.execute('DELETE FROM datamart.refresh_log WHERE dag_id=%s AND run_id=%s',(run.dag_id,run.run_id))
        q.execute("""INSERT INTO datamart.refresh_log
          (dag_id,run_id,batch_id,status,strategy,scope_json,rows_written,business_date)
          VALUES (%s,%s,%s,'success','full','[]',%s,%s)""",
          (run.dag_id,run.run_id,conf.get('batch_id') or run.run_id,n,dt))

with DAG('dm_purchase_full',start_date=pendulum.datetime(2025,1,1,tz='Europe/Moscow'),
         schedule='@daily',catchup=False,max_active_runs=1) as dag:
    PythonSensor(task_id='wait_for_dds',python_callable=ready,mode='reschedule',
                 poke_interval=10,timeout=300) >> PythonOperator(
        task_id='publish',python_callable=publish,retries=1,retry_delay=timedelta(seconds=5))

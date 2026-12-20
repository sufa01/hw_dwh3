import os, json
from datetime import date, timedelta
from pathlib import Path
import pendulum, psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.python import PythonSensor

DAG_ID='dm_delivery_partition'
def conn():
    return psycopg2.connect(os.environ['GP_DSN'], options='-c timezone=Europe/Moscow')
def business_date(ctx):
    v=(ctx['dag_run'].conf or {}).get('business_date')
    return date.fromisoformat(v) if v else ctx['data_interval_start'].in_timezone('Europe/Moscow').date()
def ready(**ctx):
    dt=business_date(ctx)
    with conn() as c, c.cursor() as q:
        q.execute("""SELECT r.row_count,
          (SELECT count(*) FROM dwh_detailed.fact_movement f
           WHERE f.movement_type='transfer' AND f.src_type='dc' AND f.dst_type='pharmacy'
             AND (f.moved_at AT TIME ZONE 'Europe/Moscow')::date=%s)
          FROM datamart.dds_readiness r JOIN dwh_detailed.load_batches b
            ON b.batch_id=r.loader_batch AND b.status='success'
          WHERE r.dataset='deliveries' AND r.business_date=%s AND r.status='ready'""",(dt,dt))
        x=q.fetchone()
        return x is not None and x[0]==x[1]
def publish(**ctx):
    dt=business_date(ctx); run=ctx['dag_run']; conf=run.conf or {}
    with conn() as c, c.cursor() as q:
        q.execute("SET application_name = %s",('hw03:'+run.run_id,))
        # Detect changed/deleted movements by comparing complete business-key snapshots.
        q.execute("""CREATE TEMP TABLE current_mv ON COMMIT DROP AS
          SELECT movement_bk,(moved_at AT TIME ZONE 'Europe/Moscow')::date AS d,
                 movement_type,src_type,src_bk,dst_type,dst_bk,qty,dispatched_at,moved_at
          FROM dwh_detailed.fact_movement
          WHERE movement_type='transfer' AND src_type='dc' AND dst_type='pharmacy'""")
        q.execute("""SELECT DISTINCT d FROM (
          SELECT o.d FROM datamart.delivery_source_snapshot o
          FULL JOIN current_mv n USING(movement_bk)
          WHERE o.movement_bk IS NULL OR n.movement_bk IS NULL OR
            (o.d,o.src_bk,o.dst_bk,o.qty,o.dispatched_at,o.moved_at)
             IS DISTINCT FROM (n.d,n.src_bk,n.dst_bk,n.qty,n.dispatched_at,n.moved_at)
          UNION ALL
          SELECT n.d FROM datamart.delivery_source_snapshot o
          FULL JOIN current_mv n USING(movement_bk)
          WHERE o.movement_bk IS NULL OR n.movement_bk IS NULL OR
            (o.d,o.src_bk,o.dst_bk,o.qty,o.dispatched_at,o.moved_at)
             IS DISTINCT FROM (n.d,n.src_bk,n.dst_bk,n.qty,n.dispatched_at,n.moved_at)
        ) z WHERE d IS NOT NULL""")
        changed=[r[0] for r in q.fetchall()]
        # A first build must include every historical date, not just the trigger date.
        q.execute('SELECT count(*) FROM datamart.delivery_source_snapshot')
        if q.fetchone()[0]==0:
            q.execute("SELECT DISTINCT (moved_at AT TIME ZONE 'Europe/Moscow')::date FROM dwh_detailed.fact_movement WHERE movement_type='transfer' AND src_type='dc' AND dst_type='pharmacy' AND (moved_at AT TIME ZONE 'Europe/Moscow')::date <= %s",(dt,))
            changed=sorted(set(changed+[r[0] for r in q.fetchall()]))
        if not changed: changed=[dt]
        scopes=[]
        rows=0
        for day in sorted(set(changed)):
            q.execute('TRUNCATE datamart.delivery_stage')
            q.execute(Path('/opt/airflow/sql/delivery.sql').read_text(),(day,))
            q.execute('SELECT count(*) FROM datamart.delivery_stage')
            rows += q.fetchone()[0]
            # Greenplum native daily partition exchange. Add missing partition if necessary.
            # init.sql pre-creates daily physical partitions for 2020-01-01..2035-01-01.
            # Add a named daily partition only when a fact date falls outside that range.
            if day < date(2020,1,1) or day >= date(2035,1,1):
                pname='p_'+day.strftime('%Y%m%d')
                q.execute("SELECT 1 FROM pg_partitions WHERE schemaname='datamart' AND tablename='delivery_daily' AND partitionname=%s",(pname,))
                if not q.fetchone():
                    q.execute(f"ALTER TABLE datamart.delivery_daily ADD PARTITION {pname} START ('{day}') INCLUSIVE END ('{day+timedelta(days=1)}') EXCLUSIVE")
            q.execute(f"ALTER TABLE datamart.delivery_daily EXCHANGE PARTITION FOR ('{day}') WITH TABLE datamart.delivery_stage WITH VALIDATION")
            scopes.append([day.isoformat()])
    # The publish transaction is committed before the injected failure.
    if conf.get('test_fail_once')=='after_publish' and ctx['ti'].try_number==1:
        raise RuntimeError('after_publish')
    # Update source snapshot only after the publish transaction has committed.
    with conn() as c, c.cursor() as q:
        q.execute("SET application_name = %s",('hw03:'+run.run_id,))
        q.execute('TRUNCATE datamart.delivery_source_snapshot')
        q.execute("""INSERT INTO datamart.delivery_source_snapshot
          SELECT movement_bk,(moved_at AT TIME ZONE 'Europe/Moscow')::date,
                 src_bk,dst_bk,qty,dispatched_at,moved_at
          FROM dwh_detailed.fact_movement
          WHERE movement_type='transfer' AND src_type='dc' AND dst_type='pharmacy'""")
        q.execute("""DELETE FROM datamart.refresh_log WHERE dag_id=%s AND run_id=%s""",(run.dag_id,run.run_id))
        q.execute("""INSERT INTO datamart.refresh_log
          (dag_id,run_id,batch_id,status,strategy,scope_json,rows_written,business_date)
          VALUES (%s,%s,%s,'success','partition',%s,%s,%s)""",
          (run.dag_id,run.run_id,conf.get('batch_id') or run.run_id,json.dumps(scopes),rows,dt))
with DAG(DAG_ID,start_date=pendulum.datetime(2025,1,1,tz='Europe/Moscow'),
         schedule='@daily',catchup=False,max_active_runs=1) as dag:
    PythonSensor(task_id='wait_for_dds',python_callable=ready,mode='reschedule',poke_interval=10,timeout=300) >> PythonOperator(
      task_id='publish',python_callable=publish,retries=1,retry_delay=timedelta(seconds=5))

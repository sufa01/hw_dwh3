"""Wait until all relevant initial physical-table rows have reached Raw."""
import os,time,psycopg2
from load_dds import MODELS,load
with psycopg2.connect(os.environ['HW02_DWH_DSN']) as con,con.cursor() as q:
    q.execute('SELECT count(*) FROM dwh_detailed.load_batches'); initialized=q.fetchone()[0]>0
if not initialized:
    expected={}
    for m in MODELS.values():
        s,_,t=m['source'].split('.')
        with psycopg2.connect(os.environ['HW02_'+s.upper()+'_DSN']) as con,con.cursor() as q:
            q.execute('SELECT count(*) FROM app.'+t); expected[m['source']]=q.fetchone()[0]
    deadline=time.monotonic()+1800
    while time.monotonic()<deadline:
        with psycopg2.connect(os.environ['HW02_DWH_DSN']) as con,con.cursor() as q:
            q.execute("SELECT topic,count(*) FROM raw.cdc_events WHERE op IN ('r','c') GROUP BY topic"); counts=dict(q.fetchall())
        pending={t:n-counts.get(t,0) for t,n in expected.items() if counts.get(t,0)<n}
        if not pending: break
        print('Waiting for snapshot:',pending,flush=True); time.sleep(5)
    else: raise RuntimeError('Snapshot incomplete: '+str(pending))
    load('initial')
print('DDS_READY',flush=True)

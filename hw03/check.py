"""Portable smoke test. SQLite only tests expressions and shape, not Greenplum."""
import json,re,sqlite3,ast
from pathlib import Path
import yaml
ast.parse(Path('dags/dm_purchase.py').read_text())
for p in [Path('../compose.override.yaml'),Path('hw03_submission.yaml'),*Path('provisioning').glob('*/*.yaml')]:
    yaml.safe_load(p.read_text())
spec=yaml.safe_load(Path('self_checker/hw03_contract.yaml').read_text())['views']
db=sqlite3.connect(':memory:')
db.execute("attach ':memory:' as datamart")
db.execute("attach ':memory:' as dwh_detailed")
for tbl in ['purchase_daily','delivery_daily','pharmacy_sales_daily']:
    cols=spec['v_'+tbl]['columns']
    db.execute('create table datamart.'+tbl+'('+','.join(cols)+')')
    for num in (1,2):
        data={c:('2026-11-15' if c.endswith('_date') else 'RUB' if c=='currency' else 'A' if v['type']=='text' else float(num)) for c,v in cols.items()}
        data.update({k:v for k,v in dict(purchase_amount=10.0,delivered_qty=2.0,delivery_minutes_sum=180.0,
                    late_movement_count=1,gross_sales_amount=12.0,refund_amount=15.0,net_sales_amount=-3.0).items() if k in data})
        db.execute('insert into datamart.'+tbl+' values('+','.join('?'*len(data))+')',list(data.values()))
for p in Path('boards').glob('*.json'):
    board=json.loads(p.read_text())
    assert len(board['panels'])==7
    for i,panel in enumerate(board['panels'][1:]):
        sql=panel['targets'][0]['rawSql']
        assert 'contract_' not in sql and 'datamart.' in sql and '${__from}' in sql and '${__to}' in sql
        for v in board['templating']['list']:
            assert '${'+v['name']+':sqlstring}' in sql
        # Substitute the selected test period and simplify PostgreSQL array/time syntax.
        sql=re.sub(r"\(to_timestamp\(\$\{__from\}.*?::date","'2026-11-15'",sql)
        sql=re.sub(r"\(to_timestamp\(\$\{__to\}.*?::date \+ 1","'2026-11-16'",sql)
        sql=re.sub(r"greatest\(date_trunc.*? AS \"time\"",'purchase_date AS "time"',sql)
        sql=sql.replace("::timestamp AT TIME ZONE 'Europe/Moscow'",'').replace('::text AS',' AS')
        sql=re.sub(r" = ANY\(ARRAY.*?::text\[\]\)\)","='A')",sql)
        sql=sql.replace('${currency:sqlstring}',"'RUB'").replace('::text','')
        rows=db.execute(sql).fetchall()
        assert rows,(p,i)
        if i==0:
            expected={'buy':(20,3,20/3),'ship':(3,4,2,200/3),'sales':(24,30,-6,3,8)}[p.stem]
            assert rows[0]==expected,rows
print('18 panel queries OK (SQLite adaptation)')
db.executescript("""
DELETE FROM datamart.purchase_daily;
CREATE TABLE dwh_detailed.fact_purchase_line(ordered_at,supplier_bk,dc_bk,sku,currency,quantity,line_cost);
CREATE TABLE dwh_detailed.dim_supplier(supplier_bk,supplier_name);
CREATE TABLE dwh_detailed.dim_distribution_center(dc_bk,dc_name);
CREATE TABLE dwh_detailed.dim_sku(sku,sku_name,category);
INSERT INTO dwh_detailed.dim_supplier VALUES('s','supplier');
INSERT INTO dwh_detailed.dim_distribution_center VALUES('d','dc');
INSERT INTO dwh_detailed.dim_sku VALUES('k','item','cat');
INSERT INTO dwh_detailed.fact_purchase_line VALUES
('2026-11-15','s','d','k','RUB',2.0,10.0),('2026-11-15','s','d','k','RUB',1.0,11.0),
('2026-11-15','s','d','k','USD',2.0,4.0),('2026-11-16','s','d','k','RUB',1.0,100.0);
DROP TABLE datamart.purchase_daily;
""")
sql=Path('sql/purchase.sql').read_text().replace('INSERT INTO','CREATE TABLE').replace('purchase_stage','purchase_daily AS').replace('::numeric(38,10)','').replace('%s::date + 1',"'2026-11-16'").replace('::date','')
db.execute(sql)
assert db.execute('select * from datamart.purchase_daily order by currency').fetchall()==[
('2026-11-15','s','d','k','RUB','supplier','dc','item','cat',2,3,21,7),
('2026-11-15','s','d','k','USD','supplier','dc','item','cat',1,2,4,2)]
print('Purchase aggregation OK')

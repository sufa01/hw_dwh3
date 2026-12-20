"""Official checker fixture: writes only to the four OLTP databases."""
import sys,json,hashlib,os
from datetime import datetime,timezone,timedelta
import psycopg2

def main():
    phase=sys.argv[1]; request=json.load(sys.stdin); events=[]
    def db(s): return psycopg2.connect(os.environ.get('HW02_'+s.upper()+'_DSN',f'postgresql://postgres:postgres_dev_only@localhost:5432/{s}_service_db'))
    def event(s,t,key,op='c'): events.append(dict(topic=f'{s}.app.{t}',key=key,op=op))
    now=datetime.now(timezone.utc); suffix=hashlib.sha256(request['batch_id'].encode()).hexdigest()[:16]
    if phase=='delta':
        k={a:b+suffix for a,b in [('customer_bk','C-'),('sku','SKU-'),('receipt_bk','R-'),('purchase_bk','PO-'),('movement_bk','M-')]}; c,s,r,p,m=[k[x] for x in ('customer_bk','sku','receipt_bk','purchase_bk','movement_bk')]; b='B-'+suffix
        with db('crm') as con,con.cursor() as q:
            q.execute("INSERT INTO app.customer(customer_bk,birth_year,sex,city,region,loyalty_level,marketing_opt_in,registered_at) VALUES (%s,1990,'F','Москва','Центральный','basic',false,%s)",(c,now)); event('crm','customer',{'customer_bk':c})
        with db('catalog') as con,con.cursor() as q:
            q.execute("INSERT INTO app.sku(sku,sku_name,manufacturer_name,category,is_rx,is_vital,pack_qty,is_active) VALUES (%s,'Test SKU','Test manufacturer','otc',false,false,1,true)",(s,)); event('catalog','sku',{'sku':s})
            q.execute("INSERT INTO app.price(sku,price_scope,scope_bk,price,currency,valid_from,is_current) VALUES (%s,'chain','ALL',100,'RUB',%s,true) RETURNING price_id",(s,now)); event('catalog','price',{'price_id':q.fetchone()[0]})
        with db('wms') as con,con.cursor() as q:
            q.execute('SELECT supplier_bk FROM app.supplier ORDER BY 1 LIMIT 1'); supplier=q.fetchone()[0]
            q.execute('SELECT dc_bk FROM app.distribution_center ORDER BY 1 LIMIT 1'); dc=q.fetchone()[0]
            q.execute('INSERT INTO app.batch(batch_bk,sku,series_no,manufactured_date,expiry_date,received_at) VALUES (%s,%s,%s,%s,%s,%s)',(b,s,'SER-'+suffix,now.date()-timedelta(days=30),now.date()+timedelta(days=365),now)); event('wms','batch',{'batch_bk':b})
            q.execute("INSERT INTO app.purchase_line(purchase_bk,line_no,supplier_bk,dc_bk,sku,batch_bk,ordered_at,received_at,quantity,unit_cost,line_cost,currency) VALUES (%s,1,%s,%s,%s,%s,%s,%s,10,50,500,'RUB')",(p,supplier,dc,s,b,now-timedelta(days=1),now)); event('wms','purchase_line',{'purchase_bk':p,'line_no':1})
            q.execute("INSERT INTO app.movement(movement_bk,batch_bk,sku,movement_type,src_type,src_bk,dst_type,dst_bk,qty,moved_at) VALUES (%s,%s,%s,'sale','dc',%s,'customer',%s,1,%s)",(m,b,s,dc,c,now)); event('wms','movement',{'movement_bk':m})
        with db('pos') as con,con.cursor() as q:
            q.execute('SELECT pharmacy_bk FROM app.pharmacy ORDER BY 1 LIMIT 1'); ph=q.fetchone()[0]
            q.execute('INSERT INTO app.batch_snapshot(batch_bk,sku,expiry_date) VALUES (%s,%s,%s)',(b,s,now.date()+timedelta(days=365))); event('pos','batch_snapshot',{'batch_bk':b})
            q.execute("INSERT INTO app.receipt(receipt_bk,pharmacy_bk,customer_bk,cashier_bk,shift_bk,receipt_dt,doc_type,total_amount,discount_amount,currency) VALUES (%s,%s,%s,'TEST','TEST',%s,'sale',100,0,'RUB')",(r,ph,c,now)); event('pos','receipt',{'receipt_bk':r})
            q.execute("INSERT INTO app.receipt_line(receipt_bk,line_no,sku,batch_bk,quantity,unit_price,line_discount,line_amount,is_rx_snapshot,sku_name_snapshot) VALUES (%s,1,%s,%s,1,100,0,100,false,'Test SKU')",(r,s,b)); event('pos','receipt_line',{'receipt_bk':r,'line_no':1})
            q.execute("INSERT INTO app.payment(receipt_bk,payment_no,payment_method,amount,currency) VALUES (%s,1,'card',100,'RUB')",(r,)); event('pos','payment',{'receipt_bk':r,'payment_no':1})
        print(json.dumps({'keys':k,'events':events})); return
    if phase=='history':
        s=request['keys']['sku']
        with db('catalog') as con,con.cursor() as q:
            q.execute('UPDATE app.sku SET sku_name=%s WHERE sku=%s',(request['sku_name'],s)); event('catalog','sku',{'sku':s},'u')
            q.execute('UPDATE app.price SET valid_to=%s,is_current=false WHERE sku=%s AND is_current RETURNING price_id,price_scope,scope_bk,price,currency',(now,s)); pid,scope,scope_bk,price,currency=q.fetchone(); event('catalog','price',{'price_id':pid},'u')
            q.execute('INSERT INTO app.price(sku,price_scope,scope_bk,price,currency,valid_from,is_current) VALUES (%s,%s,%s,%s,%s,%s,true) RETURNING price_id',(s,scope,scope_bk,price+10,currency,now)); event('catalog','price',{'price_id':q.fetchone()[0]})
    elif phase=='privacy':
        c=request['keys']['customer_bk']
        with db('crm') as con,con.cursor() as q:
            q.execute('UPDATE app.customer SET deleted_at=%s WHERE customer_bk=%s',(now,c)); event('crm','customer',{'customer_bk':c},'u')
    else: raise ValueError(phase)
    print(json.dumps({'events':events}))
if __name__=='__main__': main()

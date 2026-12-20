"""Regenerate provisioned Grafana exports from this directory."""
import json
from pathlib import Path
DS=dict(type='postgres',uid='gp03')
def report(key,title,table,dt,dag,fields,charts):
    variables=[]
    first="(to_timestamp(${__from}/1000.0) AT TIME ZONE 'Europe/Moscow')::date"
    last="(to_timestamp(${__to}/1000.0) AT TIME ZONE 'Europe/Moscow')::date"
    filters=[dt+" >= "+first,dt+" < "+last+" + 1"]
    for field,label in fields:
        multi=field!='currency'
        expr="coalesce("+field+",'∅')"
        sql=f"SELECT DISTINCT {expr} FROM datamart.{table} ORDER BY 1"
        value='$__all' if multi else 'RUB'
        variables.append(dict(type='query',name=field,label=label,datasource=DS,query=sql,definition=sql,
            refresh=1,multi=multi,includeAll=multi,skipUrlSync=not multi,
            current=dict(value=[value] if multi else value,text=['All'] if multi else value,selected=True)))
        v='${'+field+':sqlstring}'
        filters.append(f"({expr} = ANY(ARRAY[{v}]::text[]) OR cardinality(ARRAY[{v}]::text[])=0 OR '' = ANY(ARRAY[{v}]::text[]))" if multi else f"{field} = {v}")
    source=' FROM datamart.'+table+' WHERE '+' AND '.join(filters)
    panels=[]
    unit=' · $currency' if 'currency' in dict(fields) else ''
    def add(title,sql,kind,x,y,w,h):
        typ={'h':'barchart','v':'barchart','stack':'barchart','line':'timeseries','tbl':'table'}[kind]
        opts={}
        if typ=='barchart':
            opts=dict(orientation='horizontal' if kind=='h' else 'vertical',stacking='normal' if kind=='stack' else 'none',showValue='auto')
        panels.append(dict(id=len(panels)+1,title=title,type=typ,datasource=DS,gridPos=dict(x=x,y=y,w=w,h=h),
          targets=[dict(rawSql=sql,format='time_series' if kind=='line' else 'table',rawQuery=True,editorMode='code',refId='A',datasource=DS)],
          options=opts,fieldConfig=dict(defaults={'noValue':'—'},overrides=[])))
    add("Последнее обновление",f"""SELECT business_date::text AS "Бизнес-дата" FROM datamart.refresh_log WHERE status='success' AND dag_id='{dag}' ORDER BY finished_at DESC LIMIT 1""",'tbl',18,0,6,4)
    for i,(name,kind,query) in enumerate(charts):
        sql=query.replace('@',source)
        if i==0: sql+=' HAVING count(*)>0'
        add(name+unit,sql,kind,0 if i==0 else (i-1)%2*12,0 if i==0 else 4+((i-1)//2)*10,18 if not i else 24 if i==5 else 12,4 if not i else 10)
    obj=dict(uid='hw03-'+key,title='108 · '+title,timezone='Europe/Moscow',schemaVersion=40,version=1,
        time=dict(**{'from':'now-1y/d','to':'now/d'}),timepicker={'hidden':False},
        templating=dict(list=variables),panels=panels,refresh='',editable=False)
    Path('boards/'+key+'.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2))
C=('currency','Валюта')
D=('dc_bk','РЦ')
P=('pharmacy_bk','Аптека')
cost='sum(purchase_amount)/nullif(sum(purchase_qty),0)'
report('buy','Закупки','purchase_daily','purchase_date','dm_purchase_full',[C,D,('supplier_bk','Поставщик'),('category','Категория'),('sku','SKU')],[
('Итоги','tbl',f'SELECT sum(purchase_amount) "Стоимость",sum(purchase_qty) "Упаковки",{cost} "Цена за уп." @'),
('Расходы по месяцам','line',"""SELECT greatest(date_trunc('month',purchase_date::timestamp) AT TIME ZONE 'Europe/Moscow',to_timestamp(${__from}/1000.0)) AS "time",sum(purchase_amount) "Стоимость" @ GROUP BY 1 ORDER BY 1"""),
('Топ-5 товаров','h',"""SELECT sku||' · '||sku_name "Товар",sum(purchase_amount) "Стоимость" @ GROUP BY sku,sku_name ORDER BY 2 DESC,sku LIMIT 5"""),
('Структура закупок, %','v',"""SELECT coalesce(category,'∅') "Категория",100.0*sum(purchase_amount)/nullif(sum(sum(purchase_amount)) over(),0) "Доля, %" @ GROUP BY category ORDER BY 1"""),
('Топ-5 поставщиков','h',"""SELECT supplier_bk||' · '||supplier_name "Поставщик",sum(purchase_amount) "Стоимость" @ GROUP BY supplier_bk,supplier_name ORDER BY 2 DESC,supplier_bk LIMIT 5"""),
('Детализация','tbl',f'SELECT sku "SKU",supplier_bk "Код",supplier_name "Поставщик",sum(purchase_qty) "Упаковки",sum(purchase_amount) "Стоимость",{cost} "Цена за уп." @ GROUP BY sku,supplier_bk,supplier_name ORDER BY 5 DESC,sku,supplier_bk')])
hrs='sum(delivery_minutes_sum)/nullif(sum(timed_movement_count),0)/60.0'
sla='100.0*sum(late_movement_count)/nullif(sum(timed_movement_count),0)'
report('ship','Доставка','delivery_daily','delivery_date','dm_delivery_partition',[D,P],[
('Итоги','tbl',f'SELECT sum(movement_count) "Движения",sum(delivered_qty) "Упаковки",{hrs} "Часы",{sla} "Свыше 48 ч, %" @'),
('Движения по дням и РЦ','stack','SELECT delivery_date::text "Дата",dc_bk,sum(movement_count) "Движения" @ GROUP BY 1,2 ORDER BY 1,2'),
('Время по РЦ, ч','line',f"""SELECT delivery_date::timestamp AT TIME ZONE 'Europe/Moscow' AS "time",dc_bk AS metric,{hrs} AS value @ GROUP BY 1,2 ORDER BY 1,2"""),
('Нарушения SLA по РЦ, %','v',f'SELECT dc_bk "РЦ",{sla} "Свыше 48 ч, %" @ GROUP BY 1 ORDER BY 1'),
('Медленные маршруты · n = измерено','h',f"""SELECT dc_bk||' → '||pharmacy_bk||' · n='||sum(timed_movement_count)::text "Маршрут",{hrs} "Часы" @ GROUP BY dc_bk,pharmacy_bk HAVING sum(timed_movement_count)>0 ORDER BY 2 DESC,dc_bk,pharmacy_bk LIMIT 5"""),
('Полнота измерений, движений','tbl','SELECT dc_bk "РЦ",sum(movement_count) "Всего",sum(timed_movement_count) "Известно",sum(movement_count-timed_movement_count) "Неизвестно" @ GROUP BY 1 ORDER BY 1')])
tot='sum(gross_sales_amount) "Продажи",sum(refund_amount) "Возвраты",sum(net_sales_amount) "Нетто",sum(sale_receipt_count) "Чеки продаж",sum(gross_sales_amount)/nullif(sum(sale_receipt_count),0) "Средний чек"'
ph="""pharmacy_bk||' · '||pharmacy_name "Аптека" """
report('sales','Продажи и возвраты','pharmacy_sales_daily','sales_date','dm_pharmacy_sales_incremental',[C,('region','Регион'),('city','Город'),P],[
('Итоги','tbl','SELECT '+tot+' @'),
('Денежные потоки','line',"""SELECT sales_date::timestamp AT TIME ZONE 'Europe/Moscow' AS "time",sum(gross_sales_amount) "Продажи",sum(refund_amount) "Возвраты" @ GROUP BY 1 ORDER BY 1"""),
('Топ-10 аптек','h','SELECT '+ph+',sum(net_sales_amount) "Нетто" @ GROUP BY pharmacy_bk,pharmacy_name ORDER BY 2 DESC,pharmacy_bk LIMIT 10'),
('Возвраты к продажам, %','v','SELECT '+ph+',100.0*sum(refund_amount)/nullif(sum(gross_sales_amount),0) "Доля, %" @ GROUP BY 1 ORDER BY 1'),
('Нетто по рецептурности','v','SELECT sales_date::text "Дата",sum(rx_net_sales_amount) "Rx",sum(net_sales_amount-rx_net_sales_amount) "Остальные" @ GROUP BY 1 ORDER BY 1'),
('Сравнение аптек','tbl','SELECT '+ph+','+tot+' @ GROUP BY 1 ORDER BY 4 DESC,1')])
ship=json.loads(Path('boards/ship.json').read_text())
ship['panels'][2]['transformations']=[dict(id='groupingToMatrix',options=dict(rowField='Дата',columnField='dc_bk',valueField='Движения',emptyValue='zero'))]
Path('boards/ship.json').write_text(json.dumps(ship,ensure_ascii=False,indent=2))

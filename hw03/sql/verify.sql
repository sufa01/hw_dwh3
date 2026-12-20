SET TIME ZONE 'Europe/Moscow';
WITH src AS (
 SELECT ordered_at::date AS purchase_date,supplier_bk,dc_bk,sku,currency,
 count(*) AS n,sum(quantity) AS qty,sum(line_cost) AS amt
 FROM dwh_detailed.fact_purchase_line WHERE ordered_at < :'dt'::date+1
 GROUP BY 1,2,3,4,5
)
SELECT count(*) AS bad_groups FROM src s FULL JOIN datamart.purchase_daily t
USING(purchase_date,supplier_bk,dc_bk,sku,currency)
WHERE s.n IS DISTINCT FROM t.purchase_line_count OR s.qty IS DISTINCT FROM t.purchase_qty
OR s.amt IS DISTINCT FROM t.purchase_amount
OR (s.amt/nullif(s.qty,0) IS NULL) <> (t.avg_unit_cost IS NULL)
OR abs(s.amt/nullif(s.qty,0)-t.avg_unit_cost)>0.000001;
SELECT currency,count(*) AS groups_count,sum(purchase_line_count) AS lines,sum(purchase_amount) AS amount,
sum(purchase_qty) AS qty,sum(purchase_amount)/nullif(sum(purchase_qty),0) AS avg_price
FROM datamart.purchase_daily GROUP BY 1 ORDER BY 1;

INSERT INTO datamart.purchase_stage
SELECT f.ordered_at::date,f.supplier_bk,f.dc_bk,f.sku,f.currency,
 s.supplier_name,d.dc_name,k.sku_name,k.category,count(*),
 sum(f.quantity),sum(f.line_cost),sum(f.line_cost)::numeric(38,10)/nullif(sum(f.quantity),0)
FROM dwh_detailed.fact_purchase_line f
JOIN dwh_detailed.dim_supplier s USING(supplier_bk)
JOIN dwh_detailed.dim_distribution_center d USING(dc_bk)
JOIN dwh_detailed.dim_sku k USING(sku)
WHERE f.ordered_at < %s::date + 1
GROUP BY 1,2,3,4,5,6,7,8,9;

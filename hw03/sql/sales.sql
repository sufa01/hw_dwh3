INSERT INTO datamart.sales_stage
SELECT (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date,
       r.pharmacy_bk, r.currency,
       p.pharmacy_name,p.region,p.city,
       count(DISTINCT r.receipt_bk) FILTER (WHERE r.doc_type='sale'),
       count(DISTINCT r.receipt_bk) FILTER (WHERE r.doc_type='refund'),
       coalesce(sum(l.line_amount) FILTER (WHERE r.doc_type='sale'),0),
       coalesce(sum(l.line_amount) FILTER (WHERE r.doc_type='refund'),0),
       coalesce(sum(l.line_amount) FILTER (WHERE r.doc_type='sale'),0)
         - coalesce(sum(l.line_amount) FILTER (WHERE r.doc_type='refund'),0),
       coalesce(sum(l.quantity) FILTER (WHERE r.doc_type='sale'),0),
       coalesce(sum(l.quantity) FILTER (WHERE r.doc_type='refund'),0),
       coalesce(sum(l.quantity) FILTER (WHERE r.doc_type='sale'),0)
         - coalesce(sum(l.quantity) FILTER (WHERE r.doc_type='refund'),0),
       coalesce(sum(CASE WHEN l.is_rx_snapshot THEN
             CASE WHEN r.doc_type='sale' THEN l.line_amount
                  WHEN r.doc_type='refund' THEN -l.line_amount ELSE 0 END
             ELSE 0 END),0),
       sum(l.line_amount) FILTER (WHERE r.doc_type='sale')
         / nullif(count(DISTINCT r.receipt_bk) FILTER (WHERE r.doc_type='sale'),0)
FROM dwh_detailed.fact_sale_line l
JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
JOIN dwh_detailed.dim_pharmacy p USING(pharmacy_bk)
WHERE r.doc_type IN ('sale','refund')
  AND (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date=%s::date
GROUP BY 1,2,3,4,5,6;

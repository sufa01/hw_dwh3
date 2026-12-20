-- Manual confirmation helper, run only after the referenced loader batch is SUCCESS.
-- Production loader should write loading before its transaction and ready after commit.
BEGIN;
SET LOCAL TIME ZONE 'Europe/Moscow';
DELETE FROM datamart.dds_readiness WHERE business_date=:'dt'::date
  AND dataset IN ('purchases','deliveries','sales');
INSERT INTO datamart.dds_readiness
SELECT 'purchases', :'dt'::date,'ready',count(*),:'batch'
FROM dwh_detailed.fact_purchase_line
WHERE ordered_at >= :'dt'::date AND ordered_at < :'dt'::date+1
HAVING EXISTS (SELECT 1 FROM dwh_detailed.load_batches WHERE batch_id=:'batch' AND status='success');
INSERT INTO datamart.dds_readiness
SELECT 'deliveries', :'dt'::date,'ready',count(*),:'batch'
FROM dwh_detailed.fact_movement
WHERE movement_type='transfer' AND src_type='dc' AND dst_type='pharmacy'
  AND (moved_at AT TIME ZONE 'Europe/Moscow')::date=:'dt'::date
HAVING EXISTS (SELECT 1 FROM dwh_detailed.load_batches WHERE batch_id=:'batch' AND status='success');
INSERT INTO datamart.dds_readiness
SELECT 'sales', :'dt'::date,'ready',count(*),:'batch'
FROM dwh_detailed.fact_sale_line l JOIN dwh_detailed.fact_receipt r USING(receipt_bk)
WHERE r.doc_type IN ('sale','refund')
  AND (r.receipt_dt AT TIME ZONE 'Europe/Moscow')::date=:'dt'::date
HAVING EXISTS (SELECT 1 FROM dwh_detailed.load_batches WHERE batch_id=:'batch' AND status='success');
COMMIT;
SELECT * FROM datamart.dds_readiness WHERE business_date=:'dt'::date ORDER BY dataset;

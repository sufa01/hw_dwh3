-- Read-only checks; run manually after DDS_READY.
SELECT source_system,op,count(*) FROM raw.cdc_events GROUP BY 1,2 ORDER BY 1,2;
SELECT 'sales' AS entity,count(*) FROM contract_dwh.v_sale_line UNION ALL SELECT 'purchases',count(*) FROM contract_dwh.v_purchase_line UNION ALL SELECT 'movements',count(*) FROM contract_dwh.v_movement UNION ALL SELECT 'sku',count(*) FROM contract_dwh.v_sku UNION ALL SELECT 'customers',count(*) FROM contract_dwh.v_customer;
SELECT l.* FROM contract_dwh.v_sale_line l LEFT JOIN contract_dwh.v_batch b USING(batch_bk) WHERE b.batch_bk IS NULL OR b.sku<>l.sku LIMIT 20;
SELECT sku,count(*) FROM contract_dwh.v_sku_history WHERE valid_to IS NULL GROUP BY sku HAVING count(*)<>1;
SELECT a.sku,a.valid_from,b.valid_from FROM contract_dwh.v_sku_history a JOIN contract_dwh.v_sku_history b ON a.sku=b.sku AND a.valid_from<b.valid_from AND (a.valid_to IS NULL OR a.valid_to>b.valid_from);
SELECT batch_id,event_count,elapsed_seconds,offsets_json,status FROM dwh_detailed.load_batches ORDER BY loaded_at;

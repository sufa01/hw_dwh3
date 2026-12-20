CREATE OR REPLACE VIEW contract_dwh.v_customer AS SELECT customer_bk, birth_year, sex, city, region, loyalty_level, marketing_opt_in, registered_at FROM dwh_detailed.dim_customer;

CREATE OR REPLACE VIEW contract_dwh.v_sku AS SELECT sku, sku_name, inn_name, manufacturer_name, drug_form, category, is_rx, is_vital, pack_qty, is_active FROM dwh_detailed.dim_sku;

CREATE OR REPLACE VIEW contract_dwh.v_pharmacy AS SELECT pharmacy_bk, pharmacy_name, region, city, address, opened_at, closed_at, is_active FROM dwh_detailed.dim_pharmacy;

CREATE OR REPLACE VIEW contract_dwh.v_batch AS SELECT batch_bk, sku, series_no, manufactured_date, expiry_date, received_at FROM dwh_detailed.dim_batch;

CREATE OR REPLACE VIEW contract_dwh.v_supplier AS SELECT supplier_bk, supplier_name, country, is_active FROM dwh_detailed.dim_supplier;

CREATE OR REPLACE VIEW contract_dwh.v_distribution_center AS SELECT dc_bk, dc_name, region, city, is_active FROM dwh_detailed.dim_distribution_center;

CREATE OR REPLACE VIEW contract_dwh.v_purchase_line AS SELECT purchase_bk, line_no, supplier_bk, dc_bk, sku, batch_bk, ordered_at, received_at, quantity, unit_cost, line_cost, currency FROM dwh_detailed.fact_purchase_line;

CREATE OR REPLACE VIEW contract_dwh.v_movement AS SELECT m.movement_bk, m.batch_bk, m.sku, m.movement_type, m.src_type, m.src_bk, m.dst_type, CASE WHEN lower(m.dst_type)='customer' AND c.customer_bk IS NULL THEN NULL ELSE m.dst_bk END AS dst_bk, m.qty, m.dispatched_at, m.moved_at FROM dwh_detailed.fact_movement m LEFT JOIN dwh_detailed.dim_customer c ON m.dst_bk=c.customer_bk;

CREATE OR REPLACE VIEW contract_dwh.v_price_history AS SELECT sku, price_scope, scope_bk, price, currency, valid_from, valid_to, is_current FROM dwh_detailed.dim_price_history;

CREATE OR REPLACE VIEW contract_dwh.v_sale_line AS SELECT l.receipt_bk, l.line_no, l.sku, l.batch_bk, l.quantity, l.unit_price, l.line_discount, l.line_amount, l.is_rx_snapshot, l.sku_name_snapshot, h.pharmacy_bk, CASE WHEN c.customer_bk IS NOT NULL THEN h.customer_bk END AS customer_bk, h.receipt_dt, h.doc_type, h.parent_receipt_bk, h.currency FROM dwh_detailed.fact_sale_line l JOIN dwh_detailed.fact_receipt h USING(receipt_bk) LEFT JOIN dwh_detailed.dim_customer c ON h.customer_bk=c.customer_bk;

CREATE OR REPLACE VIEW contract_dwh.v_sku_history AS SELECT sku,sku_name,category,is_rx,valid_from,valid_to FROM dwh_detailed.dim_sku_history;

CREATE OR REPLACE VIEW contract_dwh.v_cdc_events AS SELECT source_system,source_schema || '.' || source_table AS source_table,event_key::text AS event_key,op,topic,partition_id,kafka_offset,received_at AS ingested_at FROM raw.cdc_events;

CREATE OR REPLACE VIEW contract_dwh.v_load_batches AS SELECT batch_id,offsets_json,status FROM dwh_detailed.load_batches;

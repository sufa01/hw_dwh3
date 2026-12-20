CREATE SCHEMA IF NOT EXISTS datamart;
CREATE SCHEMA IF NOT EXISTS contract_dm;
CREATE TABLE IF NOT EXISTS datamart.purchase_daily(
 purchase_date date NOT NULL,supplier_bk text NOT NULL,dc_bk text NOT NULL,sku text NOT NULL,currency text NOT NULL,
 supplier_name text,dc_name text,sku_name text,category text,purchase_line_count bigint,
 purchase_qty numeric,purchase_amount numeric,avg_unit_cost numeric(38,10),
 PRIMARY KEY(purchase_date,supplier_bk,dc_bk,sku,currency)) DISTRIBUTED BY(supplier_bk);
CREATE TABLE IF NOT EXISTS datamart.refresh_log(
 dag_id text,run_id text,batch_id text NOT NULL,status text NOT NULL,strategy text NOT NULL,
 scope_json text NOT NULL,rows_written bigint NOT NULL,business_date date NOT NULL,
 finished_at timestamptz DEFAULT clock_timestamp(),PRIMARY KEY(dag_id,run_id)) DISTRIBUTED BY(dag_id);
CREATE TABLE IF NOT EXISTS datamart.dds_readiness(
 dataset text,business_date date,status text NOT NULL,row_count bigint NOT NULL,
 loader_batch text NOT NULL, PRIMARY KEY(dataset,business_date)) DISTRIBUTED BY(dataset);
CREATE TABLE IF NOT EXISTS datamart.purchase_stage (LIKE datamart.purchase_daily) DISTRIBUTED BY(supplier_bk);
CREATE OR REPLACE VIEW contract_dm.v_purchase_daily AS SELECT * FROM datamart.purchase_daily;
CREATE OR REPLACE VIEW contract_dm.v_refresh_log AS SELECT dag_id,run_id,batch_id,status,strategy,scope_json,rows_written,business_date FROM datamart.refresh_log;
CREATE OR REPLACE VIEW contract_dm.v_dds_readiness AS SELECT dataset,business_date,status,row_count FROM datamart.dds_readiness;
DO $$ BEGIN IF NOT EXISTS(SELECT FROM pg_roles WHERE rolname='bi_hw03') THEN CREATE ROLE bi_hw03 LOGIN PASSWORD 'bi_local03'; END IF; END $$;
GRANT USAGE ON SCHEMA datamart TO bi_hw03;
GRANT SELECT ON datamart.purchase_daily,datamart.refresh_log TO bi_hw03;
ALTER DEFAULT PRIVILEGES IN SCHEMA datamart GRANT SELECT ON TABLES TO bi_hw03;


-- Delivery is physically partitioned by Moscow acceptance date.
CREATE TABLE IF NOT EXISTS datamart.delivery_daily(
 delivery_date date NOT NULL,dc_bk text NOT NULL,pharmacy_bk text NOT NULL,
 movement_count bigint NOT NULL,delivered_qty numeric NOT NULL,
 timed_movement_count bigint NOT NULL,delivery_minutes_sum numeric NOT NULL,
 avg_delivery_minutes numeric(38,10),late_movement_count bigint NOT NULL,late_share numeric(38,10),
 PRIMARY KEY(delivery_date,dc_bk,pharmacy_bk)
) PARTITION BY RANGE(delivery_date) (START ('2020-01-01') INCLUSIVE END ('2035-01-01') EXCLUSIVE EVERY (INTERVAL '1 day'))
DISTRIBUTED BY (dc_bk);
CREATE TABLE IF NOT EXISTS datamart.delivery_stage (LIKE datamart.delivery_daily INCLUDING DEFAULTS)
DISTRIBUTED BY (dc_bk);
CREATE TABLE IF NOT EXISTS datamart.delivery_source_snapshot(
 movement_bk text PRIMARY KEY,d date,dc_bk text,pharmacy_bk text,qty numeric,
 dispatched_at timestamptz,moved_at timestamptz
) DISTRIBUTED BY (movement_bk);

CREATE TABLE IF NOT EXISTS datamart.pharmacy_sales_daily(
 sales_date date NOT NULL,pharmacy_bk text NOT NULL,currency text NOT NULL,
 pharmacy_name text NOT NULL,region text NOT NULL,city text NOT NULL,
 sale_receipt_count bigint NOT NULL,refund_receipt_count bigint NOT NULL,
 gross_sales_amount numeric NOT NULL,refund_amount numeric NOT NULL,net_sales_amount numeric NOT NULL,
 sold_qty numeric NOT NULL,returned_qty numeric NOT NULL,net_qty numeric NOT NULL,
 rx_net_sales_amount numeric NOT NULL,avg_sale_receipt numeric(38,10),
 PRIMARY KEY(sales_date,pharmacy_bk,currency)
) DISTRIBUTED BY (pharmacy_bk);
CREATE TABLE IF NOT EXISTS datamart.sales_stage (LIKE datamart.pharmacy_sales_daily)
DISTRIBUTED BY (pharmacy_bk);
CREATE TABLE IF NOT EXISTS datamart.sales_source_snapshot(
 receipt_bk text NOT NULL,line_no integer NOT NULL,d date,pharmacy_bk text,currency text,
 doc_type text,quantity numeric,line_amount numeric,is_rx_snapshot boolean,
 pharmacy_name text,region text,city text,
 PRIMARY KEY(receipt_bk,line_no)
) DISTRIBUTED BY (receipt_bk);

CREATE OR REPLACE VIEW contract_dm.v_delivery_daily AS SELECT * FROM datamart.delivery_daily;
CREATE OR REPLACE VIEW contract_dm.v_pharmacy_sales_daily AS SELECT * FROM datamart.pharmacy_sales_daily;
GRANT SELECT ON datamart.delivery_daily,datamart.pharmacy_sales_daily TO bi_hw03;

CREATE SCHEMA IF NOT EXISTS raw;

CREATE SCHEMA IF NOT EXISTS dwh_detailed;

CREATE SCHEMA IF NOT EXISTS contract_dwh;

CREATE TABLE IF NOT EXISTS raw.cdc_events (source_system text NOT NULL, source_schema text NOT NULL, source_table text NOT NULL, event_key jsonb NOT NULL, op text NOT NULL, payload jsonb NOT NULL, topic text NOT NULL, partition_id integer NOT NULL, kafka_offset bigint NOT NULL, received_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(topic,partition_id,kafka_offset)) DISTRIBUTED BY(topic,partition_id,kafka_offset);
CREATE TABLE IF NOT EXISTS dwh_detailed.load_batches (batch_id text PRIMARY KEY, offsets_json text NOT NULL, status text NOT NULL, event_count bigint NOT NULL, elapsed_seconds numeric NOT NULL, loaded_at timestamptz DEFAULT now()) DISTRIBUTED BY(batch_id);
CREATE TABLE IF NOT EXISTS dwh_detailed.watermarks (topic text, partition_id integer, next_offset bigint NOT NULL, PRIMARY KEY(topic,partition_id)) DISTRIBUTED BY(topic,partition_id);
CREATE TABLE IF NOT EXISTS dwh_detailed.dim_sku_history (sku text NOT NULL, sku_name text NOT NULL, category text NOT NULL, is_rx boolean NOT NULL, valid_from timestamptz NOT NULL, valid_to timestamptz, PRIMARY KEY(sku,valid_from)) DISTRIBUTED BY(sku);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_customer (customer_bk text NOT NULL, birth_year bigint, sex text, city text, region text, loyalty_level text, marketing_opt_in boolean, registered_at timestamptz, PRIMARY KEY (customer_bk)) DISTRIBUTED BY (customer_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_sku (sku text NOT NULL, sku_name text, inn_name text, manufacturer_name text, drug_form text, category text, is_rx boolean, is_vital boolean, pack_qty numeric(18,4), is_active boolean, PRIMARY KEY (sku)) DISTRIBUTED BY (sku);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_pharmacy (pharmacy_bk text NOT NULL, pharmacy_name text, region text, city text, address text, opened_at date, closed_at date, is_active boolean, PRIMARY KEY (pharmacy_bk)) DISTRIBUTED BY (pharmacy_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_batch (batch_bk text NOT NULL, sku text, series_no text, manufactured_date date, expiry_date date, received_at timestamptz, PRIMARY KEY (batch_bk)) DISTRIBUTED BY (batch_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_supplier (supplier_bk text NOT NULL, supplier_name text, country text, is_active boolean, PRIMARY KEY (supplier_bk)) DISTRIBUTED BY (supplier_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_distribution_center (dc_bk text NOT NULL, dc_name text, region text, city text, is_active boolean, PRIMARY KEY (dc_bk)) DISTRIBUTED BY (dc_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.fact_purchase_line (purchase_bk text NOT NULL, line_no bigint NOT NULL, supplier_bk text, dc_bk text, sku text, batch_bk text, ordered_at timestamptz, received_at timestamptz, quantity numeric(18,4), unit_cost numeric(18,4), line_cost numeric(18,4), currency text, PRIMARY KEY (purchase_bk, line_no)) DISTRIBUTED BY (purchase_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.fact_movement (movement_bk text NOT NULL, batch_bk text, sku text, movement_type text, src_type text, src_bk text, dst_type text, dst_bk text, qty numeric(18,4), dispatched_at timestamptz, moved_at timestamptz, PRIMARY KEY (movement_bk)) DISTRIBUTED BY (movement_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.dim_price_history (sku text NOT NULL, price_scope text NOT NULL, scope_bk text NOT NULL, price numeric(18,4), currency text, valid_from timestamptz NOT NULL, valid_to timestamptz, is_current boolean, PRIMARY KEY (sku, price_scope, scope_bk, valid_from)) DISTRIBUTED BY (sku);

CREATE TABLE IF NOT EXISTS dwh_detailed.fact_sale_line (receipt_bk text NOT NULL, line_no bigint NOT NULL, sku text, batch_bk text, quantity numeric(18,4), unit_price numeric(18,4), line_discount numeric(18,4), line_amount numeric(18,4), is_rx_snapshot boolean, sku_name_snapshot text, PRIMARY KEY (receipt_bk, line_no)) DISTRIBUTED BY (receipt_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.fact_receipt (receipt_bk text NOT NULL, pharmacy_bk text, customer_bk text, receipt_dt timestamptz, doc_type text, parent_receipt_bk text, currency text, PRIMARY KEY (receipt_bk)) DISTRIBUTED BY (receipt_bk);

CREATE TABLE IF NOT EXISTS dwh_detailed.event_lineage (topic text, partition_id integer, kafka_offset bigint, event_key text, business_key text, batch_id text, op text, PRIMARY KEY(topic,partition_id,kafka_offset)) DISTRIBUTED BY(topic,partition_id,kafka_offset);

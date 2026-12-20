-- Temporary diagnostic contract view for the PostgreSQL Raw sink.
-- For submission, Raw must be placed in the chosen OLAP engine per HW02.
CREATE SCHEMA IF NOT EXISTS contract_dwh;
CREATE OR REPLACE VIEW contract_dwh.v_cdc_events AS
SELECT source_system, source_schema || '.' || source_table AS source_table,
       event_key, op, topic, partition_id, kafka_offset, received_at, payload
FROM raw.cdc_events;

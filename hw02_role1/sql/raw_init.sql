CREATE SCHEMA IF NOT EXISTS raw;
CREATE TABLE IF NOT EXISTS raw.cdc_events (
  source_system text NOT NULL,
  source_schema text NOT NULL,
  source_table text NOT NULL,
  event_key jsonb,
  op text,
  payload jsonb NOT NULL,
  topic text NOT NULL,
  partition_id integer NOT NULL,
  kafka_offset bigint NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (topic, partition_id, kafka_offset)
);
CREATE INDEX IF NOT EXISTS ix_raw_cdc_source_table ON raw.cdc_events(source_system, source_schema, source_table);
CREATE INDEX IF NOT EXISTS ix_raw_cdc_received_at ON raw.cdc_events(received_at);

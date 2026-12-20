#!/usr/bin/env python3
"""Idempotent Kafka CDC sink for the HW01 app-schema tables into Raw PostgreSQL."""
import json, os, re, sys, time
from confluent_kafka import Consumer, KafkaError
import psycopg2

TOPIC_RE = os.getenv("TOPIC_REGEX", r"^(crm|catalog|pos|wms)\.app\..+$")

def source_system(topic: str) -> str:
    return topic.split(".", 1)[0]

def parse_event(topic, key, value):
    if value is None:  # tombstones disabled in connector; skip defensively
        return None
    envelope = json.loads(value.decode("utf-8") if isinstance(value, bytes) else value)
    payload = envelope.get("payload", envelope) if isinstance(envelope, dict) else envelope
    source = payload.get("source", {}) if isinstance(payload, dict) else {}
    schema = source.get("schema") or "app"
    table = source.get("table") or topic.rsplit(".", 1)[-1]
    op = payload.get("op") if isinstance(payload, dict) else None
    if key is None:
        key_json = None
    else:
        if isinstance(key, bytes):
            key = key.decode("utf-8", errors="replace")
        try:
            key_json = json.dumps(json.loads(key), ensure_ascii=False)
        except (json.JSONDecodeError, TypeError):
            key_json = json.dumps(key, ensure_ascii=False)
    return source_system(topic), schema, table, key_json, op, json.dumps(envelope, ensure_ascii=False)

def main():
    consumer = Consumer({
        "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP", "kafka:9092"),
        "group.id": os.getenv("RAW_CONSUMER_GROUP", "hw2-raw-ingest"),
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    conn = None
    for attempt in range(60):
        try:
            conn = psycopg2.connect(os.environ["RAW_DSN"])
            break
        except psycopg2.OperationalError:
            time.sleep(2)
    if conn is None:
        raise RuntimeError("Raw PostgreSQL did not become available")
    consumer.subscribe([re.compile(TOPIC_RE)])
    print(f"Raw consumer subscribed to {TOPIC_RE}", flush=True)
    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                print(f"Kafka error: {msg.error()}", file=sys.stderr, flush=True)
                continue
            parsed = parse_event(msg.topic(), msg.key(), msg.value())
            if parsed is None:
                consumer.commit(message=msg, asynchronous=False)
                continue
            src, schema, table, key_json, op, envelope = parsed
            try:
                with conn.cursor() as cur:
                    cur.execute("""INSERT INTO raw.cdc_events
                        (source_system, source_schema, source_table, event_key, op, payload,
                         topic, partition_id, kafka_offset)
                        VALUES (%s,%s,%s,%s::jsonb,%s,%s::jsonb,%s,%s,%s)
                        ON CONFLICT (topic, partition_id, kafka_offset) DO NOTHING""",
                        (src, schema, table, key_json, op, envelope,
                         msg.topic(), msg.partition(), msg.offset()))
                conn.commit()
                consumer.commit(message=msg, asynchronous=False)
            except Exception:
                conn.rollback()
                raise
    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()
        conn.close()

if __name__ == "__main__":
    main()

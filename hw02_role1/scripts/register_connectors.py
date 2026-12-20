#!/usr/bin/env python3
"""Register Debezium connectors for HW01 CRM, Catalog, POS, WMS app tables."""
import json, os, time, urllib.request, urllib.error

CONNECT_URL = os.getenv("CONNECT_URL", "http://kafka-connect:8083")
DBS = {
    "crm": "crm_service_db",
    "catalog": "catalog_service_db",
    "pos": "pos_service_db",
    "wms": "wms_service_db",
}
def http(method, url, data=None):
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status, resp.read().decode("utf-8", errors="replace")

def connector(service, database):
    prefix = f"HW2_{service.upper()}_"
    host = os.getenv(prefix + "HOST", "postgres")
    port = os.getenv(prefix + "PORT", "5432")
    user = os.getenv(prefix + "USER", "postgres")
    password = os.getenv(prefix + "PASSWORD", "postgres_dev_only")
    return {
      "name": f"hw2-{service}-cdc",
      "config": {
        "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
        "tasks.max": "1",
        "database.hostname": host,
        "database.port": port,
        "database.user": user,
        "database.password": password,
        "database.dbname": database,
        "topic.prefix": service,
        "plugin.name": "pgoutput",
        "slot.name": f"hw2_{service}_slot",
        "publication.name": "cdc_app",
        "publication.autocreate.mode": "disabled",
        "snapshot.mode": "initial",
        "schema.include.list": "app",
        "table.include.list": r"app\..*",
        "column.exclude.list": r"app\.customer\.(email|phone)",
        "tombstones.on.delete": "false",
        "decimal.handling.mode": "string",
        "time.precision.mode": "connect",
        "heartbeat.interval.ms": "10000",
        "include.schema.changes": "false",
        "key.converter": "org.apache.kafka.connect.json.JsonConverter",
        "value.converter": "org.apache.kafka.connect.json.JsonConverter",
        "key.converter.schemas.enable": "false",
        "value.converter.schemas.enable": "false",
      }
    }

def main():
    for _ in range(90):
        try:
            http("GET", CONNECT_URL + "/connectors")
            break
        except Exception:
            time.sleep(2)
    else:
        raise SystemExit("Kafka Connect REST unavailable after 180s")
    for service, database in DBS.items():
        name = f"hw2-{service}-cdc"
        body = connector(service, database)
        try:
            http("PUT", CONNECT_URL + f"/connectors/{name}/config", body["config"])
            print(f"Updated connector {name}", flush=True)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                http("POST", CONNECT_URL + "/connectors", body)
                print(f"Created connector {name}", flush=True)
            else:
                raise
    print("All four connector configs submitted.", flush=True)

if __name__ == "__main__":
    main()

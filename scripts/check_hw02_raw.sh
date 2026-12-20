#!/usr/bin/env bash
set -euo pipefail
echo "=== HW02 connector status ==="
for c in hw2-crm-cdc hw2-catalog-cdc hw2-pos-cdc hw2-wms-cdc; do
  echo "--- $c ---"
  curl -fsS "http://localhost:8083/connectors/$c/status" || true
  echo
done
echo "=== Raw event counts ==="
docker exec hw02-raw-postgres psql -U raw_user -d raw_db -c \
  "SELECT source_system, source_schema, source_table, op, count(*) AS events
   FROM raw.cdc_events GROUP BY 1,2,3,4 ORDER BY 1,2,3,4;"
echo "=== Raw view smoke test ==="
docker exec hw02-raw-postgres psql -U raw_user -d raw_db -c \
  "SELECT count(*) FROM contract_dwh.v_cdc_events;"

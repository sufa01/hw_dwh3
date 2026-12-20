#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
gp(){ docker compose exec -T -e PGPASSWORD=gp_local_password greenplum /bin/bash -c 'source /usr/local/greenplum-db/greenplum_path.sh && exec psql "$@"' _ -X -v ON_ERROR_STOP=1 -h localhost -U gpadmin -d demo "$@"; }
case "${1:-}" in
  info)
    gp -c "SET TIME ZONE 'Europe/Moscow'; SELECT min(ordered_at)::date,max(ordered_at)::date,count(*) FROM dwh_detailed.fact_purchase_line; SELECT batch_id,status,loaded_at FROM dwh_detailed.load_batches ORDER BY loaded_at DESC LIMIT 8;"
    docker compose exec -T airflow-scheduler airflow dags list-import-errors ;;
  ready)
    gp -v dt="${2:?YYYY-MM-DD}" -v batch="${3:?loader_batch}" < hw03/sql/ready.sql ;;
  run|retry)
    dt=${2:?YYYY-MM-DD}; dag=dm_purchase_full; label=buy ;;
  run-delivery|retry-delivery)
    dt=${2:?YYYY-MM-DD}; dag=dm_delivery_partition; label=delivery ;;
  run-sales|retry-sales)
    dt=${2:?YYYY-MM-DD}; dag=dm_pharmacy_sales_incremental; label=sales ;;
  status)
    docker compose exec -T airflow-scheduler airflow dags list-runs -d dm_purchase_full --no-backfill | head -n 16 || true
    gp -c "SELECT * FROM datamart.refresh_log ORDER BY finished_at DESC LIMIT 10" ;;
  status-all)
    for dag in dm_purchase_full dm_delivery_partition dm_pharmacy_sales_incremental; do
      echo "=== $dag ==="
      docker compose exec -T airflow-scheduler airflow dags list-runs -d "$dag" --no-backfill | head -n 12 || true
    done
    gp -c "SELECT dag_id,run_id,batch_id,status,strategy,scope_json,rows_written,business_date,finished_at FROM datamart.refresh_log ORDER BY finished_at DESC LIMIT 20" ;;
  verify)
    gp -v dt="${2:?YYYY-MM-DD}" < hw03/sql/verify.sql ;;
  bi)
    gp -v first="${2:?start}" -v last="${3:?end}" -v ccy="${4:-RUB}" < hw03/sql/bi.sql ;;
  *)
    echo 'info | ready DATE BATCH | run DATE | retry DATE | run-delivery DATE | retry-delivery DATE | run-sales DATE | retry-sales DATE | status | status-all | verify DATE | bi START END CCY'
    exit 2 ;;
esac

if [[ "${1:-}" =~ ^(run|retry|run-delivery|retry-delivery|run-sales|retry-sales)$ ]]; then
  [[ "$dt" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "Дата должна быть YYYY-MM-DD" >&2; exit 2; }
  extra=''
  [[ "$1" == retry* ]] && extra=',"test_fail_once":"after_publish"'
  id="manual_${label}_$(date +%s)"
  docker compose exec -T airflow-scheduler airflow dags trigger "$dag" -r "$id" --conf "{\"business_date\":\"$dt\",\"batch_id\":\"$id\"$extra}"
fi

# HW02 — Человек 1 (адаптировано к вашему HW01)

## Проверено: это ваш HW01
В архиве HW01 обнаружены четыре базы в одном PostgreSQL primary:
- `crm_service_db`
- `catalog_service_db`
- `pos_service_db`
- `wms_service_db`

Сервис PostgreSQL в Compose: `postgres`, контейнер: `hw01-postgres`, порт primary: `5432`.
Таблицы находятся в схеме `app` (не `public`).
В `infra/init/03_cdc.sh` уже создаётся publication `cdc_app` во всех четырёх базах
(для всех таблиц) и устанавливается `REPLICA IDENTITY FULL`.
Primary запускается с `wal_level=logical`, replication slots/senders настроены.

## Что добавлено
- `docker-compose.hw2.yaml`: Kafka (KRaft), Kafka Connect/Debezium, автоматический запуск HW01 seed generator, регистрация 4 коннекторов, временный PostgreSQL Raw sink, Raw consumer.
- `hw02_role1/scripts/register_connectors.py`: коннекторы Debezium настроены на реальные БД HW01 и `app.*`.
- `hw02_role1/scripts/raw_consumer.py`: сохраняет CDC envelopes и технические поля, ключ Raw уникален по topic/partition/offset.
- `hw02_role1/sql/raw_init.sql`: Raw таблица.
- `hw02_role1/sql/raw_contract_view.sql`: диагностическое view.
- `scripts/check_hw02_raw.sh`: показывает статусы коннекторов и группировку Raw событий.
- `docs/HW02_ROLE1.md`: подробная инструкция, диагностика и ограничения.

## Запуск (из корня HW01)
Сначала убедитесь, что Docker Desktop запущен. Для чистого стенда:

```bash
docker compose -f compose.yaml -f docker-compose.hw2.yaml up -d
```

Compose HW02 использует network `hw`, объявленную в `compose.yaml` HW01. Существующий compose HW01 не заменяется. При первом запуске сервис `hw02-seed` добавляет начальные синтетические данные в четыре БД (скрипт HW01 повторно запускаем: BK вставляются с `ON CONFLICT DO NOTHING`).

## Проверка
```bash
bash scripts/check_hw02_raw.sh
```
Проверка коннекторов:
```bash
curl -s http://localhost:8083/connectors
curl -s http://localhost:8083/connectors/hw2-crm-cdc/status
curl -s http://localhost:8083/connectors/hw2-catalog-cdc/status
curl -s http://localhost:8083/connectors/hw2-pos-cdc/status
curl -s http://localhost:8083/connectors/hw2-wms-cdc/status
```
Raw:
```bash
docker exec hw02-raw-postgres psql -U raw_user -d raw_db -c 'SELECT source_system,source_table,op,count(*) FROM raw.cdc_events GROUP BY 1,2,3 ORDER BY 1,2,3;'
```

## Принцип настройки Debezium
Каждый коннектор подключается к `postgres:5432` в пределах Compose network, но к отдельной базе:
- CRM → `crm_service_db`, topic prefix `crm`
- Catalog → `catalog_service_db`, topic prefix `catalog`
- POS → `pos_service_db`, topic prefix `pos`
- WMS → `wms_service_db`, topic prefix `wms`

Debezium захватывает базовые физические таблицы в `app`, не contract views. Publication `cdc_app` уже создаётся скриптом HW01. У коннекторов уникальные replication slots (`hw2_crm_slot` и т. п.). Конфигурация исключает `app.customer.email` и `app.customer.phone` из CDC.

## Ограничение для финальной сдачи HW02
**Raw sink в этом пакете — PostgreSQL для интеграционного теста/проверки роли 1.** По HW02 raw должен физически храниться в выбранном OLAP (Greenplum/StarRocks) или в S3 для Trino+Iceberg. Это нужно интегрировать с выбором движка в вашей DDS части и изменить consumer/Raw sink, прежде чем считать весь HW02 соответствующим условию.

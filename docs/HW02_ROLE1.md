# HW02 — Инфраструктурная часть (Человек 1)

## Источники и CDC
HW01 содержит один PostgreSQL primary с четырьмя БД: `crm_service_db`, `catalog_service_db`, `pos_service_db`, `wms_service_db`.
Физические таблицы размещены в схеме `app`. CDC настраивается для `app.*`, contract views не являются источниками CDC.

В HW01 уже включён `wal_level=logical`; init-скрипт создаёт publication `cdc_app` и устанавливает `REPLICA IDENTITY FULL` для таблиц `app`. Debezium использует publication без создания собственной публикации.

| Source DB | Connector | Topic prefix | Slot |
|---|---|---|---|
| `crm_service_db` | `hw2-crm-cdc` | `crm` | `hw2_crm_slot` |
| `catalog_service_db` | `hw2-catalog-cdc` | `catalog` | `hw2_catalog_slot` |
| `pos_service_db` | `hw2-pos-cdc` | `pos` | `hw2_pos_slot` |
| `wms_service_db` | `hw2-wms-cdc` | `wms` | `hw2_wms_slot` |

Topics имеют формат `<prefix>.app.<table>`. События снимка и изменения поступают в Kafka. Raw consumer сохраняет envelope целиком и технические поля.

## Автоматический seed при запуске\n\nCompose запускает одноразовый сервис `hw02-seed` после healthcheck primary и до регистрации CDC. Он вызывает генератор HW01 с seed `20261019`. Генератор использует `ON CONFLICT DO NOTHING` для бизнес-ключей, поэтому повторное выполнение не должно создавать дубли BK.\n\n## Raw technical contract
`raw.cdc_events` содержит `source_system`, `source_schema`, `source_table`, `event_key`, `op`, `payload`, `topic`, `partition_id`, `kafka_offset`, `received_at`. Уникальность — `(topic, partition_id, kafka_offset)`, что делает повторную доставку события идемпотентной.

## Ограничения
Промежуточный Raw sink в данном пакете — PostgreSQL. Он предназначен для проверки CDC/consumer и не заменяет требование HW02 разместить Raw в выбранном OLAP (Greenplum/StarRocks) или S3/Iceberg для Trino. Уточнить финальный sink после выбора движка в DDS части.

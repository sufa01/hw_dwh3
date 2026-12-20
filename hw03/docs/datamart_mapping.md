# DDS → витрины → Grafana

| Отчёт | Ключ | Вход dwh_detailed | Выход datamart | DAG |
|---|---|---|---|---|
| hw03-buy | purchase_date, supplier_bk, dc_bk, sku, currency | fact_purchase_line + dim_supplier по supplier_bk + dim_distribution_center по dc_bk + dim_sku по sku | purchase_daily | dm_purchase_full |
| hw03-ship (часть 2) | delivery_date, dc_bk, pharmacy_bk | fact_movement | delivery_daily | dm_delivery_partition |
| hw03-sales (часть 2) | sales_date, pharmacy_bk, currency | fact_sale_line + fact_receipt + dim_pharmacy | pharmacy_sales_daily | dm_pharmacy_sales_incremental |

Закупки распределены по supplier_bk. Вход — все строки до следующей полуночи МСК без ограничения received_at. Дата заказа из ordered_at. Справочники текущие. Число строк COUNT(*), объём SUM(quantity), сумма SUM(line_cost), цена отношение сумм с NULLIF. Уникальность справочников обеспечивают ключи ДЗ2. Отсутствие связи проявится в verify.sql как расхождение групп.
Расчёт в purchase_stage, полный TRUNCATE и INSERT SELECT * FROM datamart.purchase_stage в одной транзакции каждый раз заменяют все ключи, включая исчезнувшие. Добавление только новых строк сохранило бы устаревшие категории. После commit отдельная транзакция заменяет запись журнала для dag_id/run_id. Сбой между ними приводит к полному повтору. Отдельного watermark для полного расчёта нет.
contract_dm.v_purchase_daily, v_refresh_log и v_dds_readiness только проецируют физические поля. BI читает datamart, бизнес-дата берётся по последнему finished_at успешного запуска, включая исторический пересчёт. На второй части дополните фактические стратегии по PART2.md.


## Часть 2 — реализация в этой сборке

- `dm_delivery_partition`: снимок `delivery_source_snapshot` сравнивается с актуальным DDS по `movement_bk`; в область входят старые и новые даты. Для каждого дня целиком пересчитывается `delivery_stage`, затем выполняется `EXCHANGE PARTITION`. Пустой staging также обменивается, чтобы удалить прежний день.
- `dm_pharmacy_sales_incremental`: `sales_source_snapshot` сравнивается по `(receipt_bk,line_no)`; область — объединение старых и новых `(sales_date,pharmacy_bk,currency)`. По каждому ключу staging пересчитывается из всех актуальных строк группы, затем выполняются DELETE и INSERT.
- Снимки источника обновляются после публикации. При `test_fail_once=after_publish` снимок и журнал не обновляются, поэтому retry повторяет ту же область идемпотентно.
- Проверка загрузчика через `ready.sql` является ручным подтверждением batch для локальной отладки. Для зачёта штатный загрузчик ДЗ2 должен сам записывать `loading` до загрузки и `ready` после commit, включая пустые дни.

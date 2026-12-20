# Журнал загрузки DDS

## 1. Окружение

- Дата: 01.12.2026
- СУБД: Greenplum 7.1.0
- Модель: Dimensional Modeling
- Источники: CRM, Catalog, POS, WMS
- CDC: Debezium + Apache Kafka
- Seed: 20261019
- Среда: Docker Desktop, macOS, ARM64

## 2. Результаты загрузок

| Прогон | Batch ID | Прочитано | Новых событий | Вставлено | Удалено/заменено | Время, с | Статус |
|---|---|---:|---:|---:|---:|---:|---|
| Initial | initial | 191292 | 191292 | 119316 | 0 | 20.239 | success |
| Delta | c9d483cd26c940c89d3c3653e4dcb526-delta | 10 | 10 | 8 | 0 | 1.288 | success |
| Replay | c9d483cd26c940c89d3c3653e4dcb526-delta | 10 | 0 | 0 | 0 | 0.632 | success |
| History | c9d483cd26c940c89d3c3653e4dcb526-history | 3 | 3 | 3 | 2 | 0.890 | success |
| Privacy | c9d483cd26c940c89d3c3653e4dcb526-privacy | 1 | 1 | 0 | 1 | 0.826 | success |

Время измерено загрузчиком DDS и не включает запуск инфраструктуры.

## 3. Диапазоны Kafka offsets

Используются полуоткрытые интервалы [start_offset, end_offset).

### Initial

| Topic | Partition | Start offset | End offset |
|---|---:|---:|---:|
| catalog.app.price | 0 | 0 | 1800 |
| catalog.app.sku | 0 | 0 | 600 |
| crm.app.customer | 0 | 0 | 2500 |
| crm.app.loyalty_card | 0 | 0 | 1800 |
| pos.app.batch_snapshot | 0 | 0 | 4000 |
| pos.app.payment | 0 | 0 | 21176 |
| pos.app.pharmacy | 0 | 0 | 40 |
| pos.app.receipt | 0 | 0 | 61176 |
| pos.app.receipt_line | 0 | 0 | 61176 |
| wms.app.batch | 0 | 0 | 4000 |
| wms.app.distribution_center | 0 | 0 | 4 |
| wms.app.movement | 0 | 0 | 22000 |
| wms.app.purchase_line | 0 | 0 | 6000 |
| wms.app.stock | 0 | 0 | 5000 |
| wms.app.supplier | 0 | 0 | 20 |

### Delta

| Topic | Partition | Start offset | End offset |
|---|---:|---:|---:|
| catalog.app.price | 0 | 1800 | 1801 |
| catalog.app.sku | 0 | 600 | 601 |
| crm.app.customer | 0 | 2500 | 2501 |
| pos.app.batch_snapshot | 0 | 4000 | 4001 |
| pos.app.payment | 0 | 21176 | 21177 |
| pos.app.receipt | 0 | 61176 | 61177 |
| pos.app.receipt_line | 0 | 61176 | 61177 |
| wms.app.batch | 0 | 4000 | 4001 |
| wms.app.movement | 0 | 22000 | 22001 |
| wms.app.purchase_line | 0 | 6000 | 6001 |

### Replay

| Topic | Partition | Start offset | End offset |
|---|---:|---:|---:|
| catalog.app.price | 0 | 1800 | 1801 |
| catalog.app.sku | 0 | 600 | 601 |
| crm.app.customer | 0 | 2500 | 2501 |
| pos.app.batch_snapshot | 0 | 4000 | 4001 |
| pos.app.payment | 0 | 21176 | 21177 |
| pos.app.receipt | 0 | 61176 | 61177 |
| pos.app.receipt_line | 0 | 61176 | 61177 |
| wms.app.batch | 0 | 4000 | 4001 |
| wms.app.movement | 0 | 22000 | 22001 |
| wms.app.purchase_line | 0 | 6000 | 6001 |

### History

| Topic | Partition | Start offset | End offset |
|---|---:|---:|---:|
| catalog.app.price | 0 | 1801 | 1803 |
| catalog.app.sku | 0 | 601 | 602 |

### Privacy

| Topic | Partition | Start offset | End offset |
|---|---:|---:|---:|
| crm.app.customer | 0 | 2501 | 2502 |

## 4. Изменения физических таблиц DDS

### Initial

| Таблица | Вставлено | Удалено/заменено |
|---|---:|---:|
| dim_customer | 2500 | 0 |
| dim_sku | 600 | 0 |
| dim_pharmacy | 40 | 0 |
| dim_batch | 4000 | 0 |
| dim_supplier | 20 | 0 |
| dim_distribution_center | 4 | 0 |
| fact_purchase_line | 6000 | 0 |
| fact_movement | 22000 | 0 |
| dim_price_history | 1800 | 0 |
| fact_sale_line | 61176 | 0 |
| fact_receipt | 21176 | 0 |

### Delta

| Таблица | Вставлено | Удалено/заменено |
|---|---:|---:|
| dim_customer | 1 | 0 |
| dim_sku | 1 | 0 |
| dim_pharmacy | 0 | 0 |
| dim_batch | 1 | 0 |
| dim_supplier | 0 | 0 |
| dim_distribution_center | 0 | 0 |
| fact_purchase_line | 1 | 0 |
| fact_movement | 1 | 0 |
| dim_price_history | 1 | 0 |
| fact_sale_line | 1 | 0 |
| fact_receipt | 1 | 0 |

### Replay

| Таблица | Вставлено | Удалено/заменено |
|---|---:|---:|
| dim_customer | 0 | 0 |
| dim_sku | 0 | 0 |
| dim_pharmacy | 0 | 0 |
| dim_batch | 0 | 0 |
| dim_supplier | 0 | 0 |
| dim_distribution_center | 0 | 0 |
| fact_purchase_line | 0 | 0 |
| fact_movement | 0 | 0 |
| dim_price_history | 0 | 0 |
| fact_sale_line | 0 | 0 |
| fact_receipt | 0 | 0 |

### History

| Таблица | Вставлено | Удалено/заменено |
|---|---:|---:|
| dim_customer | 0 | 0 |
| dim_sku | 1 | 1 |
| dim_pharmacy | 0 | 0 |
| dim_batch | 0 | 0 |
| dim_supplier | 0 | 0 |
| dim_distribution_center | 0 | 0 |
| fact_purchase_line | 0 | 0 |
| fact_movement | 0 | 0 |
| dim_price_history | 2 | 1 |
| fact_sale_line | 0 | 0 |
| fact_receipt | 0 | 0 |

### Privacy

| Таблица | Вставлено | Удалено/заменено |
|---|---:|---:|
| dim_customer | 0 | 1 |
| dim_sku | 0 | 0 |
| dim_pharmacy | 0 | 0 |
| dim_batch | 0 | 0 |
| dim_supplier | 0 | 0 |
| dim_distribution_center | 0 | 0 |
| fact_purchase_line | 0 | 0 |
| fact_movement | 0 | 0 |
| dim_price_history | 0 | 0 |
| fact_sale_line | 0 | 0 |
| fact_receipt | 0 | 0 |

## 5. Проверка идемпотентности

- Совпадение batch_id: True
- Совпадение диапазонов offsets: True
- Прочитано событий при Replay: 10
- Новых событий при Replay: 0
- Отсутствие изменений DDS: True

## 6. Историчность и конфиденциальность

Чекер подтвердил доступность старых и новых версий SKU и цен.
Снимок исторической продажи сохранен.
Клиент скрыт из контрактного представления, позиции чеков и суммы сохранены.

## 7. Результаты официального чекера

| Проверка | Баллы |
|---|---:|
| DDS: продажи | 1/1 |
| DDS: закупки | 1/1 |
| DDS: перемещения | 1/1 |
| DDS: измерения | 1/1 |
| CDC Snapshot | 2/2 |
| CDC Delta | 2/2 |
| Incremental Delta | 1/1 |
| Incremental Replay | 1/1 |
| Batch Log | 1/1 |
| History Versions | 1/1 |
| History Privacy | 1/1 |
| **Итого** | **13/13** |

Ручная часть оценивается преподавателем отдельно.

## 8. Фактические JSON-логи

### Initial

```json
{
  "batch_id": "initial",
  "status": "success",
  "replay": false,
  "read_events": 191292,
  "new_events": 191292,
  "elapsed_seconds": 20.239,
  "offsets": [
    {
      "topic": "catalog.app.price",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 1800
    },
    {
      "topic": "catalog.app.sku",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 600
    },
    {
      "topic": "crm.app.customer",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 2500
    },
    {
      "topic": "crm.app.loyalty_card",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 1800
    },
    {
      "topic": "pos.app.batch_snapshot",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 4000
    },
    {
      "topic": "pos.app.payment",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 21176
    },
    {
      "topic": "pos.app.pharmacy",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 40
    },
    {
      "topic": "pos.app.receipt",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 61176
    },
    {
      "topic": "pos.app.receipt_line",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 61176
    },
    {
      "topic": "wms.app.batch",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 4000
    },
    {
      "topic": "wms.app.distribution_center",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 4
    },
    {
      "topic": "wms.app.movement",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 22000
    },
    {
      "topic": "wms.app.purchase_line",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 6000
    },
    {
      "topic": "wms.app.stock",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 5000
    },
    {
      "topic": "wms.app.supplier",
      "partition": 0,
      "start_offset": 0,
      "end_offset": 20
    }
  ],
  "dds_changes": {
    "dim_customer": {
      "removed_or_replaced": 0,
      "inserted": 2500
    },
    "dim_sku": {
      "removed_or_replaced": 0,
      "inserted": 600
    },
    "dim_pharmacy": {
      "removed_or_replaced": 0,
      "inserted": 40
    },
    "dim_batch": {
      "removed_or_replaced": 0,
      "inserted": 4000
    },
    "dim_supplier": {
      "removed_or_replaced": 0,
      "inserted": 20
    },
    "dim_distribution_center": {
      "removed_or_replaced": 0,
      "inserted": 4
    },
    "fact_purchase_line": {
      "removed_or_replaced": 0,
      "inserted": 6000
    },
    "fact_movement": {
      "removed_or_replaced": 0,
      "inserted": 22000
    },
    "dim_price_history": {
      "removed_or_replaced": 0,
      "inserted": 1800
    },
    "fact_sale_line": {
      "removed_or_replaced": 0,
      "inserted": 61176
    },
    "fact_receipt": {
      "removed_or_replaced": 0,
      "inserted": 21176
    }
  }
}
```

### Delta

```json
{
  "batch_id": "c9d483cd26c940c89d3c3653e4dcb526-delta",
  "status": "success",
  "replay": false,
  "read_events": 10,
  "new_events": 10,
  "elapsed_seconds": 1.288,
  "offsets": [
    {
      "topic": "catalog.app.price",
      "partition": 0,
      "start_offset": 1800,
      "end_offset": 1801
    },
    {
      "topic": "catalog.app.sku",
      "partition": 0,
      "start_offset": 600,
      "end_offset": 601
    },
    {
      "topic": "crm.app.customer",
      "partition": 0,
      "start_offset": 2500,
      "end_offset": 2501
    },
    {
      "topic": "pos.app.batch_snapshot",
      "partition": 0,
      "start_offset": 4000,
      "end_offset": 4001
    },
    {
      "topic": "pos.app.payment",
      "partition": 0,
      "start_offset": 21176,
      "end_offset": 21177
    },
    {
      "topic": "pos.app.receipt",
      "partition": 0,
      "start_offset": 61176,
      "end_offset": 61177
    },
    {
      "topic": "pos.app.receipt_line",
      "partition": 0,
      "start_offset": 61176,
      "end_offset": 61177
    },
    {
      "topic": "wms.app.batch",
      "partition": 0,
      "start_offset": 4000,
      "end_offset": 4001
    },
    {
      "topic": "wms.app.movement",
      "partition": 0,
      "start_offset": 22000,
      "end_offset": 22001
    },
    {
      "topic": "wms.app.purchase_line",
      "partition": 0,
      "start_offset": 6000,
      "end_offset": 6001
    }
  ],
  "dds_changes": {
    "dim_customer": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "dim_sku": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "dim_pharmacy": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_batch": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "dim_supplier": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_distribution_center": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_purchase_line": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "fact_movement": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "dim_price_history": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "fact_sale_line": {
      "removed_or_replaced": 0,
      "inserted": 1
    },
    "fact_receipt": {
      "removed_or_replaced": 0,
      "inserted": 1
    }
  }
}
```

### Replay

```json
{
  "batch_id": "c9d483cd26c940c89d3c3653e4dcb526-delta",
  "status": "success",
  "replay": true,
  "read_events": 10,
  "new_events": 0,
  "elapsed_seconds": 0.632,
  "offsets": [
    {
      "topic": "catalog.app.price",
      "partition": 0,
      "start_offset": 1800,
      "end_offset": 1801
    },
    {
      "topic": "catalog.app.sku",
      "partition": 0,
      "start_offset": 600,
      "end_offset": 601
    },
    {
      "topic": "crm.app.customer",
      "partition": 0,
      "start_offset": 2500,
      "end_offset": 2501
    },
    {
      "topic": "pos.app.batch_snapshot",
      "partition": 0,
      "start_offset": 4000,
      "end_offset": 4001
    },
    {
      "topic": "pos.app.payment",
      "partition": 0,
      "start_offset": 21176,
      "end_offset": 21177
    },
    {
      "topic": "pos.app.receipt",
      "partition": 0,
      "start_offset": 61176,
      "end_offset": 61177
    },
    {
      "topic": "pos.app.receipt_line",
      "partition": 0,
      "start_offset": 61176,
      "end_offset": 61177
    },
    {
      "topic": "wms.app.batch",
      "partition": 0,
      "start_offset": 4000,
      "end_offset": 4001
    },
    {
      "topic": "wms.app.movement",
      "partition": 0,
      "start_offset": 22000,
      "end_offset": 22001
    },
    {
      "topic": "wms.app.purchase_line",
      "partition": 0,
      "start_offset": 6000,
      "end_offset": 6001
    }
  ],
  "dds_changes": {
    "dim_customer": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_sku": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_pharmacy": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_batch": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_supplier": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_distribution_center": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_purchase_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_movement": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_price_history": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_sale_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_receipt": {
      "removed_or_replaced": 0,
      "inserted": 0
    }
  }
}
```

### History

```json
{
  "batch_id": "c9d483cd26c940c89d3c3653e4dcb526-history",
  "status": "success",
  "replay": false,
  "read_events": 3,
  "new_events": 3,
  "elapsed_seconds": 0.89,
  "offsets": [
    {
      "topic": "catalog.app.price",
      "partition": 0,
      "start_offset": 1801,
      "end_offset": 1803
    },
    {
      "topic": "catalog.app.sku",
      "partition": 0,
      "start_offset": 601,
      "end_offset": 602
    }
  ],
  "dds_changes": {
    "dim_customer": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_sku": {
      "removed_or_replaced": 1,
      "inserted": 1
    },
    "dim_pharmacy": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_batch": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_supplier": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_distribution_center": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_purchase_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_movement": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_price_history": {
      "removed_or_replaced": 1,
      "inserted": 2
    },
    "fact_sale_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_receipt": {
      "removed_or_replaced": 0,
      "inserted": 0
    }
  }
}
```

### Privacy

```json
{
  "batch_id": "c9d483cd26c940c89d3c3653e4dcb526-privacy",
  "status": "success",
  "replay": false,
  "read_events": 1,
  "new_events": 1,
  "elapsed_seconds": 0.826,
  "offsets": [
    {
      "topic": "crm.app.customer",
      "partition": 0,
      "start_offset": 2501,
      "end_offset": 2502
    }
  ],
  "dds_changes": {
    "dim_customer": {
      "removed_or_replaced": 1,
      "inserted": 0
    },
    "dim_sku": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_pharmacy": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_batch": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_supplier": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_distribution_center": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_purchase_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_movement": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "dim_price_history": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_sale_line": {
      "removed_or_replaced": 0,
      "inserted": 0
    },
    "fact_receipt": {
      "removed_or_replaced": 0,
      "inserted": 0
    }
  }
}
```

## 9. Воспроизводимость

```bash
docker compose -f compose.yaml up -d --build
source env.hw02.local.sh
python3 hw02_check.py --self-test
python3 hw02_check.py --submission hw02_submission.yaml --json static.json --timeout 180
python3 hw02_check.py --submission hw02_submission.yaml --scenario --json scenario.json --timeout 180
```

## 10. Материалы проверки

- [Initial load](evidence/initial_run.txt)
- [Batch history](evidence/batch_history.txt)
- [Load runs](evidence/load_runs.jsonl)
- [Static checker](evidence/static.json)
- [Scenario checker](evidence/scenario.json)
- [Docker status](evidence/docker_status.txt)

## 11. Вывод

Первоначальная и инкрементальная загрузки завершились успешно.
Подтверждены историчность, идемпотентность и конфиденциальность.
Автоматическая проверка: 13 из 13 баллов.

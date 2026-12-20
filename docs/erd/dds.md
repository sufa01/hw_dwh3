# ER-диаграмма DDS
Связи по бизнес-ключам логические; полиморфные локации выбираются по типу. Физический DDL — `hw02_role2/sql/01_tables.sql`.
```mermaid
erDiagram
 DIM_SKU ||--o{ FACT_SALE_LINE : sku
 DIM_SKU ||--o{ FACT_PURCHASE_LINE : sku
 DIM_SKU ||--o{ FACT_MOVEMENT : sku
 DIM_SKU ||--o{ DIM_BATCH : sku
 DIM_SKU ||--o{ DIM_PRICE_HISTORY : sku
 DIM_SKU ||--o{ DIM_SKU_HISTORY : sku
 DIM_BATCH ||--o{ FACT_SALE_LINE : batch_bk
 DIM_BATCH |o--o{ FACT_PURCHASE_LINE : batch_bk
 DIM_BATCH ||--o{ FACT_MOVEMENT : batch_bk
 FACT_RECEIPT ||--o{ FACT_SALE_LINE : receipt_bk
 DIM_PHARMACY ||--o{ FACT_RECEIPT : pharmacy_bk
 DIM_CUSTOMER |o--o{ FACT_RECEIPT : customer_bk
 DIM_SUPPLIER ||--o{ FACT_PURCHASE_LINE : supplier_bk
 DIM_DISTRIBUTION_CENTER ||--o{ FACT_PURCHASE_LINE : dc_bk
 DIM_DISTRIBUTION_CENTER |o--o{ FACT_MOVEMENT : typed_endpoint
 DIM_PHARMACY |o--o{ FACT_MOVEMENT : typed_endpoint
 DIM_CUSTOMER |o--o{ FACT_MOVEMENT : typed_endpoint
 DIM_SUPPLIER |o--o{ FACT_MOVEMENT : typed_endpoint
 FACT_RECEIPT |o--o{ FACT_RECEIPT : parent_receipt_bk
 DIM_SKU_HISTORY {
 text sku PK
 timestamptz valid_from PK
 timestamptz valid_to
 text sku_name
 text category
 boolean is_rx
 }
 FACT_SALE_LINE {
 text receipt_bk PK
 bigint line_no PK
 text sku
 text batch_bk
 numeric line_amount
 text sku_name_snapshot
 }
 DIM_PRICE_HISTORY {
 text sku PK
 text price_scope PK
 text scope_bk PK
 timestamptz valid_from PK
 timestamptz valid_to
 numeric price
 }
```

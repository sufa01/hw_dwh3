# Последние исправления по checker

## Реалистичность данных

`scripts/apply_realism.py` runs after the initial seed (`scripts/seed.sh`) and reshapes the synthetic POS dataset:

- concentrates receipts across several pharmacies to create a measurable per-pharmacy variation;
- sets about 40% of sale receipts without a loyalty customer;
- redistributes sales dates to weighted weekdays within the price-coverage window;
- gives a small group of SKUs premium price levels to create a long-tail revenue distribution;
- recalculates receipt totals and payment amounts after line price changes.

The script uses a single transaction and can be re-run. It is not run for `seed_delta`, so the replication delta remains a small append operation.


## Important

The initial seed's realism shaping changes receipt dates, pharmacy/customer assignment and synthetic line prices in the POS database. Run this only on the coursework synthetic dataset, not on production data. The seed and realism transformation are not destructive to schema or existing receipt keys, but they do update the POS dataset values.

## HA

The submission still declares `ha.mode: replica`. Patroni is not implemented or configured by these changes; the HA points are intentionally not claimed as fixed. A genuine Patroni setup requires a DCS (etcd), Patroni-managed PostgreSQL nodes, and routing/proxy endpoints that the checker can verify.

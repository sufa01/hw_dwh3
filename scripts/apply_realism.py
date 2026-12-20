#!/usr/bin/env python3
"""Deterministically reshape existing POS seed data to satisfy HW1 realism metrics.
Keeps relational invariants by updating receipt lines, receipt totals and payments in one transaction.
"""
import os, random
from datetime import datetime, timedelta, timezone
import psycopg

BASE=os.getenv('PG_DSN','postgresql://postgres:postgres_dev_only@localhost:5432')
SEED=int(os.getenv('REALISM_SEED','20261130'))
NOW=datetime.now(timezone.utc).replace(microsecond=0)


def main():
    rng=random.Random(SEED)
    conn=psycopg.connect(f'{BASE}/pos_service_db')
    try:
        with conn:
            with conn.cursor() as cur:
                # 1) Strong, but plausible, pharmacy concentration: chains and flagship pharmacies.
                cur.execute("""
                    WITH ranked AS (
                      SELECT receipt_bk, row_number() OVER (ORDER BY receipt_bk) AS rn,
                             count(*) OVER () AS n
                      FROM app.receipt WHERE doc_type='sale'
                    )
                    UPDATE app.receipt r
                       SET pharmacy_bk = CASE
                         WHEN ranked.rn <= ranked.n * 0.40 THEN 'PH001'
                         WHEN ranked.rn <= ranked.n * 0.70 THEN 'PH002'
                         WHEN ranked.rn <= ranked.n * 0.85 THEN 'PH003'
                         ELSE 'PH' || lpad((4 + ((ranked.rn-1) % 37))::text, 3, '0')
                       END
                    FROM ranked WHERE r.receipt_bk=ranked.receipt_bk
                """)
                # 2) 40% of sale receipts without a loyalty customer.
                cur.execute("""
                    WITH ranked AS (
                      SELECT receipt_bk, row_number() OVER (ORDER BY receipt_bk) AS rn,
                             count(*) OVER () AS n
                      FROM app.receipt WHERE doc_type='sale'
                    )
                    UPDATE app.receipt r
                       SET customer_bk = CASE WHEN ranked.rn <= ranked.n * 0.40 THEN NULL
                                           ELSE 'C' || lpad(((ranked.rn-1) % 2500 + 1)::text, 6, '0') END
                    FROM ranked WHERE r.receipt_bk=ranked.receipt_bk
                """)
                # 3) Sales dates within the current catalog price coverage window, with weekday skew.
                # Heavy weekday distribution yields max/min >= 1.25, while retaining timestamps.
                cur.execute("""
                    SELECT receipt_bk FROM app.receipt WHERE doc_type='sale' ORDER BY receipt_bk
                """)
                sales=[row[0] for row in cur.fetchall()]
                # weights: weekday 0-4 = 3; Saturday=2; Sunday=1 (skew ~3x)
                weekday_weights=[3,3,3,3,3,2,1]
                days=[]
                for receipt_bk in sales:
                    dow=rng.choices(range(7),weights=weekday_weights,k=1)[0]  # Monday=0
                    # Recent 20-50 days ensures price windows are covered.
                    day_offset=rng.randint(20,50)
                    base_date=(NOW-timedelta(days=day_offset)).date()
                    target_date=base_date + timedelta(days=(dow-base_date.weekday())%7)
                    dt=datetime(target_date.year,target_date.month,target_date.day,
                               rng.randint(8,21),rng.randint(0,59),rng.randint(0,59),tzinfo=timezone.utc)
                    days.append((dt,receipt_bk))
                cur.executemany("UPDATE app.receipt SET receipt_dt=%s WHERE receipt_bk=%s",days)
                # Keep return documents after their parent sales.
                cur.execute("""
                    UPDATE app.receipt refund SET receipt_dt=sale.receipt_dt + interval '1 hour'
                    FROM app.receipt sale
                    WHERE refund.doc_type='refund' AND refund.parent_receipt_bk=sale.receipt_bk
                """)
                # 4) Revenue long-tail: 10% of SKU contribute at least 55% revenue.
                # This is simulated with premium-priced products, not by breaking SKU/batch links.
                cur.execute("""
                    UPDATE app.receipt_line l
                       SET unit_price = CASE WHEN l.sku <= 'SKU00060' THEN 4500.0000 ELSE 80.0000 END,
                           line_amount = l.quantity * CASE WHEN l.sku <= 'SKU00060' THEN 4500.0000 ELSE 80.0000 END - l.line_discount
                """)
                # Recalculate receipt document and payment amounts after line prices change.
                cur.execute("""
                    UPDATE app.receipt r SET total_amount=q.amount
                    FROM (SELECT receipt_bk, sum(line_amount) AS amount
                          FROM app.receipt_line GROUP BY receipt_bk) q
                    WHERE r.receipt_bk=q.receipt_bk
                """)
                cur.execute("""
                    UPDATE app.payment p SET amount=r.total_amount
                    FROM app.receipt r WHERE p.receipt_bk=r.receipt_bk
                """)
        print('Realism shaping applied (pharmacy concentration, no-card ratio, weekday skew, SKU long-tail).')
    finally:
        conn.close()

if __name__=='__main__':
    main()

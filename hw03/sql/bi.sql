SELECT sum(purchase_amount) amount,sum(purchase_qty) qty,sum(purchase_amount)/nullif(sum(purchase_qty),0) price
FROM datamart.purchase_daily WHERE purchase_date>=:'first'::date AND purchase_date<:'last'::date+1 AND currency=:'ccy';
SELECT sum(movement_count) movements,sum(delivered_qty) qty,
sum(delivery_minutes_sum)/nullif(sum(timed_movement_count),0)/60.0 hours,
100.0*sum(late_movement_count)/nullif(sum(timed_movement_count),0) sla_pct
FROM datamart.delivery_daily WHERE delivery_date>=:'first'::date AND delivery_date<:'last'::date+1;
SELECT sum(gross_sales_amount) gross,sum(refund_amount) refunds,sum(net_sales_amount) net,
sum(sale_receipt_count) receipts,sum(gross_sales_amount)/nullif(sum(sale_receipt_count),0) avg_receipt
FROM datamart.pharmacy_sales_daily WHERE sales_date>=:'first'::date AND sales_date<:'last'::date+1 AND currency=:'ccy';

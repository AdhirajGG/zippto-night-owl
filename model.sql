CREATE TABLE normalized AS
SELECT o.*, s.city AS market,
 CASE WHEN created_at LIKE '%Z' THEN datetime(created_at,'+330 minutes')
 ELSE datetime(created_at) END AS ist
FROM orders o JOIN stores s USING(store_id);

CREATE TABLE events AS
SELECT * FROM (SELECT *,row_number() OVER
 (PARTITION BY order_id ORDER BY source_system,city) AS rn FROM normalized)
WHERE rn=1 AND is_test=0;

CREATE INDEX event_idx ON events(status, order_id);
CREATE TABLE refund_totals AS
 SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund
 FROM events WHERE status='REFUNDED' GROUP BY 1;
CREATE UNIQUE INDEX ref_idx ON refund_totals(order_id);
CREATE TABLE delivered AS SELECT e.*, coalesce(refund,0) refund, date(ist) AS dt,
 CAST(strftime('%H',ist) AS INTEGER) AS hour,
 CASE WHEN time(ist)<'04:00:00' THEN 'Night' ELSE 'Day' END AS period
FROM events e LEFT JOIN refund_totals USING(order_id) WHERE status='DELIVERED';

CREATE TABLE launch AS
SELECT d.*, gross_margin_on_goods*(gmv-discount)+delivery_fee AS revenue,
 rider_cost_per_order AS rider, packaging_cost_per_order AS pack,
 delivered_minutes<=promised_minutes AS timely,
 1+CAST((julianday(dt)-julianday('2026-09-28'))/7 AS INTEGER) AS week
FROM delivered d JOIN rates USING(hour) CROSS JOIN costs WHERE dt>='2026-09-28';

-- Full calendar retains idle nights. Group before joining to avoid multiplying fixed costs.
CREATE TABLE daily AS
WITH RECURSIVE days(dt) AS (
 SELECT '2026-09-28' UNION ALL SELECT date(dt,'+1 day') FROM days
 WHERE dt<'2026-11-22'
), ledger AS (
 SELECT dt,store_id,period,count(*) n,sum(gmv) sales,sum(refund) refunds,
 sum(discount) discounts,sum(delivery_fee) fees,sum(revenue) rev,
 sum(rider) riders,sum(pack) packs,sum(timely) ontime
 FROM launch GROUP BY 1,2,3
), grid AS (
 SELECT dt,store_id,city,period,CASE WHEN period='Night' THEN
 night_store_cost_per_store_per_night_inr ELSE 0 END fixed
 FROM days CROSS JOIN stores CROSS JOIN costs CROSS JOIN
 (SELECT 'Night' period UNION ALL SELECT 'Day')
 WHERE night_enabled OR period='Day'
)
SELECT dt,city,store_id,period,coalesce(n,0) n,coalesce(sales,0) sales,
 coalesce(refunds,0) refunds,coalesce(discounts,0) discounts,coalesce(fees,0) fees,
 coalesce(rev,0) rev,coalesce(riders,0) riders,coalesce(packs,0) packs,
 coalesce(ontime,0) ontime,fixed,coalesce(rev-riders-packs,0)-fixed cm
FROM grid LEFT JOIN ledger USING(dt,store_id,period);

CREATE INDEX customer_idx ON delivered(customer_id);
CREATE TABLE users AS
SELECT a.customer_id,experiment_group arm,
 count(CASE WHEN period='Night' AND dt>='2026-09-28' THEN 1 END) nights,
 count(CASE WHEN period='Day' AND dt>='2026-09-28' THEN 1 END) daytime,
 count(CASE WHEN period='Day' AND dt<'2026-09-28' THEN 1 END) prior,
 sum(CASE WHEN period='Night' AND dt>='2026-09-28' THEN delivery_fee ELSE 0 END) fee
FROM experiment_assignment a LEFT JOIN delivered USING(customer_id) GROUP BY 1,2;

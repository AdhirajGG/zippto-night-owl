-- Q1
SELECT count(*) delivered FROM delivered;
-- Q2
SELECT market,round(sum(gmv-refund),2) net_gmv FROM launch GROUP BY market ORDER BY net_gmv DESC;
-- Q3
SELECT 100.0*avg(period='Night') night_pct FROM launch;
-- Q4
SELECT period,avg(gmv) aov FROM launch GROUP BY period;
-- Q5
SELECT period,100.0*avg(timely) on_time_pct FROM launch GROUP BY period;
-- Q6
SELECT period,sum(cm)/sum(n) cm_each FROM daily GROUP BY period;
-- Q7
SELECT city,sum(cm)/sum(n) cm_each FROM daily WHERE period='Night' GROUP BY city ORDER BY cm_each LIMIT 1;
-- Q8
SELECT 100.0*avg(nights>=2) repeat_pct FROM users WHERE nights>0;
-- Q9
SELECT period,100.0*sum(refund)/sum(gmv) refund_pct FROM launch GROUP BY period;
-- Q10
SELECT count(*)-count(DISTINCT order_id) removed FROM orders;
-- Q11
SELECT count(*) utc FROM orders WHERE created_at LIKE '%Z';
-- Q12
WITH m AS (SELECT avg(CASE WHEN arm='free_delivery' THEN nights END) f,
 avg(CASE WHEN arm='control' THEN nights END) c FROM users)
SELECT f,c,100*(f/c-1) lift_pct FROM m;

-- Run by analysis.py on the cleaned tables (SQLite)

-- Q1
SELECT COUNT(*) FROM delivered;

-- Q2
SELECT d.city_norm, SUM(d.gmv) - SUM(COALESCE(r.amt,0)) AS net_gmv FROM delivered d LEFT JOIN (SELECT base_order_id, SUM(refund_amount) amt FROM refunds GROUP BY 1) r ON r.base_order_id = d.order_id WHERE d.since_launch = 1 GROUP BY 1 ORDER BY 2 DESC;

-- Q3
SELECT 100.0 * AVG(night) FROM delivered WHERE since_launch = 1;

-- Q4
SELECT night, AVG(gmv) FROM delivered WHERE since_launch = 1 GROUP BY night ORDER BY night DESC;

-- Q5
SELECT night, 100.0 * AVG(delivered_minutes <= promised_minutes) FROM delivered WHERE since_launch = 1 GROUP BY night ORDER BY night DESC;

-- Q6
SELECT night, (SUM(base_contribution) - CASE WHEN night = 1 THEN (SELECT SUM(cost) FROM store_nights) ELSE 0 END) / COUNT(*) FROM economics GROUP BY night ORDER BY night DESC;

-- Q7
SELECT e.city_norm, (SUM(e.base_contribution) - s.cost) / COUNT(*) AS cm FROM economics e JOIN (SELECT city_norm, SUM(cost) cost FROM store_nights GROUP BY 1) s USING (city_norm) WHERE e.night = 1 GROUP BY e.city_norm ORDER BY cm LIMIT 1;

-- Q8
SELECT 100.0 * AVG(n >= 2) FROM (SELECT customer_id, COUNT(*) n FROM delivered WHERE since_launch = 1 AND night = 1 GROUP BY 1);

-- Q9
SELECT d.night, 100.0 * SUM(COALESCE(r.amt,0)) / SUM(d.gmv) FROM delivered d LEFT JOIN (SELECT base_order_id, SUM(refund_amount) amt FROM refunds GROUP BY 1) r ON r.base_order_id = d.order_id WHERE d.since_launch = 1 GROUP BY 1 ORDER BY 1 DESC;

-- Q10
SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders;

-- Q11
SELECT COUNT(*) FROM raw_orders WHERE source_system = 'legacy_pos';

-- Q12
SELECT a.experiment_group, 1.0 * COUNT(n.order_id) / COUNT(DISTINCT a.customer_id) FROM assignment a LEFT JOIN (SELECT order_id, customer_id FROM delivered WHERE since_launch = 1 AND night = 1) n USING (customer_id) GROUP BY 1;

-- Q1. How many delivered orders are there after cleaning (all 16 weeks)?
SELECT count(*) FROM orders;

-- Q2. What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
SELECT city, sum(gmv) - sum(refund) AS net_gmv
FROM orders
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3. What share of orders since launch are night orders (%)?
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share
FROM orders
WHERE since_launch;

-- Q4. What is the average order value (GMV) of night orders and of day orders since launch?
SELECT is_night, round(avg(gmv), 2) AS aov
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;

-- Q5. What is the on-time % for night and for day orders since launch?
SELECT is_night,
  round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2)
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;

-- Q6. What is the contribution margin per order for night and day orders since launch?
WITH s AS (
  SELECT o.*, 0.22*(gmv-discount) + delivery_fee
              - r.rider_cost_per_order - 7 AS cm
  FROM orders o JOIN rider_cost r ON r.hour = hour(o.created_ist)
  WHERE since_launch),
nights AS (
  SELECT date_diff('day', DATE '2026-09-28',
         max(created_ist)::DATE) + 1 AS n FROM orders),
store_cost AS (
  SELECT 2300.0 * n * (SELECT count(*) FROM stores
                       WHERE night_enabled) AS cost FROM nights)
SELECT is_night,
  (sum(cm) - CASE WHEN is_night THEN any_value(cost) ELSE 0 END)
  / count(*) AS cm_per_order
FROM s CROSS JOIN store_cost
GROUP BY is_night ORDER BY is_night DESC;

-- Q7. Which city has the most negative contribution margin per night order?
WITH s AS (
  SELECT o.*, 0.22*(gmv-discount) + delivery_fee
              - r.rider_cost_per_order - 7 AS cm
  FROM orders o JOIN rider_cost r ON r.hour = hour(o.created_ist)
  WHERE since_launch),
nights AS (
  SELECT date_diff('day', DATE '2026-09-28',
         max(created_ist)::DATE) + 1 AS n FROM orders),
night AS (
  SELECT city, sum(cm) AS cm, count(*) AS orders
  FROM s WHERE is_night GROUP BY city),
night_stores AS (
  SELECT city, count(*) AS k FROM stores
  WHERE night_enabled GROUP BY city)
SELECT city, (cm - 2300.0 * n * k) / orders AS cm_per_order
FROM night JOIN night_stores USING (city) CROSS JOIN nights
ORDER BY cm_per_order;

-- Q8. What is the night repeat rate since launch?
WITH c AS (
  SELECT customer_id, count(*) AS n
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY customer_id)
SELECT round(100.0 * avg((n >= 2)::INT), 2), count(*) FROM c;

-- Q9. What is the refund rate (refunded GMV as % of GMV) for night and day orders?
SELECT is_night, round(100.0 * sum(refund) / sum(gmv), 2)
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;

-- Q10. How many duplicate order rows did you remove?
SELECT count(*) - count(DISTINCT (order_id, status))
FROM raw;

-- Q11. How many raw rows have timestamps stamped in UTC?
SELECT count(*) FROM raw
WHERE created_at LIKE '%Z';

-- Q12. Night orders per assigned user, free delivery against control, and % lift?
WITH n AS (
  SELECT customer_id, count(*) AS orders
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY customer_id)
SELECT experiment_group, count(*) AS users,
  avg(coalesce(orders, 0)) AS per_user
FROM experiment LEFT JOIN n USING (customer_id)
GROUP BY experiment_group ORDER BY experiment_group DESC;
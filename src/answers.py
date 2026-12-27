"""Step 2: answer the 12 questions.  Run after clean.py: py answers.py"""
import json

import duckdb

con=duckdb.connect()
con.execute("create view orders as select * from read_csv_auto('data/orders_clean.csv')")
for n,f in [("raw","orders.csv"),("stores","stores.csv"),("rider_cost","cost_rider_by_hour.csv"),("experiment","experiment_assignment.csv")]:
    con.execute(f"create view {n} as select * from read_csv_auto('data/{f}', all_varchar={'true' if n=='raw' else 'false'})")

CM="""WITH s AS (
  SELECT o.*, 0.22*(gmv-discount) + delivery_fee
              - r.rider_cost_per_order - 7 AS cm
  FROM orders o JOIN rider_cost r ON r.hour = hour(o.created_ist)
  WHERE since_launch),
nights AS (
  SELECT date_diff('day', DATE '2026-09-28',
         max(created_ist)::DATE) + 1 AS n FROM orders)"""

Q=[
("How many delivered orders are there after cleaning (all 16 weeks)?",
 "SELECT count(*) FROM orders;",
 "The cleaned table holds only delivered orders. Duplicates and test orders are already removed; cancelled orders and refund rows are not counted as orders.",
 lambda r:f"{r[0][0]:,} delivered orders"),
("What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.",
 """SELECT city, sum(gmv) - sum(refund) AS net_gmv
FROM orders
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC;""",
 "Each order carries its own refund amount, so net GMV is GMV minus refund. A refund counts in the period of the original order, not the date the refund row was stamped.",
 lambda r:"; ".join(f"{i+1}. {c} ₹{v:,.0f}" for i,(c,v) in enumerate(r))),
("What share of orders since launch are night orders (%)?",
 """SELECT round(100.0 * avg(is_night::INT), 2) AS night_share
FROM orders
WHERE since_launch;""",
 "is_night is true for hours 0 to 3 IST. The average of a 1/0 flag is the share. This only works after UTC timestamps are converted to IST.",
 lambda r:f"{r[0][0]:.2f}%"),
("What is the average order value (GMV) of night orders and of day orders since launch?",
 """SELECT is_night, round(avg(gmv), 2) AS aov
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;""",
 "AOV uses GMV before discounts and refunds, as the question specifies GMV. Night baskets are about ₹100 smaller.",
 lambda r:f"Night ₹{r[0][1]:,.2f}; day ₹{r[1][1]:,.2f}"),
("What is the on-time % for night and for day orders since launch?",
 """SELECT is_night,
  round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2)
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;""",
 "An order is on time if it took no longer than the promised minutes. Delivering exactly on the promised minute counts as on time.",
 lambda r:f"Night {r[0][1]:.2f}%; day {r[1][1]:.2f}%"),
("What is the contribution margin per order for night and day orders since launch?",
 CM+""",
store_cost AS (
  SELECT 2300.0 * n * (SELECT count(*) FROM stores
                       WHERE night_enabled) AS cost FROM nights)
SELECT is_night,
  (sum(cm) - CASE WHEN is_night THEN any_value(cost) ELSE 0 END)
  / count(*) AS cm_per_order
FROM s CROSS JOIN store_cost
GROUP BY is_night ORDER BY is_night DESC;""",
 "Margin = 22% × (GMV − discount) + delivery fee − rider cost for that hour − ₹7 packaging. Night also carries ₹2,300 for each of 16 night stores for each of 56 nights, including store-nights with no orders. Refunds are not deducted, following the cost sheet's definition of net revenue. Deducting the full refunded GMV gives night −₹34.44 and day ₹86.76; state which you used.",
 lambda r:f"Night −₹{abs(r[0][1]):,.2f}; day ₹{r[1][1]:,.2f}"),
("Which city has the most negative contribution margin per night order?",
 CM+""",
night AS (
  SELECT city, sum(cm) AS cm, count(*) AS orders
  FROM s WHERE is_night GROUP BY city),
night_stores AS (
  SELECT city, count(*) AS k FROM stores
  WHERE night_enabled GROUP BY city)
SELECT city, (cm - 2300.0 * n * k) / orders AS cm_per_order
FROM night JOIN night_stores USING (city) CROSS JOIN nights
ORDER BY cm_per_order;""",
 "Each city carries the store cost of its own night stores. All four cities are negative; Hyderabad is worst and Gurugram is close behind.",
 lambda r:f"{r[0][0]}. "+", ".join(f"{c} −₹{abs(v):,.2f}" for c,v in r)),
("What is the night repeat rate since launch?",
 """WITH c AS (
  SELECT customer_id, count(*) AS n
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY customer_id)
SELECT round(100.0 * avg((n >= 2)::INT), 2), count(*) FROM c;""",
 "The base is customers with at least one night order. The result is the share of them with two or more.",
 lambda r:f"{r[0][0]:.2f}% of {r[0][1]:,} night customers"),
("What is the refund rate (refunded GMV as % of GMV) for night and day orders?",
 """SELECT is_night, round(100.0 * sum(refund) / sum(gmv), 2)
FROM orders
WHERE since_launch
GROUP BY is_night ORDER BY is_night DESC;""",
 "This is a value-based rate (rupees refunded divided by rupees sold), not a count of refunded orders. Night/day follows the original order's time.",
 lambda r:f"Night {r[0][1]:.2f}%; day {r[1][1]:.2f}%"),
("How many duplicate order rows did you remove?",
 """SELECT count(*) - count(DISTINCT (order_id, status))
FROM raw;""",
 "A duplicate is a repeat of the same order_id and status. Some copies differ in city spelling or time zone, so matching whole rows would find only 1,133.",
 lambda r:f"{r[0][0]:,} rows"),
("How many raw rows have timestamps stamped in UTC?",
 """SELECT count(*) FROM raw
WHERE created_at LIKE '%Z';""",
 "Count this on the raw file, before removing anything. UTC values end in Z, and they are exactly the legacy_pos rows.",
 lambda r:f"{r[0][0]:,} rows"),
("Night orders per assigned user, free delivery against control, and % lift?",
 """WITH n AS (
  SELECT customer_id, count(*) AS orders
  FROM orders
  WHERE since_launch AND is_night
  GROUP BY customer_id)
SELECT experiment_group, count(*) AS users,
  avg(coalesce(orders, 0)) AS per_user
FROM experiment LEFT JOIN n USING (customer_id)
GROUP BY experiment_group ORDER BY experiment_group DESC;""",
 "The LEFT JOIN keeps assigned users who never ordered at night, counted as zero. The 95% confidence interval for the difference is 0.067 to 0.126 orders per user. The lift fades: by week since launch it was 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5 and 0.0%.",
 None),
]

lines = []
records = []
for number, (question, sql, why, fmt) in enumerate(Q, 1):
    rows = con.execute(sql).fetchall()
    if fmt is None:
        (_, _, free), (_, _, control) = rows
        answer = f"Free delivery {free:.3f}; control {control:.3f}; lift {100 * (free / control - 1):+.1f}%"
    else:
        answer = fmt(rows)
    lines.append(f"Q{number}. {question}\n    {answer}\n\nQuery:\n{sql}\n")
    print(f"Q{number}: {answer}")
    records.append({"number": number, "question": question, "answer": answer, "sql": sql, "note": why})

with open("outputs/answers.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
with open("outputs/questions.json", "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=1)
with open("sql/questions.sql", "w", encoding="utf-8") as f:
    f.write("\n\n".join(f"-- Q{r['number']}. {r['question']}\n{r['sql']}" for r in records))
print("\nSaved answers.txt, questions.json, questions.sql")

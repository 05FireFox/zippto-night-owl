"""Step 1: clean the Zippto orders.  Run: python clean.py
Reads data/orders.csv, writes orders_clean.csv and cleaning_log.csv."""
import pandas as pd

o = pd.read_csv("data/orders.csv")
log = []

def record(step, affected):
    log.append({"step": step, "rows_affected": int(affected), "rows_left": len(o)})

record("raw file", 0)

# 1. Time zones: values ending in Z are UTC. IST = UTC + 5h30m.
is_utc = o.created_at.str.endswith("Z")
ts = pd.to_datetime(o.created_at.str.rstrip("Z").str.replace("T", " "))
o["created_ist"] = ts.where(~is_utc, ts + pd.Timedelta(hours=5, minutes=30))
record("UTC timestamps converted to IST", is_utc.sum())

# 2. City spellings -> four names.
names = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
         "mumbai": "Mumbai", "bombay": "Mumbai",
         "gurugram": "Gurugram", "gurgaon": "Gurugram",
         "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
fixed = o.city.str.strip().str.lower().map(names)
assert fixed.notna().all(), "unknown city spelling"
changed = (fixed != o.city).sum()
o["city"] = fixed
record("city spellings fixed", changed)

# 3. Duplicates: same order_id and status.
before = len(o)
o = o.drop_duplicates(["order_id", "status"])
record("duplicate rows removed", before - len(o))

# 4. Test orders.
before = len(o)
o = o[~o.is_test]
record("test orders removed", before - len(o))

# 5. Refunds are negative rows with order_id ending in -R.
refunds = o[o.status == "REFUNDED"]
refund_by_order = -refunds.set_index(refunds.order_id.str.removesuffix("-R")).gmv
before = len(o)
o = o[o.status == "DELIVERED"].copy()
assert refund_by_order.index.isin(o.order_id).all(), "refund without a delivered order"
o["refund"] = o.order_id.map(refund_by_order).fillna(0)
record("refund and cancelled rows taken out (refunds kept as a column)", before - len(o))

# 6. Flags used by every question.
o["is_night"] = o.created_ist.dt.hour < 4
o["since_launch"] = o.created_ist >= "2026-09-28"

o.drop(columns="created_at").to_csv("data/orders_clean.csv", index=False)
pd.DataFrame(log).to_csv("outputs/cleaning_log.csv", index=False)
print(pd.DataFrame(log).to_string(index=False))

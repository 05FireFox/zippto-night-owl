"""Step 5a: make the small data file the dashboard reads.  Run after clean.py."""
import pandas as pd

o = pd.read_csv("data/orders_clean.csv", parse_dates=["created_ist"])
e = pd.read_csv("data/experiment_assignment.csv")
stores = pd.read_csv("data/stores.csv")
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order

hour = o.created_ist.dt.hour
o["week"] = (o.created_ist.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
o["hour_band"] = pd.cut(hour, [0, 4, 12, 18, 24], right=False,
                        labels=["00-04 night", "04-12", "12-18", "18-24"]).astype(str)
o["group"] = o.customer_id.map(e.set_index("customer_id").experiment_group).fillna("not assigned")
o["on_time"] = o.delivered_minutes <= o.promised_minutes

# Night store cost: Rs 2,300 x 7 nights per store-week, shared by that store-week's night orders
night = o.is_night & o.since_launch
size = o[night].groupby(["store_id", "week"]).order_id.transform("size")
o["store_cost"] = 0.0
o.loc[night, "store_cost"] = 2300.0 * 7 / size

o["net_revenue"] = 0.22 * (o.gmv - o.discount) + o.delivery_fee
o["rider_cost"] = hour.map(rider)
o["margin"] = o.net_revenue - o.rider_cost - 7 - o.store_cost

# Every night store-week should have orders, so that no cost is lost
expected = stores.night_enabled.sum() * o[o.since_launch].week.nunique() * 2300 * 7
assert abs(o.store_cost.sum() - expected) < 1, "some store cost was not allocated"

keep = ["order_id", "customer_id", "city", "store_id", "created_ist", "week",
        "hour_band", "group", "gmv", "refund", "net_revenue", "rider_cost",
        "store_cost", "margin", "on_time"]
o[keep].to_parquet("outputs/dashboard_data.parquet", index=False)
print(f"Saved dashboard_data.parquet with {len(o):,} orders")
print("Night margin per order check:", round(o[night].margin.mean(), 2))

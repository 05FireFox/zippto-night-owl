"""Step 3: contribution margin by city and hour band.  Run after clean.py: py margin.py"""
import pandas as pd

o = pd.read_csv("data/orders_clean.csv", parse_dates=["created_ist"])
stores = pd.read_csv("data/stores.csv")
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order

s = o[o.since_launch].copy()
hour = s.created_ist.dt.hour
s["band"] = pd.cut(hour, [0, 4, 12, 18, 24], right=False,
                   labels=["00-04 night", "04-12", "12-18", "18-24"])

# Margin build-up, one column per line of the calculation
s["net_revenue"] = 0.22 * (s.gmv - s.discount) + s.delivery_fee
s["rider_cost"] = hour.map(rider)
s["packaging"] = 7.0

cols = ["gmv", "discount", "net_revenue", "rider_cost", "packaging"]
t = s.groupby(["city", "band"], observed=True)[cols].sum()
t["orders"] = s.groupby(["city", "band"], observed=True).size()

# Night store cost: Rs 2,300 per night-enabled store per night, night band only
nights = (o.created_ist.max().normalize() - pd.Timestamp("2026-09-28")).days + 1
night_stores = stores[stores.night_enabled].groupby("city").size()
t["store_cost"] = 0.0
for city, count in night_stores.items():
    t.loc[(city, "00-04 night"), "store_cost"] = 2300.0 * count * nights
t["margin"] = t.net_revenue - t.rider_cost - t.packaging - t.store_cost

def per_order(table):
    out = table[cols + ["store_cost", "margin"]].div(table.orders, axis=0).round(2)
    out.insert(0, "orders", table.orders)
    return out

by_city = per_order(t)
by_band = per_order(t.groupby(level="band", observed=True).sum())
by_city.to_csv("outputs/margin_by_city_band.csv")
by_band.to_csv("outputs/margin_by_band.csv")

print("Per order, by hour band\n")
print(by_band[["orders", "net_revenue", "rider_cost", "store_cost", "margin"]].to_string())
print("\nMargin per order, by city and hour band\n")
print(by_city.margin.unstack().to_string())
"""Bonus analyses.  Run after clean.py: py bonus_analysis.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing

LAUNCH = pd.Timestamp("2026-09-28")
o = pd.read_csv("data/orders_clean.csv", parse_dates=["created_ist"])
e = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id").experiment_group
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
o["pre_cm"] = 0.22 * (o.gmv - o.discount) + o.delivery_fee - o.created_ist.dt.hour.map(rider) - 7
o["group"] = o.customer_id.map(e)
night = o[o.is_night & o.since_launch].copy()
night["promo"] = night.promo_code.fillna("no promo")

def save(table, name):
    table.to_csv(f"outputs/bonus_{name}.csv", index=False)
    print(f"\n== {name} ==\n{table.round(3).to_string(index=False)}")

# 1. Daytime halo: difference-in-differences and experiment
day = o[~o.is_night]
after = day[day.since_launch].groupby("customer_id").size().reindex(e.index, fill_value=0)
before = day[~day.since_launch].groupby("customer_id").size().reindex(e.index, fill_value=0)
buyers = e.index.isin(night.customer_id)
rows = []
for test, a_name, b_name, mask_a, values in [
        ("Night buyers vs others (DiD, not randomised)", "Night buyers", "Others", buyers, after - before),
        ("Free delivery vs control (day orders after launch)", "Free delivery", "Control", e == "free_delivery", after),
        ("Free delivery vs control (DiD)", "Free delivery", "Control", e == "free_delivery", after - before)]:
    a, b = values[mask_a], values[~mask_a]
    diff = a.mean() - b.mean()
    half = 1.96 * np.sqrt(a.var() / len(a) + b.var() / len(b))
    rows.append([test, a_name, a.mean(), b_name, b.mean(), diff, diff - half, diff + half,
                 stats.ttest_ind(a, b, equal_var=False).pvalue])
save(pd.DataFrame(rows, columns=["test", "group_a", "value_a", "group_b", "value_b",
                                 "difference", "ci_low", "ci_high", "p_value"]), "halo")

# 2. Forecast: damped-trend Holt-Winters per city
dates = pd.date_range(LAUNCH, night.created_ist.max().normalize())
daily = night.groupby([night.created_ist.dt.normalize(), "city"]).size().unstack().reindex(dates, fill_value=0)

def fit(series):
    return ExponentialSmoothing(series.astype(float), trend="add", damped_trend=True, seasonal="add",
                                seasonal_periods=7, initialization_method="estimated").fit()

holdout = daily.iloc[-14:].sum(axis=1)
predicted = sum(fit(daily[c].iloc[:-14]).forecast(14) for c in daily)
flat = daily.iloc[-42:-14].sum(axis=1).mean()
print(f"\nBacktest (last 14 days) error: Holt-Winters {100 * (abs(holdout - predicted) / holdout).mean():.1f}%, "
      f"flat 4-week average {100 * (abs(holdout - flat) / holdout).mean():.1f}%")

models = {c: fit(daily[c]) for c in daily}
future = models["Mumbai"].forecast(28).index
paths = sum(m.simulate(28, repetitions=2000, error="add", random_state=np.random.RandomState(i)).values
            for i, m in enumerate(models.values()))
total = sum(m.forecast(28) for m in models.values())
fc = pd.DataFrame({"date": future, "forecast": total.values,
                   "low95": np.quantile(paths, 0.025, axis=1), "low80": np.quantile(paths, 0.10, axis=1),
                   "high80": np.quantile(paths, 0.90, axis=1), "high95": np.quantile(paths, 0.975, axis=1)})
actual = pd.DataFrame({"date": dates, "actual": daily.sum(axis=1).values})
pd.concat([actual, fc]).to_csv("outputs/bonus_forecast.csv", index=False)

# Inputs for cash projection and the simulator
city = pd.DataFrame({"city": daily.columns,
                     "forecast_orders": [models[c].forecast(28).sum() for c in daily],
                     "status_quo_pre_cm": [night[night.city == c].pre_cm.mean() for c in daily],
                     "fee_pre_cm": [night[(night.city == c) & (night.group == "control")].pre_cm.mean() for c in daily]})
save(city, "city_inputs")
night[night.group == "control"][["city", "gmv", "discount", "promo", "created_ist"]].assign(
    rider=lambda x: x.created_ist.dt.hour.map(rider)).drop(columns="created_ist").to_csv("outputs/bonus_baskets.csv", index=False)

# 3. Promo stacking
save(night.groupby(["group", "promo"]).agg(orders=("pre_cm", "size"), avg_discount=("discount", "mean"),
     delivery_fee=("delivery_fee", "mean"), margin_before_store=("pre_cm", "mean")).reset_index(), "promo")

# 4. Refunds: is lateness the cause?
since = o[o.since_launch].assign(time=lambda x: np.where(x.is_night, "Night", "Day"),
                                 delivery=lambda x: np.where(x.delivered_minutes > x.promised_minutes, "Late", "On time"),
                                 refunded=lambda x: x.refund > 0)
save(since.groupby(["time", "delivery"]).agg(orders=("refunded", "size"), refunded_pct=("refunded", "mean"))
     .assign(refunded_pct=lambda x: 100 * x.refunded_pct).reset_index(), "refunds")

# 5. Hour and store diagnostics
h = night.groupby(night.created_ist.dt.hour).agg(orders=("gmv", "size"), gmv=("gmv", "sum"), refund=("refund", "sum"))
h["share_pct"] = 100 * h.orders / h.orders.sum()
h["refund_pct_gmv"] = 100 * h.refund / h.gmv
save(h[["orders", "share_pct", "refund_pct_gmv"]].rename_axis("hour").reset_index(), "hours")
s = night.groupby(["city", "store_id"]).agg(orders=("pre_cm", "size"), pre=("pre_cm", "sum"))
s["orders_per_night"] = s.orders / len(dates)
s["margin_per_order"] = (s.pre - 2300 * len(dates)) / s.orders
save(s[["orders_per_night", "margin_per_order"]].reset_index(), "stores")

# Charts for the report
plt.figure(figsize=(9, 4.5))
plt.plot(actual.date, actual.actual, color="#18181B", label="Actual")
plt.plot(fc.date, fc.forecast, color="#F59E0B", linewidth=2.5, label="Forecast")
plt.fill_between(fc.date, fc.low95, fc.high95, color="#F59E0B", alpha=0.15, label="95% range")
plt.fill_between(fc.date, fc.low80, fc.high80, color="#F59E0B", alpha=0.3, label="80% range")
plt.title("Night orders per night: 4-week forecast"); plt.legend(); plt.gcf().autofmt_xdate(); plt.tight_layout()
plt.savefig("charts/bonus_forecast.png", dpi=150); plt.close()

r = pd.read_csv("outputs/bonus_halo.csv")
plt.figure(figsize=(9, 3.5))
plt.errorbar(r.difference, range(len(r)), xerr=[r.difference - r.ci_low, r.ci_high - r.difference],
             fmt="o", color="#18181B", capsize=4)
plt.axvline(0, color="#F59E0B")
plt.yticks(range(len(r)), ["Night buyers vs others (DiD)", "Experiment: after launch", "Experiment: DiD"])
plt.xlabel("Difference in day orders per user, 95% CI"); plt.title("No clear daytime halo")
plt.tight_layout(); plt.savefig("charts/bonus_halo.png", dpi=150)

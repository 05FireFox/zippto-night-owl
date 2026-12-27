"""Step 4: free delivery vs control.  Run after clean.py: py experiment.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

o = pd.read_csv("data/orders_clean.csv", parse_dates=["created_ist"])
e = pd.read_csv("data/experiment_assignment.csv")
cust = pd.read_csv("data/customers.csv")
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order

night = o[o.since_launch & o.is_night].copy()
# Margin before night store cost (store cost is fixed, it does not depend on the group)
night["cm"] = (0.22 * (night.gmv - night.discount) + night.delivery_fee
               - night.created_ist.dt.hour.map(rider) - 7)

u = e.merge(cust, on="customer_id", how="left").set_index("customer_id")
u["orders"] = night.groupby("customer_id").size()
u["margin"] = night.groupby("customer_id").cm.sum()
u["aov"] = night.groupby("customer_id").gmv.mean()          # only users who ordered
u["day_orders"] = o[o.since_launch & ~o.is_night].groupby("customer_id").size()
u["pre_orders"] = o[~o.since_launch].groupby("customer_id").size()
u[["orders", "margin", "day_orders", "pre_orders"]] = u[["orders", "margin", "day_orders", "pre_orders"]].fillna(0)
u["converted"] = (u.orders > 0).astype(float)

free = u[u.experiment_group == "free_delivery"]
ctrl = u[u.experiment_group == "control"]

print("1. RANDOMISATION CHECK (p above 0.05 = no sign of a problem)")
print(f"   users: free {len(free)}, control {len(ctrl)}, split p = {stats.chisquare([len(free), len(ctrl)]).pvalue:.3f}")
print(f"   city mix p = {stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group))[1]:.3f}")
print(f"   orders before launch: free {free.pre_orders.mean():.3f}, control {ctrl.pre_orders.mean():.3f}, "
      f"p = {stats.ttest_ind(free.pre_orders, ctrl.pre_orders, equal_var=False).pvalue:.3f}")

def compare(col):
    a, b = free[col].dropna(), ctrl[col].dropna()
    diff = a.mean() - b.mean()
    half = 1.96 * np.sqrt(a.var() / len(a) + b.var() / len(b))
    return {"metric": col, "free": a.mean(), "control": b.mean(), "difference": diff,
            "ci_low": diff - half, "ci_high": diff + half,
            "p_value": stats.ttest_ind(a, b, equal_var=False).pvalue}

res = pd.DataFrame([compare(c) for c in ["converted", "orders", "aov", "margin", "day_orders"]])
res.to_csv("outputs/experiment_results.csv", index=False)
print("\n2. EFFECT OF FREE DELIVERY (per assigned user; aov = per ordering user)")
print(res.round(4).to_string(index=False))

print("\n3. NOVELTY CHECK: night orders per user, week by week")
night["week"] = (night.created_ist - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
rows = []
for week, w in night.groupby("week"):
    n = w.groupby("customer_id").size()
    a = n.reindex(free.index, fill_value=0)
    b = n.reindex(ctrl.index, fill_value=0)
    diff = a.mean() - b.mean()
    half = 1.96 * np.sqrt(a.var() / len(a) + b.var() / len(b))
    rows.append({"week": week, "lift_%": 100 * diff / b.mean(),
                 "ci_low_%": 100 * (diff - half) / b.mean(),
                 "ci_high_%": 100 * (diff + half) / b.mean()})
wk = pd.DataFrame(rows)
wk.to_csv("outputs/experiment_weekly.csv", index=False)
print(wk.round(1).to_string(index=False))

plt.figure(figsize=(8, 4.5))
plt.errorbar(wk.week, wk["lift_%"], marker="o", capsize=4,
             yerr=[wk["lift_%"] - wk["ci_low_%"], wk["ci_high_%"] - wk["lift_%"]])
plt.axhline(0, color="grey", linewidth=1)
plt.title("Lift in night orders from free delivery")
plt.xlabel("Week since launch")
plt.ylabel("Lift vs control (%), 95% CI")
plt.tight_layout()
plt.savefig("charts/novelty_effect.png", dpi=150)
print("\nSaved experiment_results.csv, experiment_weekly.csv, novelty_effect.png")

# Extra balance checks, adjusted estimate and city results
signup = pd.to_datetime(u.signup_date)
u["tenure_days"] = (pd.Timestamp("2026-09-28") - signup).dt.days
u["pre_active"] = (u.pre_orders > 0).astype(float)
free = u[u.experiment_group == "free_delivery"]
ctrl = u[u.experiment_group == "control"]

checks = [["User split (50/50)", len(ctrl), len(free), stats.chisquare([len(free), len(ctrl)]).pvalue],
          ["City mix", np.nan, np.nan, stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group))[1]]]
for label, col in [("Orders before launch per user", "pre_orders"), ("Days since signup", "tenure_days"),
                   ("Share active before launch", "pre_active")]:
    checks.append([label, ctrl[col].mean(), free[col].mean(),
                   stats.ttest_ind(free[col], ctrl[col], equal_var=False).pvalue])
bal = pd.DataFrame(checks, columns=["check", "control", "free", "p_value"])
bal.to_csv("outputs/experiment_balance.csv", index=False)
print("\n4. FULL BALANCE CHECK")
print(bal.round(4).to_string(index=False))

# Regression adjustment for the pre-launch differences
X = np.column_stack([np.ones(len(u)), (u.experiment_group == "free_delivery").astype(float),
                     u.tenure_days, u.pre_orders, u.pre_active])
adjusted = []
for col in ["orders", "margin"]:
    beta = np.linalg.lstsq(X, u[col].values, rcond=None)[0]
    resid = u[col].values - X @ beta
    bread = np.linalg.inv(X.T @ X)
    cov = bread @ (X.T * resid ** 2) @ X @ bread
    half = 1.96 * np.sqrt(cov[1, 1])
    adjusted.append([col, free[col].mean() - ctrl[col].mean(), beta[1], beta[1] - half, beta[1] + half])
adj = pd.DataFrame(adjusted, columns=["metric", "raw_difference", "adjusted_difference", "ci_low", "ci_high"])
adj.to_csv("outputs/experiment_adjusted.csv", index=False)
print("\n5. ADJUSTED FOR PRE-LAUNCH DIFFERENCES")
print(adj.round(4).to_string(index=False))

rows = []
for city, g in u.groupby("city"):
    a, b = g[g.experiment_group == "free_delivery"], g[g.experiment_group == "control"]
    rows.append([city, len(b), len(a), b.orders.mean(), a.orders.mean(),
                 100 * (a.orders.mean() / b.orders.mean() - 1),
                 stats.ttest_ind(a.orders, b.orders, equal_var=False).pvalue,
                 a.margin.mean() - b.margin.mean()])
pd.DataFrame(rows, columns=["city", "control_users", "free_users", "control_orders", "free_orders",
                            "lift_%", "p_value", "margin_change_per_user"]).to_csv("outputs/experiment_city.csv", index=False)

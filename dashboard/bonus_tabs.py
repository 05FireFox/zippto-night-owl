"""Dashboard tabs for the bonus analyses and the turnaround simulator."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from theme import ACCENT, INK, LOSS, MUTED, show

NIGHTS, STORE_COST, STORES = 28, 2300, 4


def load(name):
    return pd.read_csv(f"outputs/bonus_{name}.csv")


def analysis():
    st.caption("Night delivery since launch. The sidebar filters do not apply to this tab.")

    st.subheader("1. Does night delivery build a daytime habit?")
    r = load("halo")
    fig = go.Figure(go.Scatter(
        x=r.difference, y=["Night buyers vs others (DiD)", "Experiment: after launch", "Experiment: DiD"],
        mode="markers", marker=dict(size=10, color=ACCENT, line=dict(color=INK, width=1)),
        error_x=dict(type="data", symmetric=False, array=r.ci_high - r.difference,
                     arrayminus=r.difference - r.ci_low, color=INK)))
    fig.add_vline(x=0, line_color=MUTED)
    show(fig, "Difference in day orders per user, 95% CI (all cross zero)", 280)
    st.dataframe(r.round(3), hide_index=True, width="stretch")

    st.subheader("2. Four-week forecast")
    fc = pd.read_csv("outputs/bonus_forecast.csv", parse_dates=["date"])
    f = fc.dropna(subset=["forecast"])
    fig = go.Figure()
    for low, high, label, alpha in [("low95", "high95", "95% range", 0.15), ("low80", "high80", "80% range", 0.3)]:
        fig.add_scatter(x=f.date, y=f[high], line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=f.date, y=f[low], line=dict(width=0), fill="tonexty",
                        fillcolor=f"rgba(245,158,11,{alpha})", name=label)
    fig.add_scatter(x=fc.date, y=fc.actual, name="Actual", line=dict(color=INK, width=2))
    fig.add_scatter(x=f.date, y=f.forecast, name="Forecast", line=dict(color=ACCENT, width=3))
    show(fig, "Night orders per night")

    st.subheader("3. Hidden operational risks")
    left, right = st.columns(2)
    with left:
        st.markdown("**Promo stacking** (margin before store cost, Rs)")
        st.dataframe(load("promo").rename(columns={"avg_discount": "discount", "delivery_fee": "fee",
                     "margin_before_store": "margin"}).round(2), hide_index=True, width="stretch")
    with right:
        st.markdown("**Refunds: late vs on time** (% of orders)")
        st.dataframe(load("refunds").round(2), hide_index=True, width="stretch")

    st.subheader("4. Hour and store diagnostics")
    h = load("hours")
    left, right = st.columns(2)
    with left:
        fig = go.Figure(go.Bar(x=h.hour, y=h.orders, marker_color=ACCENT, text=h.share_pct.round(1).astype(str) + "%"))
        fig.update_xaxes(title="Hour (IST)", dtick=1)
        show(fig, "Night orders by hour")
    with right:
        s = load("stores").sort_values("margin_per_order")
        fig = go.Figure(go.Bar(x=s.store_id, y=s.margin_per_order,
                               marker_color=[LOSS if v < 0 else ACCENT for v in s.margin_per_order]))
        show(fig, "Night margin per order by store, Rs")


def simulator():
    st.caption("A what-if model for the next 4 weeks of night delivery. It starts from the forecast and the "
               "basket sizes of users who paid the fee. The results depend on your assumptions.")
    city = load("city_inputs").set_index("city")
    baskets = load("baskets")

    a, b, c = st.columns(3)
    fee = a.slider("Delivery fee (Rs)", 0, 50, 25, 5)
    mov = b.slider("Free delivery above basket of (Rs, 0 = never)", 0, 1000, 0, 50)
    keep_fee = c.slider("Orders kept without blanket free delivery (%)", 60, 100, 93)
    st.caption("93% is the experiment's 8-week average (0.650 control vs 0.699 across both groups). "
               "It says nothing about fees other than Rs 25, or about a minimum basket, so change it to test those.")

    keep_store = st.slider("Orders kept in a city when night stores are reduced (%) - an assumption, not tested",
                           50, 100, 85)
    columns = st.columns(len(city))
    stores = {name: col.slider(f"{name}: night stores", 0, STORES, 2 if name in ("Gurugram", "Hyderabad") else STORES)
              for name, col in zip(city.index, columns)}

    rows = []
    for name, info in city.iterrows():
        status = info.forecast_orders * info.status_quo_pre_cm - STORE_COST * STORES * NIGHTS
        basket = baskets[baskets.city == name]
        charged = fee * ((mov == 0) | (basket.gmv < mov))
        margin = (0.22 * (basket.gmv - basket.discount) + charged - basket.rider - 7).mean()
        count = stores[name]
        if count == 0:
            orders, profit = 0, 0.0
        else:
            orders = info.forecast_orders * keep_fee / 100 * (keep_store / 100 if count < STORES else 1)
            profit = orders * margin - STORE_COST * count * NIGHTS
        rows.append([name, status, profit, orders, profit / orders if orders else 0])
    t = pd.DataFrame(rows, columns=["City", "Status quo (Rs)", "Your policy (Rs)", "Orders", "Margin per order (Rs)"])

    x, y, z = st.columns(3)
    x.metric("Status quo, 4 weeks", f"Rs {t['Status quo (Rs)'].sum():,.0f}", border=True)
    y.metric("Your policy, 4 weeks", f"Rs {t['Your policy (Rs)'].sum():,.0f}", border=True)
    z.metric("Change", f"Rs {t['Your policy (Rs)'].sum() - t['Status quo (Rs)'].sum():,.0f}", border=True)
    fig = go.Figure([go.Bar(name="Status quo", x=t.City, y=t["Status quo (Rs)"], marker_color=MUTED),
                     go.Bar(name="Your policy", x=t.City, y=t["Your policy (Rs)"], marker_color=ACCENT)])
    show(fig, "4-week night contribution by city, Rs (below zero = cash burn)")
    st.dataframe(t.round(0), hide_index=True, width="stretch")
    st.caption("Not modelled: longer delivery distances and on-time % after closing stores, rider cost changes, "
               "refunds, and any effect on daytime orders.")

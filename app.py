"""Dashboard.  Run with: py -m streamlit run app.py"""
import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).parent / "dashboard"))
import bonus_tabs
import theme
from theme import ACCENT, INK, LOSS, MUTED, SLATE, cards, note, show

theme.apply()


@st.cache_data
def load():
    df = pd.read_parquet("outputs/dashboard_data.parquet")
    df["hour"] = df.created_ist.dt.hour
    return df


def rs(value):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.2f}"


def table(data, **kwargs):
    st.dataframe(data, hide_index=True, width="stretch", **kwargs)


def donut(labels, values, colors, centre, title):
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.65, marker_colors=colors, sort=False,
                           textfont=dict(color=INK)))
    fig.add_annotation(text=centre, showarrow=False, font=dict(size=18, color=INK))
    show(fig, title)


def metrics(x):
    per_customer = x.groupby("customer_id").size()
    return {"Orders": len(x), "GMV (Rs)": x.gmv.sum(), "AOV (Rs)": x.gmv.mean(),
            "Margin per order (Rs)": x.margin.mean(),
            "Repeat rate %": 100 * (per_customer >= 2).mean(),
            "On-time %": 100 * x.on_time.mean()}


df = load()
st.sidebar.markdown('<div class="brand"><span>Z</span>ZIPPTO</div>', unsafe_allow_html=True)
PAGES = ["🏠 Overview", "💰 Unit Economics", "❓ 12 Questions", "🧪 Experiment", "🛡️ Data Quality",
         "🚀 Bonus & AI", "🎛️ Simulator"]
page = st.sidebar.radio("Page", PAGES, label_visibility="collapsed")

with st.sidebar.expander("Global filters"):
    st.caption("Apply to Overview and Unit Economics. Empty means all.")

    def pick(label, column):
        chosen = st.multiselect(label, sorted(df[column].unique()))
        return df[column].isin(chosen) if chosen else pd.Series(True, index=df.index)

    mask = pick("City", "city") & pick("Hour band", "hour_band") & pick("Experiment group", "group")
    first, last = st.slider("Week (launch is week 9)", 1, int(df.week.max()), (9, int(df.week.max())))

d = df[mask & df.week.between(first, last)]
theme.hero()
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()
night, day = d[d.hour < 4], d[d.hour >= 4]

if page == PAGES[0]:
    m = metrics(d)
    cards([("Orders", f"{m['Orders']:,}", "current filters"),
           ("GMV", f"₹{m['GMV (Rs)'] / 1e7:,.2f} Cr", "before refunds"),
           ("AOV", f"₹{m['AOV (Rs)']:,.2f}", "average order value")])
    cards([("Margin / order", rs(m["Margin per order (Rs)"]), "includes night store cost"),
           ("Repeat rate", f"{m['Repeat rate %']:.2f}%", "2 or more orders in selection"),
           ("On-time", f"{m['On-time %']:.2f}%", "within promised minutes")])

    a, b, c = st.columns(3)
    with a:
        g = d.assign(net=d.gmv - d.refund).groupby("city").net.sum().sort_values() / 1e7
        fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color=ACCENT,
                               text=[f"₹{v:.2f} Cr" for v in g.values], textfont=dict(color=INK)))
        show(fig, "Net GMV by city")
    with b:
        donut(["Night (00-04)", "Day"], [len(night), len(day)], [ACCENT, MUTED],
              f"{100 * len(night) / len(d):.1f}%<br>night", "Night vs day orders")
    with c:
        g = night.groupby("group").size()
        donut(list(g.index), list(g.values), [MUTED if i == "control" else ACCENT for i in g.index],
              f"{g.sum():,}<br>night", "Night orders by experiment group")

    a, b, c = st.columns(3)
    with a:
        if night.empty:
            st.info("No night orders in this selection.")
        else:
            g = night.groupby("city").margin.mean().sort_values(ascending=False)
            fig = go.Figure(go.Bar(x=g.index, y=g.values, marker_color=[LOSS if v < 0 else ACCENT for v in g],
                                   text=[rs(v) for v in g]))
            show(fig, "Night margin / order by city")
    with b:
        name = st.selectbox("Weekly measure", list(m))
        weekly = pd.Series({w: metrics(x)[name] for w, x in d.groupby("week")})
        fig = go.Figure(go.Scatter(x=weekly.index, y=weekly.values, mode="lines+markers",
                                   line=dict(color=INK, width=2.5), marker=dict(size=9, color=ACCENT, line=dict(color=INK, width=1))))
        fig.update_xaxes(title="Week", dtick=1)
        show(fig, f"{name} by week", 254)
    with c:
        note("<b>Key insights (since launch, all users)</b><ul>"
             "<li><b>Decision:</b> end blanket free delivery, and trial fewer night stores in Gurugram and Hyderabad.</li>"
             "<li><b>Loss:</b> night orders lose ₹21.52 each; day orders earn ₹97.17.</li>"
             "<li><b>Fading lift:</b> 36.6% in week 1, 0% in week 8.</li>"
             "<li><b>Refunds:</b> 2.72% of GMV at night, 1.81% by day.</li></ul>")

elif page == PAGES[1]:
    if night.empty:
        st.info("Include night hours in the filters to see night unit economics.")
        st.stop()
    by_city = night.groupby("city").margin.mean()
    stress = (night.margin.sum() - night.refund.sum()) / len(night)
    variable = (night.margin + night.store_cost).mean()
    note(f"<b>Night verdict:</b> margin per order is {rs(night.margin.mean())}. It is {rs(variable)} "
         "before the fixed store cost of ₹2,300 per store per night.")
    cards([("Margin before store cost", rs(variable), "per night order"),
           ("Store cost / order", f"₹{night.store_cost.mean():,.2f}", "shared across night orders"),
           ("Worst city", rs(by_city.min()), by_city.idxmin()),
           ("If refunds are absorbed", rs(stress), "full refunded GMV deducted")])
    a, b = st.columns(2)
    with a:
        h = d.groupby("hour").margin.mean()
        fig = go.Figure(go.Bar(x=h.index, y=h.values, marker_color=[LOSS if v < 0 else MUTED for v in h.values]))
        fig.update_xaxes(title="Hour (IST)", dtick=2)
        show(fig, "Margin per order by hour (₹)")
    with b:
        fig = go.Figure()
        groups = [("All", night, INK), ("Control (fee)", night[night.group == "control"], ACCENT),
                  ("Free delivery", night[night.group == "free_delivery"], MUTED)]
        store_cost = night.groupby("city").store_cost.mean()
        for label, part, color in groups:
            v = (part.margin + part.store_cost).groupby(part.city).mean() - store_cost
            fig.add_bar(name=label, x=v.index, y=v.values, marker_color=color)
        show(fig, "Night margin by city and fee group (₹, same store cost)")

    grid = d.pivot_table(index="city", columns="hour_band", values="margin", aggfunc="mean").round(2)
    st.subheader("Margin per order: city × hour band (₹)")
    st.dataframe(grid, width="stretch")
    st.subheader("Store drill-down (night)")
    s = night.groupby(["city", "store_id"]).agg(orders=("order_id", "size"), aov=("gmv", "mean"),
                                                margin=("margin", "mean"), total=("margin", "sum"),
                                                on_time=("on_time", "mean")).reset_index()
    s["on_time"] = 100 * s.on_time
    table(s.sort_values("margin", ascending=False).round(2))
    store = st.selectbox("See latest orders for a store", sorted(night.store_id.unique()))
    table(night[night.store_id == store].sort_values("created_ist", ascending=False).head(100))

elif page == PAGES[2]:
    with open("outputs/questions.json", encoding="utf-8") as f:
        questions = json.load(f)
    st.subheader("Answer table (DuckDB SQL)")
    st.table(pd.DataFrame(questions)[["number", "question", "answer"]].set_index("number"))
    chosen = st.selectbox("Inspect a query", questions, format_func=lambda q: f"Q{q['number']}. {q['question']}")
    note(f"<b>{chosen['answer']}</b><br>{chosen['note']}")
    st.code(chosen["sql"], language="sql")

elif page == PAGES[3]:
    res = pd.read_csv("outputs/experiment_results.csv")
    r = res.set_index("metric")
    wk = pd.read_csv("outputs/experiment_weekly.csv")
    cards([("Orders per user lift", f"+{100 * r.loc['orders', 'difference'] / r.loc['orders', 'control']:.2f}%",
            "night, 8 weeks"),
           ("Week 1 lift", f"{wk['lift_%'].iloc[0]:+.1f}%", "novelty high"),
           ("Week 8 lift", f"{abs(wk['lift_%'].iloc[-1]):.1f}%", "no clear effect"),
           ("Margin / user", rs(r.loc["margin", "difference"]), "free vs control, before store cost")])
    fig = go.Figure(go.Scatter(
        x=wk.week, y=wk["lift_%"], mode="lines+markers+text", line=dict(color=INK, width=2.5),
        marker=dict(size=9, color=ACCENT, line=dict(color=INK, width=1)),
        text=[f"{v:.1f}%" for v in wk["lift_%"].round(1) + 0], textposition="top right",
        error_y=dict(type="data", symmetric=False, array=wk["ci_high_%"] - wk["lift_%"],
                     arrayminus=wk["lift_%"] - wk["ci_low_%"], color=SLATE)))
    fig.add_hline(y=0, line_dash="dash", line_color=MUTED)
    fig.update_xaxes(title="Week since launch", dtick=1)
    show(fig, "Novelty effect: weekly lift in night orders, 95% CI", 380)
    st.subheader("Treatment effects (all assigned users)")
    table(res.round(4))
    st.subheader("Randomisation checks")
    table(pd.read_csv("outputs/experiment_balance.csv").round(4))
    st.caption("A p-value below 0.05 marks a difference. Signup age and pre-launch activity differ slightly, "
               "so the estimate is also adjusted for them below.")
    table(pd.read_csv("outputs/experiment_adjusted.csv").round(4))
    st.subheader("Results by city")
    table(pd.read_csv("outputs/experiment_city.csv").round(3))

elif page == PAGES[4]:
    log = pd.read_csv("outputs/cleaning_log.csv")
    removed = log.set_index("step").rows_affected
    cards([("UTC rows converted", f"{removed['UTC timestamps converted to IST']:,}", "legacy_pos system"),
           ("City values fixed", f"{removed['city spellings fixed']:,}", "mapped to 4 cities"),
           ("Duplicates removed", f"{removed['duplicate rows removed']:,}", "same order_id and status"),
           ("Test orders removed", f"{removed['test orders removed']:,}", "is_test = true")])
    st.subheader("Audit trail: counts before and after")
    log["rows_before"] = log.rows_left.shift(fill_value=log.rows_left.iloc[0])
    table(log[["step", "rows_before", "rows_left", "rows_affected"]])
    note("<b>Cleaning rules</b><ul><li>Timestamps ending in Z are UTC; add 5 hours 30 minutes.</li>"
         "<li>A duplicate repeats the same order_id and status.</li>"
         "<li>Refunds are negative rows; each is linked to its order and kept as a column.</li>"
         "<li>Cancelled orders are not counted as delivered orders.</li></ul>")

elif page == PAGES[5]:
    bonus_tabs.analysis()
    st.subheader("AI judgment")
    with open("report/ai_judgment.md", encoding="utf-8") as f:
        st.markdown(f.read())

else:
    bonus_tabs.simulator()

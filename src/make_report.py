"""Builds Zippto_Night_Owl_report.pdf from the result files.  Run after run_all.py: py make_report.py"""
import json
import os
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

FONTS = [("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/consola.ttf"),
         ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")]
regular, bold, mono = next(f for f in FONTS if os.path.exists(f[0]))
for name, path in [("S", regular), ("B", bold), ("M", mono)]:
    pdfmetrics.registerFont(TTFont(name, path))
pdfmetrics.registerFontFamily("S", normal="S", bold="B")

INK, GOLD = colors.HexColor("#18181B"), colors.HexColor("#F59E0B")
CREAM, LINE = colors.HexColor("#FEFCE8"), colors.HexColor("#E4E4E7")
body = ParagraphStyle("body", fontName="S", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=5)
h1 = ParagraphStyle("h1", parent=body, fontName="B", fontSize=15, leading=19, spaceAfter=8)
h2 = ParagraphStyle("h2", parent=body, fontName="B", fontSize=11, leading=14, spaceBefore=8)
cell = ParagraphStyle("cell", parent=body, fontSize=8.2, leading=10.5, spaceAfter=0)
code = ParagraphStyle("code", fontName="M", fontSize=7.4, leading=9.4, backColor=CREAM, borderPadding=5,
                      spaceBefore=4, spaceAfter=12)
WIDTH = A4[0] - 92


def P(text, style=body):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(item, body, bulletText="•") for item in items]


def table(rows, widths=None):
    data = [[Paragraph(escape(str(v)), cell) for v in row] for row in rows]
    t = Table(data, colWidths=widths or [WIDTH / len(rows[0])] * len(rows[0]), repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("BACKGROUND", (0, 0), (-1, 0), CREAM), ("LINEBELOW", (0, 0), (-1, 0), 1.2, GOLD)]))
    return t


def money(value):
    return f"{'−' if value < 0 else ''}₹{abs(value):,.2f}"


log = pd.read_csv("outputs/cleaning_log.csv")
with open("outputs/questions.json", encoding="utf-8") as f:
    questions = json.load(f)
effects = pd.read_csv("outputs/experiment_results.csv").set_index("metric")
balance = pd.read_csv("outputs/experiment_balance.csv")
adjusted = pd.read_csv("outputs/experiment_adjusted.csv")
weekly = pd.read_csv("outputs/experiment_weekly.csv")
halo = pd.read_csv("outputs/bonus_halo.csv")
forecast = pd.read_csv("outputs/bonus_forecast.csv").dropna(subset=["forecast"])
cities = pd.read_csv("outputs/bonus_city_inputs.csv")

df = pd.read_parquet("outputs/dashboard_data.parquet")
since = df[df.week >= 9]
night = since[since.hour_band == "00-04 night"]
day = since[since.hour_band != "00-04 night"]
grid = since.pivot_table(index="city", columns="hour_band", values="margin", aggfunc="mean")

# 4-week scenarios (same method as the simulator, fee Rs 25)
baskets = pd.read_csv("outputs/bonus_baskets.csv")


def scenario(stores, keep_fee=0.93, keep_store=0.85):
    total = 0.0
    for _, c in cities.iterrows():
        b = baskets[baskets.city == c.city]
        margin = (0.22 * (b.gmv - b.discount) + 25 - b.rider - 7).mean()
        count = stores.get(c.city, 4)
        orders = c.forecast_orders * keep_fee * (keep_store if count < 4 else 1)
        total += orders * margin - 2300 * count * 28
    return total


status_quo = sum(c.forecast_orders * c.status_quo_pre_cm - 2300 * 4 * 28 for _, c in cities.iterrows())
fee_only = scenario({})
trial = scenario({"Gurugram": 2, "Hyderabad": 2})
trial_bad = scenario({"Gurugram": 2, "Hyderabad": 2}, keep_store=0.70)

plt.figure(figsize=(8, 3.2))
plt.errorbar(weekly.week, weekly["lift_%"], marker="o", color="#18181B", markerfacecolor="#F59E0B", capsize=4,
             yerr=[weekly["lift_%"] - weekly["ci_low_%"], weekly["ci_high_%"] - weekly["lift_%"]])
plt.axhline(0, color="#A1A1AA", linestyle="--")
plt.title("Lift in night orders from free delivery, 95% CI")
plt.xlabel("Week since launch")
plt.ylabel("Lift vs control (%)")
plt.tight_layout()
plt.savefig("charts/report_weekly.png", dpi=170)
plt.close()

loss = -night.margin.sum()
story = [P("Zippto Night Owl: CFO memo", h1),
         P("<b>Decision:</b> end blanket free delivery now. Keep night delivery in Bengaluru and Mumbai with a ₹25 fee. "
           "In Gurugram and Hyderabad, run a 4-week trial with 2 night stores each, and stop night delivery there if "
           "the trial does not reach break-even."),
         P("Evidence", h2),
         *bullets([
             f"<b>Nights lose money.</b> Margin is {money(night.margin.mean())} per night order against "
             f"{money(day.margin.mean())} by day, a loss of ₹{loss / 1e5:,.2f} lakh in 8 weeks. Night orders earn "
             f"{money((night.margin + night.store_cost).mean())} before store cost, but the store cost is "
             f"{money(night.store_cost.mean())} per order.",
             f"<b>Free delivery destroys value.</b> It added {effects.loc['orders', 'difference']:.3f} night orders "
             f"per user but cut night margin by {money(-effects.loc['margin', 'difference'])} per user before store "
             f"cost. The order lift fell from {weekly['lift_%'].iloc[0]:.1f}% in week 1 to "
             f"{abs(weekly['lift_%'].iloc[-1]):.1f}% in week 8.",
             "<b>No proven daytime habit.</b> Free delivery did not clearly raise day orders, and night buyers did "
             "not order more by day than other users after launch."]),
         P("Expected effect on the next 4 weeks of night delivery", h2),
         table([["Policy", "Night contribution"], ["No change", money(status_quo)],
                ["End free delivery only", money(fee_only)],
                ["End free delivery and trial 2 stores in two cities", money(trial)],
                ["Same trial, but those cities keep only 70% of orders", money(trial_bad)]],
               [WIDTH * 0.7, WIDTH * 0.3]),
         P("Risks", h2),
         *bullets([
             "Closing stores was not tested. The model assumes 85% of orders are kept; longer trips could break the "
             "delivery promise.",
             "Ending free delivery is assumed to keep 93% of orders, based on the experiment's 8-week average.",
             f"Margin excludes refunds. Deducting all refunded GMV takes night margin to "
             f"{money((night.margin.sum() - night.refund.sum()) / len(night))} per order.",
             "There are only 8 weeks of data, so seasonality and long-term habit effects are unknown."]),
         P("Review after 4 weeks", h2),
         P("Track night margin per order, night orders per store-night, on-time % and refund rate by city."),
         PageBreak()]

story += [P("1. Data quality (M1)", h1),
          table([["Step", "Rows affected", "Rows left"]] +
                [[r.step, f"{r.rows_affected:,}", f"{r.rows_left:,}"] for r in log.itertuples()],
                [WIDTH * 0.6, WIDTH * 0.2, WIDTH * 0.2]),
          Spacer(1, 8),
          *bullets(["<b>Time zones:</b> values ending in Z (legacy_pos) are UTC and were moved to IST (+5h30m). "
                    "Without this, orders fall on the wrong side of the midnight window.",
                    "<b>Cities:</b> spelling variants were mapped to Bengaluru, Mumbai, Gurugram and Hyderabad.",
                    "<b>Duplicates:</b> one row kept per order_id and status. Some copies differ in format, so "
                    "whole-row matching would miss them.",
                    "<b>Refunds:</b> negative rows with an order_id ending in -R, joined to their order.",
                    "<b>Test orders:</b> rows flagged is_test were removed."]),
          P("2. Unit economics (M2)", h1),
          P("Margin = 22% × (GMV − discount) + delivery fee − rider cost for the hour − ₹7 packaging − night store "
            "cost (₹2,300 per store per night, including nights without orders). Figures are per order since launch."),
          table([["City"] + list(grid.columns)] +
                [[c] + [money(v) for v in row] for c, row in zip(grid.index, grid.values)]),
          Spacer(1, 6),
          P(f"<b>Night orders are not margin-positive</b> ({money(night.margin.mean())} per order). All four cities "
            "lose money at night; Bengaluru is closest to break-even."),
          PageBreak(), P("3. The 12 questions (M3)", h1),
          table([["#", "Question", "Answer"]] + [[q["number"], q["question"], q["answer"]] for q in questions],
                [24, WIDTH * 0.46, WIDTH * 0.54 - 24]),
          P("The query for each answer is in the appendix.")]

story += [PageBreak(), P("4. Experiment readout (M4)", h1), P("Randomisation check", h2),
          table([["Check", "Control", "Free delivery", "p-value"]] +
                [[r.check, "-" if pd.isna(r.control) else f"{r.control:,.3f}",
                  "-" if pd.isna(r.free) else (f"{r.free:,.0f}" if r.free > 1000 else f"{r.free:,.3f}"), f"{r.p_value:.3f}"] for r in balance.itertuples()]),
          Spacer(1, 6),
          P("Split, city mix and earlier orders are balanced. Days since signup and the share active before launch "
            f"differ slightly (p < 0.05). Adjusting for them, the effect on night orders per user is "
            f"{adjusted.adjusted_difference.iloc[0]:.4f} against {adjusted.raw_difference.iloc[0]:.4f} unadjusted, so "
            "the conclusion does not change."),
          P("Effects (all assigned users; margin is before store cost; AOV is per ordering user)", h2),
          table([["Measure", "Free", "Control", "Difference", "95% CI", "p-value"]] +
                [[label, f"{r.free:,.3f}", f"{r.control:,.3f}", f"{r.difference:,.3f}",
                  f"{r.ci_low:,.3f} to {r.ci_high:,.3f}", "<0.001" if r.p_value < 0.001 else f"{r.p_value:.3f}"]
                 for label, r in zip(["Night conversion", "Night orders / user", "Night AOV (₹)",
                                      "Night margin / user (₹)", "Day orders / user"], effects.itertuples())]),
          Spacer(1, 8), Image("charts/report_weekly.png", width=WIDTH, height=WIDTH * 0.4),
          P("<b>Novelty effect:</b> the lift is large at first and is not distinguishable from zero by the last weeks."),
          P("<b>Could the result be wrong?</b> Eight weeks may be too short to measure habit. Users may influence "
            "each other or compete for riders. Several measures were tested, so borderline values need care."),
          P("5. Dashboard (M5)", h1),
          P("A Streamlit app shows orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, "
            "hour band, week and experiment group, with a store and order drill-down on the Unit Economics page.")]

story += [PageBreak(), P("6. AI judgment (M7)", h1)]
with open("report/ai_judgment.md", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            story.append(P(escape(line.strip().replace("**", ""))))

story += [P("7. Bonus analyses", h1), P("Do night users order more during the day?", h2),
          table([["Test", "Difference in day orders / user", "95% CI", "p-value"]] +
                [[r.test, f"{r.difference:.3f}", f"{r.ci_low:.3f} to {r.ci_high:.3f}", f"{r.p_value:.3f}"]
                 for r in halo.itertuples()], [WIDTH * 0.46, WIDTH * 0.2, WIDTH * 0.22, WIDTH * 0.12]),
          P("There is no clear daytime halo. The night-buyer comparison is not randomised."),
          P("4-week night demand forecast", h2),
          P(f"A damped-trend Holt-Winters model per city forecasts {forecast.forecast.sum():,.0f} night orders "
            f"({forecast.forecast.mean():,.0f} a night). It rests on 8 weeks of history."),
          Image("charts/bonus_forecast.png", width=WIDTH, height=WIDTH * 0.5),
          PageBreak(), P("Appendix: SQL for the 12 questions", h1),
          P("Queries run in DuckDB on the cleaned table (orders); raw, stores, rider_cost and experiment are the "
            "source files. See answers.py.")]
for q in questions:
    story += [P(f"Q{q['number']}. {escape(q['question'])}", h2), Preformatted(q["sql"], code)]


def footer(canvas, doc):
    canvas.setFont("S", 8)
    canvas.drawRightString(A4[0] - 46, 24, f"Page {doc.page}")


SimpleDocTemplate("report/Zippto_Night_Owl_report.pdf", pagesize=A4, leftMargin=46, rightMargin=46, topMargin=42,
                  bottomMargin=40, title="Zippto Night Owl report").build(story, onFirstPage=footer,
                                                                          onLaterPages=footer)
print("Saved Zippto_Night_Owl_report.pdf")

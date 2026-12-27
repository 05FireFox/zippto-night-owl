"""Classic yellow theme, KPI cards and the shared chart helper."""
import streamlit as st

ACCENT, INK, SLATE, MUTED = "#F59E0B", "#18181B", "#52525B", "#A1A1AA"
CARD, CANVAS, CREAM, BORDER, LOSS = "#FFFFFF", "#FAFAFA", "#FEFCE8", "#E4E4E7", "#DC2626"

CSS = f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp input {{ font-family: 'Inter', sans-serif; }}
.block-container {{ max-width: 1320px; padding-top: 3rem; }}
[data-testid="stSidebar"] {{ background: {CARD}; border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{ width: 100%; padding: 8px 12px; border-radius: 10px; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: {CREAM}; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: {ACCENT}; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color: {INK}; font-weight: 700; }}
[data-baseweb="tag"] {{ background: {ACCENT} !important; }}
[data-baseweb="tag"] * {{ color: {INK} !important; fill: {INK} !important; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] p {{ color: {INK} !important; }}
.brand {{ font-size: 1.35rem; font-weight: 800; color: {INK}; margin-bottom: 12px; }}
.brand span {{ background: {ACCENT}; color: {INK}; border-radius: 8px; padding: 2px 10px; margin-right: 8px; }}
.hero {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
  background: {CARD}; border: 1px solid {BORDER}; border-left: 5px solid {ACCENT}; border-radius: 14px;
  padding: 16px 22px; margin-bottom: 14px; }}
.hero b {{ color: {INK}; font-size: 1.5rem; letter-spacing: 2px; display: block; }}
.hero strong {{ color: {INK}; font-size: 1.05rem; }}
.hero small {{ color: {SLATE}; display: block; }}
.badge {{ background: {CREAM}; border: 1px solid {ACCENT}; color: {INK}; border-radius: 999px;
  padding: 8px 16px; font-size: .75rem; font-weight: 700; letter-spacing: 1px; }}
.kpi {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; padding: 14px 16px;
  min-height: 112px; margin-bottom: 12px; }}
.kpi span {{ color: {SLATE}; font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .5px; }}
.kpi div {{ color: {INK}; font-size: 1.7rem; font-weight: 800; }}
.kpi small {{ color: {SLATE}; }}
.note {{ background: {CREAM}; border: 1px solid {BORDER}; border-left: 4px solid {ACCENT}; border-radius: 12px;
  padding: 12px 18px; margin-bottom: 14px; color: {INK}; }}
.note li {{ margin-bottom: 6px; }}
.stPlotlyChart {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; overflow: hidden; }}
</style>"""


def apply():
    st.set_page_config(page_title="Zippto Night Owl", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    st.markdown('<div class="hero"><div><b>ZIPPTO</b><strong>Night Owl Analytics Dashboard</strong>'
                '<small>Late-night unit economics and experiment readout · 00:00 to 04:00 IST</small></div>'
                '<div class="badge">END BLANKET FREE DELIVERY</div></div>', unsafe_allow_html=True)


def cards(items):
    for column, (label, value, sub) in zip(st.columns(len(items)), items):
        column.markdown(f'<div class="kpi"><span>{label}</span><div>{value}</div><small>{sub}</small></div>',
                        unsafe_allow_html=True)


def note(html):
    st.markdown(f'<div class="note">{html}</div>', unsafe_allow_html=True)


def show(fig, title, height=340):
    fig.update_layout(title=dict(text=title, font=dict(size=14, color=INK), x=0.02), height=height,
                      paper_bgcolor=CARD, plot_bgcolor=CARD, font=dict(family="Inter", color=SLATE),
                      margin=dict(l=56, r=20, t=56, b=56), legend=dict(orientation="h", y=-0.22))
    fig.update_xaxes(gridcolor=BORDER, linecolor=BORDER, automargin=True)
    fig.update_yaxes(gridcolor=BORDER, zerolinecolor=MUTED, automargin=True)
    st.plotly_chart(fig, width="stretch", theme=None)

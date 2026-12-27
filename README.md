# Zippto Night Owl Analytics

[![Live Dashboard](https://img.shields.io/badge/Live_Dashboard-Open-F59E0B?style=for-the-badge&labelColor=18181B)](https://zippto-night-owl-z5gnmnyfm73tcz4giqr3ym.streamlit.app/)
[![Report PDF](https://img.shields.io/badge/Report_PDF-Read-F59E0B?style=for-the-badge&labelColor=18181B)](report/Zippto_Night_Owl_report.pdf)
[![SQL](https://img.shields.io/badge/SQL-12_Questions-F59E0B?style=for-the-badge&labelColor=18181B)](sql/questions.sql)

**Author:** Praneet

Does Zippto's midnight-to-4 AM delivery (00:00 to 04:00 IST) make or lose money? This project covers data cleaning, unit economics, 12 business questions in DuckDB SQL, the free-delivery experiment, a CFO memo and a Streamlit dashboard.

> **Verdict:** night orders lose ₹21.52 each, while day orders earn ₹97.17. End blanket free delivery, keep a ₹25 fee, and trial 2 night stores each in Gurugram and Hyderabad.

## Links

| Resource | Link |
|---|---|
| Live dashboard | [Open the app](https://zippto-night-owl-z5gnmnyfm73tcz4giqr3ym.streamlit.app/) |
| Report and 1-page CFO memo | [Zippto_Night_Owl_report.pdf](report/Zippto_Night_Owl_report.pdf) |
| SQL for the 12 questions | [questions.sql](sql/questions.sql) |
| AI judgment note | [ai_judgment.md](report/ai_judgment.md) |

The dashboard runs on Streamlit's free hosting and sleeps after 12 hours without visitors. If you see a sleep screen, click **Yes, get this app back up!**

## Tasks completed

| Task | Key files | Summary |
|---|---|---|
| M1 Data quality | `src/clean.py` | 340,249 raw rows to 316,981 delivered orders: 102,224 UTC timestamps converted, 3,702 duplicates and 900 test orders removed |
| M2 Unit economics | `src/margin.py` | Night orders earn ₹48.71 before store cost of ₹70.23 per order |
| M3 12 questions | `src/answers.py`, `sql/questions.sql` | Reproducible DuckDB queries with answers |
| M4 Experiment | `src/experiment.py` | +14.85% night orders per user, fading from 36.6% in week 1 to 0% in week 8 |
| M5 Dashboard | `app.py`, `dashboard/` | Filters, KPI cards, charts and store drill-down |
| M6 CFO memo | `src/make_report.py` | Page 1 of the report |
| M7 AI judgment | `report/ai_judgment.md` | What AI did, how it was checked and where it was wrong |
| Bonus | `src/bonus_analysis.py` | Daytime habit test, 4-week forecast, operational risks and turnaround simulator |

## Screenshots

### Overview
![Overview](docs/screenshots/01_overview.png)

### Unit economics
![Unit economics](docs/screenshots/02_unit_economics.png)

### 12 business questions
![12 questions](docs/screenshots/03_12_questions.png)

### Experiment
![Experiment](docs/screenshots/04_experiment.png)

### Data quality
![Data quality](docs/screenshots/05_data_quality.png)

### Bonus analysis
![Bonus analysis](docs/screenshots/06_bonus.png)

## Project structure

```
zippto-night-owl/
├── app.py              Streamlit dashboard
├── run_all.py          Runs the whole pipeline
├── requirements.txt    Dashboard dependencies
├── .streamlit/         Yellow theme
├── src/                Cleaning, analysis and report scripts
├── sql/                The 12 queries
├── dashboard/          Theme and bonus pages
├── outputs/            Result tables
├── charts/             Chart images
├── report/             Report PDF and AI note
├── docs/screenshots/   README images
└── data/               Raw dataset (not uploaded)
```

## Run locally

Put the dataset files in `data/`, then run:

```bash
pip install pandas streamlit pyarrow plotly scipy matplotlib statsmodels duckdb reportlab
python run_all.py
python src/margin.py
python src/make_report.py
python -m streamlit run app.py
```


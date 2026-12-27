# Zippto Night Owl: are late-night orders making or losing money?

Night orders lose ₹21.52 each since launch; day orders earn ₹97.17.
The CFO memo and full analysis are in [the report](report/Zippto_Night_Owl_report.pdf).

## Folders
| Folder | What is inside |
|---|---|
| `src/` | Cleaning, analysis and report scripts |
| `sql/` | SQL for the 12 questions |
| `dashboard/` | Dashboard theme and bonus pages |
| `outputs/` | Result tables used by the dashboard and report |
| `charts/` | Chart images |
| `report/` | Report PDF and AI judgment note |

## Run it
1. Put the dataset files in a `data/` folder.
2. `pip install pandas streamlit pyarrow plotly scipy matplotlib statsmodels duckdb reportlab`
3. `python run_all.py`
4. `python src/make_report.py`
5. `python -m streamlit run app.py`

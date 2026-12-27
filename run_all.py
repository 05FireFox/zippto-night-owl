"""Runs every step in order: py run_all.py"""
import subprocess
import sys

for script in ["src/clean.py", "src/answers.py", "src/experiment.py", "src/prepare_dashboard.py", "src/bonus_analysis.py"]:
    print(f"\n===== {script} =====")
    subprocess.run([sys.executable, "-W", "ignore", script], check=True)
print("\nAll done. Now run: py -m streamlit run app.py")

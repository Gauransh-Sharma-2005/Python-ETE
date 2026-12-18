# Employee Sales Performance Lab

This project analyzes employee sales, visualizes the results in Streamlit, and manages employee records in SQLite.

## Run locally

Use Python 3.13. From the repository folder, run:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python sales.py
.venv\Scripts\python -m streamlit run dashboard.py
```

Open the local URL printed by Streamlit. The app creates `sales_performance.db` from the analyzed CSV on its first run. It assigns unique employee IDs during import and keeps subsequent changes in that database.

## Application modules

- `sales.py` explores the original CSV, handles missing values, calculates target attainment, and exports the analyzed CSV. `sales.ipynb` contains the notebook version of the analysis.
- **Dashboard** provides summary metrics, four Matplotlib charts, training-level comparisons, filters, and a CSV download that follows the filters.
- **Employees** supports creation, ID lookup, editing, and deletion. The record table and dashboard use the same SQLite data.

## Streamlit Community Cloud

Deploy this repository's `main` branch with `dashboard.py` as the entry point and Python 3.13. The repository includes the analyzed CSV for the initial import. Each deployment uses its own SQLite database, and changes made in a hosted instance can be lost when the host replaces its local storage.

# Summit & Stream Dashboard - Starter Kit

A partly finished Streamlit dashboard for the course dashboard project.

## What already works
- Sidebar slicers (Year, Region, Category, Channel) with a Reset button
- KPI cards (Revenue, Profit, Margin, Orders, Return rate)
- Weekly revenue line chart with shaded promotion/outage windows
- Quarterly stacked column by category
- Master table with column picker and CSV download

## What you must build
Bar chart, customer scatterplot, choropleth map, a clean layout, and your own improvements.
See the snippet library in the project instruction document.

## Run it
```
python -m venv .venv
# Windows:  .venv\Scripts\Activate.ps1      macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
The app opens at http://localhost:8501. Stop it with Ctrl + C.

## Files
- `app.py` - the dashboard (start here)
- `requirements.txt` - packages to install
- `data/DataViz_Midterm_Synthetic_Dataset.xlsx` - the dataset (do not edit)

Replace this README with your own (what it does, how to run it, screenshots, limitations).

# Interactive Sales Performance Dashboard

A modern, Power BI-style interactive sales dashboard built with **Python**, **Streamlit**, **Pandas**, and **Plotly**. It automatically loads and cleans the provided sales dataset (`data/sample_-_superstore.xls`, or any `.csv` / `.xlsx` / `.xls` placed in `data/`), calculates real KPIs, visualizes trends across categories and regions, and generates dynamic business insights.

## Features

- **Automatic Data Loading & Cleaning (`src/data_loader.py`)**
  - Detects CSV or Excel datasets automatically (prefers the `Orders` sheet when present).
  - Removes exact duplicates and duplicate order lines (ignoring `Row ID`).
  - Handles missing values, normalizes mixed postal codes to text, trims whitespace, and parses dates.
  - Maps columns flexibly (`Sales`, `Profit`, `Quantity`, `Order Date`, `Category`, `Sub-Category`, `Product Name`, `Region`, etc.) and handles missing optional columns gracefully.
- **KPI Summary Cards**
  - Total Sales, Total Profit (if available), Total Orders, Total Quantity Sold, Average Order Value, and Profit Margin (if available).
- **7 Interactive Visualizations (`src/charts.py`)**
  1. **Sales Trend Over Time** — Monthly line chart with hover tooltips for Sales, Orders, and Profit.
  2. **Sales by Product Category** — Bar chart (**click-to-filter**).
  3. **Regional Sales Performance** — Bar chart (**click-to-filter**).
  4. **Category Contribution** — Donut chart (**click-to-filter**).
  5. **Top 10 Best-Selling Products** — Horizontal bar chart.
  6. **Monthly Sales Performance** — Column chart (Jan–Dec seasonality with peak month highlighted).
  7. **Category-wise Regional Sales** — Stacked bar chart.
- **Full Interactivity**
  - Slicer filters for **Year**, **Month**, **Region**, **Product Category**, and **Subcategory**.
  - **Reset Filters** button (resets dropdowns, search term, and click-to-filter chart selections).
  - **Searchable Product Table** and **Sortable Detailed Sales Records**.
  - **Export Filtered Data as CSV** button.
- **Automatic Key Business Insights (`src/insights.py`)**
  - Dynamically updates for every filter selection to highlight the highest-selling category, lowest-performing category, best-performing region, top-selling product, peak sales month, YoY/period growth or decline, and actionable business recommendations.

## Project Structure

```text
salesdashboard/
├── .streamlit/
│   └── config.toml           # Light blue & purple theme configuration
├── data/
│   └── sample_-_superstore.xls
├── src/
│   ├── __init__.py
│   ├── data_loader.py        # Data loading, cleaning, column mapping, KPIs
│   ├── charts.py             # All 7 Plotly charts
│   └── insights.py           # Dynamic business insights & recommendations
├── app.py                    # Main Streamlit dashboard application
├── requirements.txt          # Python dependencies
├── test_dashboard.py         # Automated verification tests
└── README.md
```

## How to Run Locally

1. **Open a terminal** inside the `salesdashboard` folder:
   ```powershell
   cd c:\Users\Rishika05\Desktop\salesdashboard
   ```

2. **Install dependencies** (if not already installed):
   ```powershell
   python -m pip install -r requirements.txt
   ```

3. **Run the dashboard**:
   ```powershell
   python -m streamlit run app.py
   ```
   *(Using `python -m streamlit` works even if Python's `Scripts` folder is not on your system `PATH`.)*

4. Your browser will automatically open `http://localhost:8501`.

## Using a Different Dataset

To analyze another CSV or Excel file, place your `.csv`, `.xlsx`, or `.xls` file inside the `data/` folder (replacing the current file) and restart or refresh the app. The dashboard will automatically detect the columns, clean the data, and hide optional metrics like **Profit** or **Profit Margin** if those columns aren't present.

## Live Website Version (GitHub Pages — Zero Server!)

A standalone interactive web version is included at **`index.html`** — powered by **Plotly.js** and **PapaParse**, loading `powerbi/data/sales_cleaned.csv` automatically with **zero Python or Power BI Desktop required**.

### Enable GitHub Pages (1 Minute)
1. Open your repository on GitHub: `https://github.com/egamamidihasinireddy/interactive-sales-dashboard`
2. Go to **Settings → Pages**.
3. Under **Build and deployment**, set:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` / `/ (root)`
4. Click **Save** — in ~1 minute your live website will be available at:
   `https://egamamidihasinireddy.github.io/interactive-sales-dashboard/`

*(You can also double-click `index.html` offline and click **Upload CSV** → select `powerbi/data/sales_cleaned.csv`.)*

## Power BI Project Version (`powerbi/`)

Prefer **Microsoft Power BI Desktop**? A schema-validated Power BI Project is included in `powerbi/`:

- `powerbi/SalesPerformanceDashboard.pbip` — Open directly in free **Power BI Desktop** (Windows).
- `powerbi/data/sales_cleaned.csv` — Cleaned dataset (`10,192` rows, deduplicated, ISO dates, helper columns).
- `powerbi/theme/BluePurpleDashboardTheme.json` — Custom light blue/purple report theme (validated against Microsoft's Report Theme Schema `2.149`).
- `powerbi/SalesPerformanceDashboard.SemanticModel/` — Pre-built TMDL semantic model (`Orders`, `DateTable`, active date relationship, and `_Measures` with 15 KPI & dynamic insight DAX measures).
- `powerbi/DAX_Measures.dax` — Standalone DAX reference file.
- `powerbi/POWER_BI_GUIDE.md` — Step-by-step instructions to open, refresh, and lay out all visuals.

## Verification

Run the automated test suite anytime with:
```powershell
python test_dashboard.py
```

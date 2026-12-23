# Power BI Desktop Build & Opening Guide

This folder contains a **schema-validated Power BI Project (`.pbip`)** pre-configured with:

- **Cleaned Dataset:** `data/sales_cleaned.csv` (`10,192` clean rows — 2 duplicate order lines removed, normalized `Postal Code`, ISO dates, plus `Year`, `Month Number`, `Month Name`, `Year-Month` helper columns)
- **Custom Blue & Purple Light Theme:** `theme/BluePurpleDashboardTheme.json` (already embedded and validated against Microsoft's Report Theme JSON Schema `2.149`)
- **Semantic Model (`SalesPerformanceDashboard.SemanticModel/`):**
  - `Orders` table (typed Power Query import pointing to `DataFilePath`)
  - `DateTable` (DAX calendar table with proper `Month Number` sort order)
  - Active relationship: `Orders[Order Date]` → `DateTable[Date]`
  - `_Measures` table with **15 pre-built DAX measures** (all KPIs, YoY growth, and dynamic Key Business Insights)
- **Report Canvas (`SalesPerformanceDashboard.Report/`):**
  - `1440 × 980` page named **Sales Performance Overview** with theme applied

---

## Step 1: Install Power BI Desktop (Free)
Install **Power BI Desktop** from the **Microsoft Store** on Windows (free, no paid license needed for local use).

## Step 2: Open the Project
1. Double-click `powerbi/SalesPerformanceDashboard.pbip`.
2. Click **Refresh** on the Home ribbon to load `data/sales_cleaned.csv`.
   - *(If you moved or cloned the repo to a different folder, click **Transform data → Edit parameters**, update `DataFilePath` to the full path of `powerbi/data/sales_cleaned.csv`, and click **Close & Apply**.)*
3. Expected unfiltered numbers after refresh:
   - **Total Sales:** `$2,326,154` (`$2,326,153.86`)
   - **Total Profit:** `$292,273` (`$292,273.46`)
   - **Total Orders:** `5,111`
   - **Total Quantity Sold:** `38,644`
   - **Average Order Value:** `$455.13`
   - **Profit Margin %:** `12.56%`

> **Tip:** If your version of Power BI Desktop prompts to enable preview features for **Power BI Project (.pbip)** or **Store semantic model using TMDL format**, enable them under **File → Options and settings → Options → Preview features**, restart Power BI Desktop, and reopen the `.pbip` file.

---

## Step 3: Place Visuals on the Canvas (5–10 Minutes)

Because Power BI visual layout blobs vary across Desktop builds, the semantic model, DAX measures, relationships, and theme are pre-wired so you can drag-and-drop every visual cleanly onto the themed **Sales Performance Overview** page.

### Top Bar — Title & Interactive Filters (Slicers)
Add a **Text box** titled `Interactive Sales Performance Dashboard`, then place 5 **Dropdown Slicers**:
- `DateTable[Year]`
- `DateTable[Month]` *(already sorted Jan–Dec via `Month Number`)*
- `Orders[Region]`
- `Orders[Category]`
- `Orders[Sub-Category]`

**Reset Filters button:**
1. Make sure no slicers have selections.
2. Open **View → Bookmarks → Add**, rename it `Reset Filters`.
3. Click **Insert → Buttons → Blank** (label it `Reset Filters`), enable **Action → Type: Bookmark → Bookmark: Reset Filters**.

### Row 1 — 6 KPI Cards
Insert 6 **Card** (or **New Card**) visuals using measures from `_Measures → KPIs`:
1. `Total Sales`
2. `Total Profit`
3. `Total Orders`
4. `Total Quantity Sold`
5. `Average Order Value`
6. `Profit Margin %`

### Row 2 — Trend & Category Performance
- **Sales Trend (Line chart):** X-axis = `DateTable[Year-Month]`, Y-axis = `Total Sales`, Tooltips = `Total Profit`, `Total Orders`
- **Sales by Product Category (Clustered column chart):** X-axis = `Orders[Category]`, Y-axis = `Total Sales`, Tooltips = `Total Profit`, `Profit Margin %`

### Row 3 — Regional & Category Contribution
- **Regional Sales Performance (Clustered column chart):** X-axis = `Orders[Region]`, Y-axis = `Total Sales`, Tooltips = `Total Profit`, `Profit Margin %`
- **Category Contribution (Donut chart):** Legend = `Orders[Category]`, Values = `Total Sales`

### Row 4 — Top Products & Monthly Seasonality
- **Top 10 Best-Selling Products (Clustered bar chart):** Y-axis = `Orders[Product Name]`, X-axis = `Total Sales`, Tooltips = `Total Quantity Sold`, `Total Profit`
  - In the **Filters** pane on this visual, change `Product Name` filter type to **Top N → Top 10** by `Total Sales`.
- **Monthly Sales Performance (Clustered column chart):** X-axis = `DateTable[Month Short]`, Y-axis = `Total Sales`

### Row 5 — Category-wise Regional Sales
- **Category-wise Regional Sales (Stacked column chart):** X-axis = `Orders[Region]`, Legend = `Orders[Category]`, Y-axis = `Total Sales`

### Bottom — Key Business Insights & Detailed Sales Table
- **Key Business Insights (Cards / Multi-row card):** Drop in the measures from `_Measures → Business Insights`:
  - `Highest-Selling Category`
  - `Lowest-Performing Category`
  - `Best-Performing Region`
  - `Top-Selling Product`
  - `Highest Sales Month`
  - `Sales YoY Growth %`
  - `Executive Insights Summary`
- **Detailed Sales Table (Table visual):**
  - Columns: `Order ID`, `Order Date`, `Region`, `Category`, `Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`
  - Turn on the **Search** box via the visual's `…` menu or add a **Text Filter** slicer if desired; clicking any column header sorts records natively.
  - Users can export filtered rows via the visual's **`…` → Export data** menu (CSV).

*(Power BI automatically enables cross-filtering when you click any bar or donut slice!)*

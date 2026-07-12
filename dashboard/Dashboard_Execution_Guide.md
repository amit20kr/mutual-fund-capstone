# 🚀 Beginner's Guide: Building the Bluestock MF Dashboard

Welcome! Building your first Power BI dashboard can feel overwhelming, but this guide breaks everything down into simple, click-by-click steps. If you follow this exactly, you will have a professional, fully functional dashboard by the end.

---

## ⚠️ IMPORTANT: Re-load Your Data First

We fixed several issues in the underlying CSV files (date column formats and benchmark text strings). Before continuing in Power BI, you must **refresh the data** so Power BI picks up the latest corrected files:

1. In Power BI Desktop, click the **Home** tab.
2. Click the **Refresh** button (circular arrow icon).
3. Wait until all tables finish refreshing.

If you have not loaded the data yet, follow Phase 1 below.

---

## 📋 Table & Column Reference (Read This First!)

Power BI stores your tables with the **exact CSV filename as the table name**. Because our filenames start with numbers, DAX requires you to wrap them in **single quotes**. Here is the complete reference:

| Your Table Name in Power BI | Key Columns |
|---|---|
| `01_fund_master` | `amfi_code`, `scheme_name`, `benchmark`, `category`, `fund_house` |
| `02_nav_history` | `amfi_code`, `date`, `nav`, `daily_return_pct` |
| `03_aum_by_fund_house` | `date`, `fund_house`, `aum_crore`, `aum_lakh_crore` |
| `04_monthly_sip_inflows` | `StandardDate`, `sip_inflow_crore`, `sip_aum_lakh_crore`, `active_sip_accounts_crore` |
| `05_category_inflows` | `StandardDate`, `category`, `net_inflow_crore` |
| `06_industry_folio_count` | `StandardDate`, `equity_folios_crore`, `debt_folios_crore`, `hybrid_folios_crore`, `others_folios_crore`, `total_folios_crore` |
| `07_scheme_performance` | `amfi_code`, `scheme_name`, `return_3yr_pct`, `std_dev_ann_pct`, `sharpe_ratio`, `sortino_ratio`, `alpha`, `beta`, `max_drawdown_pct`, `aum_crore` |
| `08_investor_transactions` | `transaction_date`, `amfi_code`, `transaction_type`, `amount_inr`, `state`, `age_group`, `gender`, `city_tier` |
| `10_benchmark_indices` | `date`, `index_name`, `close_value` |
| `dim_date_new` | `Date`, `day`, `month`, `year`, `quarter`, `day_name`, `month_name`, `is_weekend` |

---

## Phase 1: Getting the Data In

1. Open Power BI Desktop.
2. On the top ribbon (Home tab), click **Get Data** → **Text/CSV**.
3. Navigate to: `C:\Users\amit0\OneDrive\Desktop\bluestock_mf_capstone\data\processed\`
4. Select `01_fund_master.csv` and click **Open**.
5. A preview window appears. Click the yellow **Load** button.
6. **Repeat steps 2–5 for ALL of these files** (in this order):
   - `02_nav_history.csv`
   - `03_aum_by_fund_house.csv`
   - `04_monthly_sip_inflows.csv`
   - `05_category_inflows.csv`
   - `06_industry_folio_count.csv`
   - `07_scheme_performance.csv`
   - `08_investor_transactions.csv`
   - `10_benchmark_indices.csv`
   - `dim_date_new.csv`
   
   *(Skip `09_portfolio_holdings.csv` — it is not used in this dashboard.)*

7. You should now have **10 tables** visible in the Data pane on the right.

---

## Phase 2: Connecting the Tables (Data Modeling)

Power BI needs to know how these tables talk to each other. We do this in the Model View.

### Step 1: Open Model View
Click the **Model View** icon on the far left panel (it looks like three little squares connected by lines).

### Step 2: Understand the Relationship Types

Before dragging any lines, understand this concept:

| Table | Side | Why |
|---|---|---|
| `01_fund_master` | **One (1)** | Has exactly 1 row per fund. `amfi_code` is unique here. |
| `02_nav_history` | **Many (*)** | Has thousands of rows — one per fund per day. |
| `08_investor_transactions` | **Many (*)** | Has thousands of rows — one per transaction. |
| `07_scheme_performance` | **One (1)** | Has exactly 1 row per fund (snapshot). |
| `dim_date_new` | **One (1)** | Has exactly 1 row per date. |
| `03_aum_by_fund_house` | **Many (*)** | Has one row per fund house per date. |
| `04_monthly_sip_inflows` | **Many (*)** | Has one row per month. |
| `05_category_inflows` | **Many (*)** | Has one row per category per month. |
| `06_industry_folio_count` | **Many (*)** | Has one row per month. |
| `10_benchmark_indices` | **Many (*)** | Has one row per index per date. |

### Step 3: Create All Relationships

Use the **Manage Relationships** button at the top for all connections (this is safer than drag-and-drop for beginners):

1. Click **Manage Relationships** → **New...**
2. Follow this table for **every relationship**:

| From Table (Many side *) | From Column | To Table (One side 1) | To Column | Cardinality | Filter Direction |
|---|---|---|---|---|---|
| `02_nav_history` | `amfi_code` | `01_fund_master` | `amfi_code` | Many to one (*:1) | Single |
| `08_investor_transactions` | `amfi_code` | `01_fund_master` | `amfi_code` | Many to one (*:1) | Single |
| `07_scheme_performance` | `amfi_code` | `01_fund_master` | `amfi_code` | Many to one (*:1) | Single |
| `02_nav_history` | `date` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `03_aum_by_fund_house` | `date` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `10_benchmark_indices` | `date` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `04_monthly_sip_inflows` | `StandardDate` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `05_category_inflows` | `StandardDate` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `06_industry_folio_count` | `StandardDate` | `dim_date_new` | `Date` | Many to one (*:1) | Single |
| `08_investor_transactions` | `transaction_date` | `dim_date_new` | `Date` | Many to one (*:1) | Single |

> **If you see the duplicate value error:** Delete the broken relationship, click New, set the **top dropdown** to the "Many" table and the **bottom dropdown** to `01_fund_master`, then confirm **Cardinality = Many to one (*:1)**.

### Step 4: Mark dim_date_new as Date Table
1. In the Data pane on the right, right-click `dim_date_new`.
2. Select **Mark as date table** → **Mark as date table**.
3. In the popup, select the **Date** column from the dropdown.
4. Click **OK**.

---

## Phase 3: Creating DAX Measures (The Brains)

### Step 1: Create the Measures Table
1. Click **Enter Data** on the Home ribbon.
2. Do not type anything in the grid. At the bottom, rename it to `_Measures`.
3. Click **Load**.

### Step 2: Add All Measures

Right-click your `_Measures` table in the Data pane → **New Measure**. Copy and paste each block below one at a time.

> ⚠️ **Why the single quotes?** Table names starting with numbers (like `01_fund_master`) MUST be wrapped in single quotes in DAX. This is why the previous guide caused the syntax error — the quotes were missing.

---

**📊 Page 1 Measures — Industry Overview:**

```dax
Funds Analyzed = DISTINCTCOUNT('01_fund_master'[amfi_code])
```

```dax
Total AUM (Cr) = 
VAR LatestDate = MAX('03_aum_by_fund_house'[date])
RETURN
CALCULATE(
    SUM('03_aum_by_fund_house'[aum_crore]),
    '03_aum_by_fund_house'[date] = LatestDate
)
```

```dax
Total Folios (Cr) = 
VAR LatestMonth = MAX('06_industry_folio_count'[StandardDate])
RETURN
CALCULATE(
    SUM('06_industry_folio_count'[equity_folios_crore]) +
    SUM('06_industry_folio_count'[debt_folios_crore]) +
    SUM('06_industry_folio_count'[hybrid_folios_crore]) +
    SUM('06_industry_folio_count'[others_folios_crore]),
    '06_industry_folio_count'[StandardDate] = LatestMonth
)
```

```dax
SIP Inflows (Cr) = 
VAR LatestMonth = MAX('04_monthly_sip_inflows'[StandardDate])
RETURN
CALCULATE(
    SUM('04_monthly_sip_inflows'[sip_inflow_crore]),
    '04_monthly_sip_inflows'[StandardDate] = LatestMonth
)
```

---

**📊 Page 2 Measures — Fund Performance:**

```dax
Fund NAV (Indexed) = 
IF(
    HASONEVALUE('01_fund_master'[scheme_name]),
    VAR FirstNAV =
        CALCULATE(MIN('02_nav_history'[nav]), FIRSTDATE('02_nav_history'[date]))
    RETURN
    DIVIDE(SUM('02_nav_history'[nav]), FirstNAV) * 100,
    BLANK()
)
```

```dax
Benchmark NAV (Indexed) = 
VAR SelectedBenchmark = SELECTEDVALUE('01_fund_master'[benchmark])
VAR FirstVal =
    CALCULATE(
        MIN('10_benchmark_indices'[close_value]),
        TREATAS({SelectedBenchmark}, '10_benchmark_indices'[index_name]),
        FIRSTDATE('10_benchmark_indices'[date])
    )
RETURN
DIVIDE(
    CALCULATE(
        SUM('10_benchmark_indices'[close_value]),
        TREATAS({SelectedBenchmark}, '10_benchmark_indices'[index_name])
    ),
    FirstVal
) * 100
```

---

**📊 Page 4 Measures — SIP & Market Trends:**

```dax
Net Inflow FY25 (Cr) = 
CALCULATE(
    SUM('05_category_inflows'[net_inflow_crore]),
    DATESBETWEEN(dim_date_new[Date], DATE(2024, 4, 1), DATE(2025, 3, 31))
)
```

---

*(Optional: Right-click `Column1` inside `_Measures` and select "Delete from model" to clean it up.)*

---

## Phase 4: Building the Visuals (Click-by-Click)

Click the **Report View** icon (bar chart icon, far left). Now build each page:

---

### 📄 Page 1: Industry Overview

1. **Title:** Click **Insert → Text box**. Type `Industry Overview`, font 24pt bold.
2. **4 KPI Cards** (place in a row across the top):
   - Click **Card** visual → drag `Funds Analyzed` from `_Measures`
   - Click **Card** visual → drag `Total AUM (Cr)` from `_Measures`
   - Click **Card** visual → drag `Total Folios (Cr)` from `_Measures`
   - Click **Card** visual → drag `SIP Inflows (Cr)` from `_Measures`
3. **AUM Trend (Line Chart):**
   - Click **Line chart** icon
   - X-axis: `date` from `03_aum_by_fund_house`
   - Y-axis: `Total AUM (Cr)` from `_Measures`
4. **Fund House Rankings (Clustered Bar Chart):**
   - Click **Clustered bar chart** icon
   - Y-axis: `fund_house` from `03_aum_by_fund_house`
   - X-axis: **MUST USE `Total AUM (Cr)` from `_Measures`** (Do *not* drag the raw `aum_crore` column here, or it will falsely sum every date together!)
   - Sort descending by `Total AUM (Cr)`

---

### 📄 Page 2: Fund Performance

*Click `+` at the bottom to add a new page.*

1. **Title:** Click **Insert → Text box**. Type `Fund Performance`, font 24pt bold.
2. **Slicer (Fund selector):**
   - Click **Slicer** icon
   - Field: `scheme_name` from `01_fund_master`
3. **Risk vs Return Scatter Plot:**
   - Click **Scatter chart** icon
   - Values (Details): `scheme_name` from `07_scheme_performance`
   - X-axis: `return_3yr_pct` from `07_scheme_performance`
   - Y-axis: `std_dev_ann_pct` from `07_scheme_performance`
   - Size: `aum_crore` from `07_scheme_performance`
4. **Fund Scorecard (Table):**
   - Click **Table** visual icon
   - Drag these columns from `07_scheme_performance` in this order:
     `scheme_name`, `return_3yr_pct`, `sharpe_ratio`, `sortino_ratio`, `alpha`, `beta`, `max_drawdown_pct`
   - **Fix the headers:** In the Visualizations pane, double-click the fields in the "Columns" bucket to remove "Sum of..." from the names.
   - **Turn off Totals:** In the Format pane (paintbrush) → **Totals** → Turn OFF (summing ratios across funds is mathematically meaningless).
5. **NAV vs Benchmark (Line Chart):**
   - Click **Line chart** icon
   - X-axis: `date` from `02_nav_history`
   - Y-axis: Drag both `Fund NAV (Indexed)` AND `Benchmark NAV (Indexed)` from `_Measures`
6. **⚠️ Disclaimer Text Box** (Insert → Text box, use red/italic):
   > *Sharpe, Sortino, CAGR, and Max Drawdown are computed from simulated NAV data — internally consistent but not real-world numbers.*
   > *Alpha and Beta compare simulated NAV to real Nifty data — these two figures are statistically invalid. Treat as placeholders only.*

---

### 📄 Page 3: Investor Analytics

*Click `+` to add a new page.*

1. **Title:** Click **Insert → Text box**. Type `Investor Analytics`, font 24pt bold.
2. **Transactions by State (Clustered Bar Chart):**
   - Y-axis: `state` from `08_investor_transactions`
   - X-axis: `amount_inr` from `08_investor_transactions` (Power BI auto-sums it)
3. **Transaction Type Split (Donut Chart):**
   - Legend: `transaction_type` from `08_investor_transactions`
   - Values: `amount_inr` from `08_investor_transactions`
4. **Investment by Age Group (Clustered Column Chart):**
   - X-axis: `age_group` from `08_investor_transactions`
   - Y-axis: `amount_inr` → right-click it in the bucket → change from **Sum** to **Average**
5. **Monthly Volume Trend (Line Chart):**
   - X-axis: `transaction_date` from `08_investor_transactions`
   - Y-axis: `amount_inr` from `08_investor_transactions` (leave as Sum)

---

### 📄 Page 4: SIP & Market Trends

*Click `+` to add a new page.*

1. **Title:** Click **Insert → Text box**. Type `SIP & Market Trends`, font 24pt bold.
2. **KPI Card:** Click **Card** visual → drag `Net Inflow FY25 (Cr)` from `_Measures`.
3. **SIP vs Nifty Dual-Axis Chart (Line and Clustered Column Chart):**
   - X-axis: `StandardDate` from `04_monthly_sip_inflows`
   - Column Y-axis: `sip_inflow_crore` from `04_monthly_sip_inflows`
   - Line Y-axis: `close_value` from `10_benchmark_indices`
   - In the **Filters** pane (right side), add `index_name` and filter to check only **NIFTY50**
4. **Category Inflow Heatmap (Matrix Visual):**
   - Click **Matrix** visual icon
   - Rows: `category` from `05_category_inflows`
   - Columns: `StandardDate` from `05_category_inflows`. **CRITICAL:** Right-click `StandardDate` in the bucket and select "StandardDate" (the actual date) instead of "Date Hierarchy", so you can see month-by-month seasonality instead of just "2024" and "2025".
   - Values: `net_inflow_crore` from `05_category_inflows`
   - **Add color:** In Format pane → **Cell elements** → Turn on **Background color** → Click `fx` → choose **Diverging** (Red = low, White = middle, Green = high)

---

## Phase 5: Polish & Save

1. **Apply a Theme:** Go to the **View** tab → under "Themes" click the dropdown → pick a professional palette.
2. **Save:** Click **File → Save As** (pause OneDrive sync first to avoid file lock errors).
3. **Export to PDF:** Click **File → Export → Export to PDF** — this is your final submission file.

Take it one page at a time. You've got this! 🚀

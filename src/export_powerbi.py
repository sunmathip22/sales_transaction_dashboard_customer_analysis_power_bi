"""Step 6: Export Power BI-ready dataset, DAX measures, page blueprint, and theme JSON."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

import pandas as pd

from src.config import CLEANED_DATA_PATH, POWERBI_DIR

logger = logging.getLogger(__name__)


def export_powerbi_assets(
    cleaned_csv_path: Path = CLEANED_DATA_PATH,
    powerbi_dir: Path = POWERBI_DIR,
) -> list[Path]:
    """Generate all Power BI helper artifacts inside powerbi/."""
    powerbi_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    # 1. Copy cleaned CSV into powerbi/
    dest_csv = powerbi_dir / cleaned_csv_path.name
    shutil.copy2(cleaned_csv_path, dest_csv)
    created.append(dest_csv)
    logger.info("Copied cleaned CSV to %s", dest_csv)

    # Compute exact benchmarks dynamically from cleaned CSV
    df = pd.read_csv(cleaned_csv_path)
    total_sales = float(df["Sales_Amount"].sum())
    total_orders = int(df["Order_ID"].nunique())
    total_customers = int(df["Customer_ID"].nunique())
    aov = total_sales / total_orders
    total_profit = float(df["Profit"].sum())
    margin_pct = (total_profit / total_sales) * 100.0
    net_sales = float(df.loc[~df["Order_Status"].isin(["Cancelled", "Returned"]), "Sales_Amount"].sum())
    lost_sales = total_sales - net_sales
    return_rate_pct = float(df["Is_Returned"].mean() * 100.0)
    ch_s = df.groupby("Sales_Channel")["Sales_Amount"].sum().sort_values(ascending=False)
    top_ch_name, top_ch_val = str(ch_s.index[0]), float(ch_s.iloc[0])
    top_ch_share = (top_ch_val / total_sales) * 100.0
    seg_s = df.groupby("Customer_Segment")["Sales_Amount"].sum().sort_values(ascending=False)
    top_seg_name, top_seg_val = str(seg_s.index[0]), float(seg_s.iloc[0])
    top_seg_share = (top_seg_val / total_sales) * 100.0
    top_seg_profit = float(df.loc[df["Customer_Segment"] == top_seg_name, "Profit"].sum())

    metrics = {
        "total_sales": total_sales,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "aov": aov,
        "total_profit": total_profit,
        "margin_pct": margin_pct,
        "net_sales": net_sales,
        "lost_sales": lost_sales,
        "return_rate_pct": return_rate_pct,
        "top_ch_name": top_ch_name,
        "top_ch_val": top_ch_val,
        "top_ch_share": top_ch_share,
        "top_seg_name": top_seg_name,
        "top_seg_val": top_seg_val,
        "top_seg_share": top_seg_share,
        "top_seg_profit": top_seg_profit,
    }

    # 2. Write powerbi/dax_measures.md
    dax_md = powerbi_dir / "dax_measures.md"
    dax_md.write_text(_build_dax_measures_md(metrics), encoding="utf-8")
    created.append(dax_md)

    # 3. Write powerbi/page_plan.md
    page_plan_md = powerbi_dir / "page_plan.md"
    page_plan_md.write_text(_build_page_plan_md(metrics), encoding="utf-8")
    created.append(page_plan_md)

    # 4. Write powerbi/theme.json
    theme_json = powerbi_dir / "theme.json"
    theme_json.write_text(json.dumps(_build_powerbi_theme(), indent=2), encoding="utf-8")
    created.append(theme_json)

    logger.info("Generated Power BI assets in %s", powerbi_dir)
    return created


def _build_dax_measures_md(metrics: dict) -> str:
    return f"""# Power BI Data Model & DAX Measures

Load `powerbi/cleaned_sales_transactions.csv` as table `Sales_Transactions` (verify `Order_Date` is Date type, `Sales_Amount`/`Cost_Amount`/`Profit` are Fixed Decimal / Decimal Number, and `Is_Returned`/`dq_flag` are True/False).

---

## 1. Dedicated Date Table (`Dim_Date`)

Create a calculated table via **Modeling > New table**:

```dax
Dim_Date =
ADDCOLUMNS (
    CALENDAR (
        MIN ( Sales_Transactions[Order_Date] ),
        MAX ( Sales_Transactions[Order_Date] )
    ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Month_Number", MONTH ( [Date] ),
    "Month_Name", FORMAT ( [Date], "mmm" ),
    "Year_Month", FORMAT ( [Date], "yyyy-mm" )
)
```

### Required Data Model Steps
1. **Mark as Date Table:** Select `Dim_Date` > **Table tools > Mark as date table** > select `Dim_Date[Date]`.
2. **Relationship:** Create a **One-to-Many (`1:*`)**, single-direction relationship from `Dim_Date[Date]` -> `Sales_Transactions[Order_Date]`.
3. **Sort By Column:** In `Dim_Date`, select `Month_Name` > **Column tools > Sort by column** > `Month_Number` (so Jan–Dec sorts chronologically, not alphabetically). Repeat for `Sales_Transactions[Month_Name]` by `Sales_Transactions[Month_Number]` if referenced directly.

---

## 2. Core DAX Measures (Create in a `_Measures` table or inside `Sales_Transactions`)

```dax
-- 1. Total Sales (Q1 & KPI Card 1)
Total Sales =
SUM ( Sales_Transactions[Sales_Amount] )

-- 2. Total Orders (Q2 & KPI Card 2)
Total Orders =
DISTINCTCOUNT ( Sales_Transactions[Order_ID] )

-- 3. Total Customers (KPI Card 3)
Total Customers =
DISTINCTCOUNT ( Sales_Transactions[Customer_ID] )

-- 4. Average Order Value (KPI Card 4)
Average Order Value =
DIVIDE ( [Total Sales], [Total Orders], 0 )

-- 5. Total Profit
Total Profit =
SUM ( Sales_Transactions[Profit] )

-- 6. Profit Margin %
Profit Margin % =
DIVIDE ( [Total Profit], [Total Sales], 0 )

-- 7. Sales YoY %
Sales YoY % =
VAR CurrentYearSales = [Total Sales]
VAR PriorYearSales =
    CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( Dim_Date[Date] ) )
RETURN
    DIVIDE ( CurrentYearSales - PriorYearSales, PriorYearSales )

-- 8a. Sales Share % (by Sales Channel)
Channel Sales Share % =
DIVIDE (
    [Total Sales],
    CALCULATE ( [Total Sales], ALLSELECTED ( Sales_Transactions[Sales_Channel] ) ),
    0
)

-- 8b. Sales Share % (by Customer Segment)
Segment Sales Share % =
DIVIDE (
    [Total Sales],
    CALCULATE ( [Total Sales], ALLSELECTED ( Sales_Transactions[Customer_Segment] ) ),
    0
)

-- 8c. Universal Sales Share % (adapts across Channel, Segment, Category, or Country)
Sales Share % =
VAR AllChannels = CALCULATE ( [Total Sales], ALLSELECTED ( Sales_Transactions[Sales_Channel] ) )
VAR AllSegments = CALCULATE ( [Total Sales], ALLSELECTED ( Sales_Transactions[Customer_Segment] ) )
RETURN
    IF (
        ISINSCOPE ( Sales_Transactions[Sales_Channel] ),
        DIVIDE ( [Total Sales], AllChannels, 0 ),
        IF (
            ISINSCOPE ( Sales_Transactions[Customer_Segment] ),
            DIVIDE ( [Total Sales], AllSegments, 0 ),
            DIVIDE ( [Total Sales], CALCULATE ( [Total Sales], ALLSELECTED ( Sales_Transactions ) ), 0 )
        )
    )

-- 9. Return Rate % (based on Return_Flag = "Yes" / Is_Returned = TRUE)
Return Rate % =
DIVIDE (
    CALCULATE (
        COUNTROWS ( Sales_Transactions ),
        Sales_Transactions[Is_Returned] = TRUE ()
    ),
    COUNTROWS ( Sales_Transactions ),
    0
)

-- 10. Net Sales (excluding Cancelled and Returned Order_Status)
Net Sales =
CALCULATE (
    [Total Sales],
    NOT ( Sales_Transactions[Order_Status] IN {{ "Cancelled", "Returned" }} )
)

-- 11. Top Channel (Text Card for Q3)
Top Channel =
VAR TopTable =
    TOPN (
        1,
        VALUES ( Sales_Transactions[Sales_Channel] ),
        [Total Sales], DESC
    )
RETURN
    IF (
        COUNTROWS ( TopTable ) > 0,
        CONCATENATEX ( TopTable, Sales_Transactions[Sales_Channel], ", " ),
        "No Data"
    )

-- 12. Top Segment (Text Card for Q4)
Top Segment =
VAR TopTable =
    TOPN (
        1,
        VALUES ( Sales_Transactions[Customer_Segment] ),
        [Total Sales], DESC
    )
RETURN
    IF (
        COUNTROWS ( TopTable ) > 0,
        CONCATENATEX ( TopTable, Sales_Transactions[Customer_Segment], ", " ),
        "No Data"
    )
```

---

## 3. Expected Unfiltered Benchmarks (For Verification in Power BI)

| Measure | Expected Value (Unfiltered) |
|---|---|
| `Total Sales` | `${metrics['total_sales']:,.2f}` |
| `Total Orders` | `{metrics['total_orders']:,}` |
| `Total Customers` | `{metrics['total_customers']:,}` |
| `Average Order Value` | `${metrics['aov']:,.2f}` |
| `Total Profit` | `${metrics['total_profit']:,.2f}` |
| `Profit Margin %` | `{metrics['margin_pct']:.2f}%` |
| `Net Sales` | `${metrics['net_sales']:,.2f}` |
| `Return Rate %` | `{metrics['return_rate_pct']:.2f}%` |
| `Top Channel` | `{metrics['top_ch_name']}` (`${metrics['top_ch_val']:,.2f}`) |
| `Top Segment` | `{metrics['top_seg_name']}` (`${metrics['top_seg_val']:,.2f}`) |
"""


def _build_page_plan_md(metrics: dict) -> str:
    return f"""# Power BI Desktop 5-Page Dashboard Build Plan

## Global Design Standards & Interactivity
- **Canvas Size:** 16:9 (`1280 x 720`).
- **Theme:** Import `powerbi/theme.json` via **View > Themes > Browse for themes**.
- **Top Header Band (Every Page):** Report Title + Page Subtitle on the left; **Reset Filters** button on the top-right (linked to a Bookmark with Data checked and all slicers cleared).
- **Global Slicers (All 5 Pages — Synced via View > Sync Slicers):**
  1. `Dim_Date[Year]` (Dropdown / Tile)
  2. `Dim_Date[Month_Name]` (Dropdown, sorted by `Month_Number`)
  3. `Sales_Transactions[Customer_Gender]` (Dropdown)
  4. `Sales_Transactions[Customer_Segment]` (Dropdown)
  5. `Sales_Transactions[Sales_Channel]` (Dropdown)
- **Layout Rules:** Max 6 data visuals per page (excluding header/slicers); KPI cards across top row; consistent 12px–16px padding; data labels enabled; cross-filtering enabled; custom report tooltip page on hover; one Drill-Through page (`Store & Product Detail`) triggered by `Store_Name` or `Product_Category`.

---

## Page 1: Executive Overview (Answers Q1 & Q2)
- **Page Title:** Executive Sales Overview (2022–2025)
- **Client Questions Answered:** Q1 (Total Sales generated = `${metrics['total_sales']:,.2f}`), Q2 (Total Orders placed = `{metrics['total_orders']:,}`)
- **Visuals (6):**
  1. **KPI Card 1:** `Total Sales`
  2. **KPI Card 2:** `Total Orders`
  3. **KPI Card 3:** `Total Customers`
  4. **KPI Card 4:** `Average Order Value`
  5. **Line & Clustered Column Chart:** Axis = `Dim_Date[Year_Month]` (or drillable `Year` -> `Month_Name`), Values = `Total Sales` & `Sales YoY %`
  6. **Clustered Bar Charts (2 side-by-side or combo):**
     - *Visual 6a:* **Clustered Bar Chart** — Y-Axis = `Sales_Channel`, X-Axis = `Total Sales`, Tooltips = `Channel Sales Share %`, `Total Orders`
     - *Visual 6b:* **Clustered Bar Chart** — Y-Axis = `Customer_Segment`, X-Axis = `Total Sales`, Tooltips = `Segment Sales Share %`, `Profit Margin %`
  *(Tip: Place KPI cards in a multi-row card or 4 compact cards in the top band so total visual density stays clean and under 6 main chart zones.)*

---

## Page 2: Sales Channel Analysis (Answers Q3)
- **Page Title:** Sales Channel Performance & Mix
- **Client Question Answered:** Q3 (Which sales channel generates the most sales? -> **{metrics['top_ch_name']}**, `${metrics['top_ch_val']:,.2f}` / `{metrics['top_ch_share']:.2f}%`)
- **Visuals (4):**
  1. **Card Visual:** `Top Channel` (with subtitle showing `Total Sales` & `Channel Sales Share %`)
  2. **Clustered Bar Chart:** Y-Axis = `Sales_Channel`, X-Axis = `Total Sales`, Tooltips = `Channel Sales Share %`, `Total Orders`, `Average Order Value`, `Profit Margin %`
  3. **Line Chart:** X-Axis = `Dim_Date[Year]`, Legend = `Sales_Channel`, Y-Axis = `Total Sales` (Channel trend by year)
  4. **100% Stacked Bar / Matrix / Clustered Column Chart:** Axis = `Sales_Channel`, Legend = `Customer_Segment`, Values = `Total Sales`

---

## Page 3: Customer Segment Analysis (Answers Q4)
- **Page Title:** Customer Segment & Demographic Insights
- **Client Question Answered:** Q4 (Which customer segment performed best? -> **{metrics['top_seg_name']}**, `${metrics['top_seg_val']:,.2f}` / `{metrics['top_seg_share']:.2f}%` share, `${metrics['top_seg_profit']:,.2f}` profit)
- **Visuals (6):**
  1. **Card Visual:** `Top Segment`
  2. **Clustered Bar Chart:** Y-Axis = `Customer_Segment`, X-Axis = `Total Sales`, Tooltips = `Segment Sales Share %`, `Total Profit`, `Profit Margin %`
  3. **Clustered Column Chart:** X-Axis = `Customer_Segment`, Y-Axis = `Total Customers`
  4. **Donut Chart:** Legend = `Customer_Gender`, Values = `Total Sales`, Detail = `Total Customers`
  5. **Clustered Column Chart (Age Groups):** Create an Age Group calculated column or group bins (`16-24`, `25-34`, `35-44`, `45-54`, `55-64`, `65-90`, `Unknown`), X-Axis = `Age Group`, Y-Axis = `Total Sales`
  6. **Clustered Bar Chart:** Y-Axis = `Customer_Segment`, X-Axis = `Average Order Value`

---

## Page 4: Product & Region Analysis
- **Page Title:** Product Portfolio & Geographic Performance
- **Client Question / Focus:** Category profitability, Top 10 SKUs, Country/Region/Store breakdown
- **Visuals (4):**
  1. **Clustered Bar Chart:** Y-Axis = `Product_Category`, X-Axis = `Total Sales`, Tooltips = `Total Profit`, `Profit Margin %`
  2. **Clustered Bar Chart (Top N Filter = Top 10 by Total Sales):** Y-Axis = `Product_Name`, X-Axis = `Total Sales`, Tooltips = `Product_Category`, `Total Profit`
  3. **Filled Map / Bubble Map:** Location = `Country` (with drill-down to `City`), Bubble Size = `Total Sales`, Tooltips = `Total Orders`, `Total Profit`
  4. **Matrix / Table Visual:** Rows = `Country` -> `Region` -> `Store_Name`, Values = `Total Sales`, `Total Orders`, `Total Profit`, `Profit Margin %`

---

## Page 5: Operations & Returns
- **Page Title:** Fulfillment, Payment & Returns Diagnostics
- **Client Question / Focus:** Order status revenue leakage (`${metrics['lost_sales']:,.2f}` across Cancelled & Returned), return reasons, delivery speed, payments
- **Visuals (5):**
  1. **KPI Strip / Multi-Row Card:** `Net Sales`, `Return Rate %`, `Average Delivery Days = AVERAGE(Sales_Transactions[Delivery_Days])`
  2. **Clustered Bar Chart:** Y-Axis = `Order_Status`, X-Axis = `Total Sales`, Tooltips = `Total Orders`, `Total Profit`
  3. **Clustered Bar Chart (Filter `Is_Returned = TRUE`):** Y-Axis = `Return_Reason`, X-Axis = `COUNT(Transaction_ID)`, Tooltips = `Total Sales`
  4. **Clustered Column Chart:** X-Axis = `Shipping_Method`, Y-Axis = `AVERAGE(Delivery_Days)` & `Return Rate %`
  5. **Donut / Bar Chart:** Axis/Legend = `Payment_Method`, Values = `Total Sales`

---

## Drill-Through Page (Bonus Interactive Page): Store & Product Deep Dive
- **Drill-Through Field:** `Store_Name` and `Product_Category`
- **Visuals:** Detailed transaction table (`Order_ID`, `Order_Date`, `Product_Name`, `Quantity`, `Discount_Percentage`, `Sales_Amount`, `Profit`, `Order_Status`, `dq_flag`) + KPI cards for the selected context.

---

## Under-2-Hour Step-by-Step Build Checklist
1. **[0:00–0:15]** Open Power BI Desktop -> **Get Data > Text/CSV** -> load `powerbi/cleaned_sales_transactions.csv` -> verify types -> **Close & Apply**.
2. **[0:15–0:25]** Import `powerbi/theme.json` (**View > Themes > Browse for themes**).
3. **[0:25–0:40]** Create `Dim_Date` table, mark as Date table, link `Dim_Date[Date]` -> `Sales_Transactions[Order_Date]`, sort `Month_Name` by `Month_Number`.
4. **[0:40–1:00]** Paste all measures from `powerbi/dax_measures.md` and format currencies (`$#,##0.00`) and percentages (`0.00%`). Verify KPI card totals against the expected benchmark table.
5. **[1:00–1:40]** Build Pages 1–5 using the visual specs above; place the 5 slicers on Page 1 first, copy-paste across Pages 2–5, and enable **Sync Slicers** for all pages.
6. **[1:40–1:55]** Add the **Reset Filters** bookmark + button, configure Drill-Through page and hover tooltips, and verify alignment/labels.
7. **[1:55–2:00]** Save `.pbix` into `dashboard/`.
"""


def _build_powerbi_theme() -> dict:
    return {
        "name": "Sales Analytics Navy Teal",
        "dataColors": [
            "#0A2540",
            "#0F4C81",
            "#0D9488",
            "#2563EB",
            "#06B6D4",
            "#64748B",
            "#D97706",
            "#DC2626",
        ],
        "background": "#F8FAFC",
        "foreground": "#0F172A",
        "tableAccent": "#0F4C81",
        "good": "#0D9488",
        "neutral": "#D97706",
        "bad": "#DC2626",
        "textClasses": {
            "callout": {
                "fontSize": 26,
                "fontFace": "Segoe UI Semibold",
                "color": "#0A2540",
            },
            "title": {
                "fontSize": 13,
                "fontFace": "Segoe UI Bold",
                "color": "#0A2540",
            },
            "header": {
                "fontSize": 11,
                "fontFace": "Segoe UI Semibold",
                "color": "#334155",
            },
            "label": {
                "fontSize": 10,
                "fontFace": "Segoe UI",
                "color": "#475569",
            },
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [
                        {
                            "color": {"solid": {"color": "#FFFFFF"}},
                            "transparency": 0,
                        }
                    ],
                    "border": [
                        {
                            "show": True,
                            "color": {"solid": {"color": "#E2E8F0"}},
                            "radius": 8,
                        }
                    ],
                    "dropShadow": [
                        {
                            "show": False,
                        }
                    ],
                }
            },
            "page": {
                "*": {
                    "background": [
                        {
                            "color": {"solid": {"color": "#F8FAFC"}},
                            "transparency": 0,
                        }
                    ]
                }
            },
        },
    }

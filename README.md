# Sales Transaction Data Analytics Dashboard (2022–2025)

A reproducible, end-to-end Python Business Intelligence project that profiles, cleans, analyzes, visualizes, and validates 2022–2025 retail/B2B sales transaction data. The interactive **Flask + Chart.js web dashboard** is **complete** (with an optional Streamlit preview), and **Power BI Desktop** preparation assets (`powerbi/`) are included; the final **Power BI (`.pbix`)** file is **still pending**.

---

## Project Overview & Client Answers

| Client Question / KPI | Verified Value | Formula / Notes |
|---|---|---|
| **Q1: What is the total sales generated?** | **$8,234,090.60** | `SUM(Sales_Amount)` across 18,000 deduplicated rows |
| **Q2: How many orders were placed?** | **14,541** | `DISTINCTCOUNT(Order_ID)` |
| **KPI: Total Customers** | **4,882** | `DISTINCTCOUNT(Customer_ID)` |
| **KPI: Average Order Value (AOV)** | **$566.27** | `Total Sales / Total Orders` |
| **Q3: Which sales channel generates the most sales?** | **Online** | **$3,112,092.21** (**37.80%** share, 7,444 orders) |
| **Q4: Which customer segment performed best?** | **Consumer** | **$3,666,739.39** (**44.53%** share, 7,283 orders, **$737,660.17** profit) |

---

## Dataset & Tools

- **Raw Dataset:** `data/raw/Sales_transactions_2022_2025.csv` (`18,045` raw rows x `36` columns; `2022-01-01` to `2025-12-31`, never modified).
- **Cleaned Dataset:** `data/cleaned/cleaned_sales_transactions.csv` (`18,000` rows x `43` columns after removing `45` exact duplicate rows and adding calendar/DQ flags).
- **Python Stack:** `flask`, `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit` (optional legacy preview).
- **Status:** Web dashboard (`app.py`) — **Complete** | Power BI (`.pbix`) — **Pending** (build assets ready in `powerbi/`).
- **BI Deliverables:** Power BI-ready CSV, DAX measures, `Dim_Date` model instructions, 5-page build plan, and `theme.json` in `powerbi/`.

---

## Folder Structure

```text
sales-transaction-data-analytics-dashboard/
├── .streamlit/
│   └── config.toml                 # Light navy/blue/teal Streamlit theme
├── app.py                          # Main Flask web app (http://127.0.0.1:5000)
├── web/
│   ├── templates/
│   │   └── index.html              # Single-page 5-view HTML dashboard
│   └── static/
│       ├── style.css               # Navy/blue/teal responsive styling
│       └── script.js               # Vanilla JS + Chart.js + API client
├── app/
│   └── streamlit_app.py            # Optional alternative Streamlit dashboard
├── analysis/                       # 21 exported CSV result tables + analysis_summary.md
├── dashboard/                      # Pending Power BI .pbix (placeholder .gitkeep)
├── data/
│   ├── raw/                        # Original immutable CSV
│   ├── cleaned/                    # cleaned_sales_transactions.csv + cleaning_log.md
│   └── data_dictionary.md          # Full column & KPI mapping documentation
├── notebooks/
│   └── major_project_analysis.ipynb
├── powerbi/
│   ├── cleaned_sales_transactions.csv
│   ├── dax_measures.md             # Working DAX measures & Dim_Date setup
│   ├── page_plan.md                # 5-page Power BI visual & slicer blueprint
│   └── theme.json                  # Importable Power BI theme
├── report/                         # Project Word report (.docx)
├── src/
│   ├── config.py                   # Centralized paths, palette, canonical mappings
│   ├── load_data.py                # Step 1: Load, profile, write data_dictionary.md
│   ├── clean_data.py               # Step 2: Clean, enrich, write cleaning_log.md
│   ├── analysis.py                 # Step 3: Filter-aware analytics & summary
│   ├── charts.py                   # Step 4: Publication PNGs in visuals/
│   ├── export_powerbi.py           # Step 6: Power BI assets export
│   └── validate.py                 # Step 7: Independent benchmark verification
├── visuals/                        # 10 PNG analytical charts
├── main.py                         # Runs the full end-to-end pipeline
├── requirements.txt
└── .gitignore
```

---

## "Upload Your Data" Mode (Custom Datasets)

The Flask web app includes a top mode switch: **Client Dataset** (default) | **Upload Your Data**.

- Drag-and-drop or browse any `.csv`, `.xlsx`, or `.xls` file (up to 50 MB). Excel files include a sheet selector.
- Automatic generic cleaning (`src/generic_analyzer.py`): standardizes column names, drops fully empty rows/columns, removes exact duplicates, strips currency/thousands separators on numeric columns, parses dates, unifies text casing, preserves numeric nulls, and fills missing categories with `Unknown`.
- Automatic column role detection with a user-editable mapping panel (**Date**, **Sales/Revenue**, **Quantity**, **Profit**, **Cost**, **Order ID**, **Customer ID**, **Product**, and category columns).
- Isolated per-session storage in memory (never overwrites or modifies the client dataset); includes **Download Cleaned CSV**, **Download Answers (.md)**, and **Clear Dataset** / **Back to Client Dataset**.

---

## How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the complete Python pipeline** (load, profile, clean, analyze, generate charts, export Power BI files, validate):
   ```bash
   python main.py
   ```

3. **Launch the main Flask web dashboard** (opens automatically at `http://127.0.0.1:5000`, or the next free port if 5000 is busy):
   ```bash
   python app.py
   ```

4. *(Optional)* **Launch the alternative Streamlit dashboard:**
   ```bash
   streamlit run app/streamlit_app.py
   ```

---

## Key Analytical Highlights

- **Yearly Sales Trajectory:** `$2.01M` (2022) -> `$2.02M` (2023, `+0.63%`) -> `$1.91M` (2024, `-5.75%`) -> `$2.30M` (2025, `+20.66%`).
- **Profitability:** Total Profit = `$1,645,439.40` (`19.98%` overall profit margin).
- **Revenue Leakage:** `$1,105,319.32` across `Returned` (`$711,969.75`) and `Cancelled` (`$393,349.57`) order statuses (`Net Sales = $7,128,771.28`).
- **Return Rate:** `10.41%` (`1,873` of `18,000` transactions via `Return_Flag == 'Yes'`), led by `Late Delivery` (`17.67%` of returns) and `Wrong Item` (`16.92%`).
- **Key Data Quality Finding:** `3,052` distinct `Order_ID` values repeat across multiple `Customer_ID`s (documented in `data/cleaned/cleaning_log.md`).

---

## Trionix Tech Submission Checklist

1. **Power BI Report (`.pbix`) — Pending:** Build in Power BI Desktop following `powerbi/page_plan.md` & `powerbi/dax_measures.md` and save to `dashboard/Sales_Transaction_Dashboard.pbix`.
2. **Word Report (`.docx`):** Generated at `report/Sales_Transaction_Data_Analytics_Report.docx` via `python -m src.generate_report`. Insert screenshots of your completed Power BI Desktop pages into Section 11 before final submission.
3. **Grant Power BI Access:** Publish to Power BI Service (`app.powerbi.com`), click **Share**, add **`hr@trionix.in`**, and grant **Read / View** access.
4. **Private GitHub Repository & Collaborator:**
   - Keep the repository **Private** (do not publish company data publicly unless authorized).
   - Go to **Settings > Collaborators > Add people** and invite **`Trionix-Tech`** (`https://github.com/Trionix-Tech`).
   - Submit the repository link via the Trionix Tech Community Project Registration Form.

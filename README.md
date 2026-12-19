# Sales Transaction Data Analytics Dashboard (2022–2025)

A reproducible, end-to-end Python Business Intelligence project that profiles, cleans, analyzes, visualizes, and validates 2022–2025 retail/B2B sales transaction data, paired with a 5-page interactive **Streamlit** dashboard and complete **Power BI Desktop** build assets (DAX measures, `Dim_Date` model, 5-page blueprint, and theme JSON).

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
- **Python Stack:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`.
- **BI Deliverables:** Power BI-ready CSV, DAX measures, `Dim_Date` model instructions, 5-page build plan, and `theme.json` in `powerbi/`.

---

## Folder Structure

```text
sales-transaction-data-analytics-dashboard/
├── .streamlit/
│   └── config.toml                 # Light navy/blue/teal Streamlit theme
├── app/
│   └── streamlit_app.py            # 5-page interactive Streamlit dashboard
├── analysis/                       # 21 exported CSV result tables + analysis_summary.md
├── dashboard/                      # Placeholder (.gitkeep) for Power BI .pbix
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
├── report/                         # Placeholder (.gitkeep) for final Word report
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

## How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the complete Python pipeline** (load, profile, clean, analyze, generate charts, export Power BI files, validate):
   ```bash
   python main.py
   ```

3. **Launch the interactive Streamlit dashboard:**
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

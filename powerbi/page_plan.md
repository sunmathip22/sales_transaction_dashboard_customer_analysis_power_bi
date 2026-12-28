# Power BI Desktop 5-Page Dashboard Build Plan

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
- **Client Questions Answered:** Q1 (Total Sales generated = `$8,234,090.60`), Q2 (Total Orders placed = `14,541`)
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
- **Client Question Answered:** Q3 (Which sales channel generates the most sales? -> **Online**, `$3,112,092.21` / `37.80%`)
- **Visuals (4):**
  1. **Card Visual:** `Top Channel` (with subtitle showing `Total Sales` & `Channel Sales Share %`)
  2. **Clustered Bar Chart:** Y-Axis = `Sales_Channel`, X-Axis = `Total Sales`, Tooltips = `Channel Sales Share %`, `Total Orders`, `Average Order Value`, `Profit Margin %`
  3. **Line Chart:** X-Axis = `Dim_Date[Year]`, Legend = `Sales_Channel`, Y-Axis = `Total Sales` (Channel trend by year)
  4. **100% Stacked Bar / Matrix / Clustered Column Chart:** Axis = `Sales_Channel`, Legend = `Customer_Segment`, Values = `Total Sales`

---

## Page 3: Customer Segment Analysis (Answers Q4)
- **Page Title:** Customer Segment & Demographic Insights
- **Client Question Answered:** Q4 (Which customer segment performed best? -> **Consumer**, `$3,666,739.39` / `44.53%` share, `$737,660.17` profit)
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
- **Client Question / Focus:** Order status revenue leakage (`$1,105,319.32` across Cancelled & Returned), return reasons, delivery speed, payments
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

---

## Trionix Tech Submission & Sharing Instructions
- **Share Power BI Dashboard with `hr@trionix.in`:**
  1. In Power BI Desktop, click **Home > Publish** and choose your Power BI Service workspace.
  2. Open [app.powerbi.com](https://app.powerbi.com), open the published report, and click **Share**.
  3. Enter **`hr@trionix.in`**, grant **View / Read** access, and click **Grant access**.
- **GitHub Repository (`Trionix-Tech` Collaborator):**
  1. Create a **Private** repository on GitHub (keep company data private unless public sharing is authorized).
  2. Push this complete project folder (including your `.pbix` in `dashboard/` and the Word report in `report/`).
  3. Go to **Settings > Collaborators > Add people**, enter **`Trionix-Tech`** (`https://github.com/Trionix-Tech`), and send the invite.
  4. Submit your repository URL through the Trionix Tech Community Project Registration Form.

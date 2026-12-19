# Power BI Data Model & DAX Measures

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
    NOT ( Sales_Transactions[Order_Status] IN { "Cancelled", "Returned" } )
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
| `Total Sales` | `$8,234,090.60` |
| `Total Orders` | `14,541` |
| `Total Customers` | `4,882` |
| `Average Order Value` | `$566.27` |
| `Total Profit` | `$1,645,439.40` |
| `Profit Margin %` | `19.98%` |
| `Net Sales` | `$7,128,771.28` |
| `Return Rate %` | `10.41%` |
| `Top Channel` | `Online` (`$3,112,092.21`) |
| `Top Segment` | `Consumer` (`$3,666,739.39`) |

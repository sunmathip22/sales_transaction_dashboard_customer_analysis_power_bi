# Data Dictionary — Sales Transaction Data Analytics Dashboard

**Source File:** `data/raw/Sales_transactions_2022_2025.csv`  
**Raw Dimensions:** 18,045 rows x 36 columns (18,000 rows after removing 45 exact duplicates)  
**Date Coverage:** 2022-01-01 to 2025-12-31  

## 1. Raw Dataset Columns (36 Columns)

| Column | Meaning | Data Type | Notes & Data Quality Observations |
|---|---|---|---|
| `Transaction_ID` | Unique identifier for each transaction line item. | `string` | Primary key after removing 45 exact duplicate rows. |
| `Order_ID` | Identifier for the customer order. | `string` | Repeats across >1 Customer_ID in 3,052 orders (documented data quality finding). |
| `Customer_ID` | Unique identifier for each customer. | `string` | 4,882 distinct customers. |
| `Customer_Name` | Full name of the customer. | `string` | 108 missing values in raw data (filled with 'Unknown' during cleaning). |
| `Customer_Age` | Age of the customer in years. | `float` | 218 missing in raw; invalid ages (<16 or >90, 4 rows) set to null. |
| `Customer_Gender` | Customer gender. | `string` | Variants ('male', 'FEMALE', 'Non Binary') and 162 nulls standardized to Male/Female/Non-binary/Unknown. |
| `Customer_Segment` | Business segment classification of the customer. | `string` | 6 segments: Consumer, Small Business, Returning Customer, Corporate, New Customer, Premium. |
| `Order_Date` | Date when the order was placed. | `date` | Covers 2022-01-01 to 2025-12-31; converted to datetime. |
| `Order_Time` | Time of day when the order was placed (HH:MM:SS). | `string` | Stored as string; no missing values. |
| `Sales_Channel` | Channel through which the order was placed. | `string` | 4 channels: Online, Retail Store, B2B Portal, Phone Order. |
| `Store_ID` | Unique store identifier. | `string` | 12 stores; authoritative key for Store_Name, Country, Region, City. |
| `Store_Name` | Name of the store or hub. | `string` | 12 unique store names matching Store_ID. |
| `Country` | Country of the store. | `string` | 6 countries: United States, United Kingdom, Canada, Germany, France, Australia. |
| `Region` | State/province/region of the store. | `string` | Variants ('North East', 'British columbia', 'NRW') standardized via Store_ID. |
| `City` | City of the store. | `string` | Case/whitespace variants ('LOS ANGELES', ' New York ', 'munich') standardized via Store_ID. |
| `Product_ID` | Unique identifier for the product SKU. | `string` | 28 distinct products; maps 1-to-1 to Product_Name. |
| `Product_Name` | Name of the product. | `string` | 144 missing values in raw data; 100% recovered from Product_ID. |
| `Product_Category` | Top-level product category. | `string` | Variants standardized to: Electronics, Office Supplies, Furniture, Appliances. |
| `Product_Subcategory` | Subcategory within Product_Category. | `string` | 17 unique subcategories. |
| `Quantity` | Number of units in the transaction. | `int` | 8 rows have Quantity <= 0 (flagged in dq_flag; rows retained). |
| `Unit_Price` | Price per unit in USD. | `float` | Positive values ranging from $21.39 to $1,425.09. |
| `Discount_Percentage` | Recorded discount percentage applied. | `float` | 1 row > 100% (110%, flagged in dq_flag); also 1 row each at 45% and 60%. |
| `Sales_Amount` | Total transaction sales amount in USD. | `float` | Kept as provided; sum after dedup = $8,234,090.60. |
| `Cost_Amount` | Total transaction cost in USD. | `float` | Positive cost values. |
| `Profit` | Transaction profit in USD (Sales_Amount - Cost_Amount). | `float` | Includes negative profit rows (min -$299.31). |
| `Payment_Method` | Payment method used. | `string` | Variants ('credit card', 'DebitCard', 'paypal', 'Bank transfer') & 144 nulls -> standardized + Unknown. |
| `Order_Status` | Fulfillment status of the order. | `string` | Variants standardized to Completed, Shipped, Returned, Processing, Cancelled. |
| `Shipping_Method` | Shipping/fulfillment method. | `string` | 4 methods: Standard, Pickup, Express, Next Day. |
| `Delivery_Days` | Number of days taken for delivery. | `float` | 162 missing in raw; left as null (not imputed). |
| `Return_Flag` | Whether the transaction was returned ('Yes'/'No'). | `string` | 1,873 'Yes' rows (matches non-null Return_Reason). |
| `Return_Reason` | Reason given for a return. | `string` | Missing (16,127 rows post-dedup) filled with 'No Return'. |
| `Sales_Representative` | Name of the sales representative. | `string` | 16 distinct sales representatives. |
| `Promotion_Code` | Promotional code applied to the transaction. | `string` | Missing (9,712 rows post-dedup) filled with 'No Promotion'. |
| `Customer_Rating` | Customer satisfaction rating (1.0 to 5.0). | `float` | 3,430 missing post-dedup; left as null (not imputed). |
| `Inventory_Level` | Stock level recorded at time of transaction. | `float` | 198 missing post-dedup; left as null (not imputed). |
| `Order_Year` | Year integer provided in raw dataset. | `int` | Verified 100% consistent with Order_Date year. |

## 2. Derived Columns Added During Cleaning (7 Columns)

| Column | Meaning | Data Type | Notes |
|---|---|---|---|
| `Year` | Calendar year extracted from Order_Date. | `int` | 2022–2025; used for Year slicer and YoY analysis. |
| `Quarter` | Calendar quarter extracted from Order_Date. | `string` | Q1–Q4. |
| `Month_Number` | Numeric month (1–12) extracted from Order_Date. | `int` | Used to sort Month_Name chronologically. |
| `Month_Name` | Three-letter month abbreviation (Jan–Dec). | `string` | Used for Month slicer and monthly trend visuals. |
| `Year_Month` | Year and month string (YYYY-MM). | `string` | Used for continuous monthly time-series analysis. |
| `Is_Returned` | Boolean flag indicating Return_Flag == 'Yes'. | `bool` | True for 1,873 returned items; used for Return Rate %. |
| `dq_flag` | Boolean data quality flag for invalid Quantity (<= 0) or Discount_Percentage (> 100). | `bool` | True for 9 flagged rows; rows kept to preserve Total Sales. |

## 3. Client Questions & KPI Column Mapping

| Business Question / KPI | Exact Formula / Logic | Columns Used |
|---|---|---|
| **Q1: What is the total sales generated?** | `SUM(Sales_Amount)` across all 18,000 deduplicated rows | `Sales_Amount` |
| **Q2: How many orders were placed?** | `DISTINCTCOUNT(Order_ID)` | `Order_ID` |
| **Q3: Which sales channel generates the most sales?** | `SUM(Sales_Amount)` grouped by `Sales_Channel`, ranked descending | `Sales_Channel`, `Sales_Amount` |
| **Q4: Which customer segment performed best?** | `SUM(Sales_Amount)`, Share %, Orders, Customers, AOV, Profit & Margin % by `Customer_Segment` | `Customer_Segment`, `Sales_Amount`, `Order_ID`, `Customer_ID`, `Profit` |
| **KPI: Total Sales** | `SUM(Sales_Amount)` | `Sales_Amount` |
| **KPI: Total Orders** | `DISTINCTCOUNT(Order_ID)` | `Order_ID` |
| **KPI: Total Customers** | `DISTINCTCOUNT(Customer_ID)` | `Customer_ID` |
| **KPI: Average Order Value (AOV)** | `SUM(Sales_Amount) / DISTINCTCOUNT(Order_ID)` | `Sales_Amount`, `Order_ID` |
| **Global Slicers (5)** | Multi-select filters synced across all dashboard pages | `Year`, `Month_Name` (sorted by `Month_Number`), `Customer_Gender`, `Customer_Segment`, `Sales_Channel` |

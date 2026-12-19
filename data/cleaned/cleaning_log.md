# Data Cleaning & Preprocessing Log

## Summary Metrics

- **Raw Row Count:** 18,045 rows x 36 columns
- **Exact Duplicate Rows Removed:** 45 rows (matching `Transaction_ID` duplicates)
- **Cleaned Row Count:** 18,000 rows x 43 columns (36 original + 7 derived)
- **Raw Total Sales (with duplicates):** $8,252,141.40
- **Cleaned Total Sales (post-deduplication):** $8,234,090.60 (100% preserved, zero non-duplicate rows dropped)

## Step-by-Step Cleaning Operations

| Step | Column(s) | Issue Found | Action Taken | Rows / Values Affected |
|---|---|---|---|---|
| 1. Deduplication | All (`Transaction_ID`) | Exact duplicate rows | Removed exact duplicates only (`drop_duplicates()`) | 45 rows removed (18,045 -> 18,000) |
| 2. Whitespace Trim | All string columns | Leading/trailing whitespace (e.g., `' New York '`) | Stripped leading and trailing spaces | 14 cell values trimmed |
| 3. Gender Standardization | `Customer_Gender` | Variants (`male`, `FEMALE`, `Non Binary`) & nulls | Mapped to `Male`, `Female`, `Non-binary`; filled nulls with `Unknown` | 159 standardized, 162 filled (`Unknown`) |
| 4. Category Standardization | `Product_Category` | Case variants (`electronics`, `FURNITURE`, `Office supplies`) | Mapped to `Electronics`, `Office Supplies`, `Furniture`, `Appliances` | 130 values standardized |
| 5. Payment Standardization | `Payment_Method` | Variants (`credit card`, `DebitCard`, `paypal`, `Bank transfer`) & nulls | Mapped to standard names; filled nulls with `Unknown` | 190 standardized, 144 filled (`Unknown`) |
| 6. Order Status Standardization | `Order_Status` | Case variants (`completed`, `SHIPPED`, `processing`) | Mapped to `Completed`, `Shipped`, `Returned`, `Processing`, `Cancelled` | 122 values standardized |
| 7. Store Geography Reference | `Region`, `City` (via `Store_ID`) | Variants (`North East`, `British columbia`, `NRW`, `LOS ANGELES`, `munich`) | Enforced canonical `Store_Name`, `Country`, `Region`, `City` per `Store_ID` | Region: 26 fixed; City: 20 fixed |
| 8. Product Recovery | `Product_Name` | Missing product names (100% recoverable via `Product_ID`) | Mapped 1-to-1 from `Product_ID` | 144 values recovered (0 nulls left) |
| 9. Categorical Null Filling | `Return_Reason`, `Promotion_Code`, `Customer_Name` | Missing values representing no return / no promo / unknown name | Filled with `'No Return'`, `'No Promotion'`, `'Unknown'` | Return_Reason: 16127; Promo: 9712; Customer_Name: 108 |
| 10. Preserve Numeric Nulls | `Delivery_Days`, `Customer_Rating`, `Inventory_Level` | Missing numeric measurements | Left as `NaN` (no imputation to avoid bias) | Delivery_Days: 162; Rating: 3430; Inventory: 198 |
| 11. Invalid Ages | `Customer_Age` | Impossible ages (`< 16`: 2 rows [4, 15]; `> 90`: 2 rows [99, 112]) | Set out-of-range ages to `NaN` without deleting rows | 4 values set to null (220 total nulls now) |
| 12. Invalid Qty / Discount Flag | `Quantity`, `Discount_Percentage` -> `dq_flag` | `Quantity <= 0` (8 rows) and `Discount_Percentage > 100` (1 row at 110%) | Retained rows & `Sales_Amount`; added boolean `dq_flag` | 9 rows flagged (`dq_flag = True`) |
| 13. Date & Derived Features | `Order_Date` | Stored as text string | Parsed datetime; added `Year`, `Quarter`, `Month_Number`, `Month_Name`, `Year_Month`, `Is_Returned` | All 18,000 rows enriched |

## Additional Data Quality Findings (Documented, Not Altered)

1. **Shared `Order_ID` Across Multiple Customers:** `3,052` distinct `Order_ID` values (out of `14,541` total distinct orders) appear across more than one `Customer_ID`. Because `Total Orders = DISTINCTCOUNT(Order_ID)`, order-level KPIs remain accurate (`14,541` orders), but customer-order joins in downstream systems should treat `(Order_ID, Customer_ID)` carefully and investigate the source POS/e-commerce ID generator.
2. **`Return_Flag` vs. `Order_Status` Discrepancy:** `1,873` transactions have `Return_Flag = 'Yes'` (every one of which has a populated `Return_Reason`), whereas `1,597` transactions have `Order_Status = 'Returned'`. The remaining `276` returned items appear under `Completed` (182), `Shipped` (39), `Processing` (29), or `Cancelled` (26). `Is_Returned` uses `Return_Flag == 'Yes'` so all return reasons are captured consistently.
3. **Elevated Discount Percentages (45% & 60%):** Beyond the 1 row at `110%` (`T02015278`), `2` additional rows record discounts of `45%` (`T02014305`) and `60%` (`T02006726`). All rows and `Sales_Amount` values were preserved as instructed.

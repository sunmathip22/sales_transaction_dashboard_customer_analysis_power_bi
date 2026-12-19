# Sales Transaction Analysis Summary (2022–2025)

All metrics below are computed directly from `data/cleaned/cleaned_sales_transactions.csv` (`18,000` deduplicated transactions across `2022-01-01` to `2025-12-31`).

## 1. Direct Answers to Client Questions & Required KPIs

| Client Question / KPI | Verified Answer | Details |
|---|---|---|
| **Q1: What is the total sales generated?** | **$8,234,090.60** | Sum of `Sales_Amount` across 18,000 deduplicated transactions (Net Sales excluding Cancelled & Returned status = **$7,128,771.28**). |
| **Q2: How many orders were placed?** | **14,541 orders** | `DISTINCTCOUNT(Order_ID)` across 18,000 transaction line items. |
| **Q3: Which sales channel generates the most sales?** | **Online** | **$3,112,092.21** (**37.80%** of total sales, 7,444 orders). |
| **Q4: Which customer segment performed best?** | **Consumer** | **$3,666,739.39** (**44.53%** share), 7,283 orders, 2,575 customers, **$737,660.17** profit (20.12% margin). |
| **KPI: Total Customers** | **4,882 customers** | `DISTINCTCOUNT(Customer_ID)`. |
| **KPI: Average Order Value (AOV)** | **$566.27** | `Total Sales / Total Orders` (`$8,234,090.60 / 14,541`). |
| **KPI: Total Profit & Margin** | **$1,645,439.40 (19.98%)** | Sum of `Profit` divided by `Total Sales`. |

## 2. Channel & Customer Segment Breakdown

### Sales by Channel
| Sales_Channel | Transactions | Total_Orders | Total_Customers | Total_Sales | Share_Pct | Total_Cost | Total_Profit | Profit_Margin_Pct | AOV | Return_Rate_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Online | 8,195 | 7,444 | 3,725 | 3,112,092.21 | 37.80 | 2,483,344.66 | 629,813.67 | 20.24 | 418.07 | 10.49 | 1 |
| Retail Store | 6,221 | 5,779 | 3,283 | 2,449,189.44 | 29.74 | 1,962,674.86 | 487,427.54 | 19.90 | 423.81 | 10.54 | 2 |
| B2B Portal | 2,124 | 2,070 | 1,640 | 2,121,499.06 | 25.76 | 1,701,494.32 | 419,770.48 | 19.79 | 1,024.88 | 9.60 | 3 |
| Phone Order | 1,460 | 1,432 | 1,231 | 551,309.89 | 6.70 | 442,874.35 | 108,427.71 | 19.67 | 384.99 | 10.48 | 4 |

### Sales by Customer Segment
| Customer_Segment | Transactions | Total_Orders | Total_Customers | Total_Sales | Share_Pct | Total_Cost | Total_Profit | Profit_Margin_Pct | AOV | Return_Rate_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Consumer | 8,027 | 7,283 | 2,575 | 3,666,739.39 | 44.53 | 2,928,850.39 | 737,660.17 | 20.12 | 503.47 | 10.32 | 1 |
| Small Business | 3,169 | 3,055 | 1,047 | 1,421,953.05 | 17.27 | 1,135,408.53 | 287,598.58 | 20.23 | 465.45 | 11.55 | 2 |
| Returning Customer | 2,466 | 2,383 | 1,823 | 1,115,273.90 | 13.54 | 891,161.74 | 224,109.25 | 20.09 | 468.01 | 10.30 | 3 |
| Corporate | 2,089 | 2,039 | 677 | 942,132.17 | 11.44 | 767,366.37 | 175,673.11 | 18.65 | 462.06 | 10.10 | 4 |
| New Customer | 1,450 | 1,417 | 1,214 | 708,173.63 | 8.60 | 566,805.41 | 141,279.15 | 19.95 | 499.77 | 8.76 | 5 |
| Premium | 799 | 792 | 260 | 379,818.46 | 4.61 | 300,795.75 | 79,119.14 | 20.83 | 479.57 | 10.89 | 6 |

## 3. Yearly Trend, Seasonality & Product Performance

### Yearly Trend (2022–2025)
| Year | Transactions | Total_Orders | Total_Customers | Total_Sales | Total_Profit | Profit_Margin_Pct | YoY_Growth_Pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2,022.00 | 4,087.00 | 3,900.00 | 2,596.00 | 2,008,643.54 | 406,576.64 | 20.24 | N/A |
| 2,023.00 | 4,599.00 | 4,345.00 | 2,782.00 | 2,021,352.88 | 401,259.01 | 19.85 | 0.63 |
| 2,024.00 | 4,345.00 | 4,127.00 | 2,651.00 | 1,905,207.68 | 382,799.40 | 20.09 | -5.75 |
| 2,025.00 | 4,969.00 | 4,686.00 | 2,885.00 | 2,298,886.50 | 454,804.35 | 19.78 | 20.66 |

### Product Category Performance
| Product_Category | Transactions | Total_Orders | Total_Customers | Total_Sales | Share_Pct | Total_Cost | Total_Profit | Profit_Margin_Pct | AOV | Return_Rate_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Electronics | 8,188 | 7,432 | 3,716 | 4,922,081.42 | 59.78 | 3,971,325.41 | 952,110.92 | 19.34 | 662.28 | 10.37 | 1 |
| Furniture | 3,303 | 3,165 | 2,250 | 1,986,144.85 | 24.12 | 1,566,279.71 | 420,015.02 | 21.15 | 627.53 | 10.20 | 2 |
| Office Supplies | 4,524 | 4,267 | 2,752 | 741,774.85 | 9.01 | 597,005.56 | 144,728.13 | 19.51 | 173.84 | 9.92 | 3 |
| Appliances | 1,985 | 1,936 | 1,552 | 584,089.48 | 7.09 | 455,777.51 | 128,585.33 | 22.01 | 301.70 | 11.99 | 4 |

### Top 10 Products by Revenue
| Product_ID | Product_Name | Product_Category | Transactions | Units_Sold | Total_Sales | Share_Pct | Total_Profit | Profit_Margin_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P001 | AeroBook 14 Laptop | Electronics | 740 | 1,644 | 1,387,591.65 | 16.85 | 235,680.81 | 16.98 | 1 |
| P002 | ProBook 16 Laptop | Electronics | 499 | 1,114 | 1,349,981.11 | 16.40 | 252,229.16 | 18.68 | 2 |
| P003 | EdgeTab 11 Tablet | Electronics | 675 | 1,449 | 680,055.12 | 8.26 | 100,912.71 | 14.84 | 3 |
| P010 | Standing Desk | Furniture | 474 | 903 | 594,699.23 | 7.22 | 119,822.42 | 20.15 | 4 |
| P011 | Meeting Table | Furniture | 337 | 632 | 537,883.34 | 6.53 | 84,180.26 | 15.65 | 5 |
| P004 | Vision 27 Monitor | Electronics | 676 | 1,500 | 462,904.46 | 5.62 | 90,882.91 | 19.63 | 6 |
| P009 | Office Chair Pro | Furniture | 587 | 1,047 | 439,080.79 | 5.33 | 96,145.53 | 21.90 | 7 |
| P015 | Printer Plus | Office Supplies | 466 | 970 | 256,136.72 | 3.11 | 35,880.23 | 14.01 | 8 |
| P022 | Air Purifier | Appliances | 396 | 785 | 237,303.16 | 2.88 | 51,332.04 | 21.63 | 9 |
| P014 | Filing Cabinet | Furniture | 516 | 965 | 223,847.76 | 2.72 | 55,780.46 | 24.92 | 10 |

## 4. Geographic, Operations, Payment & Sales Rep Summary

### Country Performance
| Country | Transactions | Total_Orders | Total_Customers | Total_Sales | Share_Pct | Total_Cost | Total_Profit | Profit_Margin_Pct | AOV | Return_Rate_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| United States | 7,526 | 6,859 | 2,087 | 3,503,885.80 | 42.55 | 2,804,181.08 | 699,600.24 | 19.97 | 510.84 | 10.56 | 1 |
| United Kingdom | 2,974 | 2,870 | 783 | 1,326,891.54 | 16.11 | 1,057,908.74 | 269,790.34 | 20.33 | 462.33 | 10.12 | 2 |
| Canada | 2,680 | 2,600 | 688 | 1,199,510.15 | 14.57 | 959,052.69 | 240,793.71 | 20.07 | 461.35 | 10.45 | 3 |
| Germany | 2,126 | 2,084 | 577 | 965,192.00 | 11.72 | 776,161.53 | 189,543.85 | 19.64 | 463.14 | 10.02 | 4 |
| France | 1,581 | 1,557 | 439 | 725,734.88 | 8.81 | 581,184.22 | 144,662.55 | 19.93 | 466.11 | 10.12 | 5 |
| Australia | 1,113 | 1,097 | 308 | 512,876.23 | 6.23 | 411,899.93 | 101,048.71 | 19.70 | 467.53 | 11.14 | 6 |

### Order Status & Revenue Impact
| Order_Status | Transactions | Transaction_Share_Pct | Total_Orders | Total_Sales | Sales_Share_Pct | Total_Profit | Is_Lost_Revenue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Completed | 11,536 | 64.09 | 10,056 | 5,259,013.44 | 63.87 | 1,057,539.13 | 0 |
| Shipped | 2,554 | 14.19 | 2,478 | 1,194,674.77 | 14.51 | 232,276.34 | 0 |
| Returned | 1,597 | 8.87 | 1,570 | 711,969.75 | 8.65 | 142,411.34 | 1 |
| Processing | 1,420 | 7.89 | 1,403 | 675,083.07 | 8.20 | 133,795.05 | 0 |
| Cancelled | 893 | 4.96 | 884 | 393,349.57 | 4.78 | 79,417.54 | 1 |

- **Sales Lost to Cancelled & Returned Orders (`Order_Status`):** **$1,105,319.32** (Returned: $711,969.75; Cancelled: $393,349.57).
- **Return Rate (`Return_Flag == 'Yes'`):** **10.41%** (1,873 of 18,000 transactions, totaling **$828,295.43** in returned item value).

### Top Return Reasons
| Return_Reason | Returned_Transactions | Share_of_Returns_Pct | Returned_Sales | Returned_Profit | Rank |
| --- | --- | --- | --- | --- | --- |
| Late Delivery | 331 | 17.67 | 145,309.89 | 27,995.64 | 1 |
| Wrong Item | 317 | 16.92 | 121,065.41 | 24,027.39 | 2 |
| Damaged | 312 | 16.66 | 132,387.58 | 26,375.43 | 3 |
| Other | 311 | 16.60 | 140,189.48 | 29,175.59 | 4 |
| Defective | 302 | 16.12 | 135,428.71 | 27,623.78 | 5 |
| Changed Mind | 300 | 16.02 | 153,914.36 | 31,630.69 | 6 |

### Delivery Performance by Shipping Method
| Shipping_Method | Transactions | Avg_Delivery_Days | Median_Delivery_Days | Max_Delivery_Days | Total_Sales | Return_Rate_Pct |
| --- | --- | --- | --- | --- | --- | --- |
| Standard | 7,735 | 4.53 | 5.00 | 10.00 | 3,639,937.61 | 10.64 |
| Pickup | 6,939 | 0.00 | 0.00 | 0.00 | 2,997,592.73 | 10.04 |
| Express | 2,377 | 1.85 | 1.00 | 7.00 | 1,139,896.55 | 10.18 |
| Next Day | 949 | 1.37 | 1.00 | 6.00 | 456,663.71 | 11.70 |

### Payment Method Summary
| Payment_Method | Transactions | Total_Orders | Total_Customers | Total_Sales | Share_Pct | Total_Cost | Total_Profit | Profit_Margin_Pct | AOV | Return_Rate_Pct | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Credit Card | 6,804 | 6,263 | 3,450 | 3,251,316.13 | 39.49 | 2,597,616.29 | 654,572.40 | 20.13 | 519.13 | 9.89 | 1 |
| Debit Card | 3,954 | 3,749 | 2,524 | 1,738,074.95 | 21.11 | 1,390,673.44 | 348,173.54 | 20.03 | 463.61 | 10.27 | 2 |
| PayPal | 2,816 | 2,725 | 2,012 | 1,329,415.75 | 16.15 | 1,069,168.81 | 260,901.10 | 19.63 | 487.86 | 11.33 | 3 |
| Bank Transfer | 2,157 | 2,108 | 1,682 | 932,102.67 | 11.32 | 751,518.64 | 180,396.38 | 19.35 | 442.17 | 11.13 | 4 |
| Cash | 1,038 | 1,022 | 914 | 471,008.39 | 5.72 | 373,146.95 | 97,285.57 | 20.65 | 460.87 | 10.40 | 5 |
| Apple Pay | 1,087 | 1,070 | 935 | 466,580.38 | 5.67 | 372,367.76 | 94,414.50 | 20.24 | 436.06 | 10.58 | 6 |
| Unknown | 144 | 144 | 140 | 45,592.33 | 0.55 | 35,896.30 | 9,695.91 | 21.27 | 316.61 | 8.33 | 7 |

## 5. Ten Data-Backed Business Insights

1. **Digital Dominance:** `Online` is the #1 sales channel at **$3,112,092.21** (**37.80%**), followed by `Retail Store` (**$2,449,189.44**, **29.74%**) and `B2B Portal` (**$2,121,499.06**, **25.76%**). Together, `Online` and `Retail Store` drive **67.54%** of revenue.
2. **B2B Portal Commands the Highest AOV:** Although `Online` leads total sales, `B2B Portal` records the highest AOV (**$1,024.88**) vs. `Online` (**$418.07**), indicating larger multi-unit commercial orders.
3. **`Consumer` Drives Scale While `Small Business` and `Premium` Lead Efficiency:** `Consumer` leads all segments in revenue (**$3,666,739.39**, **44.53%**), orders (7,283), and profit (**$737,660.17**). Meanwhile, `Premium` achieves an AOV of **$479.57** and `Corporate` achieves **$462.06**.
4. **Consistent Multi-Year Trajectory:** Annual revenue moved from **$2,008,643.54** (2022) to **$2,021,352.88** (2023, +0.63% YoY), **$1,905,207.68** (2024, -5.75% YoY), and **$2,298,886.50** (2025, +20.66% YoY).
5. **Strong Q4 Seasonality:** Across the 4-year span, **Dec** is the peak revenue month (**$948,889.20**, **11.52%** of annual mix), whereas **Jan** is the softest (**$496,603.50**, **6.03%**).
6. **`Electronics` Anchors Both Revenue & Margin Dollars:** `Electronics` generates **$4,922,081.42** (**59.78%** of total sales) and **$952,110.92** in profit (19.34% margin), led by `AeroBook 14 Laptop` (**$1,387,591.65**).
7. **Geographic Concentration in the United States:** The United States generates **$3,503,885.80** (**42.55%** of global sales), with `New York Central` (**$1,010,755.50**) and `Los Angeles Downtown` (**$992,310.33**) ranking #1 and #2 among all 12 stores.
8. **Material Revenue Leakage from Returns & Cancellations:** Cancelled ($393,349.57) and Returned ($711,969.75) order statuses represent **$1,105,319.32** in non-realized sales. Under `Return_Flag == 'Yes'`, **10.41%** of transactions are returned, led by `Late Delivery` (331 returns, **17.67%** of returns).
9. **Discounts Erode Profit Margin:** Transactions with `0%` discount earn a **25.07%** profit margin, compared to **4.99%** when discounts reach `>= 20%`. Orders without promotions (`No Promotion`) still account for **$4,420,583.44** (**53.69%** share) at **19.99%** margin vs. **19.98%** on promotional orders.
10. **Balanced Gender, Payment & Rep Execution:** Female (**$3,992,094.43**) and Male (**$3,957,323.86**) shoppers contribute nearly equally; `Credit Card` leads payments (**39.49%**); and top representative `Lucas Moore` generated **$579,157.20**.

## 6. Five Data-Based Recommendations

1. **Target `Late Delivery` and `Wrong Item` to Recover Lost Revenue:** Since `Order_Status` cancellations/returns total **$1,105,319.32** and `Late Delivery` + `Wrong Item` account for **34.59%** of all returns, tighten carrier SLA tracking (especially on Standard shipping averaging 4.53 days) and pre-dispatch barcode verification.
2. **Expand `B2B Portal` Adoption for `Small Business` and `Corporate` Accounts:** `B2B Portal` delivers the highest AOV (**$1,024.88**). Introducing tiered volume incentives and streamlined reordering for `Small Business` (**$1,421,953.05**) can lift order frequency without heavy flat discounting.
3. **Protect Margins by Replacing Deep Discounts (>=20%) with Targeted Seasonal Bundles:** With margin dropping from **25.07%** (0% discount) to **4.99%** (>=20% discount), reserve 20%+ promos strictly for peak events (`BLACKFRIDAY25`, `HOLIDAY20`) and bundle high-margin `Office Supplies` or `Accessories` with `Electronics`.
4. **Double Down on Q4 Peak Readiness & Off-Peak Activation:** Align inventory replenishment ahead of **Dec** (**$948,889.20**) for top SKUs (`AeroBook 14 Laptop`, `ProBook 16 Laptop`), while running targeted `Returning Customer` retention campaigns during softer Q1/early-year months like **Jan**.
5. **Fix Upstream Source Data Hygiene:** Audit the `Order_ID` generator (`3,052` orders shared across multiple `Customer_ID`s), enforce age/quantity/discount input validation at checkout, and synchronize `Return_Flag` with `Order_Status` (`276` returned items currently carry non-`Returned` statuses).

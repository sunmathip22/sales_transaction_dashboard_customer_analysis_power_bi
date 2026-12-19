"""Step 7: Independent validation of cleaned dataset, analysis tables, and Power BI benchmarks."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    ANALYSIS_DIR,
    CLEANED_DATA_PATH,
    EXPECTED_BENCHMARKS,
    RAW_DATA_PATH,
)

logger = logging.getLogger(__name__)


def validate_pipeline(
    raw_path: Path = RAW_DATA_PATH,
    cleaned_path: Path = CLEANED_DATA_PATH,
    analysis_dir: Path = ANALYSIS_DIR,
) -> pd.DataFrame:
    """Independently recompute KPIs, channel/segment leaders, and assert consistency.

    Returns:
        DataFrame with Check, Computed_Value, Expected_Value, and Status (PASS/FAIL).
    """
    raw_df = pd.read_csv(raw_path)
    clean_df = pd.read_csv(cleaned_path)

    kpi_csv = pd.read_csv(analysis_dir / "kpis.csv").iloc[0]
    ch_csv = pd.read_csv(analysis_dir / "sales_by_channel.csv")
    seg_csv = pd.read_csv(analysis_dir / "sales_by_segment.csv")

    # Independent recomputation directly from cleaned CSV
    ind_sales = round(float(clean_df["Sales_Amount"].sum()), 2)
    ind_orders = int(clean_df["Order_ID"].nunique())
    ind_customers = int(clean_df["Customer_ID"].nunique())
    ind_aov = round(ind_sales / ind_orders, 2)

    ch_grp = clean_df.groupby("Sales_Channel")["Sales_Amount"].sum().sort_values(ascending=False)
    ind_top_channel = str(ch_grp.index[0])
    ind_top_channel_sales = round(float(ch_grp.iloc[0]), 2)

    seg_grp = clean_df.groupby("Customer_Segment")["Sales_Amount"].sum().sort_values(ascending=False)
    ind_top_segment = str(seg_grp.index[0])
    ind_top_segment_sales = round(float(seg_grp.iloc[0]), 2)

    checks = [
        (
            "Raw Row Count",
            len(raw_df),
            EXPECTED_BENCHMARKS["total_rows_raw"],
            len(raw_df) == EXPECTED_BENCHMARKS["total_rows_raw"],
        ),
        (
            "Cleaned Row Count (45 exact dupes removed)",
            len(clean_df),
            EXPECTED_BENCHMARKS["total_rows_cleaned"],
            len(clean_df) == EXPECTED_BENCHMARKS["total_rows_cleaned"],
        ),
        (
            "Total Sales (USD) vs Analysis CSV & Benchmark",
            f"${ind_sales:,.2f}",
            f"${EXPECTED_BENCHMARKS['total_sales']:,.2f}",
            np.isclose(ind_sales, float(kpi_csv["Total_Sales"]), atol=0.01)
            and np.isclose(ind_sales, EXPECTED_BENCHMARKS["total_sales"], atol=0.01),
        ),
        (
            "Total Orders (Distinct Order_ID)",
            f"{ind_orders:,}",
            f"{EXPECTED_BENCHMARKS['total_orders']:,}",
            ind_orders == int(kpi_csv["Total_Orders"]) == EXPECTED_BENCHMARKS["total_orders"],
        ),
        (
            "Total Customers (Distinct Customer_ID)",
            f"{ind_customers:,}",
            f"{EXPECTED_BENCHMARKS['total_customers']:,}",
            ind_customers == int(kpi_csv["Total_Customers"]) == EXPECTED_BENCHMARKS["total_customers"],
        ),
        (
            "Average Order Value (USD)",
            f"${ind_aov:,.2f}",
            f"${EXPECTED_BENCHMARKS['average_order_value']:,.2f}",
            np.isclose(ind_aov, float(kpi_csv["Average_Order_Value"]), atol=0.01)
            and np.isclose(ind_aov, EXPECTED_BENCHMARKS["average_order_value"], atol=0.01),
        ),
        (
            "Top Sales Channel (Name & Sales)",
            f"{ind_top_channel} (${ind_top_channel_sales:,.2f})",
            f"{EXPECTED_BENCHMARKS['top_channel']} (${EXPECTED_BENCHMARKS['top_channel_sales']:,.2f})",
            ind_top_channel == str(ch_csv.iloc[0]["Sales_Channel"]) == EXPECTED_BENCHMARKS["top_channel"]
            and np.isclose(ind_top_channel_sales, float(ch_csv.iloc[0]["Total_Sales"]), atol=0.01)
            and np.isclose(ind_top_channel_sales, EXPECTED_BENCHMARKS["top_channel_sales"], atol=0.01),
        ),
        (
            "Top Customer Segment (Name & Sales)",
            f"{ind_top_segment} (${ind_top_segment_sales:,.2f})",
            f"{EXPECTED_BENCHMARKS['top_segment']} (${EXPECTED_BENCHMARKS['top_segment_sales']:,.2f})",
            ind_top_segment == str(seg_csv.iloc[0]["Customer_Segment"]) == EXPECTED_BENCHMARKS["top_segment"]
            and np.isclose(ind_top_segment_sales, float(seg_csv.iloc[0]["Total_Sales"]), atol=0.01)
            and np.isclose(ind_top_segment_sales, EXPECTED_BENCHMARKS["top_segment_sales"], atol=0.01),
        ),
    ]

    results_df = pd.DataFrame(
        [
            {
                "Check": name,
                "Computed_Value": str(comp),
                "Expected_PowerBI_Benchmark": str(exp),
                "Status": "PASS" if passed else "FAIL",
            }
            for name, comp, exp, passed in checks
        ]
    )

    print("\n=== PIPELINE VALIDATION SUMMARY ===")
    print(results_df.to_string(index=False))

    failed = results_df[results_df["Status"] != "PASS"]
    if not failed.empty:
        raise AssertionError(f"Validation failed for checks:\n{failed.to_string(index=False)}")

    logger.info("All %d validation checks PASSED.", len(results_df))
    return results_df

"""End-to-end orchestrator for the Sales Transaction Data Analytics Dashboard pipeline."""

from __future__ import annotations

import logging
import sys

from src.analysis import run_all_analyses, write_analysis_summary
from src.charts import generate_all_charts
from src.clean_data import clean_sales_data
from src.export_powerbi import export_powerbi_assets
from src.load_data import load_raw_data, profile_raw_data, write_data_dictionary
from src.validate import validate_pipeline


def configure_logging() -> None:
    """Configure root logging format and level."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> None:
    """Execute load -> profile -> clean -> analyze -> chart -> Power BI export -> validate."""
    configure_logging()
    logger = logging.getLogger("main")

    logger.info("Step 1/7: Loading and profiling raw data...")
    raw_df = load_raw_data()
    profile_raw_data(raw_df)
    write_data_dictionary(raw_df)

    logger.info("Step 2/7: Cleaning and preprocessing data...")
    cleaned_df = clean_sales_data(raw_df)

    logger.info("Step 3/7: Running analytical aggregations and writing summary...")
    tables = run_all_analyses(cleaned_df)
    write_analysis_summary(cleaned_df, tables)

    logger.info("Step 4/7: Generating PNG charts in visuals/...")
    generate_all_charts(tables)

    logger.info("Step 5/7: Exporting Power BI assets in powerbi/...")
    export_powerbi_assets()

    logger.info("Step 6/7: Validating numbers against independent recomputation...")
    validate_pipeline()

    logger.info("Pipeline completed successfully.")


if __name__ == "__main__":
    main()

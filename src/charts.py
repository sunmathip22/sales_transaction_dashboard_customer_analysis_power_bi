"""Step 4: Generate publication-quality PNG charts saved in visuals/."""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mplconfig"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

from src.config import CHART_COLOR_SEQUENCE, PALETTE, VISUALS_DIR

logger = logging.getLogger(__name__)


def _apply_chart_style() -> None:
    """Configure consistent light-theme styling across all matplotlib/seaborn figures."""
    sns.set_theme(style="whitegrid", font="DejaVu Sans")
    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": PALETTE["light_gray"],
        "axes.labelcolor": PALETTE["navy"],
        "axes.titlecolor": PALETTE["navy"],
        "axes.titleweight": "bold",
        "xtick.color": PALETTE["slate"],
        "ytick.color": PALETTE["slate"],
        "grid.color": "#EEF2F6",
        "grid.linestyle": "--",
        "grid.alpha": 0.8,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    })


def _currency_formatter(x: float, _pos: int) -> str:
    """Format large axis ticks as $M or $K."""
    if abs(x) >= 1_000_000:
        return f"${x / 1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"${x / 1_000:.0f}K"
    return f"${x:,.0f}"


def _save_fig(fig: plt.Figure, output_path: Path) -> Path:
    """Save figure to disk, close it to free memory, and log path."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved chart: %s", output_path)
    return output_path


def _plot_horizontal_bar(
    df: pd.DataFrame,
    y_col: str,
    x_col: str,
    title: str,
    subtitle: str,
    output_path: Path,
    share_col: str | None = "Share_Pct",
    color: str = PALETTE["deep_blue"],
    highlight_top: bool = True,
) -> Path:
    """Shared helper to render clean horizontal bar charts with direct value labels."""
    plot_df = df.sort_values(x_col, ascending=True).reset_index(drop=True)
    colors = [
        PALETTE["navy"] if (highlight_top and i == len(plot_df) - 1) else color
        for i in range(len(plot_df))
    ]
    fig, ax = plt.subplots(figsize=(10, max(4.5, 0.52 * len(plot_df) + 1.5)))
    bars = ax.barh(plot_df[y_col], plot_df[x_col], color=colors, height=0.62)

    max_val = float(plot_df[x_col].max()) if not plot_df.empty else 1.0
    ax.set_xlim(0, max_val * 1.24)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    ax.set_xlabel("Total Sales (USD)", fontsize=10, fontweight="bold")
    ax.set_title(f"{title}\n{subtitle}", loc="left", fontsize=13, pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, (_, row) in zip(bars, plot_df.iterrows()):
        val = row[x_col]
        label = f"${val:,.0f}"
        if share_col and share_col in row:
            label += f" ({row[share_col]:.1f}%)"
        ax.text(
            val + max_val * 0.015,
            bar.get_y() + bar.get_height() / 2,
            label,
            va="center",
            ha="left",
            fontsize=9,
            color=PALETTE["navy"],
            fontweight="semibold",
        )
    return _save_fig(fig, output_path)


def generate_all_charts(tables: dict[str, pd.DataFrame], output_dir: Path = VISUALS_DIR) -> list[Path]:
    """Generate and save all analytical PNG charts into visuals/.

    Args:
        tables: Dictionary of analytical DataFrames produced by run_all_analyses.
        output_dir: Destination folder for PNG charts.

    Returns:
        List of generated chart file paths.
    """
    _apply_chart_style()
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    # 1. Yearly Sales Trend
    yr = tables["yearly_trend"].sort_values("Year")
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(yr["Year"].astype(str), yr["Total_Sales"], color=PALETTE["deep_blue"], width=0.52)
    ax.plot(yr["Year"].astype(str), yr["Total_Sales"], color=PALETTE["teal"], marker="o", linewidth=2.2)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    ax.set_ylim(0, yr["Total_Sales"].max() * 1.18)
    ax.set_title("Annual Sales Performance (2022–2025)\nTotal Sales with Year-over-Year Growth", loc="left", fontsize=13, pad=12)
    ax.set_xlabel("Year", fontweight="bold")
    ax.set_ylabel("Total Sales (USD)", fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, (_, row) in zip(bars, yr.iterrows()):
        yoy = f" ({row['YoY_Growth_Pct']:+.1f}%)" if pd.notna(row["YoY_Growth_Pct"]) else ""
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            row["Total_Sales"] + yr["Total_Sales"].max() * 0.025,
            f"${row['Total_Sales']:,.0f}{yoy}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="semibold",
            color=PALETTE["navy"],
        )
    generated.append(_save_fig(fig, output_dir / "01_yearly_sales_trend.png"))

    # 2. Monthly Sales Trend (Year_Month)
    mo = tables["monthly_trend"].sort_values(["Year", "Month_Number"])
    fig, ax = plt.subplots(figsize=(13, 5))
    ax.plot(mo["Year_Month"], mo["Total_Sales"], color=PALETTE["deep_blue"], marker="o", markersize=4, linewidth=2.2)
    ax.fill_between(range(len(mo)), mo["Total_Sales"], color=PALETTE["cyan"], alpha=0.12)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    tick_indices = list(range(0, len(mo), 3))
    ax.set_xticks(tick_indices)
    ax.set_xticklabels([mo.iloc[i]["Year_Month"] for i in tick_indices], rotation=45, ha="right")
    ax.set_title("Monthly Sales Trend (Jan 2022 – Dec 2025)\n48-Month Revenue Trajectory Showing Recurring Q4 Peaks", loc="left", fontsize=13, pad=12)
    ax.set_xlabel("Year-Month", fontweight="bold")
    ax.set_ylabel("Monthly Sales (USD)", fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    generated.append(_save_fig(fig, output_dir / "02_monthly_sales_trend.png"))

    # 3. Sales by Channel (Q3)
    generated.append(
        _plot_horizontal_bar(
            tables["sales_by_channel"],
            y_col="Sales_Channel",
            x_col="Total_Sales",
            title="Sales by Channel (Client Q3)",
            subtitle="Online leads all channels with $3.11M (37.8% of total revenue)",
            output_path=output_dir / "03_sales_by_channel.png",
            color=PALETTE["steel_blue"],
        )
    )

    # 4. Sales by Customer Segment (Q4)
    generated.append(
        _plot_horizontal_bar(
            tables["sales_by_segment"],
            y_col="Customer_Segment",
            x_col="Total_Sales",
            title="Sales by Customer Segment (Client Q4)",
            subtitle="Consumer is the top-performing segment across revenue, orders, customers & profit",
            output_path=output_dir / "04_sales_by_segment.png",
            color=PALETTE["teal"],
        )
    )

    # 5. Sales by Category
    generated.append(
        _plot_horizontal_bar(
            tables["sales_by_category"],
            y_col="Product_Category",
            x_col="Total_Sales",
            title="Sales by Product Category",
            subtitle="Electronics leads revenue and profit contribution",
            output_path=output_dir / "05_sales_by_category.png",
            color=PALETTE["deep_blue"],
        )
    )

    # 6. Top 10 Products
    generated.append(
        _plot_horizontal_bar(
            tables["top_10_products"],
            y_col="Product_Name",
            x_col="Total_Sales",
            title="Top 10 Products by Total Sales",
            subtitle="Highest revenue-generating SKUs across 2022–2025",
            output_path=output_dir / "06_top_10_products.png",
            color=PALETTE["steel_blue"],
        )
    )

    # 7. Country & Region Performance (Dual Panel)
    ctry = tables["sales_by_country"].sort_values("Total_Sales", ascending=True)
    reg = tables["sales_by_region"].sort_values("Total_Sales", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    axes[0].barh(ctry["Country"], ctry["Total_Sales"], color=PALETTE["deep_blue"], height=0.58)
    axes[0].xaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    axes[0].set_xlim(0, ctry["Total_Sales"].max() * 1.25)
    axes[0].set_title("Sales by Country", loc="left", fontsize=12)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    for idx, (_, row) in enumerate(ctry.iterrows()):
        axes[0].text(row["Total_Sales"] * 1.02, idx, f"${row['Total_Sales']:,.0f}", va="center", fontsize=8.5, color=PALETTE["navy"])

    axes[1].barh(reg["Region"], reg["Total_Sales"], color=PALETTE["teal"], height=0.62)
    axes[1].xaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    axes[1].set_xlim(0, reg["Total_Sales"].max() * 1.25)
    axes[1].set_title("Sales by Region", loc="left", fontsize=12)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    for idx, (_, row) in enumerate(reg.iterrows()):
        axes[1].text(row["Total_Sales"] * 1.02, idx, f"${row['Total_Sales']:,.0f}", va="center", fontsize=8.5, color=PALETTE["navy"])

    fig.suptitle("Geographic Sales Performance — Country & Region", x=0.02, ha="left", fontsize=14, fontweight="bold", color=PALETTE["navy"])
    plt.tight_layout()
    generated.append(_save_fig(fig, output_dir / "07_sales_by_country_region.png"))

    # 8. Order Status Split
    status = tables["order_status_summary"].sort_values("Total_Sales", ascending=True)
    status_colors = [
        PALETTE["accent_coral"] if lost else PALETTE["deep_blue"]
        for lost in status["Is_Lost_Revenue"]
    ]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    bars = ax.barh(status["Order_Status"], status["Total_Sales"], color=status_colors, height=0.58)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    ax.set_xlim(0, status["Total_Sales"].max() * 1.25)
    ax.set_title("Order Status Sales Breakdown\nCoral bars highlight revenue lost to Returned & Cancelled statuses", loc="left", fontsize=13, pad=12)
    ax.set_xlabel("Total Sales (USD)", fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, (_, row) in zip(bars, status.iterrows()):
        ax.text(
            row["Total_Sales"] + status["Total_Sales"].max() * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"${row['Total_Sales']:,.0f} ({row['Sales_Share_Pct']:.1f}%)",
            va="center",
            fontsize=9,
            color=PALETTE["navy"],
            fontweight="semibold",
        )
    generated.append(_save_fig(fig, output_dir / "08_order_status_split.png"))

    # 9. Return Reasons
    ret = tables["return_reasons"].sort_values("Returned_Transactions", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    bars = ax.barh(ret["Return_Reason"], ret["Returned_Transactions"], color=PALETTE["accent_amber"], height=0.58)
    ax.set_xlim(0, ret["Returned_Transactions"].max() * 1.25)
    ax.set_title("Return Reasons Breakdown (Return_Flag = 'Yes')\nCount and Share of Returned Transactions", loc="left", fontsize=13, pad=12)
    ax.set_xlabel("Returned Transactions", fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, (_, row) in zip(bars, ret.iterrows()):
        ax.text(
            row["Returned_Transactions"] + ret["Returned_Transactions"].max() * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['Returned_Transactions'])} ({row['Share_of_Returns_Pct']:.1f}%)",
            va="center",
            fontsize=9,
            color=PALETTE["navy"],
            fontweight="semibold",
        )
    generated.append(_save_fig(fig, output_dir / "09_return_reasons.png"))

    # 10. Gender Split
    gen = tables["sales_by_gender"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    gen_sorted = gen.sort_values("Total_Sales", ascending=False)
    axes[0].bar(gen_sorted["Customer_Gender"], gen_sorted["Total_Sales"], color=CHART_COLOR_SEQUENCE[: len(gen_sorted)], width=0.52)
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(_currency_formatter))
    axes[0].set_ylim(0, gen_sorted["Total_Sales"].max() * 1.18)
    axes[0].set_title("Total Sales by Gender", loc="left", fontsize=12)
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    for idx, (_, row) in enumerate(gen_sorted.iterrows()):
        axes[0].text(idx, row["Total_Sales"] * 1.02, f"${row['Total_Sales']:,.0f}\n({row['Share_Pct']:.1f}%)", ha="center", va="bottom", fontsize=8.5, color=PALETTE["navy"])

    axes[1].bar(gen_sorted["Customer_Gender"], gen_sorted["Total_Customers"], color=PALETTE["teal"], width=0.52)
    axes[1].set_ylim(0, gen_sorted["Total_Customers"].max() * 1.18)
    axes[1].set_title("Distinct Customers by Gender", loc="left", fontsize=12)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    for idx, (_, row) in enumerate(gen_sorted.iterrows()):
        axes[1].text(idx, row["Total_Customers"] * 1.02, f"{int(row['Total_Customers']):,}", ha="center", va="bottom", fontsize=9, color=PALETTE["navy"])

    fig.suptitle("Customer Gender Distribution — Sales & Customer Count", x=0.02, ha="left", fontsize=14, fontweight="bold", color=PALETTE["navy"])
    plt.tight_layout()
    generated.append(_save_fig(fig, output_dir / "10_gender_split.png"))

    return generated

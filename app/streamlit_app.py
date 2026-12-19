"""Interactive 5-page Streamlit dashboard for cross-checking and exploring sales analytics."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Ensure project root is importable when launched via `streamlit run app/streamlit_app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analysis import (
    apply_filters,
    channel_by_segment,
    channel_by_year,
    delivery_performance,
    get_kpis,
    monthly_trend,
    order_status_summary,
    payment_method_summary,
    return_reason_summary,
    sales_by_age_group,
    sales_by_category,
    sales_by_channel,
    sales_by_country,
    sales_by_gender,
    sales_by_region,
    sales_by_segment,
    sales_by_store,
    top_products,
    yearly_trend,
)
from src.config import CHART_COLOR_SEQUENCE, CLEANED_DATA_PATH, MONTH_ORDER, PALETTE

st.set_page_config(
    page_title="Sales Transaction Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject clean light-theme card styling
st.markdown(
    f"""
    <style>
    .main {{ background-color: {PALETTE['bg_light']}; }}
    .kpi-card {{
        background-color: #FFFFFF;
        border: 1px solid {PALETTE['light_gray']};
        border-top: 4px solid {PALETTE['deep_blue']};
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    }}
    .kpi-label {{
        font-size: 0.82rem;
        font-weight: 600;
        color: {PALETTE['slate']};
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
    }}
    .kpi-value {{
        font-size: 1.65rem;
        font-weight: 700;
        color: {PALETTE['navy']};
        line-height: 1.2;
    }}
    .kpi-sub {{
        font-size: 0.80rem;
        color: {PALETTE['teal']};
        margin-top: 4px;
        font-weight: 500;
    }}
    .answer-box {{
        background-color: #EFF6FF;
        border-left: 4px solid {PALETTE['deep_blue']};
        border-radius: 6px;
        padding: 12px 16px;
        margin: 8px 0 16px 0;
        color: {PALETTE['navy']};
        font-size: 0.95rem;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_cleaned_data(path: Path = CLEANED_DATA_PATH) -> pd.DataFrame:
    """Load cleaned CSV dataset with proper dtypes."""
    df = pd.read_csv(path)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


def render_kpi_card(label: str, value: str, subtitle: str = "") -> None:
    """Render a consistent styled KPI card."""
    sub_html = f"<div class='kpi-sub'>{subtitle}</div>" if subtitle else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, title: str) -> go.Figure:
    """Apply consistent layout, typography, and tooltips to Plotly figures."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=PALETTE["navy"])),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color=PALETTE["navy"], size=12),
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, font_color=PALETTE["navy"]),
    )
    fig.update_xaxes(showgrid=False, linecolor=PALETTE["light_gray"])
    fig.update_yaxes(gridcolor="#EEF2F6", linecolor=PALETTE["light_gray"])
    return fig


def main() -> None:
    """Run the multi-page interactive Streamlit dashboard."""
    if not CLEANED_DATA_PATH.exists():
        st.error(f"Cleaned dataset not found at `{CLEANED_DATA_PATH}`. Run `python main.py` first.")
        return

    df = load_cleaned_data()

    # Option lists for the 5 required slicers
    all_years = sorted(df["Year"].unique().tolist())
    all_months = [m for m in MONTH_ORDER if m in df["Month_Name"].unique()]
    all_genders = sorted(df["Customer_Gender"].unique().tolist())
    all_segments = sorted(df["Customer_Segment"].unique().tolist())
    all_channels = sorted(df["Sales_Channel"].unique().tolist())

    # Initialize slicer session state
    defaults = {
        "f_year": all_years,
        "f_month": all_months,
        "f_gender": all_genders,
        "f_segment": all_segments,
        "f_channel": all_channels,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

    def reset_filters() -> None:
        for key, val in defaults.items():
            st.session_state[key] = val

    with st.sidebar:
        st.title("📊 Sales Analytics")
        st.caption("2022–2025 Transaction Dashboard")
        page = st.radio(
            "Dashboard Pages",
            options=[
                "1. Executive Overview",
                "2. Sales Channel Analysis",
                "3. Customer Segment Analysis",
                "4. Product & Region Analysis",
                "5. Operations & Returns",
            ],
        )
        st.divider()
        col_hdr, col_btn = st.columns([2, 1])
        col_hdr.subheader("Global Slicers")
        col_btn.button("Reset", on_click=reset_filters, width="stretch")

        sel_years = st.multiselect("Year", options=all_years, key="f_year")
        sel_months = st.multiselect("Month", options=all_months, key="f_month")
        sel_genders = st.multiselect("Gender", options=all_genders, key="f_gender")
        sel_segments = st.multiselect("Customer Segment", options=all_segments, key="f_segment")
        sel_channels = st.multiselect("Sales Channel", options=all_channels, key="f_channel")

        filtered_df = apply_filters(
            df,
            years=sel_years,
            months=sel_months,
            genders=sel_genders,
            segments=sel_segments,
            channels=sel_channels,
        )
        st.divider()
        st.caption(f"Showing **{len(filtered_df):,}** of **{len(df):,}** transactions")
        st.download_button(
            label="Download filtered data (CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_sales_transactions.csv",
            mime="text/csv",
            width="stretch",
            disabled=filtered_df.empty,
        )

    if filtered_df.empty:
        st.warning(
            "No transactions match your current filter selection. "
            "Adjust one or more slicers or click **Reset** in the sidebar to restore all data."
        )
        return

    filter_kwargs = dict(
        years=sel_years,
        months=sel_months,
        genders=sel_genders,
        segments=sel_segments,
        channels=sel_channels,
    )
    kpi = get_kpis(df, **filter_kwargs).iloc[0]

    # Top KPI Strip shown on Executive Overview (and helpful summary across pages)
    if page == "1. Executive Overview":
        st.header("Executive Sales Overview")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Total Sales", f"${kpi['Total_Sales']:,.2f}", f"Profit Margin: {kpi['Profit_Margin_Pct']:.2f}%")
        with c2:
            render_kpi_card("Total Orders", f"{int(kpi['Total_Orders']):,}", f"{int(kpi['Total_Transactions']):,} line items")
        with c3:
            render_kpi_card("Total Customers", f"{int(kpi['Total_Customers']):,}", "Distinct active buyers")
        with c4:
            render_kpi_card("Average Order Value", f"${kpi['Average_Order_Value']:,.2f}", f"Net Sales: ${kpi['Net_Sales']:,.2f}")

        st.markdown(
            f"""
            <div class="answer-box">
                <strong>Client Q1 & Q2 Answers (Current Filter Scope):</strong>
                Total sales generated is <strong>${kpi['Total_Sales']:,.2f}</strong> across
                <strong>{int(kpi['Total_Orders']):,}</strong> distinct orders placed by
                <strong>{int(kpi['Total_Customers']):,}</strong> customers (AOV: <strong>${kpi['Average_Order_Value']:,.2f}</strong>).
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Trend Chart (Monthly + Yearly toggle)
        trend_mode = st.radio("Trend Granularity", ["Monthly (YYYY-MM)", "Yearly"], horizontal=True)
        if trend_mode == "Yearly":
            yr_df = yearly_trend(df, **filter_kwargs)
            fig_trend = px.bar(
                yr_df, x="Year", y="Total_Sales", text_auto="$.2s",
                color_discrete_sequence=[PALETTE["deep_blue"]],
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f", "YoY_Growth_Pct": ":.2f"},
            )
            fig_trend.update_xaxes(type="category")
            st.plotly_chart(style_plotly(fig_trend, "Annual Sales Trend"), width="stretch")
        else:
            mo_df = monthly_trend(df, **filter_kwargs)
            fig_trend = px.line(
                mo_df, x="Year_Month", y="Total_Sales", markers=True,
                color_discrete_sequence=[PALETTE["deep_blue"]],
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f", "MoM_Growth_Pct": ":.2f"},
            )
            st.plotly_chart(style_plotly(fig_trend, "Monthly Sales Trend (Chronological)"), width="stretch")

        col_l, col_r = st.columns(2)
        with col_l:
            ch_df = sales_by_channel(df, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_ch = px.bar(
                ch_df, x="Total_Sales", y="Sales_Channel", orientation="h",
                text=ch_df.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Share_Pct']:.1f}%)", axis=1),
                color_discrete_sequence=[PALETTE["steel_blue"]],
                hover_data={"Total_Orders": ":,", "AOV": ":$,.2f", "Share_Pct": ":.2f"},
            )
            fig_ch.update_traces(textposition="outside")
            fig_ch.update_xaxes(range=[0, ch_df["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig_ch, "Sales by Channel"), width="stretch")

        with col_r:
            seg_df = sales_by_segment(df, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_seg = px.bar(
                seg_df, x="Total_Sales", y="Customer_Segment", orientation="h",
                text=seg_df.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Share_Pct']:.1f}%)", axis=1),
                color_discrete_sequence=[PALETTE["teal"]],
                hover_data={"Total_Orders": ":,", "Total_Customers": ":,", "Profit_Margin_Pct": ":.2f"},
            )
            fig_seg.update_traces(textposition="outside")
            fig_seg.update_xaxes(range=[0, seg_df["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig_seg, "Sales by Customer Segment"), width="stretch")

    elif page == "2. Sales Channel Analysis":
        st.header("Sales Channel Analysis")
        ch_df = sales_by_channel(df, **filter_kwargs)
        top_ch = ch_df.iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Top Channel (Q3)", str(top_ch["Sales_Channel"]), f"Rank #1 of {len(ch_df)}")
        with c2:
            render_kpi_card("Top Channel Sales", f"${top_ch['Total_Sales']:,.2f}", f"{top_ch['Share_Pct']:.2f}% share")
        with c3:
            render_kpi_card("Top Channel Orders", f"{int(top_ch['Total_Orders']):,}", f"AOV: ${top_ch['AOV']:,.2f}")
        with c4:
            render_kpi_card("Top Channel Profit", f"${top_ch['Total_Profit']:,.2f}", f"Margin: {top_ch['Profit_Margin_Pct']:.2f}%")

        st.markdown(
            f"""
            <div class="answer-box">
                <strong>Client Q3 Answer:</strong> <strong>{top_ch['Sales_Channel']}</strong> generates the most sales at
                <strong>${top_ch['Total_Sales']:,.2f}</strong> (<strong>{top_ch['Share_Pct']:.2f}%</strong> of selected revenue).
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_l, col_r = st.columns(2)
        with col_l:
            ch_plot = ch_df.sort_values("Total_Sales", ascending=True)
            fig1 = px.bar(
                ch_plot, x="Total_Sales", y="Sales_Channel", orientation="h",
                color="Sales_Channel", color_discrete_sequence=CHART_COLOR_SEQUENCE,
                text=ch_plot.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Share_Pct']:.1f}%)", axis=1),
                hover_data={"Total_Orders": ":,", "AOV": ":$,.2f", "Profit_Margin_Pct": ":.2f"},
            )
            fig1.update_traces(textposition="outside", showlegend=False)
            fig1.update_xaxes(range=[0, ch_plot["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig1, "Channel Sales Comparison"), width="stretch")

        with col_r:
            ch_yr = channel_by_year(df, **filter_kwargs)
            fig2 = px.line(
                ch_yr, x="Year", y="Total_Sales", color="Sales_Channel", markers=True,
                color_discrete_sequence=CHART_COLOR_SEQUENCE,
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f"},
            )
            fig2.update_xaxes(type="category")
            st.plotly_chart(style_plotly(fig2, "Channel Sales Trend by Year"), width="stretch")

        ch_seg = channel_by_segment(df, **filter_kwargs)
        fig3 = px.bar(
            ch_seg, x="Sales_Channel", y="Total_Sales", color="Customer_Segment",
            barmode="stack", color_discrete_sequence=CHART_COLOR_SEQUENCE,
            hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f"},
        )
        st.plotly_chart(style_plotly(fig3, "Sales Channel Mix by Customer Segment"), width="stretch")

    elif page == "3. Customer Segment Analysis":
        st.header("Customer Segment & Demographic Analysis")
        seg_df = sales_by_segment(df, **filter_kwargs)
        top_seg = seg_df.iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Best Performing Segment (Q4)", str(top_seg["Customer_Segment"]), f"Rank #1 of {len(seg_df)}")
        with c2:
            render_kpi_card("Segment Sales", f"${top_seg['Total_Sales']:,.2f}", f"{top_seg['Share_Pct']:.2f}% share")
        with c3:
            render_kpi_card("Segment Customers", f"{int(top_seg['Total_Customers']):,}", f"{int(top_seg['Total_Orders']):,} orders")
        with c4:
            render_kpi_card("Segment Profit & AOV", f"${top_seg['Total_Profit']:,.2f}", f"Margin: {top_seg['Profit_Margin_Pct']:.2f}% | AOV: ${top_seg['AOV']:,.2f}")

        st.markdown(
            f"""
            <div class="answer-box">
                <strong>Client Q4 Answer:</strong> <strong>{top_seg['Customer_Segment']}</strong> performed best, generating
                <strong>${top_seg['Total_Sales']:,.2f}</strong> (<strong>{top_seg['Share_Pct']:.2f}%</strong> share),
                <strong>{int(top_seg['Total_Orders']):,}</strong> orders, and <strong>${top_seg['Total_Profit']:,.2f}</strong> in profit.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)
        with col1:
            seg_plot = seg_df.sort_values("Total_Sales", ascending=True)
            fig_s = px.bar(
                seg_plot, x="Total_Sales", y="Customer_Segment", orientation="h",
                text=seg_plot.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Share_Pct']:.1f}%)", axis=1),
                color_discrete_sequence=[PALETTE["deep_blue"]],
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f", "Profit_Margin_Pct": ":.2f"},
            )
            fig_s.update_traces(textposition="outside")
            fig_s.update_xaxes(range=[0, seg_plot["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig_s, "Sales by Customer Segment"), width="stretch")

        with col2:
            fig_cust = px.bar(
                seg_df.sort_values("Total_Customers", ascending=False),
                x="Customer_Segment", y="Total_Customers", text_auto=",",
                color_discrete_sequence=[PALETTE["teal"]],
                hover_data={"Total_Orders": ":,", "Total_Sales": ":$,.2f"},
            )
            st.plotly_chart(style_plotly(fig_cust, "Distinct Customers per Segment"), width="stretch")

        col3, col4, col5 = st.columns(3)
        with col3:
            gen_df = sales_by_gender(df, **filter_kwargs)
            fig_gen = px.pie(
                gen_df, names="Customer_Gender", values="Total_Sales", hole=0.48,
                color_discrete_sequence=CHART_COLOR_SEQUENCE,
                hover_data={"Total_Customers": ":,", "Share_Pct": ":.2f"},
            )
            st.plotly_chart(style_plotly(fig_gen, "Sales Split by Gender"), width="stretch")

        with col4:
            age_df = sales_by_age_group(df, **filter_kwargs)
            fig_age = px.bar(
                age_df, x="Age_Group", y="Total_Sales", text_auto="$.2s",
                color_discrete_sequence=[PALETTE["steel_blue"]],
                hover_data={"Total_Customers": ":,", "AOV": ":$,.2f"},
            )
            st.plotly_chart(style_plotly(fig_age, "Sales by Customer Age Group"), width="stretch")

        with col5:
            aov_plot = seg_df.sort_values("AOV", ascending=True)
            fig_aov = px.bar(
                aov_plot, x="AOV", y="Customer_Segment", orientation="h",
                text=aov_plot["AOV"].apply(lambda v: f"${v:,.2f}"),
                color_discrete_sequence=[PALETTE["navy"]],
                hover_data={"Total_Orders": ":,", "Total_Sales": ":$,.2f"},
            )
            fig_aov.update_traces(textposition="outside")
            fig_aov.update_xaxes(range=[0, aov_plot["AOV"].max() * 1.25])
            st.plotly_chart(style_plotly(fig_aov, "Average Order Value by Segment"), width="stretch")

    elif page == "4. Product & Region Analysis":
        st.header("Product Portfolio & Geographic Performance")

        col1, col2 = st.columns(2)
        with col1:
            cat_df = sales_by_category(df, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_cat = px.bar(
                cat_df, x="Total_Sales", y="Product_Category", orientation="h",
                text=cat_df.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Profit_Margin_Pct']:.1f}% margin)", axis=1),
                color_discrete_sequence=[PALETTE["deep_blue"]],
                hover_data={"Total_Profit": ":$,.2f", "Total_Orders": ":,", "Share_Pct": ":.2f"},
            )
            fig_cat.update_traces(textposition="outside")
            fig_cat.update_xaxes(range=[0, cat_df["Total_Sales"].max() * 1.32])
            st.plotly_chart(style_plotly(fig_cat, "Sales by Product Category"), width="stretch")

        with col2:
            top_p = top_products(df, top_n=10, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_prod = px.bar(
                top_p, x="Total_Sales", y="Product_Name", orientation="h",
                color="Product_Category", color_discrete_sequence=CHART_COLOR_SEQUENCE,
                hover_data={"Units_Sold": ":,", "Total_Profit": ":$,.2f", "Profit_Margin_Pct": ":.2f"},
            )
            st.plotly_chart(style_plotly(fig_prod, "Top 10 Products by Total Sales"), width="stretch")

        col3, col4 = st.columns(2)
        with col3:
            ctry_df = sales_by_country(df, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_ctry = px.bar(
                ctry_df, x="Total_Sales", y="Country", orientation="h",
                text=ctry_df.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Share_Pct']:.1f}%)", axis=1),
                color_discrete_sequence=[PALETTE["teal"]],
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f"},
            )
            fig_ctry.update_traces(textposition="outside")
            fig_ctry.update_xaxes(range=[0, ctry_df["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig_ctry, "Sales by Country"), width="stretch")

        with col4:
            reg_df = sales_by_region(df, **filter_kwargs).sort_values("Total_Sales", ascending=True)
            fig_reg = px.bar(
                reg_df, x="Total_Sales", y="Region", orientation="h",
                color="Country", color_discrete_sequence=CHART_COLOR_SEQUENCE,
                hover_data={"Total_Orders": ":,", "Total_Profit": ":$,.2f", "Profit_Margin_Pct": ":.2f"},
            )
            st.plotly_chart(style_plotly(fig_reg, "Sales by Region"), width="stretch")

        st.subheader("Store Performance Leaderboard")
        store_df = sales_by_store(df, **filter_kwargs)
        st.dataframe(
            store_df.style.format({
                "Total_Sales": "${:,.2f}",
                "Total_Profit": "${:,.2f}",
                "Share_Pct": "{:.2f}%",
                "Profit_Margin_Pct": "{:.2f}%",
                "Return_Rate_Pct": "{:.2f}%",
            }),
            width="stretch",
            hide_index=True,
        )

    elif page == "5. Operations & Returns":
        st.header("Operations, Fulfillment & Returns")
        status_df = order_status_summary(df, **filter_kwargs)
        lost_sales = float(status_df.loc[status_df["Is_Lost_Revenue"], "Total_Sales"].sum())
        avg_deliv = float(filtered_df["Delivery_Days"].mean()) if filtered_df["Delivery_Days"].notna().any() else 0.0

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Net Realized Sales", f"${kpi['Net_Sales']:,.2f}", "Excludes Cancelled & Returned status")
        with c2:
            render_kpi_card("Lost Revenue (Status)", f"${lost_sales:,.2f}", "Cancelled + Returned statuses")
        with c3:
            render_kpi_card("Return Rate", f"{kpi['Return_Rate_Pct']:.2f}%", f"{int(kpi['Returned_Transactions']):,} returned items")
        with c4:
            render_kpi_card("Avg Delivery Days", f"{avg_deliv:.2f} days", "Non-null delivery records")

        col1, col2 = st.columns(2)
        with col1:
            st_plot = status_df.sort_values("Total_Sales", ascending=True)
            st_plot["Color_Tag"] = st_plot["Is_Lost_Revenue"].map({True: "Lost (Cancelled/Returned)", False: "Active/Fulfilled"})
            fig_os = px.bar(
                st_plot, x="Total_Sales", y="Order_Status", orientation="h",
                color="Color_Tag",
                color_discrete_map={"Active/Fulfilled": PALETTE["deep_blue"], "Lost (Cancelled/Returned)": PALETTE["accent_coral"]},
                text=st_plot.apply(lambda r: f"${r['Total_Sales']:,.0f} ({r['Sales_Share_Pct']:.1f}%)", axis=1),
                hover_data={"Transactions": ":,", "Total_Orders": ":,"},
            )
            fig_os.update_traces(textposition="outside")
            fig_os.update_xaxes(range=[0, st_plot["Total_Sales"].max() * 1.28])
            st.plotly_chart(style_plotly(fig_os, "Order Status Sales Split"), width="stretch")

        with col2:
            ret_df = return_reason_summary(df, **filter_kwargs)
            if ret_df.empty:
                st.info("No returned transactions under the current filter selection.")
            else:
                ret_plot = ret_df.sort_values("Returned_Transactions", ascending=True)
                fig_rr = px.bar(
                    ret_plot, x="Returned_Transactions", y="Return_Reason", orientation="h",
                    text=ret_plot.apply(lambda r: f"{int(r['Returned_Transactions'])} ({r['Share_of_Returns_Pct']:.1f}%)", axis=1),
                    color_discrete_sequence=[PALETTE["accent_amber"]],
                    hover_data={"Returned_Sales": ":$,.2f"},
                )
                fig_rr.update_traces(textposition="outside")
                fig_rr.update_xaxes(range=[0, ret_plot["Returned_Transactions"].max() * 1.28])
                st.plotly_chart(style_plotly(fig_rr, "Return Reasons Breakdown"), width="stretch")

        col3, col4 = st.columns(2)
        with col3:
            del_df = delivery_performance(df, **filter_kwargs)
            fig_del = px.bar(
                del_df, x="Shipping_Method", y="Avg_Delivery_Days",
                text=del_df["Avg_Delivery_Days"].apply(lambda v: f"{v:.2f}d"),
                color_discrete_sequence=[PALETTE["teal"]],
                hover_data={"Median_Delivery_Days": ":.1f", "Return_Rate_Pct": ":.2f", "Total_Sales": ":$,.2f"},
            )
            fig_del.update_traces(textposition="outside")
            st.plotly_chart(style_plotly(fig_del, "Average Delivery Days by Shipping Method"), width="stretch")

        with col4:
            pay_df = payment_method_summary(df, **filter_kwargs)
            fig_pay = px.pie(
                pay_df, names="Payment_Method", values="Total_Sales", hole=0.45,
                color_discrete_sequence=CHART_COLOR_SEQUENCE,
                hover_data={"Transactions": ":,", "Share_Pct": ":.2f"},
            )
            st.plotly_chart(style_plotly(fig_pay, "Sales Share by Payment Method"), width="stretch")


if __name__ == "__main__":
    main()

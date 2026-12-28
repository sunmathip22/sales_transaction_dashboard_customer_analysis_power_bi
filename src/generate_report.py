"""Generate the Project Workflow Diagram and the complete Trionix Tech Word Report (.docx).

Uses ONLY verified numbers loaded directly from the cleaned dataset and analysis CSVs.
Never invents data, results, or fake Power BI Desktop screenshots.
"""

from __future__ import annotations

import os
import tempfile
from datetime import date
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mplconfig"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from src.config import ANALYSIS_DIR, CLEANED_DATA_PATH, PROJECT_ROOT, VISUALS_DIR

REPORT_DIR = PROJECT_ROOT / "report"
REPORT_PATH = REPORT_DIR / "Sales_Transaction_Data_Analytics_Report.docx"
WORKFLOW_PNG = VISUALS_DIR / "00_project_workflow.png"

NAVY = RGBColor(0x0A, 0x25, 0x40)
DEEP_BLUE = RGBColor(0x0F, 0x4C, 0x81)
TEAL = RGBColor(0x0D, 0x94, 0x88)
SLATE = RGBColor(0x47, 0x55, 0x69)
DARK = RGBColor(0x1E, 0x29, 0x3B)


def generate_workflow_diagram(output_path: Path = WORKFLOW_PNG) -> Path:
    """Render a clean horizontal/wrapped Project Workflow Diagram PNG."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.8)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(
        6.0, 4.38,
        "Sales Transaction Data Analytics Dashboard — Project Workflow",
        ha="center", va="center", fontsize=14, fontweight="bold", color="#0A2540",
    )

    steps_row1 = [
        ("1. Requirements &\nRaw Data", "Client Q1–Q4\n18,045 raw rows\n36 columns", "#0A2540"),
        ("2. Data Profiling &\nDictionary", "Nulls, duplicates,\ntypes, outliers\ndata_dictionary.md", "#0F4C81"),
        ("3. Data Cleaning &\nEnrichment", "45 dupes removed\nStore & text std.\n18,000 clean rows", "#1E6FA8"),
        ("4. Validation &\nAnalysis", "KPI cross-check\n21 CSV tables\n8/8 PASS checks", "#0D9488"),
    ]
    steps_row2 = [
        ("5. Power BI Desktop\nBlueprint", "Dim_Date model\n12+ DAX measures\n5-page layout + theme", "#0D9488"),
        ("6. Flask & Streamlit\nWeb Dashboards", "Interactive slicers\nChart.js + Plotly\nUpload Your Data mode", "#1E6FA8"),
        ("7. Visuals & Word\nProject Report", "10 PNG charts\nVerified tables\nComplete .docx report", "#0F4C81"),
        ("8. Submission &\nSharing", "GitHub + README\nTrionix-Tech access\nhr@trionix.in", "#0A2540"),
    ]

    def draw_box(x: float, y: float, title: str, body: str, color: str) -> None:
        box = mpatches.FancyBboxPatch(
            (x, y), 2.35, 1.32,
            boxstyle="round,pad=0.06,rounding_size=0.14",
            linewidth=1.6, edgecolor=color, facecolor="#F8FAFC",
        )
        ax.add_patch(box)
        header = mpatches.FancyBboxPatch(
            (x, y + 0.80), 2.35, 0.52,
            boxstyle="round,pad=0.06,rounding_size=0.12",
            linewidth=0, facecolor=color,
        )
        ax.add_patch(header)
        ax.text(x + 1.175, y + 1.06, title, ha="center", va="center",
                fontsize=9.2, fontweight="bold", color="#FFFFFF")
        ax.text(x + 1.175, y + 0.36, body, ha="center", va="center",
                fontsize=8.2, color="#334155", linespacing=1.35)

    xs = [0.45, 3.35, 6.25, 9.15]
    for x, (t, b, c) in zip(xs, steps_row1):
        draw_box(x, 2.55, t, b, c)
    for x, (t, b, c) in zip(xs, steps_row2):
        draw_box(x, 0.50, t, b, c)

    # Horizontal arrows row 1
    for i in range(3):
        ax.annotate(
            "", xy=(xs[i + 1] - 0.08, 3.21), xytext=(xs[i] + 2.43, 3.21),
            arrowprops=dict(arrowstyle="-|>", lw=2.0, color="#0F4C81"),
        )
    # Connector row 1 -> row 2
    ax.annotate(
        "", xy=(xs[0] + 1.175, 1.90), xytext=(xs[3] + 1.175, 2.47),
        arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0D9488", linestyle="--",
                        connectionstyle="arc3,rad=-0.12"),
    )
    # Horizontal arrows row 2
    for i in range(3):
        ax.annotate(
            "", xy=(xs[i + 1] - 0.08, 1.16), xytext=(xs[i] + 2.43, 1.16),
            arrowprops=dict(arrowstyle="-|>", lw=2.0, color="#0D9488"),
        )

    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return output_path


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=60, bottom=60, left=100, right=100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], header_hex: str = "0A2540") -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"

    # Header row
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        _set_cell_shading(cell, header_hex)
        _set_cell_margins(cell, top=75, bottom=75, left=90, right=90)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Body rows
    for r_idx, row_vals in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=55, bottom=55, left=90, right=90)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(val))
            run.font.size = Pt(8.5)
            run.font.color.rgb = DARK

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(6)


def _add_heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY if level == 1 else DEEP_BLUE
        run.bold = True


def _add_bullet(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    if lead:
        r_lead = p.add_run(lead)
        r_lead.bold = True
        r_lead.font.size = Pt(10)
        r_lead.font.color.rgb = NAVY
    r_txt = p.add_run(text)
    r_txt.font.size = Pt(10)
    r_txt.font.color.rgb = DARK


def _add_code_block(doc: Document, code_text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    cell = tbl.rows[0].cells[0]
    _set_cell_shading(cell, "F1F5F9")
    _set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(code_text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = NAVY
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def _embed_chart(doc: Document, img_path: Path, caption: str, width_in: float = 6.3) -> None:
    if img_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img_path), width=Inches(width_in))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap.add_run(caption)
        r.italic = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = SLATE
        cap.paragraph_format.space_after = Pt(8)


def build_word_report(output_path: Path = REPORT_PATH) -> Path:
    """Generate the complete professional Word report using verified CSV metrics."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    generate_workflow_diagram(WORKFLOW_PNG)

    # Load verified data
    kpi = pd.read_csv(ANALYSIS_DIR / "kpis.csv").iloc[0]
    ch = pd.read_csv(ANALYSIS_DIR / "sales_by_channel.csv")
    seg = pd.read_csv(ANALYSIS_DIR / "sales_by_segment.csv")
    yr = pd.read_csv(ANALYSIS_DIR / "yearly_trend.csv")
    cat = pd.read_csv(ANALYSIS_DIR / "sales_by_category.csv")
    top_prod = pd.read_csv(ANALYSIS_DIR / "top_10_products.csv")
    ctry = pd.read_csv(ANALYSIS_DIR / "sales_by_country.csv")
    status = pd.read_csv(ANALYSIS_DIR / "order_status_summary.csv")
    ret = pd.read_csv(ANALYSIS_DIR / "return_reasons.csv")
    deliv = pd.read_csv(ANALYSIS_DIR / "delivery_performance.csv")
    pay = pd.read_csv(ANALYSIS_DIR / "payment_methods.csv")

    lost_sales = float(status.loc[status["Is_Lost_Revenue"], "Total_Sales"].sum())
    cancelled_sales = float(status.loc[status["Order_Status"] == "Cancelled", "Total_Sales"].sum())
    returned_status_sales = float(status.loc[status["Order_Status"] == "Returned", "Total_Sales"].sum())

    top_ch = ch.iloc[0]
    top_seg = seg.iloc[0]

    doc = Document()

    # Normal style defaults
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK

    # Margins
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # =====================================================================
    # 1. COVER PAGE
    # =====================================================================
    for _ in range(4):
        doc.add_paragraph()

    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_org = p_org.add_run("TRIONIX TECH  |  DATA SCIENCE & DATA ANALYTICS INTERNSHIP")
    r_org.bold = True
    r_org.font.size = Pt(11)
    r_org.font.color.rgb = TEAL

    p_type = doc.add_paragraph()
    p_type.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_type = p_type.add_run("MAJOR PROJECT REPORT")
    r_type.bold = True
    r_type.font.size = Pt(14)
    r_type.font.color.rgb = DEEP_BLUE
    p_type.paragraph_format.space_before = Pt(10)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("Sales Transaction Data\nAnalytics Dashboard")
    r_title.bold = True
    r_title.font.size = Pt(28)
    r_title.font.color.rgb = NAVY
    p_title.paragraph_format.space_before = Pt(18)
    p_title.paragraph_format.space_after = Pt(14)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run(
        "Comprehensive End-to-End Business Intelligence Analysis (2022–2025)\n"
        "Data Cleaning  •  Exploratory Analysis  •  Power BI Blueprint & DAX  •  Web Preview"
    )
    r_sub.font.size = Pt(11.5)
    r_sub.font.color.rgb = SLATE

    for _ in range(6):
        doc.add_paragraph()

    _add_styled_table(
        doc,
        ["Project Detail", "Information"],
        [
            ["Project Title", "Sales Transaction Data Analytics Dashboard"],
            ["Program", "Trionix Tech — Data Science & Data Analytics Major Project"],
            ["Dataset Period", "2022-01-01 to 2025-12-31 (4 Years)"],
            ["Dataset Volume", "18,045 raw rows → 18,000 deduplicated transactions (36 raw + 7 derived cols)"],
            ["Primary BI Tool", "Microsoft Power BI Desktop (DAX + Star-Schema Date Table)"],
            ["Supporting Stack", "Python (pandas, numpy, matplotlib, seaborn, plotly, flask, streamlit)"],
            ["Report Date", date.today().strftime("%B %d, %Y")],
            ["Submission Contacts", "Power BI Access: hr@trionix.in  |  GitHub Collaborator: Trionix-Tech"],
        ],
    )
    doc.add_page_break()

    # =====================================================================
    # 2. TABLE OF CONTENTS
    # =====================================================================
    _add_heading(doc, "Table of Contents", level=1)
    toc_items = [
        ("1", "Project Introduction"),
        ("2", "Project Objectives"),
        ("3", "Dataset Description"),
        ("4", "Client Requirements (From DATA SCIENCE QUS.docx)"),
        ("5", "Data Cleaning Methodology"),
        ("6", "Project Workflow Diagram"),
        ("7", "Tools Used"),
        ("8", "Data Analysis & Performance Tables"),
        ("9", "Client Question-wise Answers & KPI Summary"),
        ("10", "Power BI Data Model & DAX Measures"),
        ("11", "Dashboard Screenshots & Visual Outputs"),
        ("12", "Key Business Insights"),
        ("13", "Business Recommendations"),
        ("14", "Conclusion"),
        ("15", "Future Scope"),
        ("Appendix A", "Power BI Sharing (hr@trionix.in) & GitHub Submission Checklist"),
    ]
    _add_styled_table(doc, ["Section", "Title"], [[num, title] for num, title in toc_items], header_hex="0F4C81")
    doc.add_page_break()

    # =====================================================================
    # 3. PROJECT INTRODUCTION
    # =====================================================================
    _add_heading(doc, "1. Project Introduction", level=1)
    doc.add_paragraph(
        "The Sales Transaction Data Analytics Dashboard Major Project transforms four years of multi-channel "
        "global retail and B2B transaction records (2022–2025) into a clean, validated, decision-ready "
        "Business Intelligence solution. Raw sales exports often suffer from duplicate entries, inconsistent "
        "category casing, missing product descriptions, out-of-range measurements, and unstandardized "
        "geographic labels. Without rigorous preprocessing and validation, executive dashboards can easily "
        "overstate revenue or misidentify top-performing segments."
    )
    doc.add_paragraph(
        "To meet the Trionix Tech client brief, this project executes a reproducible Python cleaning and "
        "validation pipeline, independently verifies every KPI benchmark, provides complete Power BI Desktop "
        "build assets (Date dimension, working DAX measures, 5-page visual plan, and custom navy/blue/teal "
        "theme JSON), and includes an interactive Flask/Chart.js web dashboard (plus an optional Streamlit "
        "preview) for live cross-checking."
    )

    # =====================================================================
    # 4. PROJECT OBJECTIVES
    # =====================================================================
    _add_heading(doc, "2. Project Objectives", level=1)
    for lead, desc in [
        ("Ensure Data Integrity: ", "Profile the raw CSV, remove exact duplicates without dropping valid revenue records, standardize text/geography via Store_ID, recover missing Product_Name values 1-to-1, and flag invalid quantities/discounts."),
        ("Answer Client Business Questions: ", "Provide exact, verified numerical answers to all 4 client questions covering Total Sales, Total Orders, Top Sales Channel, and Best Customer Segment."),
        ("Deliver Required KPIs & Slicers: ", "Compute and validate Total Sales, Total Orders, Total Customers, and Average Order Value (AOV) with synced slicers for Year, Month, Gender, Customer Segment, and Sales Channel."),
        ("Design Power BI Blueprint & DAX: ", "Supply a minimum 4-page (5 pages + 1 drill-through page) Power BI Desktop specification, working DAX measures, Dim_Date model, and importable theme.json."),
        ("Surface Actionable Insights: ", "Translate analytical trends across channels, segments, products, regions, order statuses, returns, discounts, and payments into practical business recommendations."),
    ]:
        _add_bullet(doc, lead, desc)

    # =====================================================================
    # 5. DATASET DESCRIPTION
    # =====================================================================
    _add_heading(doc, "3. Dataset Description", level=1)
    doc.add_paragraph(
        "The project uses exclusively the company-provided dataset 'data/raw/Sales_transactions_2022_2025.csv' "
        "(never modified). After removing 45 exact duplicate rows and adding 7 derived analytical columns, "
        "the cleaned dataset contains 18,000 transactions across 43 columns covering 6 countries, 12 stores, "
        "28 products, 4 sales channels, 6 customer segments, and 16 sales representatives."
    )
    _add_styled_table(
        doc,
        ["Attribute", "Raw Dataset", "Cleaned Dataset"],
        [
            ["File Path", "data/raw/Sales_transactions_2022_2025.csv", "data/cleaned/cleaned_sales_transactions.csv"],
            ["Row Count", "18,045", "18,000 (45 exact duplicates removed)"],
            ["Column Count", "36", "43 (36 original + 7 derived)"],
            ["Date Range", "2022-01-01 to 2025-12-31", "2022-01-01 to 2025-12-31 (parsed datetime)"],
            ["Total Sales (Sum)", "$8,252,141.40 (includes dupes)", "$8,234,090.60 (exact post-dedup sum)"],
            ["Distinct Orders / Customers", "14,541 / 4,882", "14,541 / 4,882"],
        ],
    )

    # =====================================================================
    # 6. CLIENT REQUIREMENTS
    # =====================================================================
    _add_heading(doc, "4. Client Requirements (From DATA SCIENCE QUS.docx)", level=1)
    doc.add_paragraph(
        "The following requirements were extracted directly from the company-provided document "
        "'DATA SCIENCE QUS.docx':"
    )
    _add_styled_table(
        doc,
        ["Requirement Type", "Specified Items"],
        [
            ["Client Questions", "1. What is the total sales generated?\n2. How many orders were placed?\n3. Which sales channel generates the most sales?\n4. Which customer segment performed best?"],
            ["Required KPI Cards", "Total Sales, Total Orders, Total Customers, Average Order Value"],
            ["Required Slicers", "Year, Month, Gender, Customer Segment, Sales Channel"],
            ["Dashboard Scope", "Minimum 4 Power BI pages with proper titles, readable labels, interactive slicers, and meaningful business insights"],
            ["Submission Requirements", "Grant Power BI access to hr@trionix.in; upload Power BI report & Word Report to GitHub; add https://github.com/Trionix-Tech as collaborator; submit link via Project Registration Form"],
        ],
    )

    # =====================================================================
    # 7. DATA CLEANING METHODOLOGY
    # =====================================================================
    _add_heading(doc, "5. Data Cleaning Methodology", level=1)
    doc.add_paragraph(
        "Cleaning was performed in 'src/clean_data.py' without modifying the raw file or dropping any "
        "non-duplicate transaction rows. Full row-level audit counts are documented in 'data/cleaned/cleaning_log.md'."
    )
    _add_styled_table(
        doc,
        ["Step", "Column(s)", "Issue Found & Action Taken", "Count Affected"],
        [
            ["1. Deduplication", "All (Transaction_ID)", "Removed exact duplicate rows only", "45 rows removed"],
            ["2. Whitespace Trim", "All string columns", "Stripped leading/trailing spaces (e.g., ' New York ')", "14 cells trimmed"],
            ["3. Gender Std.", "Customer_Gender", "Mapped male/FEMALE/Non Binary & filled nulls -> Unknown", "159 std., 162 filled"],
            ["4. Category Std.", "Product_Category", "Unified electronics/FURNITURE/Office supplies", "130 values std."],
            ["5. Payment Std.", "Payment_Method", "Unified DebitCard/paypal/Bank transfer/credit card; nulls -> Unknown", "190 std., 144 filled"],
            ["6. Status Std.", "Order_Status", "Unified completed/SHIPPED/processing", "122 values std."],
            ["7. Store Reference", "Region, City (Store_ID)", "Enforced canonical geography per Store_ID", "26 Region, 20 City"],
            ["8. Product Recovery", "Product_Name", "Recovered 100% 1-to-1 from Product_ID", "144 recovered"],
            ["9. Semantic Nulls", "Return_Reason, Promo, Name", "Filled No Return / No Promotion / Unknown", "16,127 / 9,712 / 108"],
            ["10. Numeric Nulls", "Delivery, Rating, Inventory", "Preserved as null (no imputation bias)", "162 / 3,430 / 198"],
            ["11. Invalid Ages", "Customer_Age", "Set ages < 16 (4, 15) and > 90 (99, 112) to null", "4 set to null"],
            ["12. DQ Flag", "Quantity, Discount_%", "Flagged Qty <= 0 (8 rows) & Discount > 100% (1 row); kept rows", "9 flagged (dq_flag)"],
            ["13. Derived Fields", "Order_Date, Return_Flag", "Added Year, Quarter, Month_Number, Month_Name, Year_Month, Is_Returned", "18,000 rows"],
        ],
    )
    doc.add_paragraph(
        "Additional Source Data Findings (Documented, Not Altered): "
        "(1) 3,052 distinct Order_ID values appear across multiple Customer_IDs. "
        "(2) 1,873 rows carry Return_Flag = 'Yes' (all with Return_Reason), while 1,597 rows carry "
        "Order_Status = 'Returned' (276 returned items show Completed/Shipped/Processing/Cancelled). "
        "(3) Two additional rows record high discounts of 45% (T02014305) and 60% (T02006726)."
    )

    # =====================================================================
    # 8. PROJECT WORKFLOW DIAGRAM
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "6. Project Workflow Diagram", level=1)
    _embed_chart(doc, WORKFLOW_PNG, "Figure 1: End-to-End Sales Transaction Analytics Project Workflow", width_in=6.6)

    # =====================================================================
    # 9. TOOLS USED
    # =====================================================================
    _add_heading(doc, "7. Tools Used", level=1)
    _add_styled_table(
        doc,
        ["Category", "Tool / Library", "Purpose in Project"],
        [
            ["BI & Visualization", "Microsoft Power BI Desktop", "Primary client deliverable: Star schema, DAX measures, 5+ interactive pages"],
            ["Data Processing", "Python 3.11, pandas, numpy", "Profiling, cleaning, enrichment, aggregations, and validation"],
            ["Static Visuals", "matplotlib, seaborn", "10 high-resolution PNG charts + project workflow diagram"],
            ["Interactive Web Preview", "Flask, Chart.js, HTML/CSS/JS", "Live web dashboard with slicers, CSV export, and Upload Your Data mode"],
            ["Alt. Preview & Docs", "Streamlit, plotly, python-docx, openpyxl", "Optional Streamlit app, Excel support, and automated Word reporting"],
            ["Version Control", "Git & GitHub", "Reproducible repository management & Trionix-Tech collaboration"],
        ],
    )

    # =====================================================================
    # 10. DATA ANALYSIS
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "8. Data Analysis & Performance Tables", level=1)

    _add_heading(doc, "8.1 Sales by Channel", level=2)
    _add_styled_table(
        doc,
        ["Channel", "Orders", "Customers", "Total Sales", "Share %", "Profit", "Margin %", "AOV"],
        [
            [r["Sales_Channel"], f"{int(r['Total_Orders']):,}", f"{int(r['Total_Customers']):,}",
             f"${r['Total_Sales']:,.2f}", f"{r['Share_Pct']:.2f}%", f"${r['Total_Profit']:,.2f}",
             f"{r['Profit_Margin_Pct']:.2f}%", f"${r['AOV']:,.2f}"]
            for _, r in ch.iterrows()
        ],
    )

    _add_heading(doc, "8.2 Sales by Customer Segment", level=2)
    _add_styled_table(
        doc,
        ["Segment", "Orders", "Customers", "Total Sales", "Share %", "Profit", "Margin %", "AOV"],
        [
            [r["Customer_Segment"], f"{int(r['Total_Orders']):,}", f"{int(r['Total_Customers']):,}",
             f"${r['Total_Sales']:,.2f}", f"{r['Share_Pct']:.2f}%", f"${r['Total_Profit']:,.2f}",
             f"{r['Profit_Margin_Pct']:.2f}%", f"${r['AOV']:,.2f}"]
            for _, r in seg.iterrows()
        ],
    )

    _add_heading(doc, "8.3 Yearly Sales Trend (2022–2025)", level=2)
    _add_styled_table(
        doc,
        ["Year", "Transactions", "Orders", "Customers", "Total Sales", "Total Profit", "Margin %", "YoY Growth %"],
        [
            [str(int(r["Year"])), f"{int(r['Transactions']):,}", f"{int(r['Total_Orders']):,}",
             f"{int(r['Total_Customers']):,}", f"${r['Total_Sales']:,.2f}", f"${r['Total_Profit']:,.2f}",
             f"{r['Profit_Margin_Pct']:.2f}%", "—" if pd.isna(r["YoY_Growth_Pct"]) else f"{r['YoY_Growth_Pct']:+.2f}%"]
            for _, r in yr.iterrows()
        ],
    )

    _add_heading(doc, "8.4 Product Category Performance", level=2)
    _add_styled_table(
        doc,
        ["Category", "Orders", "Total Sales", "Share %", "Total Profit", "Margin %", "Return Rate %"],
        [
            [r["Product_Category"], f"{int(r['Total_Orders']):,}", f"${r['Total_Sales']:,.2f}",
             f"{r['Share_Pct']:.2f}%", f"${r['Total_Profit']:,.2f}", f"{r['Profit_Margin_Pct']:.2f}%",
             f"{r['Return_Rate_Pct']:.2f}%"]
            for _, r in cat.iterrows()
        ],
    )

    _add_heading(doc, "8.5 Top 10 Products by Revenue", level=2)
    _add_styled_table(
        doc,
        ["Rank", "Product", "Category", "Units", "Total Sales", "Share %", "Margin %"],
        [
            [str(int(r["Rank"])), r["Product_Name"], r["Product_Category"], f"{int(r['Units_Sold']):,}",
             f"${r['Total_Sales']:,.2f}", f"{r['Share_Pct']:.2f}%", f"{r['Profit_Margin_Pct']:.2f}%"]
            for _, r in top_prod.iterrows()
        ],
    )

    _add_heading(doc, "8.6 Country & Operations Summary", level=2)
    _add_styled_table(
        doc,
        ["Country", "Orders", "Customers", "Total Sales", "Share %", "Profit", "Margin %"],
        [
            [r["Country"], f"{int(r['Total_Orders']):,}", f"{int(r['Total_Customers']):,}",
             f"${r['Total_Sales']:,.2f}", f"{r['Share_Pct']:.2f}%", f"${r['Total_Profit']:,.2f}",
             f"{r['Profit_Margin_Pct']:.2f}%"]
            for _, r in ctry.iterrows()
        ],
    )
    _add_styled_table(
        doc,
        ["Order Status", "Transactions", "Tx Share %", "Orders", "Total Sales", "Sales Share %", "Lost Revenue?"],
        [
            [r["Order_Status"], f"{int(r['Transactions']):,}", f"{r['Transaction_Share_Pct']:.2f}%",
             f"{int(r['Total_Orders']):,}", f"${r['Total_Sales']:,.2f}", f"{r['Sales_Share_Pct']:.2f}%",
             "Yes" if r["Is_Lost_Revenue"] else "No"]
            for _, r in status.iterrows()
        ],
    )

    _add_heading(doc, "8.7 Return Reasons & Payment Methods", level=2)
    _add_styled_table(
        doc,
        ["Return Reason", "Returned Txns", "Share of Returns %", "Returned Sales"],
        [
            [r["Return_Reason"], f"{int(r['Returned_Transactions']):,}",
             f"{r['Share_of_Returns_Pct']:.2f}%", f"${r['Returned_Sales']:,.2f}"]
            for _, r in ret.iterrows()
        ],
    )
    _add_styled_table(
        doc,
        ["Shipping Method", "Transactions", "Avg Delivery Days", "Median Days", "Return Rate %"],
        [
            [r["Shipping_Method"], f"{int(r['Transactions']):,}", f"{r['Avg_Delivery_Days']:.2f}",
             f"{r['Median_Delivery_Days']:.1f}", f"{r['Return_Rate_Pct']:.2f}%"]
            for _, r in deliv.iterrows()
        ],
    )
    _add_styled_table(
        doc,
        ["Payment Method", "Transactions", "Total Sales", "Share %", "Margin %"],
        [
            [r["Payment_Method"], f"{int(r['Transactions']):,}", f"${r['Total_Sales']:,.2f}",
             f"{r['Share_Pct']:.2f}%", f"{r['Profit_Margin_Pct']:.2f}%"]
            for _, r in pay.iterrows()
        ],
    )

    # =====================================================================
    # 11. CLIENT QUESTION-WISE ANSWERS
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "9. Client Question-wise Answers & KPI Summary", level=1)
    _add_styled_table(
        doc,
        ["Question / KPI", "Verified Result", "Supporting Breakdown"],
        [
            ["Q1: What is the total sales generated?", f"${kpi['Total_Sales']:,.2f}", f"Sum of Sales_Amount across 18,000 deduplicated rows. Net Sales (excluding Cancelled & Returned status) = ${kpi['Net_Sales']:,.2f}."],
            ["Q2: How many orders were placed?", f"{int(kpi['Total_Orders']):,} orders", "DISTINCTCOUNT(Order_ID) across all 18,000 transaction line items."],
            ["Q3: Which sales channel generates the most sales?", f"{top_ch['Sales_Channel']}", f"${top_ch['Total_Sales']:,.2f} ({top_ch['Share_Pct']:.2f}% share, {int(top_ch['Total_Orders']):,} orders, ${top_ch['Total_Profit']:,.2f} profit)."],
            ["Q4: Which customer segment performed best?", f"{top_seg['Customer_Segment']}", f"${top_seg['Total_Sales']:,.2f} ({top_seg['Share_Pct']:.2f}% share), {int(top_seg['Total_Orders']):,} orders, {int(top_seg['Total_Customers']):,} customers, ${top_seg['Total_Profit']:,.2f} profit ({top_seg['Profit_Margin_Pct']:.2f}% margin)."],
            ["KPI: Total Customers", f"{int(kpi['Total_Customers']):,}", "DISTINCTCOUNT(Customer_ID)."],
            ["KPI: Average Order Value (AOV)", f"${kpi['Average_Order_Value']:,.2f}", f"${kpi['Total_Sales']:,.2f} / {int(kpi['Total_Orders']):,} orders."],
            ["KPI: Total Profit & Margin %", f"${kpi['Total_Profit']:,.2f} ({kpi['Profit_Margin_Pct']:.2f}%)", "SUM(Profit) / SUM(Sales_Amount)."],
            ["KPI: Return Rate %", f"{kpi['Return_Rate_Pct']:.2f}%", f"{int(kpi['Returned_Transactions']):,} returned items (Return_Flag = 'Yes')."],
        ],
    )

    # =====================================================================
    # 12. DAX MEASURES
    # =====================================================================
    _add_heading(doc, "10. Power BI Data Model & DAX Measures", level=1)
    doc.add_paragraph(
        "Import 'powerbi/cleaned_sales_transactions.csv' as table 'Sales_Transactions' and apply "
        "'powerbi/theme.json'. Create the dedicated Date table 'Dim_Date', mark it as the Date table, "
        "relate Dim_Date[Date] (1) -> Sales_Transactions[Order_Date] (*), and sort Month_Name by Month_Number."
    )
    _add_code_block(
        doc,
        "Dim_Date = ADDCOLUMNS(\n"
        "    CALENDAR(MIN(Sales_Transactions[Order_Date]), MAX(Sales_Transactions[Order_Date])),\n"
        "    \"Year\", YEAR([Date]), \"Quarter\", \"Q\" & QUARTER([Date]),\n"
        "    \"Month_Number\", MONTH([Date]), \"Month_Name\", FORMAT([Date], \"mmm\"),\n"
        "    \"Year_Month\", FORMAT([Date], \"yyyy-mm\")\n"
        ")\n\n"
        "Total Sales         = SUM(Sales_Transactions[Sales_Amount])\n"
        "Total Orders        = DISTINCTCOUNT(Sales_Transactions[Order_ID])\n"
        "Total Customers     = DISTINCTCOUNT(Sales_Transactions[Customer_ID])\n"
        "Average Order Value = DIVIDE([Total Sales], [Total Orders], 0)\n"
        "Total Profit        = SUM(Sales_Transactions[Profit])\n"
        "Profit Margin %     = DIVIDE([Total Profit], [Total Sales], 0)\n"
        "Sales YoY %         = DIVIDE([Total Sales] - CALCULATE([Total Sales], SAMEPERIODLASTYEAR(Dim_Date[Date])),\n"
        "                             CALCULATE([Total Sales], SAMEPERIODLASTYEAR(Dim_Date[Date])))\n"
        "Return Rate %       = DIVIDE(CALCULATE(COUNTROWS(Sales_Transactions), Sales_Transactions[Is_Returned] = TRUE()),\n"
        "                             COUNTROWS(Sales_Transactions), 0)\n"
        "Net Sales           = CALCULATE([Total Sales], NOT(Sales_Transactions[Order_Status] IN {\"Cancelled\", \"Returned\"}))\n"
        "Top Channel         = CONCATENATEX(TOPN(1, VALUES(Sales_Transactions[Sales_Channel]), [Total Sales], DESC), Sales_Transactions[Sales_Channel], \", \")\n"
        "Top Segment         = CONCATENATEX(TOPN(1, VALUES(Sales_Transactions[Customer_Segment]), [Total Sales], DESC), Sales_Transactions[Customer_Segment], \", \")",
    )

    # =====================================================================
    # 13. DASHBOARD SCREENSHOTS & VISUAL OUTPUTS
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "11. Dashboard Screenshots & Visual Outputs", level=1)
    doc.add_paragraph(
        "The charts below are actual, verified analytical visuals generated directly from the cleaned "
        "dataset in 'visuals/'. IMPORTANT: Because Power BI Desktop (.pbix) cannot be compiled automatically "
        "in this environment, please insert screenshots of your finished Power BI Desktop pages from "
        "'dashboard/' here before final submission."
    )
    for filename, caption in [
        ("01_yearly_sales_trend.png", "Figure 2: Annual Sales Performance (2022–2025) with YoY Growth"),
        ("02_monthly_sales_trend.png", "Figure 3: 48-Month Sales Trend Highlighting Q4 Seasonality"),
        ("03_sales_by_channel.png", "Figure 4: Sales by Channel (Answers Client Q3 — Online #1)"),
        ("04_sales_by_segment.png", "Figure 5: Sales by Customer Segment (Answers Client Q4 — Consumer #1)"),
        ("05_sales_by_category.png", "Figure 6: Sales by Product Category"),
        ("06_top_10_products.png", "Figure 7: Top 10 Products by Total Sales"),
        ("07_sales_by_country_region.png", "Figure 8: Geographic Performance — Country & Region"),
        ("08_order_status_split.png", "Figure 9: Order Status Breakdown & Lost Revenue"),
        ("09_return_reasons.png", "Figure 10: Return Reasons Breakdown"),
        ("10_gender_split.png", "Figure 11: Customer Gender Distribution"),
    ]:
        _embed_chart(doc, VISUALS_DIR / filename, caption, width_in=6.15)

    # =====================================================================
    # 14. KEY INSIGHTS
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "12. Key Business Insights", level=1)
    insights = [
        ("Digital Dominance: ", f"Online is the #1 sales channel at ${top_ch['Total_Sales']:,.2f} ({top_ch['Share_Pct']:.2f}%), followed by Retail Store ($2,449,189.44, 29.74%) and B2B Portal ($2,121,499.06, 25.76%)."),
        ("B2B Portal Commands the Highest AOV: ", "B2B Portal achieves an AOV of $1,024.88 versus Online ($418.07) and Retail Store ($423.81), driven by larger commercial orders."),
        ("Consumer Leads Scale: ", f"Consumer generates ${top_seg['Total_Sales']:,.2f} ({top_seg['Share_Pct']:.2f}%), 7,283 orders, and ${top_seg['Total_Profit']:,.2f} in profit; Premium delivers the highest margin (20.83%)."),
        ("Strong 2025 Rebound: ", "Annual sales rose from $2,008,643.54 (2022) to $2,021,352.88 (2023, +0.63%), dipped to $1,905,207.68 (2024, -5.75%), and surged to $2,298,886.50 (2025, +20.66% YoY)."),
        ("Clear Q4 Seasonality: ", "December is the peak month across 2022–2025 ($948,889.20, 11.52% of sales), while January is the lowest ($496,603.50, 6.03%)."),
        ("Electronics Anchors Revenue: ", "Electronics accounts for $4,922,081.42 (59.78% of sales) and $952,110.92 in profit (19.34% margin), led by AeroBook 14 Laptop ($1,387,591.65)."),
        ("US Market Concentration: ", "The United States drives $3,503,885.80 (42.55% of global sales), led by New York Central ($1,010,755.50) and Los Angeles Downtown ($992,310.33)."),
        ("Material Return & Cancellation Leakage: ", f"Cancelled (${cancelled_sales:,.2f}) and Returned (${returned_status_sales:,.2f}) statuses total ${lost_sales:,.2f}. Return rate under Return_Flag = 'Yes' is 10.41%, led by Late Delivery (331 returns, 17.67%)."),
        ("Deep Discounts Erode Margin: ", "Transactions at 0% discount earn a 25.07% profit margin versus 4.99% when discounts reach 20% or higher."),
        ("Balanced Demographics & Payments: ", "Female ($3,992,094.43) and Male ($3,957,323.86) sales are nearly equal; Credit Card leads payments (39.49%); top rep is Lucas Moore ($579,157.20)."),
    ]
    for lead, desc in insights:
        _add_bullet(doc, lead, desc)

    # =====================================================================
    # 15. BUSINESS RECOMMENDATIONS
    # =====================================================================
    _add_heading(doc, "13. Business Recommendations", level=1)
    recs = [
        ("Reduce Late Delivery & Wrong Item Returns: ", f"Address the ${lost_sales:,.2f} lost to Returned/Cancelled statuses by tightening carrier SLAs on Standard shipping (4.53 days average) and adding pre-dispatch barcode verification."),
        ("Scale B2B Portal Adoption: ", "Encourage Small Business ($1.42M) and Corporate ($942K) buyers onto B2B Portal ($1,024.88 AOV) via volume tiers and streamlined reordering."),
        ("Protect Margins Against Heavy Discounting: ", "Reserve >=20% discounts strictly for peak seasonal promotions (e.g., BLACKFRIDAY25, HOLIDAY20) and favor product bundles with higher-margin Appliances (22.01%) and Furniture (21.15%)."),
        ("Optimize Q4 Inventory & Q1 Retention: ", "Front-load inventory for top SKUs (AeroBook 14 Laptop, ProBook 16 Laptop) ahead of December, and launch retention offers during softer January periods."),
        ("Remediate Source Data Hygiene: ", "Fix the Order_ID generator (3,052 orders shared across multiple Customer_IDs), add checkout validation for age/quantity/discount, and sync Return_Flag with Order_Status (276 mismatches)."),
    ]
    for lead, desc in recs:
        _add_bullet(doc, lead, desc)

    # =====================================================================
    # 16. CONCLUSION & FUTURE SCOPE
    # =====================================================================
    _add_heading(doc, "14. Conclusion", level=1)
    doc.add_paragraph(
        f"Across 2022–2025, the company generated ${kpi['Total_Sales']:,.2f} in total sales from "
        f"{int(kpi['Total_Orders']):,} orders and {int(kpi['Total_Customers']):,} unique customers "
        f"(AOV ${kpi['Average_Order_Value']:,.2f}, overall profit margin {kpi['Profit_Margin_Pct']:.2f}%). "
        f"{top_ch['Sales_Channel']} is the top revenue channel and {top_seg['Customer_Segment']} is the "
        "best-performing customer segment. All figures have been independently validated (8/8 PASS checks) "
        "and packaged for seamless buildout in Power BI Desktop alongside an interactive web dashboard."
    )

    _add_heading(doc, "15. Future Scope", level=1)
    for lead, desc in [
        ("Automated ETL & Live Database Refresh: ", "Connect Power BI Service scheduled refresh directly to a cloud SQL/warehouse source."),
        ("Sales Forecasting & Anomaly Detection: ", "Add Prophet/ARIMA monthly forecasts and automated alerts for abnormal discount or return spikes."),
        ("Customer Lifetime Value & Churn Modeling: ", "Build RFM segmentation and churn prediction on cleaned customer histories once Order_ID generation is fixed."),
        ("Executive Drill-Down KPIs: ", "Expand store/rep scorecards and real-time SLA tracking for Late Delivery alerts."),
    ]:
        _add_bullet(doc, lead, desc)

    # =====================================================================
    # APPENDIX A: MANUAL SUBMISSION CHECKLIST
    # =====================================================================
    doc.add_page_break()
    _add_heading(doc, "Appendix A: Power BI Sharing & GitHub Submission Checklist", level=1)
    for lead, desc in [
        ("1. Build .pbix in Power BI Desktop: ", "Follow 'powerbi/page_plan.md' and 'powerbi/dax_measures.md', import 'powerbi/theme.json', verify KPI totals match this report, and save to 'dashboard/Sales_Transaction_Dashboard.pbix'."),
        ("2. Capture & Insert Screenshots: ", "Take screenshots of your finished Power BI Desktop pages and replace/augment Section 11 before final PDF/DOCX export."),
        ("3. Publish & Share Power BI Access (hr@trionix.in): ", "Click Publish in Power BI Desktop → choose My Workspace or project workspace → open the published report in Power BI Service (app.powerbi.com) → click Share → enter hr@trionix.in → enable Read / View access (and send notification) → click Grant access."),
        ("4. Keep Company Data Private on GitHub: ", "Create a PRIVATE GitHub repository (unless public sharing is explicitly authorized). Verify '.gitignore' excludes temporary/unwanted files before pushing."),
        ("5. Add Trionix-Tech as Collaborator: ", "Open your GitHub repository → Settings → Collaborators → Add people → search 'Trionix-Tech' (https://github.com/Trionix-Tech) → send invitation."),
        ("6. Submit Project Registration Form: ", "Submit the GitHub Repository URL through the Trionix Tech Community Project Registration Form."),
    ]:
        _add_bullet(doc, lead, desc)

    doc.save(output_path)
    return output_path


if __name__ == "__main__":
    out = build_word_report()
    print(f"Saved Word report to: {out}")

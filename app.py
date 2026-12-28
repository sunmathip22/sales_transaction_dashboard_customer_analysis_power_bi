"""Flask web application for the Sales Transaction Data Analytics Dashboard.

Run with:
    python app.py

Opens at http://127.0.0.1:5000 (or the next free port if 5000 is busy).
Reuses the existing cleaning and analysis functions from ``src/``.
"""

from __future__ import annotations

import json
import logging
import secrets
import socket
import threading
import webbrowser
from typing import Any

import numpy as np
import pandas as pd
from flask import Flask, Response, jsonify, render_template, request, session
from werkzeug.utils import secure_filename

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
from src.clean_data import clean_sales_data
from src.config import CLEANED_DATA_PATH, MONTH_ORDER, PROJECT_ROOT
from src.generic_analyzer import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_BYTES,
    clean_generic_dataframe,
    compute_custom_dashboard,
    detect_column_roles,
    generate_custom_answers,
    get_custom_filter_options,
    get_file_extension,
    get_preview_records,
    read_uploaded_dataframe,
)
from src.load_data import load_raw_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("flask_app")

WEB_DIR = PROJECT_ROOT / "web"
app = Flask(
    __name__,
    template_folder=str(WEB_DIR / "templates"),
    static_folder=str(WEB_DIR / "static"),
)
app.secret_key = secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_BYTES

# In-memory per-session storage for "Upload Your Data" mode (isolated from client data)
CUSTOM_SESSIONS: dict[str, dict[str, Any]] = {}


def _load_or_prepare_dataset() -> pd.DataFrame:
    """Load the cleaned dataset once at startup; run cleaning if missing."""
    if not CLEANED_DATA_PATH.exists():
        logger.info(
            "Cleaned dataset not found at %s. Running cleaning pipeline automatically...",
            CLEANED_DATA_PATH,
        )
        raw_df = load_raw_data()
        df = clean_sales_data(raw_df)
    else:
        df = pd.read_csv(CLEANED_DATA_PATH)
        df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    logger.info("Loaded cleaned dataset with %d rows and %d columns.", len(df), df.shape[1])
    return df


DF: pd.DataFrame = _load_or_prepare_dataset()


def _df_to_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a DataFrame to JSON-safe records (NaN/Inf -> None)."""
    if frame.empty:
        return []
    sanitized = frame.replace([np.inf, -np.inf], np.nan)
    return json.loads(sanitized.to_json(orient="records", date_format="iso"))


def _parse_filters() -> dict[str, list[Any] | None]:
    """Parse multi-value query parameters for the 5 global slicers.

    Supported parameter names: ``year``, ``month``, ``gender``, ``segment``, ``channel``.
    Omitted parameters default to ``None`` (meaning all values included).
    Comma-separated values (e.g. ``?year=2024,2025``) and repeated params
    (e.g. ``?year=2024&year=2025``) are both accepted.
    """

    def _get_list(param: str) -> list[str] | None:
        raw_values = request.args.getlist(param)
        if not raw_values:
            return None
        items: list[str] = []
        for raw in raw_values:
            for part in raw.split(","):
                cleaned = part.strip()
                if cleaned:
                    items.append(cleaned)
        # If the user explicitly passed an empty sentinel "__NONE__", filter to no rows
        if raw_values == ["__NONE__"]:
            return []
        return items if items else None

    raw_years = _get_list("year")
    years: list[int] | None = None
    if raw_years is not None:
        years = []
        for y in raw_years:
            try:
                years.append(int(y))
            except ValueError as exc:
                raise ValueError(f"Invalid year filter value: '{y}'. Expected an integer.") from exc

    return {
        "years": years,
        "months": _get_list("month"),
        "genders": _get_list("gender"),
        "segments": _get_list("segment"),
        "channels": _get_list("channel"),
    }


def _empty_payload(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Standard response envelope when active filters match zero transactions."""
    payload: dict[str, Any] = {
        "empty": True,
        "message": "No transactions match the selected filters. Adjust a slicer or click Reset.",
        "data": [],
    }
    if extra:
        payload.update(extra)
    return payload


@app.errorhandler(ValueError)
def handle_value_error(err: ValueError):
    """Return a clean 400 JSON response for invalid query parameters."""
    return jsonify({"error": str(err), "empty": True, "data": []}), 400


@app.errorhandler(404)
def handle_not_found(_err):
    """Return JSON for missing API routes and HTML fallback otherwise."""
    if request.path.startswith("/api/"):
        return jsonify({"error": f"Endpoint not found: {request.path}"}), 404
    return render_template("index.html"), 404


@app.errorhandler(500)
def handle_server_error(err):
    """Return a clean 500 JSON response on unexpected server errors."""
    logger.exception("Unhandled server error: %s", err)
    return jsonify({"error": "An internal server error occurred while computing analytics."}), 500


@app.route("/")
def index():
    """Serve the single-page dashboard frontend."""
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    """Serve empty 204 for browser favicon requests to prevent console 404 warnings."""
    return Response(status=204)


@app.route("/api/filters")
def api_filters():
    """Return all available values for the 5 global slicers."""
    return jsonify({
        "years": sorted(int(y) for y in DF["Year"].unique().tolist()),
        "months": [m for m in MONTH_ORDER if m in set(DF["Month_Name"].unique())],
        "genders": sorted(str(g) for g in DF["Customer_Gender"].unique().tolist()),
        "segments": sorted(str(s) for s in DF["Customer_Segment"].unique().tolist()),
        "channels": sorted(str(c) for c in DF["Sales_Channel"].unique().tolist()),
        "total_rows": int(len(DF)),
    })


@app.route("/api/kpis")
def api_kpis():
    """Return executive KPIs plus Top Channel, Best Segment, and delivery summary."""
    filters = _parse_filters()
    fdf = apply_filters(DF, **filters)
    if fdf.empty:
        return jsonify(_empty_payload({
            "kpis": _df_to_records(get_kpis(DF, **filters))[0],
            "top_channel": None,
            "top_segment": None,
            "avg_delivery_days": 0.0,
            "filtered_rows": 0,
            "total_rows": int(len(DF)),
            "lost_revenue": 0.0,
        }))

    kpi_record = _df_to_records(get_kpis(DF, **filters))[0]
    ch_df = sales_by_channel(DF, **filters)
    seg_df = sales_by_segment(DF, **filters)
    status_df = order_status_summary(DF, **filters)
    lost_revenue = float(status_df.loc[status_df["Is_Lost_Revenue"], "Total_Sales"].sum())
    avg_delivery_days = (
        round(float(fdf["Delivery_Days"].mean()), 2)
        if fdf["Delivery_Days"].notna().any()
        else 0.0
    )

    return jsonify({
        "empty": False,
        "kpis": kpi_record,
        "top_channel": _df_to_records(ch_df.head(1))[0] if not ch_df.empty else None,
        "top_segment": _df_to_records(seg_df.head(1))[0] if not seg_df.empty else None,
        "avg_delivery_days": avg_delivery_days,
        "lost_revenue": round(lost_revenue, 2),
        "filtered_rows": int(len(fdf)),
        "total_rows": int(len(DF)),
    })


@app.route("/api/trend")
def api_trend():
    """Return both monthly (YYYY-MM) and yearly sales trends."""
    filters = _parse_filters()
    mo_df = monthly_trend(DF, **filters)
    yr_df = yearly_trend(DF, **filters)
    if mo_df.empty and yr_df.empty:
        return jsonify(_empty_payload({"monthly": [], "yearly": []}))
    return jsonify({
        "empty": False,
        "monthly": _df_to_records(mo_df),
        "yearly": _df_to_records(yr_df),
    })


@app.route("/api/channel")
def api_channel():
    """Return sales channel summary, yearly trend by channel, and channel x segment mix."""
    filters = _parse_filters()
    summary_df = sales_by_channel(DF, **filters)
    if summary_df.empty:
        return jsonify(_empty_payload({"by_year": [], "by_segment": []}))
    return jsonify({
        "empty": False,
        "data": _df_to_records(summary_df),
        "by_year": _df_to_records(channel_by_year(DF, **filters)),
        "by_segment": _df_to_records(channel_by_segment(DF, **filters)),
    })


@app.route("/api/segment")
def api_segment():
    """Return customer segment summary and age-group distribution."""
    filters = _parse_filters()
    seg_df = sales_by_segment(DF, **filters)
    if seg_df.empty:
        return jsonify(_empty_payload({"age_groups": []}))
    return jsonify({
        "empty": False,
        "data": _df_to_records(seg_df),
        "age_groups": _df_to_records(sales_by_age_group(DF, **filters)),
    })


@app.route("/api/gender")
def api_gender():
    """Return sales and customer split by Customer_Gender."""
    filters = _parse_filters()
    gen_df = sales_by_gender(DF, **filters)
    if gen_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(gen_df)})


@app.route("/api/category")
def api_category():
    """Return sales and margin metrics by Product_Category."""
    filters = _parse_filters()
    cat_df = sales_by_category(DF, **filters)
    if cat_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(cat_df)})


@app.route("/api/products")
def api_products():
    """Return top 10 products ranked by Total Sales."""
    filters = _parse_filters()
    top_n_raw = request.args.get("top_n", "10")
    try:
        top_n = max(1, min(100, int(top_n_raw)))
    except ValueError as exc:
        raise ValueError(f"Invalid top_n value: '{top_n_raw}'. Expected an integer.") from exc
    prod_df = top_products(DF, top_n=top_n, **filters)
    if prod_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(prod_df)})


@app.route("/api/region")
def api_region():
    """Return sales metrics by Country, Region, and Store."""
    filters = _parse_filters()
    reg_df = sales_by_region(DF, **filters)
    if reg_df.empty:
        return jsonify(_empty_payload({"countries": [], "regions": [], "stores": []}))
    return jsonify({
        "empty": False,
        "countries": _df_to_records(sales_by_country(DF, **filters)),
        "regions": _df_to_records(reg_df),
        "stores": _df_to_records(sales_by_store(DF, **filters)),
    })


@app.route("/api/status")
def api_status():
    """Return order status breakdown and lost revenue indicator."""
    filters = _parse_filters()
    st_df = order_status_summary(DF, **filters)
    if st_df.empty:
        return jsonify(_empty_payload({"lost_revenue": 0.0}))
    lost_revenue = float(st_df.loc[st_df["Is_Lost_Revenue"], "Total_Sales"].sum())
    return jsonify({
        "empty": False,
        "data": _df_to_records(st_df),
        "lost_revenue": round(lost_revenue, 2),
    })


@app.route("/api/returns")
def api_returns():
    """Return return-reason summary for returned transactions."""
    filters = _parse_filters()
    ret_df = return_reason_summary(DF, **filters)
    if ret_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(ret_df)})


@app.route("/api/delivery")
def api_delivery():
    """Return delivery-days performance by Shipping_Method."""
    filters = _parse_filters()
    del_df = delivery_performance(DF, **filters)
    if del_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(del_df)})


@app.route("/api/payment")
def api_payment():
    """Return sales and share breakdown by Payment_Method."""
    filters = _parse_filters()
    pay_df = payment_method_summary(DF, **filters)
    if pay_df.empty:
        return jsonify(_empty_payload())
    return jsonify({"empty": False, "data": _df_to_records(pay_df)})


@app.route("/api/download")
def api_download():
    """Stream the currently filtered transactions as a downloadable CSV."""
    filters = _parse_filters()
    fdf = apply_filters(DF, **filters)
    csv_bytes = fdf.to_csv(index=False).encode("utf-8")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=filtered_sales_transactions.csv"
        },
    )


# =============================================================================
# "Upload Your Data" Mode — Isolated Endpoints (Does NOT touch client dataset)
# =============================================================================


@app.errorhandler(413)
def handle_file_too_large(_err):
    """Return clean JSON error when an upload exceeds 50 MB."""
    return jsonify({"error": "File is too large. Maximum allowed upload size is 50 MB."}), 413


def _get_or_create_session_id() -> str:
    """Return a stable session key for isolating uploaded datasets."""
    sid = session.get("custom_sid")
    if not sid:
        sid = secrets.token_urlsafe(24)
        session["custom_sid"] = sid
    return sid


def _get_custom_store() -> dict[str, Any]:
    """Fetch the active uploaded dataset for the caller's session or raise 404."""
    sid = session.get("custom_sid")
    if not sid or sid not in CUSTOM_SESSIONS:
        raise LookupError("No uploaded dataset found in this session. Please upload a file first.")
    return CUSTOM_SESSIONS[sid]


@app.errorhandler(LookupError)
def handle_lookup_error(err: LookupError):
    """Return clean 404 JSON when no custom dataset exists for the session."""
    return jsonify({"error": str(err)}), 404


def _parse_custom_filters_from_request() -> dict[str, Any]:
    """Extract Year, Month, and dynamic category filters from JSON body or query params."""
    if request.is_json:
        body = request.get_json(silent=True) or {}
        raw_filters = body.get("filters") or {}
        return {
            "year": raw_filters.get("year"),
            "month": raw_filters.get("month"),
            "categories": raw_filters.get("categories") or {},
        }

    # Query-string fallback (useful for GET requests & CSV/MD downloads)
    def _parse_list(name: str) -> list[str] | None:
        vals = request.args.getlist(name)
        if not vals:
            return None
        if vals == ["__NONE__"]:
            return []
        items = []
        for v in vals:
            items.extend([p.strip() for p in v.split(",") if p.strip()])
        return items if items else None

    cat_filters: dict[str, list[str] | None] = {}
    for key in request.args.keys():
        if key.startswith("cat:"):
            col_name = key[4:]
            cat_filters[col_name] = _parse_list(key)

    return {
        "year": _parse_list("year"),
        "month": _parse_list("month"),
        "categories": cat_filters,
    }


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Upload a CSV/Excel file, or switch sheets for the already-uploaded Excel workbook."""
    sid = _get_or_create_session_id()
    requested_sheet = request.form.get("sheet") or None

    # Allow re-selecting a sheet from the previously uploaded Excel bytes
    if "file" not in request.files:
        if requested_sheet and sid in CUSTOM_SESSIONS and CUSTOM_SESSIONS[sid].get("raw_bytes"):
            store = CUSTOM_SESSIONS[sid]
            file_bytes = store["raw_bytes"]
            safe_name = store["filename"]
        else:
            return jsonify({"error": "No file provided. Please choose a .csv, .xlsx, or .xls file."}), 400
    else:
        uploaded = request.files["file"]
        if not uploaded or not uploaded.filename:
            return jsonify({"error": "No file selected."}), 400
        safe_name = secure_filename(uploaded.filename)
        ext = get_file_extension(safe_name)
        if ext not in ALLOWED_EXTENSIONS:
            return jsonify({
                "error": f"Unsupported file type '{ext or 'unknown'}'. Please upload .csv, .xlsx, or .xls."
            }), 400
        file_bytes = uploaded.read()
        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            return jsonify({"error": "File exceeds maximum allowed size of 50 MB."}), 413

    try:
        raw_df, load_meta = read_uploaded_dataframe(file_bytes, safe_name, sheet_name=requested_sheet)
        cleaned_df, cleaning_summary = clean_generic_dataframe(raw_df)
        mapping = detect_column_roles(cleaned_df)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as exc:
        logger.exception("Failed to process uploaded file %s: %s", safe_name, exc)
        return jsonify({"error": f"Could not read file: {exc}"}), 400

    CUSTOM_SESSIONS[sid] = {
        "filename": safe_name,
        "raw_bytes": file_bytes if load_meta["file_type"] in ("xlsx", "xls") else None,
        "load_meta": load_meta,
        "df": cleaned_df,
        "cleaning_summary": cleaning_summary,
        "mapping": mapping,
    }

    return jsonify({
        "filename": safe_name,
        "load_meta": load_meta,
        "cleaning_summary": cleaning_summary,
        "columns": list(cleaned_df.columns),
        "dtypes": cleaning_summary["dtypes"],
        "preview": get_preview_records(cleaned_df, max_rows=10),
        "mapping": mapping,
        "filters": get_custom_filter_options(cleaned_df, mapping),
    })


@app.route("/api/custom/mapping", methods=["GET", "POST"])
def api_custom_mapping():
    """Retrieve or update the column role mapping for the session's uploaded dataset."""
    store = _get_custom_store()
    df = store["df"]

    if request.method == "GET":
        return jsonify({
            "mapping": store["mapping"],
            "columns": list(df.columns),
            "dtypes": store["cleaning_summary"]["dtypes"],
        })

    body = request.get_json(silent=True) or {}
    incoming = body.get("mapping")
    if not isinstance(incoming, dict):
        return jsonify({"error": "Invalid payload: expected a 'mapping' object."}), 400

    valid_cols = set(df.columns)
    updated: dict[str, Any] = {}
    for role in ("date", "amount", "quantity", "profit", "cost", "order_id", "customer_id", "product"):
        val = incoming.get(role) or None
        if val is not None and val not in valid_cols:
            return jsonify({"error": f"Column '{val}' does not exist in the uploaded dataset."}), 400
        updated[role] = val

    cats = incoming.get("categories") or []
    if not isinstance(cats, list):
        return jsonify({"error": "'categories' must be a list of column names."}), 400
    clean_cats = [c for c in cats if c in valid_cols]
    updated["categories"] = clean_cats

    store["mapping"] = updated
    return jsonify({
        "mapping": updated,
        "filters": get_custom_filter_options(df, updated),
    })


@app.route("/api/custom/filters", methods=["GET"])
def api_custom_filters():
    """Return auto-generated slicer options for the uploaded dataset."""
    store = _get_custom_store()
    return jsonify(get_custom_filter_options(store["df"], store["mapping"]))


@app.route("/api/custom/dashboard", methods=["GET", "POST"])
def api_custom_dashboard():
    """Compute KPIs, trends, breakdowns, and top items for the uploaded dataset."""
    store = _get_custom_store()
    filters = _parse_custom_filters_from_request()
    result = compute_custom_dashboard(store["df"], store["mapping"], filters)
    result["filename"] = store["filename"]
    result["cleaning_summary"] = store["cleaning_summary"]
    result["mapping"] = store["mapping"]
    return jsonify(result)


@app.route("/api/custom/answers", methods=["GET", "POST"])
def api_custom_answers():
    """Return plain-English Q&A, insights, summary, and markdown export."""
    store = _get_custom_store()
    filters = _parse_custom_filters_from_request()
    dashboard_data = compute_custom_dashboard(store["df"], store["mapping"], filters)
    return jsonify(generate_custom_answers(dashboard_data, store["filename"]))


@app.route("/api/custom/download", methods=["GET"])
def api_custom_download():
    """Download the cleaned uploaded dataset (CSV) or generated answers (Markdown)."""
    store = _get_custom_store()
    dl_type = request.args.get("type", "csv").lower()

    if dl_type == "md":
        filters = _parse_custom_filters_from_request()
        dashboard_data = compute_custom_dashboard(store["df"], store["mapping"], filters)
        answers = generate_custom_answers(dashboard_data, store["filename"])
        return Response(
            answers["markdown"].encode("utf-8"),
            mimetype="text/markdown",
            headers={"Content-Disposition": "attachment; filename=uploaded_data_insights.md"},
        )

    csv_bytes = store["df"].to_csv(index=False).encode("utf-8")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=cleaned_uploaded_dataset.csv"},
    )


@app.route("/api/custom/reset", methods=["POST"])
def api_custom_reset():
    """Delete the session's uploaded dataset from memory."""
    sid = session.get("custom_sid")
    if sid and sid in CUSTOM_SESSIONS:
        del CUSTOM_SESSIONS[sid]
    return jsonify({"reset": True, "message": "Uploaded dataset removed from session."})


def _find_free_port(start_port: int = 5000, max_attempts: int = 50) -> int:
    """Return ``start_port`` if available, otherwise the next free port on localhost."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"Could not find a free port in range {start_port}–{start_port + max_attempts - 1}.")


def main() -> None:
    """Start the Flask server and automatically open the dashboard in the default browser."""
    port = _find_free_port(5000)
    url = f"http://127.0.0.1:{port}"
    print(f"\nSales Transaction Data Analytics Dashboard running at: {url}\n")

    def _open_browser() -> None:
        try:
            webbrowser.open(url)
        except Exception as exc:  # pragma: no cover
            logger.warning("Could not open browser automatically: %s", exc)

    timer = threading.Timer(1.0, _open_browser)
    timer.daemon = True
    timer.start()

    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()

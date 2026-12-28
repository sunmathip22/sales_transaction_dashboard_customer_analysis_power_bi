"""Generic CSV/Excel loader, cleaner, column role detector, and analyzer.

Supports arbitrary sales datasets uploaded through the Flask web app without
affecting or modifying the project's client dataset pipeline.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import MONTH_ORDER

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Keyword patterns for automatic column role detection (lowercase, normalized)
ROLE_KEYWORDS: dict[str, list[str]] = {
    "date": ["order_date", "order date", "invoice_date", "invoice date", "trans_date", "transaction_date", "sale_date", "ship_date", "date", "timestamp"],
    "amount": ["sales_amount", "sales amount", "total_sales", "total sales", "revenue", "sales", "amount", "total_amount", "net_sales", "gross_sales", "subtotal", "price"],
    "quantity": ["quantity", "qty", "units_sold", "units", "count", "volume"],
    "profit": ["profit", "net_profit", "margin_amount", "gross_profit", "earnings"],
    "cost": ["cost_amount", "cost amount", "total_cost", "cost", "cogs", "expense"],
    "order_id": ["order_id", "order id", "invoice_id", "invoice id", "invoice_no", "transaction_id", "order_number", "receipt_id"],
    "customer_id": ["customer_id", "customer id", "cust_id", "client_id", "buyer_id", "user_id", "account_id", "customer_name", "customer name"],
    "product": ["product_name", "product name", "item_name", "item name", "sku_name", "product", "item", "description", "title", "product_id"],
}

CURRENCY_CLEAN_RE = re.compile(r"[\$€£₹,\s]")


def get_file_extension(filename: str) -> str:
    """Return lowercase file extension including leading dot."""
    return Path(filename).suffix.lower()


def inspect_excel_sheets(file_bytes: bytes, ext: str) -> list[str]:
    """Return sheet names for an uploaded Excel workbook."""
    engine = "openpyxl" if ext == ".xlsx" else None
    with pd.ExcelFile(io.BytesIO(file_bytes), engine=engine) as xls:
        return list(xls.sheet_names)


def _detect_csv_delimiter(sample_text: str) -> str:
    """Auto-detect CSV delimiter from a text sample with sensible fallback."""
    try:
        dialect = csv.Sniffer().sniff(sample_text, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        counts = {d: sample_text.count(d) for d in [",", ";", "\t", "|"]}
        best = max(counts, key=counts.get)
        return best if counts[best] > 0 else ","


def read_uploaded_dataframe(
    file_bytes: bytes,
    filename: str,
    sheet_name: str | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read an uploaded CSV or Excel file into a raw DataFrame.

    Args:
        file_bytes: Raw file bytes.
        filename: Sanitized filename with extension.
        sheet_name: Optional Excel sheet name to load.

    Returns:
        Tuple of (raw_dataframe, load_metadata).
    """
    ext = get_file_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Allowed formats: .csv, .xlsx, .xls"
        )
    if len(file_bytes) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError("Uploaded file exceeds the maximum allowed size of 50 MB.")

    meta: dict[str, Any] = {"file_type": ext.lstrip("."), "sheets": [], "selected_sheet": None}

    if ext == ".csv":
        decoded_text = None
        used_encoding = None
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                decoded_text = file_bytes.decode(enc)
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue
        if decoded_text is None:
            raise ValueError("Could not decode CSV file with UTF-8 or Latin-1 encoding.")

        sample = "\n".join(decoded_text.splitlines()[:25])
        delimiter = _detect_csv_delimiter(sample)
        df = pd.read_csv(io.StringIO(decoded_text), sep=delimiter, low_memory=False)
        meta["encoding"] = used_encoding
        meta["delimiter"] = "\\t" if delimiter == "\t" else delimiter
    else:
        sheets = inspect_excel_sheets(file_bytes, ext)
        if not sheets:
            raise ValueError("Excel workbook contains no readable sheets.")
        meta["sheets"] = sheets
        selected = sheet_name if (sheet_name and sheet_name in sheets) else sheets[0]
        meta["selected_sheet"] = selected
        engine = "openpyxl" if ext == ".xlsx" else None
        df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=selected, engine=engine)

    if df.empty and len(df.columns) == 0:
        raise ValueError("The uploaded file contains no data or columns.")

    return df, meta


def _standardize_column_name(col: Any) -> str:
    """Trim whitespace and collapse internal spacing in column names."""
    name = str(col).replace("\ufeff", "").strip()
    name = re.sub(r"\s+", " ", name)
    return name if name else "Unnamed"


def _try_parse_numeric(series: pd.Series) -> tuple[pd.Series, bool]:
    """Attempt to convert a text column to numeric by stripping currency & separators."""
    non_null = series.dropna()
    if non_null.empty:
        return series, False

    raw_str = non_null.astype(str).str.strip()
    # Handle accounting negatives like (123.45)
    cleaned = raw_str.str.replace(r"^\((.+)\)$", r"-\1", regex=True)
    cleaned = cleaned.apply(lambda s: CURRENCY_CLEAN_RE.sub("", s))
    # Remove trailing % sign only if it looks numeric
    pct_mask = cleaned.str.endswith("%")
    if pct_mask.mean() > 0.8:
        cleaned = cleaned.str.rstrip("%")

    parsed = pd.to_numeric(cleaned, errors="coerce")
    success_ratio = float(parsed.notna().mean())
    if success_ratio >= 0.80:
        full_str = series.astype("string").str.strip()
        full_clean = full_str.str.replace(r"^\((.+)\)$", r"-\1", regex=True)
        full_clean = full_clean.apply(lambda s: CURRENCY_CLEAN_RE.sub("", s) if pd.notna(s) else np.nan)
        if pct_mask.mean() > 0.8:
            full_clean = full_clean.astype("string").str.rstrip("%")
        return pd.to_numeric(full_clean, errors="coerce"), True
    return series, False


def _try_parse_date(series: pd.Series, col_name: str) -> tuple[pd.Series, bool]:
    """Attempt to parse a column as datetime safely."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce"), True

    # Don't accidentally treat pure integer ID/year columns as dates
    if pd.api.types.is_numeric_dtype(series):
        return series, False

    non_null = series.dropna()
    if non_null.empty:
        return series, False

    sample = non_null.astype(str).str.strip().head(200)
    col_lower = col_name.lower()
    has_date_keyword = any(kw in col_lower for kw in ("date", "time", "day", "timestamp", "created", "updated"))

    # Require either a date-like column name or recognizable date separators
    has_date_chars = sample.str.contains(r"[-/]|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec", case=False, regex=True).mean() > 0.6
    if not (has_date_keyword or has_date_chars):
        return series, False

    parsed_sample = pd.to_datetime(sample, errors="coerce", format="mixed")
    if float(parsed_sample.notna().mean()) >= 0.80:
        parsed_full = pd.to_datetime(series, errors="coerce", format="mixed")
        return parsed_full, True
    return series, False


def _unify_text_casing(series: pd.Series) -> tuple[pd.Series, int]:
    """Trim text values and unify case variants to the most frequent spelling."""
    non_null_mask = series.notna()
    if not non_null_mask.any():
        return series, 0

    original = series.loc[non_null_mask].astype(str)
    trimmed = original.str.strip()
    lowered = trimmed.str.lower()

    # For each lowercase group, pick the most frequent trimmed representation
    canonical_map: dict[str, str] = {}
    for low_val, group in trimmed.groupby(lowered):
        counts = group.value_counts()
        canonical_map[low_val] = str(counts.index[0])

    unified = lowered.map(canonical_map)
    changed_count = int((original != unified).sum())

    result = series.copy().astype("object")
    result.loc[non_null_mask] = unified
    return result, changed_count


def clean_generic_dataframe(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean any uploaded tabular dataset without dropping non-duplicate valid rows.

    Returns:
        Tuple of (cleaned_df, cleaning_summary).
    """
    rows_before = int(len(raw_df))
    cols_before = int(raw_df.shape[1])

    # 1. Standardize column names & make unique if duplicates occur
    seen_names: dict[str, int] = {}
    new_cols: list[str] = []
    for col in raw_df.columns:
        base = _standardize_column_name(col)
        if base in seen_names:
            seen_names[base] += 1
            new_cols.append(f"{base}_{seen_names[base]}")
        else:
            seen_names[base] = 0
            new_cols.append(base)
    df = raw_df.copy()
    df.columns = new_cols

    # 2. Drop fully empty rows & columns
    empty_cols = [c for c in df.columns if df[c].isna().all() or (df[c].astype(str).str.strip() == "").all()]
    if empty_cols:
        df = df.drop(columns=empty_cols)
    empty_rows_mask = df.isna().all(axis=1)
    empty_rows_dropped = int(empty_rows_mask.sum())
    if empty_rows_dropped > 0:
        df = df.loc[~empty_rows_mask].copy()

    # 3. Record missing values per column before cleaning
    missing_before = {c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().sum() > 0}

    # 4. Remove exact duplicate rows
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        df = df.drop_duplicates().copy()

    # 5. Type conversions & text standardization
    converted_numeric: list[str] = []
    converted_dates: list[str] = []
    unified_text_cols: dict[str, int] = {}

    for col in df.columns:
        series = df[col]
        # Skip already-numeric columns except preserving dtype
        if pd.api.types.is_numeric_dtype(series):
            continue

        # Check dates first
        parsed_date, is_date = _try_parse_date(series, col)
        if is_date:
            df[col] = parsed_date
            converted_dates.append(col)
            continue

        # Check numeric conversion (currency, commas, etc.)
        parsed_num, is_num = _try_parse_numeric(series)
        if is_num:
            df[col] = parsed_num
            converted_numeric.append(col)
            continue

        # Otherwise treat as text: trim, unify casing, fill nulls with 'Unknown'
        unified, changed = _unify_text_casing(series)
        if changed > 0:
            unified_text_cols[col] = changed
        df[col] = unified.fillna("Unknown")

    df = df.reset_index(drop=True)
    missing_after = {c: int(df[c].isna().sum()) for c in df.columns if df[c].isna().sum() > 0}

    # Build readable dtype summary
    dtypes_map: dict[str, str] = {}
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            dtypes_map[col] = "date"
        elif pd.api.types.is_numeric_dtype(df[col]):
            dtypes_map[col] = "numeric"
        else:
            dtypes_map[col] = "text"

    summary = {
        "rows_before": rows_before,
        "rows_after": int(len(df)),
        "cols_before": cols_before,
        "cols_after": int(df.shape[1]),
        "empty_rows_dropped": empty_rows_dropped,
        "empty_cols_dropped": len(empty_cols),
        "empty_col_names": empty_cols,
        "duplicates_removed": dup_count,
        "converted_numeric": converted_numeric,
        "converted_dates": converted_dates,
        "unified_text_cols": unified_text_cols,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "dtypes": dtypes_map,
    }
    return df, summary


def _score_keyword_match(col_name: str, keywords: list[str]) -> int:
    """Return higher score for exact or stronger keyword match."""
    norm = re.sub(r"[^a-z0-9]+", "_", col_name.lower()).strip("_")
    best = 0
    for idx, kw in enumerate(keywords):
        kw_norm = re.sub(r"[^a-z0-9]+", "_", kw.lower()).strip("_")
        weight = len(keywords) - idx
        if norm == kw_norm:
            best = max(best, 100 + weight)
        elif kw_norm in norm:
            best = max(best, 50 + weight)
    return best


def detect_column_roles(df: pd.DataFrame) -> dict[str, Any]:
    """Automatically detect semantic column roles by keywords, dtype, and cardinality."""
    used: set[str] = set()
    mapping: dict[str, Any] = {
        "date": None,
        "amount": None,
        "quantity": None,
        "profit": None,
        "cost": None,
        "order_id": None,
        "customer_id": None,
        "product": None,
        "categories": [],
    }

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
    text_cols = [
        c for c in df.columns
        if not pd.api.types.is_numeric_dtype(df[c])
        and not pd.api.types.is_datetime64_any_dtype(df[c])
    ]

    def _pick_best(candidates: list[str], role: str) -> str | None:
        scored = []
        for col in candidates:
            if col in used:
                continue
            score = _score_keyword_match(col, ROLE_KEYWORDS[role])
            if score > 0:
                scored.append((score, col))
        if not scored:
            return None
        scored.sort(key=lambda t: t[0], reverse=True)
        chosen = scored[0][1]
        used.add(chosen)
        return chosen

    # 1. Date role
    mapping["date"] = _pick_best(date_cols, "date") or (date_cols[0] if date_cols else None)
    if mapping["date"]:
        used.add(mapping["date"])

    # 2. Numeric roles
    mapping["amount"] = _pick_best(numeric_cols, "amount")
    mapping["profit"] = _pick_best(numeric_cols, "profit")
    mapping["cost"] = _pick_best(numeric_cols, "cost")
    mapping["quantity"] = _pick_best(numeric_cols, "quantity")

    # 3. ID & Product roles (check all columns so numeric IDs can still match)
    mapping["order_id"] = _pick_best(list(df.columns), "order_id")
    mapping["customer_id"] = _pick_best(list(df.columns), "customer_id")
    mapping["product"] = _pick_best(text_cols, "product") or _pick_best(list(df.columns), "product")

    # 4. Category-type columns: text columns with 2..30 unique values (not already used as ID/product)
    categories: list[str] = []
    for col in text_cols:
        if col in used:
            continue
        nunique = int(df[col].nunique(dropna=True))
        if 2 <= nunique <= 30:
            categories.append(col)
    mapping["categories"] = categories

    return mapping


def get_preview_records(df: pd.DataFrame, max_rows: int = 10) -> list[dict[str, Any]]:
    """Return first N rows formatted cleanly for JSON preview."""
    if df.empty:
        return []
    import json
    head = df.head(max_rows).copy()
    for col in head.columns:
        if pd.api.types.is_datetime64_any_dtype(head[col]):
            head[col] = head[col].dt.strftime("%Y-%m-%d").fillna("")
    return json.loads(head.to_json(orient="records"))


def _apply_custom_filters(
    df: pd.DataFrame,
    mapping: dict[str, Any],
    filters: dict[str, list[Any] | None] | None,
) -> pd.DataFrame:
    """Filter generic DataFrame using Year, Month, and dynamic category slicers."""
    if not filters:
        return df.copy()
    mask = pd.Series(True, index=df.index)

    date_col = mapping.get("date")
    if date_col and date_col in df.columns and pd.api.types.is_datetime64_any_dtype(df[date_col]):
        years = filters.get("year")
        if years is not None:
            if len(years) == 0:
                return df.iloc[0:0].copy()
            mask &= df[date_col].dt.year.isin([int(y) for y in years])
        months = filters.get("month")
        if months is not None:
            if len(months) == 0:
                return df.iloc[0:0].copy()
            mask &= df[date_col].dt.strftime("%b").isin([str(m) for m in months])

    cat_filters = filters.get("categories") or {}
    for col, values in cat_filters.items():
        if values is not None and col in df.columns:
            if len(values) == 0:
                return df.iloc[0:0].copy()
            mask &= df[col].astype(str).isin([str(v) for v in values])

    return df.loc[mask].copy()


def get_custom_filter_options(df: pd.DataFrame, mapping: dict[str, Any]) -> dict[str, Any]:
    """Build filter options from the active mapping (Year, Month, up to 4 categories)."""
    years: list[int] = []
    months: list[str] = []
    date_col = mapping.get("date")
    if date_col and date_col in df.columns and pd.api.types.is_datetime64_any_dtype(df[date_col]):
        valid_dates = df[date_col].dropna()
        if not valid_dates.empty:
            years = sorted(int(y) for y in valid_dates.dt.year.unique().tolist())
            month_set = set(valid_dates.dt.strftime("%b").unique().tolist())
            months = [m for m in MONTH_ORDER if m in month_set]

    categories: dict[str, list[str]] = {}
    for col in (mapping.get("categories") or [])[:4]:
        if col in df.columns:
            categories[col] = sorted(str(v) for v in df[col].dropna().unique().tolist())

    return {
        "has_date": bool(date_col and years),
        "years": years,
        "months": months,
        "categories": categories,
        "total_rows": int(len(df)),
    }


def _safe_float(val: Any) -> float:
    """Convert numeric scalar safely to rounded float."""
    if val is None or pd.isna(val) or np.isinf(val):
        return 0.0
    return round(float(val), 2)


def compute_custom_dashboard(
    df: pd.DataFrame,
    mapping: dict[str, Any],
    filters: dict[str, list[Any] | None] | None = None,
) -> dict[str, Any]:
    """Compute KPIs, trends, category breakdowns, and top items for any dataset."""
    fdf = _apply_custom_filters(df, mapping, filters)
    skipped: list[str] = []

    date_col = mapping.get("date") if mapping.get("date") in df.columns else None
    amt_col = mapping.get("amount") if mapping.get("amount") in df.columns else None
    qty_col = mapping.get("quantity") if mapping.get("quantity") in df.columns else None
    prof_col = mapping.get("profit") if mapping.get("profit") in df.columns else None
    cost_col = mapping.get("cost") if mapping.get("cost") in df.columns else None
    oid_col = mapping.get("order_id") if mapping.get("order_id") in df.columns else None
    cid_col = mapping.get("customer_id") if mapping.get("customer_id") in df.columns else None
    prod_col = mapping.get("product") if mapping.get("product") in df.columns else None
    cat_cols = [c for c in (mapping.get("categories") or []) if c in df.columns]

    if not amt_col:
        skipped.append("Sales/Revenue KPIs and amount-based charts skipped (no Amount column mapped; showing row counts where applicable).")
    if not date_col:
        skipped.append("Yearly/Monthly trends and Year/Month filters skipped (no Date column mapped).")
    if not cid_col:
        skipped.append("Total Customers KPI skipped (no Customer ID column mapped).")
    if not prof_col:
        skipped.append("Total Profit and Profit Margin % KPIs skipped (no Profit column mapped).")
    if not prod_col and not cid_col:
        skipped.append("Top 10 Products/Customers chart skipped (no Product or Customer column mapped).")

    if fdf.empty:
        return {
            "empty": True,
            "message": "No rows match the current filter selection. Adjust a filter or click Reset.",
            "filtered_rows": 0,
            "total_rows": int(len(df)),
            "kpis": {},
            "trends": {"monthly": [], "yearly": []},
            "breakdowns": [],
            "top_items": {"title": None, "metric_label": None, "items": []},
            "skipped_analyses": skipped,
        }

    metric_label = "Sales" if amt_col else "Row Count"
    total_sales = _safe_float(fdf[amt_col].sum()) if amt_col else None
    total_orders = int(fdf[oid_col].nunique(dropna=True)) if oid_col else int(len(fdf))
    total_customers = int(fdf[cid_col].nunique(dropna=True)) if cid_col else None
    aov = _safe_float(total_sales / total_orders) if (total_sales is not None and total_orders > 0) else None
    total_profit = _safe_float(fdf[prof_col].sum()) if prof_col else None
    profit_margin = _safe_float((total_profit / total_sales) * 100.0) if (total_profit is not None and total_sales and total_sales != 0) else None
    total_qty = _safe_float(fdf[qty_col].sum()) if qty_col else None
    total_cost = _safe_float(fdf[cost_col].sum()) if cost_col else None

    kpis = {
        "total_sales": total_sales,
        "total_orders": total_orders,
        "orders_source": f"Distinct {oid_col}" if oid_col else "Row count",
        "total_customers": total_customers,
        "aov": aov,
        "total_profit": total_profit,
        "profit_margin_pct": profit_margin,
        "total_quantity": total_qty,
        "total_cost": total_cost,
        "row_count": int(len(fdf)),
    }

    # Trends
    monthly_rows: list[dict[str, Any]] = []
    yearly_rows: list[dict[str, Any]] = []
    if date_col and pd.api.types.is_datetime64_any_dtype(fdf[date_col]):
        dated = fdf.dropna(subset=[date_col]).copy()
        if not dated.empty:
            dated["_year"] = dated[date_col].dt.year.astype(int)
            dated["_month_num"] = dated[date_col].dt.month.astype(int)
            dated["_ym"] = dated[date_col].dt.strftime("%Y-%m")

            val_series = dated[amt_col] if amt_col else pd.Series(1, index=dated.index)
            dated["_val"] = val_series

            mo_grp = dated.groupby(["_ym", "_year", "_month_num"])["_val"].sum().reset_index().sort_values(["_year", "_month_num"])
            mo_grp["growth_pct"] = mo_grp["_val"].pct_change() * 100.0
            for _, row in mo_grp.iterrows():
                monthly_rows.append({
                    "label": str(row["_ym"]),
                    "value": _safe_float(row["_val"]),
                    "growth_pct": None if pd.isna(row["growth_pct"]) or np.isinf(row["growth_pct"]) else round(float(row["growth_pct"]), 2),
                })

            yr_grp = dated.groupby("_year")["_val"].sum().reset_index().sort_values("_year")
            yr_grp["growth_pct"] = yr_grp["_val"].pct_change() * 100.0
            for _, row in yr_grp.iterrows():
                yearly_rows.append({
                    "label": str(int(row["_year"])),
                    "value": _safe_float(row["_val"]),
                    "growth_pct": None if pd.isna(row["growth_pct"]) or np.isinf(row["growth_pct"]) else round(float(row["growth_pct"]), 2),
                })

    # Category Breakdowns
    breakdowns: list[dict[str, Any]] = []
    for col in cat_cols:
        if amt_col:
            grp = fdf.groupby(col, dropna=False)[amt_col].sum().reset_index().rename(columns={amt_col: "value"})
        else:
            grp = fdf.groupby(col, dropna=False).size().reset_index(name="value")
        grp = grp.sort_values("value", ascending=False).reset_index(drop=True)
        total_val = float(grp["value"].sum())
        items = []
        for _, row in grp.iterrows():
            v = float(row["value"])
            items.append({
                "label": str(row[col]),
                "value": _safe_float(v),
                "share_pct": _safe_float((v / total_val) * 100.0) if total_val > 0 else 0.0,
            })
        breakdowns.append({
            "column": col,
            "metric_label": metric_label,
            "items": items,
        })

    # Top 10 Products (fallback to Customers)
    top_title = None
    top_items: list[dict[str, Any]] = []
    target_col = prod_col or cid_col
    if target_col:
        top_title = f"Top 10 by {target_col}"
        if amt_col:
            grp = fdf.groupby(target_col, dropna=False)[amt_col].sum().reset_index().rename(columns={amt_col: "value"})
        else:
            grp = fdf.groupby(target_col, dropna=False).size().reset_index(name="value")
        grp = grp.sort_values("value", ascending=False).head(10).reset_index(drop=True)
        total_val = float(fdf[amt_col].sum()) if amt_col else float(len(fdf))
        for idx, row in grp.iterrows():
            v = float(row["value"])
            top_items.append({
                "rank": idx + 1,
                "label": str(row[target_col]),
                "value": _safe_float(v),
                "share_pct": _safe_float((v / total_val) * 100.0) if total_val > 0 else 0.0,
            })

    return {
        "empty": False,
        "filtered_rows": int(len(fdf)),
        "total_rows": int(len(df)),
        "metric_label": metric_label,
        "is_currency": bool(amt_col),
        "kpis": kpis,
        "trends": {"monthly": monthly_rows, "yearly": yearly_rows},
        "breakdowns": breakdowns,
        "top_items": {"title": top_title, "metric_label": metric_label, "items": top_items},
        "skipped_analyses": skipped,
    }


def generate_custom_answers(
    dashboard_data: dict[str, Any],
    filename: str,
) -> dict[str, Any]:
    """Generate plain-English Q&A, 5–8 insights, summary paragraph, and Markdown export."""
    if dashboard_data.get("empty"):
        return {
            "summary": "No data matches the current filters. Adjust filters to generate insights.",
            "answers": [],
            "insights": [],
            "markdown": "# Analysis Answers\n\nNo matching rows under current filters.\n",
        }

    k = dashboard_data["kpis"]
    is_curr = dashboard_data["is_currency"]
    fmt = (lambda v: f"${v:,.2f}") if is_curr else (lambda v: f"{v:,.0f}")
    metric_word = "sales" if is_curr else "records"

    answers: list[dict[str, str]] = []
    insights: list[str] = []

    if k["total_sales"] is not None:
        answers.append({
            "question": "What is the total sales generated?",
            "answer": f"Total sales generated is {fmt(k['total_sales'])} across {k['row_count']:,} rows.",
        })
    answers.append({
        "question": "How many orders were placed?",
        "answer": f"{k['total_orders']:,} orders were placed ({k['orders_source']}).",
    })
    if k["total_customers"] is not None:
        answers.append({
            "question": "How many unique customers are in the dataset?",
            "answer": f"There are {k['total_customers']:,} unique customers.",
        })
    if k["aov"] is not None:
        answers.append({
            "question": "What is the Average Order Value (AOV)?",
            "answer": f"Average Order Value is ${k['aov']:,.2f} per order.",
        })
    if k["total_profit"] is not None:
        margin_txt = f" ({k['profit_margin_pct']:.2f}% profit margin)" if k["profit_margin_pct"] is not None else ""
        answers.append({
            "question": "What is the total profit?",
            "answer": f"Total profit is ${k['total_profit']:,.2f}{margin_txt}.",
        })
        insights.append(f"Overall profitability stands at ${k['total_profit']:,.2f}{margin_txt}.")

    # Category answers & insights
    for bd in dashboard_data["breakdowns"]:
        items = bd["items"]
        if not items:
            continue
        col = bd["column"]
        top = items[0]
        bottom = items[-1]
        answers.append({
            "question": f"Which {col} generates the most {metric_word}?",
            "answer": (
                f"{top['label']} leads with {fmt(top['value'])} ({top['share_pct']:.2f}% share). "
                f"Weakest is {bottom['label']} with {fmt(bottom['value'])} ({bottom['share_pct']:.2f}% share)."
            ),
        })
        if len(insights) < 8:
            insights.append(
                f"In '{col}', '{top['label']}' drives {top['share_pct']:.2f}% of total {metric_word} "
                f"({fmt(top['value'])}), outperforming '{bottom['label']}' ({fmt(bottom['value'])})."
            )

    # Trend answers & insights
    monthly = dashboard_data["trends"]["monthly"]
    yearly = dashboard_data["trends"]["yearly"]
    if monthly:
        best_mo = max(monthly, key=lambda r: r["value"])
        worst_mo = min(monthly, key=lambda r: r["value"])
        answers.append({
            "question": "Which month performed best and worst?",
            "answer": (
                f"Best month: {best_mo['label']} ({fmt(best_mo['value'])}). "
                f"Worst month: {worst_mo['label']} ({fmt(worst_mo['value'])})."
            ),
        })
        if len(insights) < 8:
            insights.append(
                f"Peak monthly {metric_word} occurred in {best_mo['label']} ({fmt(best_mo['value'])}), "
                f"while the lowest month was {worst_mo['label']} ({fmt(worst_mo['value'])})."
            )
    if yearly:
        best_yr = max(yearly, key=lambda r: r["value"])
        first_yr, last_yr = yearly[0], yearly[-1]
        overall_growth = (
            ((last_yr["value"] - first_yr["value"]) / first_yr["value"]) * 100.0
            if len(yearly) > 1 and first_yr["value"] != 0
            else None
        )
        growth_txt = (
            f" Overall change from {first_yr['label']} to {last_yr['label']}: {overall_growth:+.2f}%."
            if overall_growth is not None
            else ""
        )
        answers.append({
            "question": "Which year was the strongest and what was the overall growth?",
            "answer": f"Best year: {best_yr['label']} ({fmt(best_yr['value'])}).{growth_txt}",
        })
        if overall_growth is not None and len(insights) < 8:
            direction = "grew" if overall_growth >= 0 else "declined"
            insights.append(
                f"Across {first_yr['label']}–{last_yr['label']}, annual {metric_word} {direction} by "
                f"{abs(overall_growth):.2f}% (from {fmt(first_yr['value'])} to {fmt(last_yr['value'])})."
            )

    # Top items insight
    top_items = dashboard_data["top_items"]["items"]
    if top_items:
        leader = top_items[0]
        if len(insights) < 8:
            insights.append(
                f"Top performer in {dashboard_data['top_items']['title']} is '{leader['label']}' "
                f"at {fmt(leader['value'])} ({leader['share_pct']:.2f}% of total)."
            )

    # Ensure at least 5 concise data-driven insights when available
    if len(insights) < 5:
        insights.append(f"The active dataset view analyzes {dashboard_data['filtered_rows']:,} of {dashboard_data['total_rows']:,} cleaned rows.")
    if len(insights) < 5 and k["aov"] is not None:
        insights.append(f"Average order value across {k['total_orders']:,} orders is ${k['aov']:,.2f}.")

    summary_parts = [f"Analysis of '{filename}' covers {dashboard_data['filtered_rows']:,} rows"]
    if k["total_sales"] is not None:
        summary_parts.append(f"totaling {fmt(k['total_sales'])} in sales across {k['total_orders']:,} orders")
    if k["total_customers"] is not None:
        summary_parts.append(f"and {k['total_customers']:,} unique customers")
    summary = ", ".join(summary_parts) + "."
    if dashboard_data["breakdowns"]:
        lead_bd = dashboard_data["breakdowns"][0]
        if lead_bd["items"]:
            summary += f" By {lead_bd['column']}, '{lead_bd['items'][0]['label']}' is the leading contributor at {lead_bd['items'][0]['share_pct']:.2f}% share."

    # Markdown document
    md_lines = [
        f"# Automated Insights & Answers — {filename}",
        "",
        "## Executive Summary",
        summary,
        "",
        "## Key Questions & Answers",
        "",
    ]
    for qa in answers:
        md_lines.append(f"- **{qa['question']}** {qa['answer']}")

    md_lines.extend(["", "## Key Insights", ""])
    for idx, ins in enumerate(insights, start=1):
        md_lines.append(f"{idx}. {ins}")

    if top_items:
        md_lines.extend(["", f"## {dashboard_data['top_items']['title']}", ""])
        md_lines.append(f"| Rank | Name | {dashboard_data['top_items']['metric_label']} | Share % |")
        md_lines.append("|---|---|---|---|")
        for item in top_items:
            md_lines.append(f"| {item['rank']} | {item['label']} | {fmt(item['value'])} | {item['share_pct']:.2f}% |")

    if dashboard_data["skipped_analyses"]:
        md_lines.extend(["", "## Skipped Analyses", ""])
        for s in dashboard_data["skipped_analyses"]:
            md_lines.append(f"- {s}")

    return {
        "summary": summary,
        "answers": answers,
        "insights": insights[:8],
        "markdown": "\n".join(md_lines) + "\n",
    }

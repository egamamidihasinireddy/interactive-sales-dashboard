"""Data loading, automatic column detection, cleaning, and KPI calculations.

Designed to automatically load the project's CSV or Excel dataset, clean
missing values and duplicate records, map common business column names,
and calculate KPI metrics directly from the actual data.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import pandas as pd

# Supported dataset file extensions in priority search order
SUPPORTED_EXTENSIONS = (".xlsx", ".xls", ".csv")

# Ordered month names used across filters and charts
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Flexible alias mapping so the dashboard works with Superstore and similar datasets
COLUMN_ALIASES: dict[str, list[str]] = {
    "row_id": ["row id", "rowid", "row_id", "index"],
    "order_id": ["order id", "orderid", "order_id", "invoice id", "transaction id", "order number"],
    "order_date": ["order date", "orderdate", "order_date", "date", "sale date", "sales date", "invoice date"],
    "ship_date": ["ship date", "shipdate", "ship_date", "delivery date"],
    "sales": ["sales", "revenue", "total sales", "amount", "sales amount", "total amount", "net sales"],
    "profit": ["profit", "net profit", "gross profit", "margin amount", "earnings"],
    "quantity": ["quantity", "qty", "units", "units sold", "quantity sold", "count"],
    "discount": ["discount", "discount rate", "discount %"],
    "category": ["category", "product category", "item category", "dept", "department"],
    "subcategory": ["sub-category", "subcategory", "sub category", "product subcategory", "sub_category"],
    "product": ["product name", "product", "item name", "item", "sku name", "description"],
    "region": ["region", "sales region", "area", "territory", "zone"],
    "state": ["state/province", "state", "province"],
    "city": ["city", "town"],
    "country": ["country/region", "country"],
    "customer": ["customer name", "customer", "client name", "client"],
    "segment": ["segment", "customer segment", "market segment"],
    "postal_code": ["postal code", "zip", "zip code", "zipcode", "postcode"],
}


def find_dataset_file(project_dir: Path | None = None) -> Path | None:
    """Automatically locate a CSV or Excel dataset in ``data/`` or project root."""
    base_dir = Path(project_dir) if project_dir else Path(__file__).resolve().parent.parent
    search_dirs = [base_dir / "data", base_dir]

    for directory in search_dirs:
        if not directory.exists():
            continue
        candidates = sorted(
            p for p in directory.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS and not p.name.startswith("~$")
        )
        if candidates:
            return candidates[0]
    return None


def _read_raw_file(file_path: Path) -> tuple[pd.DataFrame, str]:
    """Read a CSV or Excel file, preferring an 'Orders' sheet when present."""
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(file_path)
        return df, "CSV"

    if suffix == ".xls":
        # Suppress pandas deprecation warning for xlrd on legacy .xls files
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            excel = pd.ExcelFile(file_path, engine="xlrd")
            sheet_name = _pick_best_sheet(excel.sheet_names)
            df = pd.read_excel(excel, sheet_name=sheet_name)
        return df, sheet_name

    # Modern .xlsx / Excel formats
    excel = pd.ExcelFile(file_path, engine="openpyxl")
    sheet_name = _pick_best_sheet(excel.sheet_names)
    df = pd.read_excel(excel, sheet_name=sheet_name)
    return df, sheet_name


def _pick_best_sheet(sheet_names: list[str]) -> str:
    """Select the primary transactions sheet (prefers 'Orders' or 'Sales')."""
    preferred = ("orders", "sales", "data", "transactions", "sheet1")
    lower_map = {name.lower().strip(): name for name in sheet_names}
    for target in preferred:
        if target in lower_map:
            return lower_map[target]
    return sheet_names[0]


def detect_columns(df: pd.DataFrame) -> dict[str, str | None]:
    """Match dataset columns to canonical dashboard roles using flexible aliases."""
    normalized = {col: str(col).strip().lower() for col in df.columns}
    col_map: dict[str, str | None] = {}

    for role, aliases in COLUMN_ALIASES.items():
        matched: str | None = None
        # First pass: exact normalized match
        for alias in aliases:
            for col, norm_col in normalized.items():
                if norm_col == alias:
                    matched = col
                    break
            if matched is not None:
                break
        col_map[role] = matched

    return col_map


def clean_dataset(df: pd.DataFrame, col_map: dict[str, str | None]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean missing values, duplicate rows, whitespace, and data types.

    Returns the cleaned DataFrame and a summary dictionary describing the
    exact cleaning actions performed.
    """
    cleaned = df.copy()
    cleaned.columns = [str(c).strip() for c in cleaned.columns]

    # Re-map after trimming column names
    col_map = detect_columns(cleaned)

    raw_rows = len(cleaned)
    raw_nulls = int(cleaned.isna().sum().sum())

    # 1. Strip whitespace in string/object text columns and convert postal codes to str
    postal_col = col_map.get("postal_code")
    if postal_col and postal_col in cleaned.columns:
        cleaned[postal_col] = cleaned[postal_col].astype(str).str.strip().replace({"nan": "", "None": ""})

    for col in cleaned.columns:
        if col == postal_col:
            continue
        if pd.api.types.is_string_dtype(cleaned[col]) or cleaned[col].dtype == "object":
            # Only normalize columns that don't hold mixed numeric/datetime objects
            if cleaned[col].dropna().map(lambda v: isinstance(v, str)).all():
                cleaned[col] = cleaned[col].astype("string").str.strip()

    # 2. Remove exact duplicate rows
    exact_dupes = int(cleaned.duplicated().sum())
    if exact_dupes > 0:
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)

    # 3. Remove duplicate transaction lines ignoring Row ID (e.g., identical order lines)
    row_id_col = col_map.get("row_id")
    subset_cols = [c for c in cleaned.columns if c != row_id_col]
    business_dupes = int(cleaned.duplicated(subset=subset_cols).sum())
    if business_dupes > 0:
        cleaned = cleaned.drop_duplicates(subset=subset_cols, keep="first").reset_index(drop=True)

    # 4. Convert numeric columns safely
    for role in ("sales", "profit", "quantity", "discount"):
        col = col_map.get(role)
        if col and col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # 5. Drop rows missing essential Sales values (cannot analyze sales without an amount)
    sales_col = col_map.get("sales")
    dropped_missing_sales = 0
    if sales_col and sales_col in cleaned.columns:
        before = len(cleaned)
        cleaned = cleaned.dropna(subset=[sales_col]).reset_index(drop=True)
        dropped_missing_sales = before - len(cleaned)

    # 6. Fill missing optional numeric values with 0
    filled_numeric_nulls = 0
    for role in ("profit", "quantity", "discount"):
        col = col_map.get(role)
        if col and col in cleaned.columns:
            null_count = int(cleaned[col].isna().sum())
            if null_count > 0:
                cleaned[col] = cleaned[col].fillna(0)
                filled_numeric_nulls += null_count

    # 7. Fill missing categorical text columns with 'Unknown'
    filled_text_nulls = 0
    for role in ("category", "subcategory", "product", "region", "state", "city", "country", "customer", "segment"):
        col = col_map.get(role)
        if col and col in cleaned.columns:
            null_count = int(cleaned[col].isna().sum())
            if null_count > 0:
                cleaned[col] = cleaned[col].fillna("Unknown")
                filled_text_nulls += null_count

    # 8. Parse date columns and derive Year / Month helper columns
    date_col = col_map.get("order_date")
    dropped_invalid_dates = 0
    if date_col and date_col in cleaned.columns:
        cleaned[date_col] = pd.to_datetime(cleaned[date_col], errors="coerce")
        before = len(cleaned)
        cleaned = cleaned.dropna(subset=[date_col]).reset_index(drop=True)
        dropped_invalid_dates = before - len(cleaned)

        cleaned["_year"] = cleaned[date_col].dt.year.astype(int)
        cleaned["_month_num"] = cleaned[date_col].dt.month.astype(int)
        cleaned["_month_name"] = cleaned[date_col].dt.strftime("%B")
        cleaned["_year_month"] = cleaned[date_col].dt.to_period("M").dt.to_timestamp()

    ship_col = col_map.get("ship_date")
    if ship_col and ship_col in cleaned.columns:
        cleaned[ship_col] = pd.to_datetime(cleaned[ship_col], errors="coerce")

    quality_report = {
        "raw_rows": raw_rows,
        "clean_rows": len(cleaned),
        "raw_nulls": raw_nulls,
        "exact_duplicates_removed": exact_dupes,
        "business_duplicates_removed": business_dupes,
        "total_duplicates_removed": exact_dupes + business_dupes,
        "dropped_missing_sales": dropped_missing_sales,
        "dropped_invalid_dates": dropped_invalid_dates,
        "filled_numeric_nulls": filled_numeric_nulls,
        "filled_text_nulls": filled_text_nulls,
    }
    return cleaned, quality_report


def load_and_prepare_data(file_path: str | Path | None = None) -> tuple[pd.DataFrame, dict[str, str | None], dict[str, Any]]:
    """Load, detect columns, and clean the sales dataset."""
    if file_path is None:
        resolved = find_dataset_file()
    else:
        candidate = Path(file_path)
        resolved = find_dataset_file(candidate) if candidate.is_dir() else candidate
    if resolved is None or not resolved.exists():
        raise FileNotFoundError(
            "No CSV or Excel dataset found. Place a .csv, .xlsx, or .xls file inside the 'data/' folder."
        )

    raw_df, sheet_name = _read_raw_file(resolved)
    col_map = detect_columns(raw_df)
    cleaned_df, quality_report = clean_dataset(raw_df, col_map)

    # Re-detect after column trimming so callers always receive exact column names
    final_col_map = detect_columns(cleaned_df)
    quality_report["file_name"] = resolved.name
    quality_report["sheet_name"] = sheet_name
    quality_report["file_path"] = str(resolved)
    return cleaned_df, final_col_map, quality_report


def apply_filters(
    df: pd.DataFrame,
    col_map: dict[str, str | None],
    years: list[int] | None = None,
    months: list[str] | None = None,
    regions: list[str] | None = None,
    categories: list[str] | None = None,
    subcategories: list[str] | None = None,
    search_query: str = "",
) -> pd.DataFrame:
    """Filter the dataset using slicer selections and an optional search term."""
    filtered = df

    if years and "_year" in filtered.columns:
        filtered = filtered[filtered["_year"].isin(years)]

    if months and "_month_name" in filtered.columns:
        filtered = filtered[filtered["_month_name"].isin(months)]

    region_col = col_map.get("region")
    if regions and region_col and region_col in filtered.columns:
        filtered = filtered[filtered[region_col].isin(regions)]

    cat_col = col_map.get("category")
    if categories and cat_col and cat_col in filtered.columns:
        filtered = filtered[filtered[cat_col].isin(categories)]

    sub_col = col_map.get("subcategory")
    if subcategories and sub_col and sub_col in filtered.columns:
        filtered = filtered[filtered[sub_col].isin(subcategories)]

    query = search_query.strip().lower()
    if query:
        search_roles = ("product", "category", "subcategory", "order_id", "customer", "city", "state", "region")
        search_cols = [col_map[r] for r in search_roles if col_map.get(r) and col_map[r] in filtered.columns]
        if search_cols:
            mask = pd.Series(False, index=filtered.index)
            for col in search_cols:
                mask = mask | filtered[col].astype(str).str.lower().str.contains(query, regex=False, na=False)
            filtered = filtered[mask]

    return filtered


def calculate_kpis(df: pd.DataFrame, col_map: dict[str, str | None]) -> dict[str, float | int | None]:
    """Compute core sales KPIs from the currently filtered DataFrame."""
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    order_col = col_map.get("order_id")
    qty_col = col_map.get("quantity")

    total_sales = float(df[sales_col].sum()) if sales_col and sales_col in df.columns else 0.0
    total_profit = float(df[profit_col].sum()) if profit_col and profit_col in df.columns else None

    if order_col and order_col in df.columns:
        total_orders = int(df[order_col].nunique())
    else:
        total_orders = int(len(df))

    total_quantity = int(df[qty_col].sum()) if qty_col and qty_col in df.columns else None
    avg_order_value = (total_sales / total_orders) if total_orders > 0 else 0.0
    profit_margin = ((total_profit / total_sales) * 100.0) if (total_profit is not None and total_sales != 0) else None

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "total_quantity": total_quantity,
        "avg_order_value": avg_order_value,
        "profit_margin": profit_margin,
        "row_count": int(len(df)),
    }


def format_currency(value: float | None, decimals: int = 0) -> str:
    """Format a number as USD currency (e.g., $1,234,567 or -$450)."""
    if value is None:
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.{decimals}f}"


def format_compact_currency(value: float | None) -> str:
    """Format large currency numbers compactly (e.g., $2.33M, $412.5K)."""
    if value is None:
        return "N/A"
    sign = "-" if value < 0 else ""
    abs_val = abs(value)
    if abs_val >= 1_000_000:
        return f"{sign}${abs_val / 1_000_000:.2f}M"
    if abs_val >= 1_000:
        return f"{sign}${abs_val / 1_000:.1f}K"
    return f"{sign}${abs_val:,.0f}"


def build_product_summary(df: pd.DataFrame, col_map: dict[str, str | None]) -> pd.DataFrame:
    """Aggregate product-level metrics for the searchable product table."""
    prod_col = col_map.get("product")
    sales_col = col_map.get("sales")
    if not prod_col or not sales_col or df.empty:
        return pd.DataFrame()

    group_cols = [prod_col]
    for role in ("category", "subcategory"):
        c = col_map.get(role)
        if c and c in df.columns:
            group_cols.append(c)

    agg_spec: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    profit_col = col_map.get("profit")
    if profit_col and profit_col in df.columns:
        agg_spec["Profit"] = (profit_col, "sum")
    qty_col = col_map.get("quantity")
    if qty_col and qty_col in df.columns:
        agg_spec["Quantity"] = (qty_col, "sum")
    order_col = col_map.get("order_id")
    if order_col and order_col in df.columns:
        agg_spec["Orders"] = (order_col, "nunique")
    else:
        agg_spec["Orders"] = (sales_col, "count")

    summary = df.groupby(group_cols, observed=True, as_index=False).agg(**agg_spec)
    if "Profit" in summary.columns:
        summary["Profit Margin %"] = (summary["Profit"] / summary["Sales"].replace(0, pd.NA) * 100).fillna(0.0)
    summary = summary.sort_values("Sales", ascending=False).reset_index(drop=True)
    return summary

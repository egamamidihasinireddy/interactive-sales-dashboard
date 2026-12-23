"""Interactive Sales Performance Dashboard built with Streamlit and Plotly.

Run locally with:
    python -m streamlit run app.py
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.charts import (
    create_category_bar_chart,
    create_category_donut_chart,
    create_category_region_stacked_chart,
    create_monthly_sales_chart,
    create_regional_sales_chart,
    create_sales_trend_chart,
    create_top_products_chart,
)
from src.data_loader import (
    MONTH_NAMES,
    apply_filters,
    build_product_summary,
    calculate_kpis,
    format_compact_currency,
    format_currency,
    load_and_prepare_data,
)
from src.insights import generate_business_insights

# ---------------------------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Interactive Sales Performance Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
    /* Light Power BI-inspired canvas */
    .stApp {
        background-color: #F4F6FB;
    }
    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2.5rem;
        max-width: 1440px;
    }

    /* Hide Streamlit default chrome clutter */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Header Banner */
    .hero-banner {
        background: linear-gradient(120deg, #1E3A8A 0%, #4F46E5 55%, #7C3AED 100%);
        border-radius: 18px;
        padding: 1.45rem 1.8rem;
        margin-bottom: 1rem;
        color: #FFFFFF;
        box-shadow: 0 8px 24px rgba(79, 70, 229, 0.16);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 0.92rem;
        color: rgba(255, 255, 255, 0.88);
        margin: 0.25rem 0 0 0;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        border-radius: 999px;
        padding: 0.42rem 0.95rem;
        font-size: 0.82rem;
        font-weight: 500;
        color: #FFFFFF;
        white-space: nowrap;
    }

    /* Rounded KPI Cards */
    .kpi-card {
        background: #FFFFFF;
        border-radius: 16px;
        padding: 1.05rem 1.15rem;
        border: 1px solid #E2E8F0;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
        position: relative;
        overflow: hidden;
        height: 100%;
    }
    .kpi-card::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 4px;
        background: linear-gradient(90deg, #2563EB, #7C3AED);
    }
    .kpi-card.purple::before {
        background: linear-gradient(90deg, #7C3AED, #A78BFA);
    }
    .kpi-card.indigo::before {
        background: linear-gradient(90deg, #4F46E5, #2563EB);
    }
    .kpi-card.negative::before {
        background: linear-gradient(90deg, #DC2626, #F87171);
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.2;
        margin-bottom: 0.2rem;
    }
    .kpi-value.negative {
        color: #DC2626;
    }
    .kpi-sub {
        font-size: 0.77rem;
        color: #64748B;
    }

    /* Section Headings */
    .section-heading {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.6rem 0 0.5rem 0;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }

    /* Insight Cards */
    .insight-card {
        background: #FFFFFF;
        border-radius: 14px;
        padding: 0.95rem 1.05rem;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #2563EB;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .insight-card.purple { border-left-color: #7C3AED; }
    .insight-card.slate { border-left-color: #64748B; }
    .insight-card.positive { border-left-color: #059669; }
    .insight-card.negative { border-left-color: #DC2626; }
    .insight-label {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.28rem;
    }
    .insight-value {
        font-size: 1.05rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.18rem;
        line-height: 1.3;
    }
    .insight-detail {
        font-size: 0.82rem;
        color: #475569;
    }

    /* Recommendations Box */
    .rec-box {
        background: linear-gradient(135deg, #EEF2FF 0%, #F5F3FF 100%);
        border: 1px solid #C7D2FE;
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        margin-top: 0.85rem;
    }
    .rec-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #3730A3;
        margin-bottom: 0.5rem;
    }
    .rec-list {
        margin: 0;
        padding-left: 1.2rem;
        color: #1E293B;
        font-size: 0.9rem;
        line-height: 1.6;
    }
    .rec-list li {
        margin-bottom: 0.25rem;
    }

    /* White rounded card containers for filter bar & charts */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border-radius: 16px !important;
        border-color: #E2E8F0 !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }

    /* Active click-filter pill strip */
    .filter-pill {
        display: inline-block;
        background: #EEF2FF;
        color: #3730A3;
        border: 1px solid #C7D2FE;
        border-radius: 999px;
        padding: 0.22rem 0.72rem;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 0.45rem;
    }
    .filter-hint {
        font-size: 0.8rem;
        color: #64748B;
    }

    /* Polished buttons */
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px;
        font-weight: 600;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached Data Loader
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and cleaning dataset...")
def get_cleaned_data() -> tuple[pd.DataFrame, dict[str, str | None], dict[str, Any]]:
    """Cache the loaded and cleaned dataset for snappy interactive filtering."""
    return load_and_prepare_data(Path(__file__).resolve().parent)


# ---------------------------------------------------------------------------
# Session State Helpers for Filters & Click-to-Filter Charts
# ---------------------------------------------------------------------------
def init_session_state() -> None:
    """Initialize filter and chart click-selection state keys once."""
    defaults: dict[str, Any] = {
        "filter_years": [],
        "filter_months": [],
        "filter_regions": [],
        "filter_categories": [],
        "filter_subcategories": [],
        "table_search": "",
        "chart_category_filter": None,
        "chart_region_filter": None,
        "last_click_cat_bar": None,
        "last_click_cat_donut": None,
        "last_click_region_bar": None,
        "chart_reset_version": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_all_filters() -> None:
    """Clear all slicer dropdowns, search input, and chart click-filters."""
    st.session_state["filter_years"] = []
    st.session_state["filter_months"] = []
    st.session_state["filter_regions"] = []
    st.session_state["filter_categories"] = []
    st.session_state["filter_subcategories"] = []
    st.session_state["table_search"] = ""
    st.session_state["chart_category_filter"] = None
    st.session_state["chart_region_filter"] = None
    st.session_state["last_click_cat_bar"] = None
    st.session_state["last_click_cat_donut"] = None
    st.session_state["last_click_region_bar"] = None
    # Increment version to clear lingering visual selection inside Plotly charts
    st.session_state["chart_reset_version"] += 1


def extract_clicked_label(event: Any) -> str | None:
    """Extract the clicked bar/slice label from a Streamlit Plotly selection event."""
    if not event or not hasattr(event, "selection"):
        return None
    points = event.selection.get("points", []) if isinstance(event.selection, dict) else getattr(event.selection, "points", [])
    if not points:
        return None
    first = points[0]
    label = first.get("label") or first.get("x")
    return str(label) if label is not None else None


def handle_click_filter(event: Any, last_key: str, target_filter_key: str) -> None:
    """Toggle a dashboard filter when the user clicks a new bar or donut slice."""
    clicked = extract_clicked_label(event)
    if clicked != st.session_state[last_key]:
        st.session_state[last_key] = clicked
        if clicked is None:
            st.session_state[target_filter_key] = None
        elif st.session_state[target_filter_key] == clicked:
            st.session_state[target_filter_key] = None
        else:
            st.session_state[target_filter_key] = clicked
        st.rerun()


def render_kpi_card(label: str, value: str, subtext: str, variant: str = "blue", negative: bool = False) -> None:
    """Render one rounded Power BI-style KPI card."""
    card_class = "kpi-card negative" if negative else f"kpi-card {variant}"
    val_class = "kpi-value negative" if negative else "kpi-value"
    st.markdown(
        f"""
        <div class="{card_class}">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="{val_class}">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
def main() -> None:
    init_session_state()

    try:
        raw_df, col_map, quality = get_cleaned_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()
    except Exception as exc:
        st.error(f"Could not load the dataset: {exc}")
        st.stop()

    date_col = col_map.get("order_date")
    region_col = col_map.get("region")
    cat_col = col_map.get("category")
    sub_col = col_map.get("subcategory")
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    qty_col = col_map.get("quantity")

    # Build date range label for header badge
    date_range_label = ""
    if date_col and date_col in raw_df.columns and not raw_df.empty:
        min_dt = raw_df[date_col].min().strftime("%b %Y")
        max_dt = raw_df[date_col].max().strftime("%b %Y")
        date_range_label = f" · {min_dt} – {max_dt}"

    # ---- Top Banner ----
    st.markdown(
        f"""
        <div class="hero-banner">
            <div>
                <div class="hero-title">📊 Interactive Sales Performance Dashboard</div>
                <div class="hero-subtitle">
                    Explore revenue, profitability, regional trends, and automated business insights
                </div>
            </div>
            <div class="hero-badge">
                {html.escape(quality['file_name'])} ({html.escape(quality['sheet_name'])}) · {len(raw_df):,} clean records{html.escape(date_range_label)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- Interactive Filters Bar ----
    year_options = sorted(raw_df["_year"].unique().tolist()) if "_year" in raw_df.columns else []
    month_options = (
        [m for m in MONTH_NAMES if m in raw_df["_month_name"].unique()]
        if "_month_name" in raw_df.columns
        else []
    )
    region_options = sorted(raw_df[region_col].dropna().unique().tolist()) if region_col else []
    category_options = sorted(raw_df[cat_col].dropna().unique().tolist()) if cat_col else []

    with st.container(border=True):
        f1, f2, f3, f4, f5, f6 = st.columns([1.0, 1.15, 1.1, 1.25, 1.35, 0.85], vertical_alignment="bottom")

        with f1:
            selected_years = st.multiselect(
                "Year",
                options=year_options,
                key="filter_years",
                placeholder="All Years",
                disabled=not year_options,
            )
        with f2:
            selected_months = st.multiselect(
                "Month",
                options=month_options,
                key="filter_months",
                placeholder="All Months",
                disabled=not month_options,
            )
        with f3:
            selected_regions = st.multiselect(
                "Region",
                options=region_options,
                key="filter_regions",
                placeholder="All Regions",
                disabled=not region_options,
            )
        with f4:
            selected_categories = st.multiselect(
                "Product Category",
                options=category_options,
                key="filter_categories",
                placeholder="All Categories",
                disabled=not category_options,
            )

        # Dynamically narrow subcategory options based on selected category (slicer or chart click)
        active_cat_for_sub = (
            selected_categories
            or ([st.session_state["chart_category_filter"]] if st.session_state["chart_category_filter"] else [])
        )
        if sub_col and cat_col and active_cat_for_sub:
            sub_source = raw_df[raw_df[cat_col].isin(active_cat_for_sub)]
        else:
            sub_source = raw_df
        sub_options = sorted(sub_source[sub_col].dropna().unique().tolist()) if sub_col else []

        # Drop any stale subcategory selection that no longer belongs to chosen categories
        if st.session_state["filter_subcategories"]:
            valid_subs = [s for s in st.session_state["filter_subcategories"] if s in sub_options]
            if valid_subs != st.session_state["filter_subcategories"]:
                st.session_state["filter_subcategories"] = valid_subs

        with f5:
            selected_subcategories = st.multiselect(
                "Subcategory",
                options=sub_options,
                key="filter_subcategories",
                placeholder="All Subcategories",
                disabled=not sub_options,
            )
        with f6:
            st.button(
                "↺ Reset Filters",
                on_click=reset_all_filters,
                width="stretch",
                type="secondary",
            )

    # Combine dropdown slicer filters with chart click-to-filter selections
    effective_categories = list(selected_categories)
    if st.session_state["chart_category_filter"]:
        effective_categories = (
            [st.session_state["chart_category_filter"]]
            if not effective_categories
            else [c for c in effective_categories if c == st.session_state["chart_category_filter"]]
            or [st.session_state["chart_category_filter"]]
        )

    effective_regions = list(selected_regions)
    if st.session_state["chart_region_filter"]:
        effective_regions = (
            [st.session_state["chart_region_filter"]]
            if not effective_regions
            else [r for r in effective_regions if r == st.session_state["chart_region_filter"]]
            or [st.session_state["chart_region_filter"]]
        )

    # Show active chart click-filter pills (or helpful hint)
    pills = []
    if st.session_state["chart_category_filter"]:
        pills.append(f"<span class='filter-pill'>Chart Category: {html.escape(st.session_state['chart_category_filter'])}</span>")
    if st.session_state["chart_region_filter"]:
        pills.append(f"<span class='filter-pill'>Chart Region: {html.escape(st.session_state['chart_region_filter'])}</span>")

    if pills:
        pill_col, clear_col = st.columns([5, 1], vertical_alignment="center")
        with pill_col:
            st.markdown("".join(pills) + "<span class='filter-hint'>Click the same bar/slice again or Reset Filters to clear.</span>", unsafe_allow_html=True)
        with clear_col:
            if st.button("Clear Click Filters", width="stretch"):
                st.session_state["chart_category_filter"] = None
                st.session_state["chart_region_filter"] = None
                st.session_state["last_click_cat_bar"] = None
                st.session_state["last_click_cat_donut"] = None
                st.session_state["last_click_region_bar"] = None
                st.session_state["chart_reset_version"] += 1
                st.rerun()

    # Apply dashboard filters (without table search so charts/KPIs reflect global slicers)
    filtered_df = apply_filters(
        raw_df,
        col_map,
        years=selected_years,
        months=selected_months,
        regions=effective_regions,
        categories=effective_categories,
        subcategories=selected_subcategories,
    )

    if filtered_df.empty:
        st.warning("No sales records match your current filter combination. Click **Reset Filters** to restore all data.")

    # ---- Row 1: KPI Cards ----
    kpis = calculate_kpis(filtered_df, col_map)
    kpi_items: list[tuple[str, str, str, str, bool]] = [
        (
            "Total Sales",
            format_currency(kpis["total_sales"]),
            f"{format_compact_currency(kpis['total_sales'])} · {kpis['row_count']:,} rows",
            "blue",
            False,
        )
    ]
    if kpis["total_profit"] is not None:
        kpi_items.append((
            "Total Profit",
            format_currency(kpis["total_profit"]),
            f"{format_compact_currency(kpis['total_profit'])} net profit",
            "purple",
            kpis["total_profit"] < 0,
        ))
    kpi_items.append((
        "Total Orders",
        f"{kpis['total_orders']:,}",
        "Unique order transactions",
        "indigo",
        False,
    ))
    if kpis["total_quantity"] is not None:
        kpi_items.append((
            "Total Quantity Sold",
            f"{kpis['total_quantity']:,}",
            "Total units shipped",
            "blue",
            False,
        ))
    kpi_items.append((
        "Average Order Value",
        format_currency(kpis["avg_order_value"], decimals=2),
        "Sales per unique order",
        "purple",
        False,
    ))
    if kpis["profit_margin"] is not None:
        kpi_items.append((
            "Profit Margin",
            f"{kpis['profit_margin']:.2f}%",
            "Profit as % of total sales",
            "indigo",
            kpis["profit_margin"] < 0,
        ))

    st.markdown("<div style='height: 0.45rem'></div>", unsafe_allow_html=True)
    kpi_cols = st.columns(len(kpi_items))
    for col, (label, value, sub, variant, is_neg) in zip(kpi_cols, kpi_items):
        with col:
            render_kpi_card(label, value, sub, variant=variant, negative=is_neg)

    st.markdown("<div style='height: 0.65rem'></div>", unsafe_allow_html=True)
    ver = st.session_state["chart_reset_version"]
    plot_config = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

    # ---- Row 2: Sales Trend & Category Performance ----
    r2_left, r2_right = st.columns([1.45, 1], gap="medium")
    with r2_left:
        with st.container(border=True):
            trend_fig = create_sales_trend_chart(filtered_df, col_map)
            st.plotly_chart(trend_fig, width="stretch", config=plot_config, key=f"chart_trend_{ver}")

    with r2_right:
        with st.container(border=True):
            # Keep all categories visible on the clickable chart so users can switch clicks easily
            cat_base_df = apply_filters(
                raw_df, col_map,
                years=selected_years, months=selected_months,
                regions=effective_regions, categories=selected_categories,
                subcategories=selected_subcategories,
            )
            cat_fig = create_category_bar_chart(
                cat_base_df, col_map,
                selected_categories=[st.session_state["chart_category_filter"]] if st.session_state["chart_category_filter"] else None,
            )
            cat_event = st.plotly_chart(
                cat_fig, width="stretch", config=plot_config,
                on_select="rerun", selection_mode="points",
                key=f"chart_cat_bar_{ver}",
            )
            handle_click_filter(cat_event, "last_click_cat_bar", "chart_category_filter")

    # ---- Row 3: Regional Sales & Category Contribution ----
    r3_left, r3_right = st.columns([1.3, 1], gap="medium")
    with r3_left:
        with st.container(border=True):
            # Keep all regions visible on the clickable chart so users can switch between regions
            reg_base_df = apply_filters(
                raw_df, col_map,
                years=selected_years, months=selected_months,
                regions=selected_regions, categories=effective_categories,
                subcategories=selected_subcategories,
            )
            reg_fig = create_regional_sales_chart(
                reg_base_df, col_map,
                selected_regions=[st.session_state["chart_region_filter"]] if st.session_state["chart_region_filter"] else None,
            )
            reg_event = st.plotly_chart(
                reg_fig, width="stretch", config=plot_config,
                on_select="rerun", selection_mode="points",
                key=f"chart_region_bar_{ver}",
            )
            handle_click_filter(reg_event, "last_click_region_bar", "chart_region_filter")

    with r3_right:
        with st.container(border=True):
            donut_fig = create_category_donut_chart(filtered_df, col_map)
            donut_event = st.plotly_chart(
                donut_fig, width="stretch", config=plot_config,
                on_select="rerun", selection_mode="points",
                key=f"chart_cat_donut_{ver}",
            )
            handle_click_filter(donut_event, "last_click_cat_donut", "chart_category_filter")

    # ---- Row 4: Top 10 Products & Monthly Sales Performance ----
    r4_left, r4_right = st.columns([1.15, 1], gap="medium")
    with r4_left:
        with st.container(border=True):
            top_fig = create_top_products_chart(filtered_df, col_map, top_n=10)
            st.plotly_chart(top_fig, width="stretch", config=plot_config, key=f"chart_top_products_{ver}")

    with r4_right:
        with st.container(border=True):
            monthly_fig = create_monthly_sales_chart(filtered_df, col_map)
            st.plotly_chart(monthly_fig, width="stretch", config=plot_config, key=f"chart_monthly_{ver}")

    # ---- Row 5: Category-wise Regional Sales (Stacked Bar Chart) ----
    with st.container(border=True):
        stacked_fig = create_category_region_stacked_chart(filtered_df, col_map)
        st.plotly_chart(stacked_fig, width="stretch", config=plot_config, key=f"chart_cat_region_{ver}")

    # ---- Bottom Section 1: Key Business Insights ----
    st.markdown("<div class='section-heading'>💡 Key Business Insights</div>", unsafe_allow_html=True)
    insights = generate_business_insights(filtered_df, col_map)

    with st.container(border=True):
        st.markdown(insights["summary_text"])
        cards = insights["cards"]
        if cards:
            # Display up to 3 cards per row cleanly
            for i in range(0, len(cards), 3):
                row_cards = cards[i : i + 3]
                cols = st.columns(len(row_cards))
                for col, item in zip(cols, row_cards):
                    with col:
                        tone = item.get("tone", "blue")
                        st.markdown(
                            f"""
                            <div class="insight-card {tone}">
                                <div class="insight-label">{html.escape(item['icon'])} {html.escape(item['label'])}</div>
                                <div class="insight-value">{html.escape(item['value'])}</div>
                                <div class="insight-detail">{html.escape(item['detail'])}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                if i + 3 < len(cards):
                    st.markdown("<div style='height: 0.45rem'></div>", unsafe_allow_html=True)

        rec_items_html = []
        for rec in insights["recommendations"]:
            escaped = html.escape(rec)
            # Safely convert markdown **bold** segments to <strong> tags
            formatted = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
            rec_items_html.append(f"<li>{formatted}</li>")
        st.markdown(
            f"""
            <div class='rec-box'>
                <div class='rec-title'>🎯 Business Recommendations</div>
                <ul class='rec-list'>{"".join(rec_items_html)}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ---- Bottom Section 2: Searchable Product Table & Detailed Sales Records ----
    st.markdown("<div class='section-heading'>📋 Product Summary & Detailed Sales Table</div>", unsafe_allow_html=True)
    with st.container(border=True):
        search_col, count_col, export_col = st.columns([2.6, 1.1, 1.1], vertical_alignment="bottom")
        with search_col:
            search_query = st.text_input(
                "Search products, orders, customers, or locations",
                key="table_search",
                placeholder="e.g., Canon, Chairs, California, Consumer...",
            )

        table_df = apply_filters(filtered_df, col_map, search_query=search_query)

        # Prepare clean CSV without internal helper columns
        export_cols = [c for c in table_df.columns if not c.startswith("_")]
        export_df = table_df[export_cols].copy()
        csv_bytes = export_df.to_csv(index=False).encode("utf-8")

        with count_col:
            st.caption(f"Showing **{len(export_df):,}** of **{len(raw_df):,}** rows")
        with export_col:
            st.download_button(
                "⬇ Export Filtered CSV",
                data=csv_bytes,
                file_name="filtered_sales_data.csv",
                mime="text/csv",
                width="stretch",
                type="primary",
                disabled=export_df.empty,
            )

        tab_products, tab_records = st.tabs(["🏷 Searchable Product Table", "🧾 Detailed Sales Records"])

        with tab_products:
            prod_summary = build_product_summary(table_df, col_map)
            if prod_summary.empty:
                st.info("No products match the current filters and search term.")
            else:
                prod_config: dict[str, Any] = {
                    "Sales": st.column_config.NumberColumn("Sales", format="$%,.2f"),
                    "Orders": st.column_config.NumberColumn("Orders", format="%d"),
                }
                if "Profit" in prod_summary.columns:
                    prod_config["Profit"] = st.column_config.NumberColumn("Profit", format="$%,.2f")
                if "Quantity" in prod_summary.columns:
                    prod_config["Quantity"] = st.column_config.NumberColumn("Quantity Sold", format="%d")
                if "Profit Margin %" in prod_summary.columns:
                    prod_config["Profit Margin %"] = st.column_config.NumberColumn("Profit Margin", format="%.1f%%")

                st.dataframe(
                    prod_summary,
                    width="stretch",
                    hide_index=True,
                    height=390,
                    column_config=prod_config,
                )

        with tab_records:
            if export_df.empty:
                st.info("No sales records match the current filters and search term.")
            else:
                record_config: dict[str, Any] = {}
                if sales_col and sales_col in export_df.columns:
                    record_config[sales_col] = st.column_config.NumberColumn(sales_col, format="$%,.2f")
                if profit_col and profit_col in export_df.columns:
                    record_config[profit_col] = st.column_config.NumberColumn(profit_col, format="$%,.2f")
                if qty_col and qty_col in export_df.columns:
                    record_config[qty_col] = st.column_config.NumberColumn(qty_col, format="%d")
                if date_col and date_col in export_df.columns:
                    record_config[date_col] = st.column_config.DateColumn(date_col, format="YYYY-MM-DD")
                ship_col = col_map.get("ship_date")
                if ship_col and ship_col in export_df.columns:
                    record_config[ship_col] = st.column_config.DateColumn(ship_col, format="YYYY-MM-DD")
                disc_col = col_map.get("discount")
                if disc_col and disc_col in export_df.columns:
                    record_config[disc_col] = st.column_config.NumberColumn(disc_col, format="%.2f")

                st.caption("Click any column header to sort records ascending or descending.")
                st.dataframe(
                    export_df,
                    width="stretch",
                    hide_index=True,
                    height=410,
                    column_config=record_config,
                )

    # ---- Transparent Data Quality & Cleaning Summary ----
    with st.expander("🧹 Data Quality & Cleaning Summary"):
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Raw Rows Loaded", f"{quality['raw_rows']:,}")
        q2.metric("Clean Rows Used", f"{quality['clean_rows']:,}")
        q3.metric("Duplicates Removed", f"{quality['total_duplicates_removed']:,}")
        q4.metric("Missing Values Found", f"{quality['raw_nulls']:,}")

        st.markdown(
            f"**Source file:** `{quality['file_name']}` (Sheet: `{quality['sheet_name']}`)  \n"
            f"**Duplicate breakdown:** {quality['exact_duplicates_removed']} exact duplicates, "
            f"{quality['business_duplicates_removed']} identical transaction lines (ignoring Row ID).  \n"
            f"**Missing values handled:** {quality['dropped_missing_sales']} rows dropped (missing Sales), "
            f"{quality['dropped_invalid_dates']} rows dropped (invalid Order Date), "
            f"{quality['filled_numeric_nulls']} numeric nulls filled with 0, "
            f"{quality['filled_text_nulls']} text nulls filled with `Unknown`."
        )

        mapped_items = {role.replace("_", " ").title(): (col or "Not present") for role, col in col_map.items()}
        st.dataframe(
            pd.DataFrame(list(mapped_items.items()), columns=["Detected Role", "Dataset Column"]),
            hide_index=True,
            width="stretch",
        )


if __name__ == "__main__":
    main()

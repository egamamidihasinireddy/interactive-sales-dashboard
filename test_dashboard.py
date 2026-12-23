"""Automated verification tests for the Interactive Sales Performance Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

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
    apply_filters,
    build_product_summary,
    calculate_kpis,
    clean_dataset,
    detect_columns,
    load_and_prepare_data,
)
from src.insights import generate_business_insights


def run_tests() -> None:
    # 1. Data loading & cleaning
    df, col_map, quality = load_and_prepare_data()
    assert quality["raw_rows"] == 10194, f"Unexpected raw rows: {quality['raw_rows']}"
    assert quality["business_duplicates_removed"] == 2, f"Expected 2 duplicate rows removed, got {quality['business_duplicates_removed']}"
    assert quality["clean_rows"] == len(df) == 10192, f"Expected 10192 clean rows, got {len(df)}"
    assert df["Postal Code"].map(type).eq(str).all(), "Postal Code should be normalized to str"
    assert col_map["sales"] == "Sales"
    assert col_map["profit"] == "Profit"
    assert col_map["order_date"] == "Order Date"
    assert col_map["category"] == "Category"
    assert col_map["subcategory"] == "Sub-Category"
    assert col_map["region"] == "Region"
    assert col_map["product"] == "Product Name"
    print(f"[PASS] Data loading & cleaning: {quality['raw_rows']} -> {quality['clean_rows']} rows")

    # 2. Unfiltered KPI verification
    kpis = calculate_kpis(df, col_map)
    assert abs(kpis["total_sales"] - float(df["Sales"].sum())) < 1e-6
    assert abs(kpis["total_profit"] - float(df["Profit"].sum())) < 1e-6
    assert kpis["total_orders"] == int(df["Order ID"].nunique())
    assert kpis["total_quantity"] == int(df["Quantity"].sum())
    assert abs(kpis["avg_order_value"] - (kpis["total_sales"] / kpis["total_orders"])) < 1e-6
    assert abs(kpis["profit_margin"] - (kpis["total_profit"] / kpis["total_sales"] * 100)) < 1e-6
    print(
        f"[PASS] Unfiltered KPIs: Sales=${kpis['total_sales']:,.2f}, "
        f"Profit=${kpis['total_profit']:,.2f}, Orders={kpis['total_orders']:,}, "
        f"Qty={kpis['total_quantity']:,}, AOV=${kpis['avg_order_value']:,.2f}, "
        f"Margin={kpis['profit_margin']:.2f}%"
    )

    # 3. Filter combinations
    filtered = apply_filters(df, col_map, years=[2026], regions=["West"], categories=["Technology"])
    assert not filtered.empty
    assert (filtered["_year"] == 2026).all()
    assert (filtered["Region"] == "West").all()
    assert (filtered["Category"] == "Technology").all()
    f_kpis = calculate_kpis(filtered, col_map)
    assert abs(f_kpis["total_sales"] - float(filtered["Sales"].sum())) < 1e-6

    month_filtered = apply_filters(df, col_map, months=["November", "December"])
    assert set(month_filtered["_month_name"].unique()).issubset({"November", "December"})

    sub_filtered = apply_filters(df, col_map, subcategories=["Chairs"])
    assert (sub_filtered["Sub-Category"] == "Chairs").all()

    search_filtered = apply_filters(df, col_map, search_query="canon")
    assert not search_filtered.empty
    assert len(search_filtered) < len(df)

    empty_filtered = apply_filters(df, col_map, years=[1999])
    assert empty_filtered.empty
    e_kpis = calculate_kpis(empty_filtered, col_map)
    assert e_kpis["total_sales"] == 0.0 and e_kpis["total_orders"] == 0 and e_kpis["avg_order_value"] == 0.0
    print("[PASS] All filter combinations (Year, Month, Region, Category, Subcategory, Search, Empty)")

    # 4. Charts (populated & empty)
    chart_fns = [
        create_sales_trend_chart,
        create_category_bar_chart,
        create_category_donut_chart,
        create_regional_sales_chart,
        create_top_products_chart,
        create_monthly_sales_chart,
        create_category_region_stacked_chart,
    ]
    for fn in chart_fns:
        fig = fn(df, col_map)
        assert isinstance(fig, go.Figure) and len(fig.data) > 0, f"{fn.__name__} returned empty figure"
        empty_fig = fn(empty_filtered, col_map)
        assert isinstance(empty_fig, go.Figure), f"{fn.__name__} failed on empty df"
    print(f"[PASS] All {len(chart_fns)} Plotly charts render cleanly on full and empty data")

    # 5. Product summary
    summary = build_product_summary(df, col_map)
    assert not summary.empty
    assert abs(float(summary["Sales"].sum()) - kpis["total_sales"]) < 1e-4
    print(f"[PASS] Product summary table: {len(summary):,} unique product entries match total sales")

    # 6. Dynamic business insights (multi-year, single-year, empty)
    ins_full = generate_business_insights(df, col_map)
    assert len(ins_full["cards"]) >= 5 and len(ins_full["recommendations"]) >= 1
    ins_single_yr = generate_business_insights(apply_filters(df, col_map, years=[2026]), col_map)
    assert any("Period" in c["label"] for c in ins_single_yr["cards"]), "Single-year view should compute period growth"
    ins_empty = generate_business_insights(empty_filtered, col_map)
    assert ins_empty["cards"] == []
    print("[PASS] Dynamic insights generator (multi-year, single-year, empty)")
    for card in ins_full["cards"]:
        print(f"       - {card['label']}: {card['value']} ({card['detail']})")

    # 7. Graceful missing-column handling (no Profit, no Sub-Category, no Region)
    minimal_df = pd.DataFrame({
        "Order Date": ["2025-01-15", "2025-02-20", None, "2025-02-20"],
        "Product": ["Widget A", "Widget B", "Widget C", "Widget B"],
        "Category": ["Tools", None, "Tools", None],
        "Sales": [100.0, 250.0, 50.0, 250.0],
    })
    m_map = detect_columns(minimal_df)
    m_clean, m_qual = clean_dataset(minimal_df, m_map)
    m_map = detect_columns(m_clean)
    assert m_qual["dropped_invalid_dates"] == 1
    assert m_qual["exact_duplicates_removed"] == 1
    m_kpis = calculate_kpis(m_clean, m_map)
    assert m_kpis["total_profit"] is None
    assert m_kpis["profit_margin"] is None
    assert m_kpis["total_quantity"] is None
    for fn in chart_fns:
        assert isinstance(fn(m_clean, m_map), go.Figure)
    m_ins = generate_business_insights(m_clean, m_map)
    assert len(m_ins["cards"]) >= 2
    print("[PASS] Graceful missing-column handling & null/duplicate cleaning")

    # 8. Streamlit AppTest end-to-end UI test
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception, f"AppTest raised exception: {at.exception}"
    assert not at.error, f"AppTest rendered error: {at.error}"

    # Verify changing filters updates the app without errors
    at.multiselect(key="filter_years").set_value([2026]).run()
    assert not at.exception, f"Year filter raised exception: {at.exception}"
    at.multiselect(key="filter_regions").set_value(["West"]).run()
    assert not at.exception, f"Region filter raised exception: {at.exception}"
    at.multiselect(key="filter_categories").set_value(["Technology"]).run()
    assert not at.exception, f"Category filter raised exception: {at.exception}"
    at.text_input(key="table_search").set_value("Canon").run()
    assert not at.exception, f"Search raised exception: {at.exception}"

    # Verify Reset Filters button clears all filters
    reset_btn = next(b for b in at.button if "Reset Filters" in b.label)
    reset_btn.click().run()
    assert not at.exception, f"Reset Filters raised exception: {at.exception}"
    assert at.multiselect(key="filter_years").value == []
    assert at.multiselect(key="filter_regions").value == []
    assert at.multiselect(key="filter_categories").value == []
    assert at.text_input(key="table_search").value == ""
    print("[PASS] Streamlit AppTest end-to-end render, filters, search, and Reset Filters")


if __name__ == "__main__":
    run_tests()

"""Interactive Plotly charts using a clean light blue-and-purple theme."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.data_loader import MONTH_NAMES, format_compact_currency

# Cohesive Power BI-style blue & purple palette
PRIMARY_BLUE = "#2563EB"
ROYAL_INDIGO = "#4F46E5"
SOFT_PURPLE = "#7C3AED"
LIGHT_VIOLET = "#A78BFA"
SKY_BLUE = "#38BDF8"
TEAL_ACCENT = "#0EA5E9"
DEEP_NAVY = "#0F172A"
SLATE_TEXT = "#475569"
GRID_COLOR = "#E2E8F0"

CATEGORY_PALETTE = [PRIMARY_BLUE, SOFT_PURPLE, SKY_BLUE, ROYAL_INDIGO, LIGHT_VIOLET, "#6366F1"]
REGION_PALETTE = [ROYAL_INDIGO, PRIMARY_BLUE, SOFT_PURPLE, "#8B5CF6", SKY_BLUE, "#60A5FA"]


def _apply_base_layout(fig: go.Figure, title: str, height: int = 360) -> go.Figure:
    """Apply consistent typography, white background, subtle gridlines, and hover style."""
    fig.update_layout(
        title=dict(
            text=f"<b>{title}</b>",
            font=dict(size=15, color=DEEP_NAVY, family="Inter, Segoe UI, sans-serif"),
            x=0.01,
            xanchor="left",
            y=0.96,
        ),
        height=height,
        margin=dict(l=18, r=18, t=54, b=24),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color=SLATE_TEXT, family="Inter, Segoe UI, sans-serif", size=12),
        hoverlabel=dict(
            bgcolor="#1E1B4B",
            font_size=12,
            font_color="#FFFFFF",
            bordercolor="#4F46E5",
        ),
        xaxis=dict(
            showgrid=False,
            linecolor=GRID_COLOR,
            tickfont=dict(color=SLATE_TEXT),
            title_font=dict(color=DEEP_NAVY, size=12),
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            gridwidth=1,
            zeroline=False,
            linecolor="rgba(0,0,0,0)",
            tickfont=dict(color=SLATE_TEXT),
            title_font=dict(color=DEEP_NAVY, size=12),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color=SLATE_TEXT),
            title=dict(text=""),
        ),
    )
    return fig


def _empty_figure(title: str, message: str = "No data matches the selected filters.", height: int = 360) -> go.Figure:
    """Create a graceful placeholder figure when data or a column is unavailable."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=13, color="#64748B"),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _apply_base_layout(fig, title, height=height)


def create_sales_trend_chart(df: pd.DataFrame, col_map: dict[str, str | None]) -> go.Figure:
    """Line chart showing monthly sales trend over time (with profit tooltip if available)."""
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    if df.empty or not sales_col or "_year_month" not in df.columns:
        return _empty_figure("Sales Trend Over Time", "Date or Sales column not available for trend chart.")

    agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    if profit_col and profit_col in df.columns:
        agg_dict["Profit"] = (profit_col, "sum")
    order_col = col_map.get("order_id")
    if order_col and order_col in df.columns:
        agg_dict["Orders"] = (order_col, "nunique")
    else:
        agg_dict["Orders"] = (sales_col, "count")

    trend = (
        df.groupby("_year_month", observed=True, as_index=False)
        .agg(**agg_dict)
        .sort_values("_year_month")
    )

    custom_cols = ["Orders"]
    hover_extra = "<br>Orders: %{customdata[0]:,}"
    if "Profit" in trend.columns:
        custom_cols.append("Profit")
        hover_extra += "<br>Profit: $%{customdata[1]:,.2f}"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=trend["_year_month"],
            y=trend["Sales"],
            mode="lines+markers",
            name="Sales",
            line=dict(color=ROYAL_INDIGO, width=2.8, shape="spline", smoothing=0.6),
            marker=dict(size=6, color=SOFT_PURPLE, line=dict(color="#FFFFFF", width=1.5)),
            fill="tozeroy",
            fillcolor="rgba(79, 70, 229, 0.10)",
            customdata=trend[custom_cols].values,
            hovertemplate="<b>%{x|%b %Y}</b><br>Sales: $%{y:,.2f}" + hover_extra + "<extra></extra>",
        )
    )

    _apply_base_layout(fig, "Sales Trend Over Time", height=360)
    fig.update_xaxes(title_text="Order Month", tickformat="%b %Y")
    fig.update_yaxes(title_text="Sales ($)", tickprefix="$", separatethousands=True)
    return fig


def create_category_bar_chart(
    df: pd.DataFrame,
    col_map: dict[str, str | None],
    selected_categories: list[str] | None = None,
) -> go.Figure:
    """Bar chart showing total sales by product category (supports click-to-filter)."""
    cat_col = col_map.get("category")
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    if df.empty or not cat_col or not sales_col:
        return _empty_figure("Sales by Product Category", "Category or Sales column not available.")

    agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    if profit_col and profit_col in df.columns:
        agg_dict["Profit"] = (profit_col, "sum")
    order_col = col_map.get("order_id")
    if order_col and order_col in df.columns:
        agg_dict["Orders"] = (order_col, "nunique")
    else:
        agg_dict["Orders"] = (sales_col, "count")

    grouped = (
        df.groupby(cat_col, observed=True, as_index=False)
        .agg(**agg_dict)
        .sort_values("Sales", ascending=False)
    )
    total_sales = grouped["Sales"].sum()
    grouped["Share %"] = (grouped["Sales"] / total_sales * 100) if total_sales else 0.0

    # Slightly highlight active click-filter category when selected
    colors = [CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(grouped))]
    if selected_categories:
        colors = [
            colors[i] if row_cat in selected_categories else "#CBD5E1"
            for i, row_cat in enumerate(grouped[cat_col])
        ]

    custom_cols = ["Share %", "Orders"]
    hover_extra = "<br>Share: %{customdata[0]:.1f}%<br>Orders: %{customdata[1]:,}"
    if "Profit" in grouped.columns:
        custom_cols.append("Profit")
        hover_extra += "<br>Profit: $%{customdata[2]:,.2f}"

    fig = go.Figure(
        go.Bar(
            x=grouped[cat_col],
            y=grouped["Sales"],
            marker=dict(color=colors, cornerradius=8),
            text=grouped["Sales"].map(format_compact_currency),
            textposition="outside",
            textfont=dict(color=DEEP_NAVY, size=12),
            customdata=grouped[custom_cols].values,
            hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}" + hover_extra + "<extra></extra>",
        )
    )

    _apply_base_layout(fig, "Sales by Product Category  ·  Click a bar to filter", height=360)
    fig.update_xaxes(title_text="Product Category")
    fig.update_yaxes(title_text="Sales ($)", tickprefix="$", separatethousands=True)
    fig.update_layout(
        yaxis_range=[0, grouped["Sales"].max() * 1.18 if not grouped.empty else 1],
        clickmode="event+select",
    )
    return fig


def create_category_donut_chart(df: pd.DataFrame, col_map: dict[str, str | None]) -> go.Figure:
    """Donut chart displaying each category's percentage contribution to total sales."""
    cat_col = col_map.get("category")
    sales_col = col_map.get("sales")
    if df.empty or not cat_col or not sales_col:
        return _empty_figure("Category Contribution", "Category or Sales column not available.")

    grouped = (
        df.groupby(cat_col, observed=True, as_index=False)[sales_col]
        .sum()
        .sort_values(sales_col, ascending=False)
    )
    total_sales = float(grouped[sales_col].sum())

    fig = go.Figure(
        go.Pie(
            labels=grouped[cat_col],
            values=grouped[sales_col],
            hole=0.60,
            marker=dict(
                colors=CATEGORY_PALETTE[: len(grouped)],
                line=dict(color="#FFFFFF", width=2.5),
            ),
            textinfo="percent",
            textfont=dict(size=12, color="#FFFFFF"),
            hovertemplate="<b>%{label}</b><br>Sales: $%{value:,.2f}<br>Share: %{percent}<extra></extra>",
            sort=False,
        )
    )

    fig.add_annotation(
        text=f"<b>{format_compact_currency(total_sales)}</b><br><span style='font-size:11px;color:#64748B'>Total Sales</span>",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=17, color=DEEP_NAVY),
        align="center",
    )

    _apply_base_layout(fig, "Category Contribution  ·  Click a slice to filter", height=360)
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.08, xanchor="center", x=0.5),
        clickmode="event+select",
    )
    return fig


def create_regional_sales_chart(
    df: pd.DataFrame,
    col_map: dict[str, str | None],
    selected_regions: list[str] | None = None,
) -> go.Figure:
    """Bar chart comparing sales performance across regions (supports click-to-filter)."""
    region_col = col_map.get("region")
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    if df.empty or not region_col or not sales_col:
        return _empty_figure("Regional Sales Performance", "Region or Sales column not available.")

    agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    if profit_col and profit_col in df.columns:
        agg_dict["Profit"] = (profit_col, "sum")
    order_col = col_map.get("order_id")
    if order_col and order_col in df.columns:
        agg_dict["Orders"] = (order_col, "nunique")
    else:
        agg_dict["Orders"] = (sales_col, "count")

    grouped = (
        df.groupby(region_col, observed=True, as_index=False)
        .agg(**agg_dict)
        .sort_values("Sales", ascending=False)
    )
    total_sales = grouped["Sales"].sum()
    grouped["Share %"] = (grouped["Sales"] / total_sales * 100) if total_sales else 0.0

    colors = [REGION_PALETTE[i % len(REGION_PALETTE)] for i in range(len(grouped))]
    if selected_regions:
        colors = [
            colors[i] if r in selected_regions else "#CBD5E1"
            for i, r in enumerate(grouped[region_col])
        ]

    custom_cols = ["Share %", "Orders"]
    hover_extra = "<br>Share: %{customdata[0]:.1f}%<br>Orders: %{customdata[1]:,}"
    if "Profit" in grouped.columns:
        custom_cols.append("Profit")
        hover_extra += "<br>Profit: $%{customdata[2]:,.2f}"

    fig = go.Figure(
        go.Bar(
            x=grouped[region_col],
            y=grouped["Sales"],
            marker=dict(color=colors, cornerradius=8),
            text=grouped["Sales"].map(format_compact_currency),
            textposition="outside",
            textfont=dict(color=DEEP_NAVY, size=12),
            customdata=grouped[custom_cols].values,
            hovertemplate="<b>%{x}</b><br>Sales: $%{y:,.2f}" + hover_extra + "<extra></extra>",
        )
    )

    _apply_base_layout(fig, "Regional Sales Performance  ·  Click a bar to filter", height=360)
    fig.update_xaxes(title_text="Region")
    fig.update_yaxes(title_text="Sales ($)", tickprefix="$", separatethousands=True)
    fig.update_layout(
        yaxis_range=[0, grouped["Sales"].max() * 1.18 if not grouped.empty else 1],
        clickmode="event+select",
    )
    return fig


def _truncate_label(text: str, max_len: int = 34) -> str:
    """Shorten long product names cleanly for horizontal bar labels."""
    text = str(text)
    return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"


def create_top_products_chart(df: pd.DataFrame, col_map: dict[str, str | None], top_n: int = 10) -> go.Figure:
    """Horizontal bar chart of the top 10 best-selling products by revenue."""
    prod_col = col_map.get("product")
    sales_col = col_map.get("sales")
    qty_col = col_map.get("quantity")
    if df.empty or not prod_col or not sales_col:
        return _empty_figure("Top 10 Best-Selling Products", "Product or Sales column not available.")

    agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    if qty_col and qty_col in df.columns:
        agg_dict["Quantity"] = (qty_col, "sum")
    profit_col = col_map.get("profit")
    if profit_col and profit_col in df.columns:
        agg_dict["Profit"] = (profit_col, "sum")

    top_df = (
        df.groupby(prod_col, observed=True, as_index=False)
        .agg(**agg_dict)
        .sort_values("Sales", ascending=False)
        .head(top_n)
        .sort_values("Sales", ascending=True)  # Ascending so #1 renders at the top
    )
    top_df["ShortLabel"] = top_df[prod_col].map(lambda s: _truncate_label(s, 36))

    # Build hover details dynamically
    custom_cols = [prod_col]
    hover_extra = ""
    idx = 1
    if "Quantity" in top_df.columns:
        custom_cols.append("Quantity")
        hover_extra += f"<br>Units Sold: %{{customdata[{idx}]:,}}"
        idx += 1
    if "Profit" in top_df.columns:
        custom_cols.append("Profit")
        hover_extra += f"<br>Profit: $%{{customdata[{idx}]:,.2f}}"

    # Gradient from light violet (rank 10) to deep blue (rank 1)
    n = len(top_df)
    bar_colors = [
        f"rgba({int(124 + (37 - 124) * (i / max(n - 1, 1)))}, "
        f"{int(58 + (99 - 58) * (i / max(n - 1, 1)))}, "
        f"{int(237 + (235 - 237) * (i / max(n - 1, 1)))}, 0.92)"
        for i in range(n)
    ]

    fig = go.Figure(
        go.Bar(
            x=top_df["Sales"],
            y=top_df["ShortLabel"],
            orientation="h",
            marker=dict(color=bar_colors, cornerradius=6),
            text=top_df["Sales"].map(format_compact_currency),
            textposition="outside",
            textfont=dict(color=DEEP_NAVY, size=11),
            customdata=top_df[custom_cols].values,
            hovertemplate="<b>%{customdata[0]}</b><br>Sales: $%{x:,.2f}" + hover_extra + "<extra></extra>",
        )
    )

    _apply_base_layout(fig, "Top 10 Best-Selling Products", height=400)
    fig.update_xaxes(
        title_text="Sales ($)",
        tickprefix="$",
        separatethousands=True,
        showgrid=True,
        gridcolor=GRID_COLOR,
        range=[0, top_df["Sales"].max() * 1.20 if not top_df.empty else 1],
    )
    fig.update_yaxes(title_text="", showgrid=False, tickfont=dict(size=11))
    fig.update_layout(margin=dict(l=16, r=24, t=54, b=28))
    return fig


def create_monthly_sales_chart(df: pd.DataFrame, col_map: dict[str, str | None]) -> go.Figure:
    """Column chart showing seasonal sales performance grouped by calendar month (Jan–Dec)."""
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    if df.empty or not sales_col or "_month_num" not in df.columns:
        return _empty_figure("Monthly Sales Performance", "Order Date or Sales column not available.")

    agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
    if profit_col and profit_col in df.columns:
        agg_dict["Profit"] = (profit_col, "sum")

    monthly = (
        df.groupby(["_month_num", "_month_name"], observed=True, as_index=False)
        .agg(**agg_dict)
        .sort_values("_month_num")
    )
    monthly["ShortMonth"] = monthly["_month_name"].str.slice(0, 3)

    # Highlight the peak month in purple; others in cohesive blue/indigo
    max_sales = monthly["Sales"].max()
    bar_colors = [SOFT_PURPLE if val == max_sales else PRIMARY_BLUE for val in monthly["Sales"]]

    hover_extra = ""
    customdata = None
    if "Profit" in monthly.columns:
        customdata = monthly[["_month_name", "Profit"]].values
        hover_extra = "<br>Profit: $%{customdata[1]:,.2f}"
    else:
        customdata = monthly[["_month_name"]].values

    fig = go.Figure(
        go.Bar(
            x=monthly["ShortMonth"],
            y=monthly["Sales"],
            marker=dict(color=bar_colors, cornerradius=6),
            text=monthly["Sales"].map(format_compact_currency),
            textposition="outside",
            textfont=dict(color=DEEP_NAVY, size=10),
            customdata=customdata,
            hovertemplate="<b>%{customdata[0]}</b><br>Sales: $%{y:,.2f}" + hover_extra + "<extra></extra>",
        )
    )

    _apply_base_layout(fig, "Monthly Sales Performance (Peak Highlighted)", height=400)
    fig.update_xaxes(
        title_text="Month",
        categoryorder="array",
        categoryarray=[m[:3] for m in MONTH_NAMES],
    )
    fig.update_yaxes(title_text="Sales ($)", tickprefix="$", separatethousands=True)
    fig.update_layout(yaxis_range=[0, max_sales * 1.18 if max_sales else 1])
    return fig


def create_category_region_stacked_chart(df: pd.DataFrame, col_map: dict[str, str | None]) -> go.Figure:
    """Stacked bar chart comparing category-wise sales across regions."""
    cat_col = col_map.get("category")
    region_col = col_map.get("region")
    sales_col = col_map.get("sales")
    if df.empty or not cat_col or not region_col or not sales_col:
        return _empty_figure("Category-wise Regional Sales", "Region, Category, or Sales column not available.")

    grouped = (
        df.groupby([region_col, cat_col], observed=True, as_index=False)[sales_col]
        .sum()
    )
    region_order = (
        grouped.groupby(region_col, observed=True)[sales_col]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )

    fig = px.bar(
        grouped,
        x=region_col,
        y=sales_col,
        color=cat_col,
        barmode="stack",
        category_orders={region_col: region_order},
        color_discrete_sequence=CATEGORY_PALETTE,
    )
    fig.update_traces(
        marker_line_color="#FFFFFF",
        marker_line_width=1,
        hovertemplate="<b>%{x}</b><br>Category: %{fullData.name}<br>Sales: $%{y:,.2f}<extra></extra>",
    )

    _apply_base_layout(fig, "Category-wise Regional Sales", height=360)
    fig.update_xaxes(title_text="Region")
    fig.update_yaxes(title_text="Sales ($)", tickprefix="$", separatethousands=True)
    return fig

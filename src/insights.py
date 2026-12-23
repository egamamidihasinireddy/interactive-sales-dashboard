"""Dynamic business insights generator based on filtered dataset metrics."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.data_loader import format_currency


def generate_business_insights(df: pd.DataFrame, col_map: dict[str, str | None]) -> dict[str, Any]:
    """Generate automated highlights, growth/decline status, and recommendations.

    Every figure is computed directly from the currently filtered DataFrame.
    """
    sales_col = col_map.get("sales")
    profit_col = col_map.get("profit")
    cat_col = col_map.get("category")
    sub_col = col_map.get("subcategory")
    region_col = col_map.get("region")
    prod_col = col_map.get("product")
    qty_col = col_map.get("quantity")
    discount_col = col_map.get("discount")

    if df.empty or not sales_col:
        return {
            "cards": [],
            "recommendations": ["No records match the current filters. Try clicking 'Reset Filters' to restore all data."],
            "summary_text": "No data available for the active filter selection.",
        }

    total_sales = float(df[sales_col].sum())
    total_profit = float(df[profit_col].sum()) if profit_col and profit_col in df.columns else None
    cards: list[dict[str, str]] = []
    recommendations: list[str] = []

    # 1. Highest-selling & lowest-performing category
    highest_cat_name = None
    lowest_cat_name = None
    if cat_col and cat_col in df.columns:
        cat_sales = df.groupby(cat_col, observed=True)[sales_col].sum().sort_values(ascending=False)
        if not cat_sales.empty:
            highest_cat_name = str(cat_sales.index[0])
            high_val = float(cat_sales.iloc[0])
            high_share = (high_val / total_sales * 100) if total_sales else 0.0
            cards.append({
                "icon": "🏆",
                "label": "Highest-Selling Category",
                "value": highest_cat_name,
                "detail": f"{format_currency(high_val)} ({high_share:.1f}% of total sales)",
                "tone": "blue",
            })

            if len(cat_sales) > 1:
                lowest_cat_name = str(cat_sales.index[-1])
                low_val = float(cat_sales.iloc[-1])
                low_share = (low_val / total_sales * 100) if total_sales else 0.0
                cards.append({
                    "icon": "📉",
                    "label": "Lowest-Performing Category",
                    "value": lowest_cat_name,
                    "detail": f"{format_currency(low_val)} ({low_share:.1f}% of total sales)",
                    "tone": "slate",
                })
                recommendations.append(
                    f"Grow **{lowest_cat_name}** ({low_share:.1f}% share) through targeted bundles with "
                    f"**{highest_cat_name}** products or seasonal promotions."
                )

    # 2. Best-performing region
    best_region_name = None
    worst_region_name = None
    if region_col and region_col in df.columns:
        reg_sales = df.groupby(region_col, observed=True)[sales_col].sum().sort_values(ascending=False)
        if not reg_sales.empty:
            best_region_name = str(reg_sales.index[0])
            reg_val = float(reg_sales.iloc[0])
            reg_share = (reg_val / total_sales * 100) if total_sales else 0.0
            reg_detail = f"{format_currency(reg_val)} ({reg_share:.1f}% share)"
            if profit_col and profit_col in df.columns and reg_val != 0:
                reg_profit = float(df.loc[df[region_col] == best_region_name, profit_col].sum())
                reg_detail += f" · {reg_profit / reg_val * 100:.1f}% margin"
            cards.append({
                "icon": "🌎",
                "label": "Best-Performing Region",
                "value": best_region_name,
                "detail": reg_detail,
                "tone": "purple",
            })
            if len(reg_sales) > 1:
                worst_region_name = str(reg_sales.index[-1])
                worst_reg_val = float(reg_sales.iloc[-1])
                recommendations.append(
                    f"Replicate top-performing sales strategies from **{best_region_name}** "
                    f"({format_currency(reg_val)}) in **{worst_region_name}** ({format_currency(worst_reg_val)}) "
                    "to close the regional gap."
                )

    # 3. Top-selling product
    if prod_col and prod_col in df.columns:
        agg_dict: dict[str, tuple[str, str]] = {"Sales": (sales_col, "sum")}
        if qty_col and qty_col in df.columns:
            agg_dict["Qty"] = (qty_col, "sum")
        prod_df = df.groupby(prod_col, observed=True, as_index=False).agg(**agg_dict).sort_values("Sales", ascending=False)
        if not prod_df.empty:
            top_row = prod_df.iloc[0]
            top_name = str(top_row[prod_col])
            short_name = top_name if len(top_name) <= 44 else top_name[:41].rstrip() + "…"
            detail = format_currency(float(top_row["Sales"]))
            if "Qty" in prod_df.columns:
                detail += f" · {int(top_row['Qty']):,} units sold"
            cards.append({
                "icon": "⭐",
                "label": "Top-Selling Product",
                "value": short_name,
                "detail": detail,
                "tone": "blue",
            })

    # 4. Highest sales month
    if "_year_month" in df.columns:
        ym_sales = df.groupby("_year_month", observed=True)[sales_col].sum().sort_values(ascending=False)
        if not ym_sales.empty:
            peak_ym = pd.Timestamp(ym_sales.index[0])
            peak_val = float(ym_sales.iloc[0])
            cards.append({
                "icon": "📅",
                "label": "Highest Sales Month",
                "value": peak_ym.strftime("%B %Y"),
                "detail": f"{format_currency(peak_val)} in revenue",
                "tone": "purple",
            })

            # Seasonal inventory tip using calendar month across filtered data
            if "_month_name" in df.columns:
                cal_month = df.groupby("_month_name", observed=True)[sales_col].sum().sort_values(ascending=False)
                top_season = str(cal_month.index[0])
                recommendations.append(
                    f"Prepare inventory and marketing campaigns ahead of **{top_season}**, "
                    f"the strongest seasonal month ({format_currency(float(cal_month.iloc[0]))} combined sales)."
                )

    # 5. Sales growth or decline (Year-over-Year when ≥2 years, else period change)
    if "_year" in df.columns:
        yearly = df.groupby("_year", observed=True)[sales_col].sum().sort_index()
        if len(yearly) >= 2:
            prev_yr, latest_yr = int(yearly.index[-2]), int(yearly.index[-1])
            prev_val, latest_val = float(yearly.iloc[-2]), float(yearly.iloc[-1])
            if prev_val != 0:
                pct = ((latest_val - prev_val) / prev_val) * 100.0
                direction = "Growth" if pct >= 0 else "Decline"
                tone = "positive" if pct >= 0 else "negative"
                cards.append({
                    "icon": "📈" if pct >= 0 else "⚠️",
                    "label": f"Sales {direction} ({prev_yr}→{latest_yr})",
                    "value": f"{pct:+.1f}%",
                    "detail": f"{format_currency(prev_val)} → {format_currency(latest_val)}",
                    "tone": tone,
                })
        elif "_year_month" in df.columns:
            monthly_seq = df.groupby("_year_month", observed=True)[sales_col].sum().sort_index()
            if len(monthly_seq) >= 2:
                first_m, last_m = monthly_seq.index[0], monthly_seq.index[-1]
                first_val, last_val = float(monthly_seq.iloc[0]), float(monthly_seq.iloc[-1])
                if first_val != 0:
                    pct = ((last_val - first_val) / first_val) * 100.0
                    direction = "Growth" if pct >= 0 else "Decline"
                    tone = "positive" if pct >= 0 else "negative"
                    cards.append({
                        "icon": "📈" if pct >= 0 else "⚠️",
                        "label": f"Period {direction} ({pd.Timestamp(first_m).strftime('%b %y')}→{pd.Timestamp(last_m).strftime('%b %y')})",
                        "value": f"{pct:+.1f}%",
                        "detail": f"{format_currency(first_val)} → {format_currency(last_val)}",
                        "tone": tone,
                    })

    # 6. Profitability & discount-based recommendation (data-driven)
    if profit_col and profit_col in df.columns and sub_col and sub_col in df.columns:
        sub_agg = df.groupby(sub_col, observed=True).agg(
            Sales=(sales_col, "sum"),
            Profit=(profit_col, "sum"),
        )
        loss_subs = sub_agg[sub_agg["Profit"] < 0].sort_values("Profit")
        if not loss_subs.empty:
            worst_sub = str(loss_subs.index[0])
            worst_loss = float(loss_subs.iloc[0]["Profit"])
            if discount_col and discount_col in df.columns:
                avg_disc = float(df.loc[df[sub_col] == worst_sub, discount_col].mean()) * 100.0
                recommendations.insert(
                    0,
                    f"Review pricing and discounts for **{worst_sub}** — it generated a net loss of "
                    f"**{format_currency(worst_loss)}** with an average discount of **{avg_disc:.1f}%**."
                )
            else:
                recommendations.insert(
                    0,
                    f"Review cost structure and pricing for **{worst_sub}** — it generated a net loss of "
                    f"**{format_currency(worst_loss)}**."
                )

    if total_profit is not None and total_sales > 0:
        margin = (total_profit / total_sales) * 100.0
        summary_text = (
            f"Across the active selection, total revenue is **{format_currency(total_sales)}** "
            f"with **{format_currency(total_profit)}** in profit (**{margin:.1f}%** margin)."
        )
    else:
        summary_text = f"Across the active selection, total revenue is **{format_currency(total_sales)}**."

    if not recommendations:
        recommendations.append(
            "Continue tracking monthly category trends and regional profit margins to spot emerging opportunities early."
        )

    return {
        "cards": cards,
        "recommendations": recommendations[:4],
        "summary_text": summary_text,
    }

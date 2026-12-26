"""Business KPI calculations and analytical aggregations."""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------- KPIs
def kpi_total_revenue(df: pd.DataFrame) -> float:
    return float(df["sales"].sum()) if "sales" in df.columns else 0.0


def kpi_total_profit(df: pd.DataFrame) -> float:
    return float(df["profit"].sum()) if "profit" in df.columns else 0.0


def kpi_total_orders(df: pd.DataFrame) -> int:
    if "order_id" in df.columns:
        return int(df["order_id"].nunique())
    return int(len(df))


def kpi_total_quantity(df: pd.DataFrame) -> int:
    return int(df["quantity"].sum()) if "quantity" in df.columns else 0


def kpi_aov(df: pd.DataFrame) -> float:
    orders = kpi_total_orders(df)
    return kpi_total_revenue(df) / orders if orders else 0.0


def kpi_profit_margin(df: pd.DataFrame) -> float:
    revenue = kpi_total_revenue(df)
    profit = kpi_total_profit(df)
    return (profit / revenue) if revenue else 0.0


def kpi_customers(df: pd.DataFrame) -> int:
    if "customer_id" in df.columns:
        return int(df["customer_id"].nunique())
    if "customer" in df.columns:
        return int(df["customer"].nunique())
    return 0


def kpi_growth(df: pd.DataFrame) -> float:
    """Period-over-period revenue growth (last complete month vs prior)."""
    if "order_date" not in df.columns or "sales" not in df.columns:
        return 0.0
    monthly = (df.assign(month=df["order_date"].dt.to_period("M"))
               .groupby("month")["sales"].sum().sort_index())
    if len(monthly) < 2:
        return 0.0
    last = monthly.iloc[-1]
    prev = monthly.iloc[-2]
    return float((last - prev) / prev * 100) if prev else 0.0


# ---------------------------------------------------------------- Aggregations
def group_sales(df: pd.DataFrame, by: str, metric: str = "sales") -> pd.DataFrame:
    if by not in df.columns or metric not in df.columns:
        return pd.DataFrame()
    g = df.groupby(by, as_index=False)[metric].sum().sort_values(metric, ascending=False)
    return g


def monthly_trend(df: pd.DataFrame, metric: str = "sales") -> pd.DataFrame:
    if "order_date" not in df.columns or metric not in df.columns:
        return pd.DataFrame()
    tmp = df.assign(month=df["order_date"].dt.to_period("M").astype(str))
    return tmp.groupby("month", as_index=False)[metric].sum().sort_values("month")


def quarterly_trend(df: pd.DataFrame, metric: str = "sales") -> pd.DataFrame:
    if "order_date" not in df.columns or metric not in df.columns:
        return pd.DataFrame()
    tmp = df.assign(quarter=df["order_date"].dt.to_period("Q").astype(str))
    return tmp.groupby("quarter", as_index=False)[metric].sum().sort_values("quarter")


def yearly_trend(df: pd.DataFrame, metric: str = "sales") -> pd.DataFrame:
    if "order_date" not in df.columns or metric not in df.columns:
        return pd.DataFrame()
    tmp = df.assign(year=df["order_date"].dt.year)
    return tmp.groupby("year", as_index=False)[metric].sum().sort_values("year")


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Category-level revenue, profit, quantity, and margins."""
    if "category" not in df.columns:
        return pd.DataFrame()
    fields = [c for c in ("sales", "profit", "quantity") if c in df.columns]
    if not fields:
        return pd.DataFrame()
    g = df.groupby("category", as_index=False)[fields].sum()
    if "sales" in g.columns and "profit" in g.columns:
        g["profit_margin"] = (g["profit"] / g["sales"]).replace([np.inf, -np.inf], 0)
    if "sales" in g.columns:
        total = g["sales"].sum()
        g["contribution_%"] = (g["sales"] / total * 100) if total else 0
    return g.sort_values("sales", ascending=False) if "sales" in g.columns else g


def top_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if "product" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    g = (df.groupby("product", as_index=False)
         .agg(sales=("sales", "sum"),
              profit=("profit", "sum") if "profit" in df.columns else ("sales", "sum"),
              quantity=("quantity", "sum") if "quantity" in df.columns else ("sales", "size"),
              orders=("order_id", "nunique") if "order_id" in df.columns else ("sales", "size"))
         .sort_values("sales", ascending=False))
    return g.head(n)


def bottom_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if "product" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    g = (df.groupby("product", as_index=False)["sales"].sum()
         .sort_values("sales", ascending=True))
    return g.head(n)


def customer_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Segment-level revenue, orders, customers."""
    if "segment" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    if "order_id" in df.columns:
        agg["order_id"] = "nunique"
    if "customer_id" in df.columns:
        agg["customer_id"] = "nunique"
    g = df.groupby("segment", as_index=False).agg(agg)
    return g.sort_values("sales", ascending=False)


def top_customers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if "customer" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    if "order_id" in df.columns:
        agg["orders"] = ("order_id", "nunique")
    g = df.groupby("customer", as_index=False).agg(agg)
    return g.sort_values("sales", ascending=False).head(n)


def regional_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Region-level revenue and profit."""
    if "region" not in df.columns:
        return pd.DataFrame()
    fields = [c for c in ("sales", "profit", "quantity") if c in df.columns]
    if not fields:
        return pd.DataFrame()
    g = df.groupby("region", as_index=False)[fields].sum()
    if "sales" in g.columns and "profit" in g.columns:
        g["profit_margin"] = (g["profit"] / g["sales"]).replace([np.inf, -np.inf], 0)
    return g.sort_values("sales", ascending=False)


def state_performance(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    if "state" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    g = df.groupby("state", as_index=False).agg(agg)
    return g.sort_values("sales", ascending=False).head(n)


def recent_transactions(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return the n most recent transactions."""
    if "order_date" not in df.columns:
        return df.head(n)
    cols = [c for c in ("order_date", "order_id", "customer", "product",
                        "category", "sales", "profit", "quantity", "region")
            if c in df.columns]
    return df.sort_values("order_date", ascending=False)[cols].head(n)


# ---------------------------------------------------------------- Filters
def apply_filters(
    df: pd.DataFrame,
    start_date=None,
    end_date=None,
    categories: list[str] | None = None,
    regions: list[str] | None = None,
    segments: list[str] | None = None,
    search: str | None = None,
) -> pd.DataFrame:
    """Apply the interactive filters used across pages."""
    out = df.copy()

    if start_date and "order_date" in out.columns:
        out = out[out["order_date"] >= pd.to_datetime(start_date)]
    if end_date and "order_date" in out.columns:
        out = out[out["order_date"] <= pd.to_datetime(end_date)]

    if categories and "category" in out.columns:
        out = out[out["category"].isin(categories)]
    if regions and "region" in out.columns:
        out = out[out["region"].isin(regions)]
    if segments and "segment" in out.columns:
        out = out[out["segment"].isin(segments)]

    if search:
        text_cols = [c for c in ("product", "customer", "order_id", "category")
                     if c in out.columns]
        if text_cols:
            mask = pd.Series(False, index=out.index)
            for c in text_cols:
                mask |= out[c].astype(str).str.contains(search, case=False, na=False)
            out = out[mask]

    return out
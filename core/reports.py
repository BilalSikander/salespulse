"""Report generation and export utilities."""
from __future__ import annotations

from io import BytesIO

import pandas as pd


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Encode a DataFrame as UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Report") -> bytes:
    """Encode a DataFrame as an XLSX file."""
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return buf.getvalue()


def build_summary_report(
    df: pd.DataFrame,
    kpis: dict,
    filters: dict,
) -> pd.DataFrame:
    """Build a one-page summary of KPIs and active filters."""
    rows = [{"Section": "KPI", "Metric": k, "Value": v} for k, v in kpis.items()]
    rows += [{"Section": "Filter", "Metric": k, "Value": str(v)}
             for k, v in filters.items()]
    rows += [
        {"Section": "Data", "Metric": "Rows in filtered set", "Value": len(df)},
        {"Section": "Data", "Metric": "Columns", "Value": len(df.columns)},
    ]
    return pd.DataFrame(rows)


def build_category_report(df: pd.DataFrame) -> pd.DataFrame:
    if "category" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    if "quantity" in df.columns:
        agg["quantity"] = "sum"
    g = df.groupby("category", as_index=False).agg(agg).sort_values("sales", ascending=False)
    return g


def build_monthly_report(df: pd.DataFrame) -> pd.DataFrame:
    if "order_date" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    tmp = df.assign(month=df["order_date"].dt.to_period("M").astype(str))
    agg = {"sales": "sum"}
    if "profit" in tmp.columns:
        agg["profit"] = "sum"
    return tmp.groupby("month", as_index=False).agg(agg).sort_values("month")


def build_region_report(df: pd.DataFrame) -> pd.DataFrame:
    if "region" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    return df.groupby("region", as_index=False).agg(agg).sort_values("sales", ascending=False)


def build_product_report(df: pd.DataFrame) -> pd.DataFrame:
    if "product" not in df.columns or "sales" not in df.columns:
        return pd.DataFrame()
    agg = {"sales": "sum"}
    if "profit" in df.columns:
        agg["profit"] = "sum"
    if "quantity" in df.columns:
        agg["quantity"] = "sum"
    return df.groupby("product", as_index=False).agg(agg).sort_values("sales", ascending=False)
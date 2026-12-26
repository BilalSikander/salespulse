"""Data cleaning, type coercion, and feature preparation."""
from __future__ import annotations

import numpy as np
import pandas as pd


def coerce_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Parse date columns to datetime, dropping invalid rows."""
    for col in ("order_date", "ship_date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def coerce_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure numeric business fields are truly numeric."""
    numeric_fields = ("sales", "profit", "quantity", "discount")
    for col in numeric_fields:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning: dates, numerics, dedupe, basic imputation."""
    df = df.copy()

    # Strip whitespace in string columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()

    df = coerce_dates(df)
    df = coerce_numeric(df)

    # Drop rows with no order_date or no sales — they cannot be used
    required = [c for c in ("order_date", "sales") if c in df.columns]
    for col in required:
        df = df[df[col].notna()]

    # Fill missing categorical values
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].replace("", np.nan).fillna("Unknown")

    # Fill missing numerics with 0
    for col in ("profit", "quantity", "discount"):
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Remove exact duplicate rows
    df = df.drop_duplicates()

    # Derived helper columns
    if "order_date" in df.columns:
        df["year"] = df["order_date"].dt.year
        df["month"] = df["order_date"].dt.month
        df["month_name"] = df["order_date"].dt.strftime("%b")
        df["quarter"] = df["order_date"].dt.quarter
        df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
        df["weekday"] = df["order_date"].dt.day_name()

    if "profit" in df.columns and "sales" in df.columns:
        df["profit_margin"] = np.where(
            df["sales"] > 0, df["profit"] / df["sales"], 0
        )
        df["profit_margin"] = df["profit_margin"].replace([np.inf, -np.inf], 0)

    if "quantity" in df.columns and "sales" in df.columns:
        df["unit_price"] = np.where(
            df["quantity"] > 0, df["sales"] / df["quantity"], 0
        )

    return df.reset_index(drop=True)


def diagnostics(df: pd.DataFrame) -> dict:
    """Return diagnostics for the upload/preprocessing page."""
    return {
        "shape": df.shape,
        "dtypes": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "missing_pct": (df.isna().sum() / len(df) * 100).round(2),
        "duplicates": int(df.duplicated().sum()),
        "date_range": _date_range(df),
    }


def _date_range(df: pd.DataFrame) -> dict | None:
    if "order_date" not in df.columns:
        return None
    dates = df["order_date"].dropna()
    if dates.empty:
        return None
    return {
        "min": dates.min().strftime("%Y-%m-%d"),
        "max": dates.max().strftime("%Y-%m-%d"),
        "days": (dates.max() - dates.min()).days,
    }
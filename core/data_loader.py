"""Load, validate, and map business datasets."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from config import (
    DATA_DIR,
    FIELD_ALIASES,
    REQUIRED_FIELDS,
    SAMPLE_DATASET,
    SUPERSTORE_COLUMNS,
)


def _normalize(name: str) -> str:
    return str(name).strip().lower().replace("_", " ")


def auto_map_columns(columns: list[str]) -> dict[str, str]:
    """Attempt to auto-map raw columns to canonical business fields."""
    mapping: dict[str, str] = {}
    normalized = {_normalize(c): c for c in columns}

    for canonical, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break
    return mapping


def load_from_upload(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel file from raw bytes."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "csv":
        for sep in [",", ";", "\t", "|"]:
            try:
                df = pd.read_csv(BytesIO(file_bytes), sep=sep)
                if df.shape[1] > 1:
                    return df
            except Exception:
                continue
        return pd.read_csv(BytesIO(file_bytes))
    if ext in ("xlsx", "xls"):
        return pd.read_excel(BytesIO(file_bytes))
    raise ValueError(f"Unsupported file type: .{ext}")


def load_sample() -> pd.DataFrame:
    """Load the bundled sample Superstore dataset if available."""
    if not SAMPLE_DATASET.exists():
        raise FileNotFoundError(
            f"Sample dataset not found at {SAMPLE_DATASET}. "
            "Upload a CSV or place a dataset in data/."
        )
    return pd.read_csv(SAMPLE_DATASET)


def validate_upload(df: pd.DataFrame) -> tuple[bool, list[str]]:
    """Return (is_valid, list_of_issues)."""
    issues: list[str] = []
    if df is None or df.empty:
        issues.append("The uploaded file is empty.")
    if df.shape[1] < 2:
        issues.append("The dataset must contain at least 2 columns.")
    if df.shape[0] < 1:
        issues.append("The dataset contains no data rows.")
    return (len(issues) == 0), issues


def apply_column_mapping(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    """Rename source columns to canonical business field names."""
    rename = {src: canonical for canonical, src in mapping.items() if src}
    return df.rename(columns=rename)


def missing_required_fields(df: pd.DataFrame) -> list[str]:
    """Return list of required fields not present in the DataFrame."""
    return [f for f in REQUIRED_FIELDS if f not in df.columns]


def dataset_summary(df: pd.DataFrame) -> dict:
    """Headline stats used on the Overview page."""
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_cells": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
    }
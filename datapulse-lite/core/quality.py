"""
core/quality.py
Three independent quality checks:
  1. Missing value analysis
  2. Duplicate row detection
  3. Schema validation against an expected schema
"""
from __future__ import annotations

import pandas as pd


def missing_values(df: pd.DataFrame) -> dict:
    """
    Return per-column missing value counts and percentages.
    Only includes columns that have at least one missing value.
    """
    total = len(df)
    findings = []
    for col in df.columns:
        n = int(df[col].isna().sum())
        if n > 0:
            findings.append({
                "column": col,
                "missing_count": n,
                "missing_pct": round(n / total * 100, 2),
            })
    return {
        "total_rows": total,
        "columns_with_missing": len(findings),
        "findings": findings,
    }


def duplicate_rows(df: pd.DataFrame) -> dict:
    """
    Detect fully duplicate rows.
    Returns count, percentage, and the indices of duplicate rows.
    """
    mask = df.duplicated(keep="first")
    dup_indices = df.index[mask].tolist()
    return {
        "total_rows": len(df),
        "duplicate_count": int(mask.sum()),
        "duplicate_pct": round(mask.mean() * 100, 2),
        "duplicate_indices": dup_indices,
    }


def validate_schema(df: pd.DataFrame, expected_schema: dict[str, str]) -> dict:
    """
    Validate the DataFrame against an expected schema.

    Parameters
    ----------
    expected_schema : {column_name: expected_dtype_string}
        e.g. {"age": "int64", "name": "object"}

    Returns
    -------
    {
        "missing_columns": [...],   columns in expected but not in df
        "extra_columns":   [...],   columns in df but not in expected
        "type_mismatches": [...],   columns present but with wrong dtype
        "valid": bool
    }
    """
    actual = {col: str(df[col].dtype) for col in df.columns}
    expected_cols = set(expected_schema.keys())
    actual_cols = set(actual.keys())

    missing_cols = sorted(expected_cols - actual_cols)
    extra_cols = sorted(actual_cols - expected_cols)

    type_mismatches = []
    for col in expected_cols & actual_cols:
        if actual[col] != expected_schema[col]:
            type_mismatches.append({
                "column": col,
                "expected": expected_schema[col],
                "actual": actual[col],
            })

    return {
        "missing_columns": missing_cols,
        "extra_columns": extra_cols,
        "type_mismatches": type_mismatches,
        "valid": not missing_cols and not type_mismatches,
    }

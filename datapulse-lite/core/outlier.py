"""
core/outlier.py
IQR-based outlier detection for all numerical columns.
"""
from __future__ import annotations

import pandas as pd


def detect_outliers(df: pd.DataFrame, iqr_multiplier: float = 1.5) -> dict:
    """
    Detect outliers in every numerical column using the IQR method.

    A value is an outlier if it falls below  Q1 - multiplier*IQR
    or above  Q3 + multiplier*IQR.

    Returns
    -------
    {
        "iqr_multiplier": float,
        "columns": [
            {
                "column": str,
                "q1": float, "q3": float, "iqr": float,
                "lower_fence": float, "upper_fence": float,
                "outlier_count": int,
                "outlier_pct": float,
                "outlier_indices": [int, ...]
            },
            ...
        ],
        "total_outlier_rows": int   # unique rows flagged in any column
    }
    """
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    results = []
    all_outlier_indices: set[int] = set()

    for col in numeric_cols:
        series = df[col].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - iqr_multiplier * iqr
        upper = q3 + iqr_multiplier * iqr

        mask = (df[col] < lower) | (df[col] > upper)
        indices = df.index[mask & df[col].notna()].tolist()
        all_outlier_indices.update(indices)

        results.append({
            "column": col,
            "q1": round(q1, 6),
            "q3": round(q3, 6),
            "iqr": round(iqr, 6),
            "lower_fence": round(lower, 6),
            "upper_fence": round(upper, 6),
            "outlier_count": len(indices),
            "outlier_pct": round(len(indices) / len(df) * 100, 2),
            "outlier_indices": indices,
        })

    return {
        "iqr_multiplier": iqr_multiplier,
        "columns": results,
        "total_outlier_rows": len(all_outlier_indices),
    }

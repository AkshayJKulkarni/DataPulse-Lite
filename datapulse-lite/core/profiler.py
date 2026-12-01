"""
core/profiler.py
Comprehensive per-column statistical profiling.
"""
from __future__ import annotations

import pandas as pd


def _safe_float(val) -> float | None:
    try:
        return round(float(val), 6)
    except (TypeError, ValueError):
        return None


def profile(df: pd.DataFrame) -> dict:
    """
    Compute a full statistical profile of the DataFrame.

    Returns
    -------
    {
        "row_count": int,
        "column_count": int,
        "columns": [ { per-column stats } ]
    }
    """
    columns = []
    for col in df.columns:
        series = df[col]
        col_stat: dict = {
            "name": col,
            "dtype": str(series.dtype),
            "count": int(series.count()),
            "null_count": int(series.isna().sum()),
            "null_pct": round(series.isna().mean() * 100, 2),
            "unique_count": int(series.nunique(dropna=False)),
        }

        if pd.api.types.is_numeric_dtype(series):
            desc = series.describe(percentiles=[0.25, 0.5, 0.75])
            col_stat.update({
                "min": _safe_float(desc.get("min")),
                "max": _safe_float(desc.get("max")),
                "mean": _safe_float(desc.get("mean")),
                "std": _safe_float(desc.get("std")),
                "p25": _safe_float(desc.get("25%")),
                "p50": _safe_float(desc.get("50%")),
                "p75": _safe_float(desc.get("75%")),
            })
        else:
            top = series.mode(dropna=True)
            col_stat.update({
                "top_value": str(top.iloc[0]) if not top.empty else None,
                "top_freq": int((series == top.iloc[0]).sum()) if not top.empty else 0,
            })

        columns.append(col_stat)

    return {
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": columns,
    }

"""
core/versioning.py
Dataset version comparison:
  - Schema diff  : added, removed, type-changed columns
  - Distribution : delegates to core.drift for statistical comparison
"""
from __future__ import annotations

import pandas as pd

from core.drift import detect_drift


def compare_versions(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    alpha: float = 0.05,
) -> dict:
    """
    Compare two dataset versions.

    Returns
    -------
    {
        "schema_diff": {
            "added_columns":   [...],   in current, not in reference
            "removed_columns": [...],   in reference, not in current
            "type_changes":    [{"column", "reference_dtype", "current_dtype"}, ...]
        },
        "row_count_reference": int,
        "row_count_current":   int,
        "drift": { ... }   # full output from detect_drift
    }
    """
    ref_schema = {col: str(reference[col].dtype) for col in reference.columns}
    cur_schema = {col: str(current[col].dtype) for col in current.columns}

    ref_cols = set(ref_schema.keys())
    cur_cols = set(cur_schema.keys())

    added = sorted(cur_cols - ref_cols)
    removed = sorted(ref_cols - cur_cols)
    type_changes = [
        {
            "column": col,
            "reference_dtype": ref_schema[col],
            "current_dtype": cur_schema[col],
        }
        for col in ref_cols & cur_cols
        if ref_schema[col] != cur_schema[col]
    ]

    drift_report = detect_drift(reference, current, alpha=alpha)

    return {
        "schema_diff": {
            "added_columns": added,
            "removed_columns": removed,
            "type_changes": type_changes,
        },
        "row_count_reference": len(reference),
        "row_count_current": len(current),
        "drift": drift_report,
    }

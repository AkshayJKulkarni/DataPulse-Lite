"""
core/drift.py
Distribution drift detection between a reference and a current dataset.

  - Numerical columns  : two-sample Kolmogorov-Smirnov test
  - Categorical columns: Chi-square goodness-of-fit test
      (skipped when any expected cell frequency < 5 — reported as "insufficient_data")
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


_MIN_EXPECTED_FREQ = 5  # Chi-square validity threshold


def detect_drift(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    alpha: float = 0.05,
) -> dict:
    """
    Compare distributions of every common column between reference and current.

    Parameters
    ----------
    reference : baseline DataFrame
    current   : new DataFrame to compare against the baseline
    alpha     : significance level for drift flagging (default 0.05)

    Returns
    -------
    {
        "alpha": float,
        "columns_tested": int,
        "columns_drifted": int,
        "results": [
            {
                "column": str,
                "test": "ks" | "chi2" | "skipped" | "insufficient_data",
                "statistic": float | None,
                "p_value": float | None,
                "drifted": bool,
                "reason": str          # human-readable explanation
            },
            ...
        ]
    }
    """
    common_cols = [c for c in reference.columns if c in current.columns]
    results = []

    for col in common_cols:
        ref_series = reference[col].dropna()
        cur_series = current[col].dropna()

        if ref_series.empty or cur_series.empty:
            results.append(_skipped(col, "one or both series are empty after dropping nulls"))
            continue

        if pd.api.types.is_numeric_dtype(ref_series) and pd.api.types.is_numeric_dtype(cur_series):
            result = _ks_test(col, ref_series, cur_series, alpha)
        else:
            result = _chi2_test(col, ref_series.astype(str), cur_series.astype(str), alpha)

        results.append(result)

    drifted = sum(1 for r in results if r["drifted"])
    return {
        "alpha": alpha,
        "columns_tested": len(results),
        "columns_drifted": drifted,
        "results": results,
    }


def _ks_test(col: str, ref: pd.Series, cur: pd.Series, alpha: float) -> dict:
    stat, p_value = stats.ks_2samp(ref.values, cur.values)
    drifted = bool(p_value < alpha)
    reason = (
        f"KS statistic={stat:.4f}, p={p_value:.4f} — "
        + ("significant drift detected" if drifted else "no significant drift")
    )
    return {
        "column": col,
        "test": "ks",
        "statistic": round(float(stat), 6),
        "p_value": round(float(p_value), 6),
        "drifted": drifted,
        "reason": reason,
    }


def _chi2_test(col: str, ref: pd.Series, cur: pd.Series, alpha: float) -> dict:
    all_cats = pd.Index(set(ref.unique()) | set(cur.unique()))
    ref_counts = ref.value_counts().reindex(all_cats, fill_value=0)
    cur_counts = cur.value_counts().reindex(all_cats, fill_value=0)

    # Scale reference counts to match current total so expected freqs are comparable
    ref_total = ref_counts.sum()
    cur_total = cur_counts.sum()
    if ref_total == 0 or cur_total == 0:
        return _skipped(col, "zero total counts in one series")

    expected = ref_counts * (cur_total / ref_total)

    if (expected < _MIN_EXPECTED_FREQ).any():
        return {
            "column": col,
            "test": "insufficient_data",
            "statistic": None,
            "p_value": None,
            "drifted": False,
            "reason": (
                f"Chi-square skipped: expected cell frequency < {_MIN_EXPECTED_FREQ} "
                "in one or more categories. Increase dataset size for reliable results."
            ),
        }

    stat, p_value = stats.chisquare(f_obs=cur_counts.values, f_exp=expected.values)
    drifted = bool(p_value < alpha)
    reason = (
        f"Chi-square statistic={stat:.4f}, p={p_value:.4f} — "
        + ("significant drift detected" if drifted else "no significant drift")
    )
    return {
        "column": col,
        "test": "chi2",
        "statistic": round(float(stat), 6),
        "p_value": round(float(p_value), 6),
        "drifted": drifted,
        "reason": reason,
    }


def _skipped(col: str, reason: str) -> dict:
    return {
        "column": col,
        "test": "skipped",
        "statistic": None,
        "p_value": None,
        "drifted": False,
        "reason": reason,
    }

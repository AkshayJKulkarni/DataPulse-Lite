"""tests/test_drift.py"""
import numpy as np
import pandas as pd
import pytest
from core.drift import detect_drift


def test_no_drift_identical(reference_df):
    """Identical datasets should produce no drift."""
    result = detect_drift(reference_df, reference_df.copy())
    assert result["columns_drifted"] == 0


def test_numerical_drift_detected(reference_df, drifted_df):
    """Amount shifted from ₹1,000 to ₹4,500 must be flagged as drifted."""
    result = detect_drift(reference_df, drifted_df)
    amount = next(r for r in result["results"] if r["column"] == "amount")
    assert amount["test"] == "ks"
    assert amount["drifted"] is True
    assert amount["p_value"] < 0.05


def test_categorical_no_drift(reference_df):
    """Same categorical distribution should not drift."""
    result = detect_drift(reference_df, reference_df.copy())
    cat = next(r for r in result["results"] if r["column"] == "category")
    assert cat["drifted"] is False


def test_categorical_drift_detected():
    """Heavily skewed category distribution should be flagged."""
    rng = np.random.default_rng(10)
    ref = pd.DataFrame({"cat": rng.choice(["A", "B", "C"], size=300, p=[1/3, 1/3, 1/3]).tolist()})
    cur = pd.DataFrame({"cat": rng.choice(["A", "B", "C"], size=300, p=[0.9, 0.05, 0.05]).tolist()})
    result = detect_drift(ref, cur)
    cat = next(r for r in result["results"] if r["column"] == "cat")
    assert cat["test"] == "chi2"
    assert cat["drifted"] is True


def test_insufficient_data_skips_chi2():
    """Chi-square should be skipped when expected cell frequency < 5."""
    ref = pd.DataFrame({"cat": ["A", "B", "C", "D", "E"]})
    cur = pd.DataFrame({"cat": ["A", "B", "C", "D", "F"]})
    result = detect_drift(ref, cur)
    cat = result["results"][0]
    assert cat["test"] == "insufficient_data"
    assert cat["drifted"] is False


def test_alpha_threshold(reference_df, drifted_df):
    """At very strict alpha=0.001 the drift should still be detected for large shift."""
    result = detect_drift(reference_df, drifted_df, alpha=0.001)
    amount = next(r for r in result["results"] if r["column"] == "amount")
    assert amount["drifted"] is True


def test_result_structure(reference_df, drifted_df):
    result = detect_drift(reference_df, drifted_df)
    assert "alpha" in result
    assert "columns_tested" in result
    assert "columns_drifted" in result
    for r in result["results"]:
        assert "column" in r
        assert "test" in r
        assert "drifted" in r
        assert "reason" in r

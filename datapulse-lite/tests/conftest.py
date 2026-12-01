"""
tests/conftest.py
Shared pytest fixtures providing deterministic DataFrames and temp files.
"""
from __future__ import annotations

import io
import pytest
import numpy as np
import pandas as pd


@pytest.fixture
def clean_df() -> pd.DataFrame:
    """A small, clean DataFrame with no nulls, no duplicates, no outliers."""
    rng = np.random.default_rng(42)
    return pd.DataFrame({
        "id": range(1, 101),
        "amount": rng.normal(loc=1000.0, scale=50.0, size=100).round(2),
        "category": rng.choice(["A", "B", "C"], size=100).tolist(),
        "score": rng.integers(1, 10, size=100).astype(float),
    })


@pytest.fixture
def dirty_df() -> pd.DataFrame:
    """DataFrame with known nulls, duplicates, and outliers."""
    rng = np.random.default_rng(0)
    base = pd.DataFrame({
        "id": range(1, 51),
        "amount": rng.normal(loc=1000.0, scale=50.0, size=50).round(2),
        "category": rng.choice(["A", "B", "C"], size=50).tolist(),
        "score": rng.integers(1, 10, size=50).astype(float),
    })
    # Append 15 exact duplicate rows BEFORE injecting nulls/outliers
    df = pd.concat([base, base.iloc[0:15]], ignore_index=True)
    # Inject nulls (into rows beyond the first 50 so duplicates stay exact)
    df.loc[50, "amount"] = None
    df.loc[51, "category"] = None
    # Inject outliers
    df.loc[52, "amount"] = 9999.0
    df.loc[53, "amount"] = -5000.0
    return df


@pytest.fixture
def reference_df() -> pd.DataFrame:
    """Reference dataset: amount centred around ₹1,000."""
    rng = np.random.default_rng(1)
    return pd.DataFrame({
        "amount": rng.normal(loc=1000.0, scale=100.0, size=200).round(2),
        "category": rng.choice(["A", "B", "C"], size=200).tolist(),
    })


@pytest.fixture
def drifted_df() -> pd.DataFrame:
    """Current dataset: amount shifted to ₹4,500 — clear numerical drift."""
    rng = np.random.default_rng(2)
    return pd.DataFrame({
        "amount": rng.normal(loc=4500.0, scale=100.0, size=200).round(2),
        "category": rng.choice(["A", "B", "C"], size=200).tolist(),
    })


@pytest.fixture
def csv_bytes(clean_df) -> bytes:
    buf = io.BytesIO()
    clean_df.to_csv(buf, index=False)
    return buf.getvalue()


@pytest.fixture
def parquet_bytes(clean_df) -> bytes:
    buf = io.BytesIO()
    clean_df.to_parquet(buf, index=False, engine="pyarrow")
    return buf.getvalue()

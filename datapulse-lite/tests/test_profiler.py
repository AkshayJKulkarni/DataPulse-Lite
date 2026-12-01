"""tests/test_profiler.py"""
from core.profiler import profile


def test_profile_shape(clean_df):
    result = profile(clean_df)
    assert result["row_count"] == 100
    assert result["column_count"] == 4
    assert len(result["columns"]) == 4


def test_profile_numeric_fields(clean_df):
    col = next(c for c in profile(clean_df)["columns"] if c["name"] == "amount")
    assert col["mean"] is not None
    assert col["p50"] is not None
    assert col["null_count"] == 0


def test_profile_categorical_fields(clean_df):
    col = next(c for c in profile(clean_df)["columns"] if c["name"] == "category")
    assert col["top_value"] in ("A", "B", "C")
    assert "mean" not in col


def test_profile_null_counts(dirty_df):
    result = profile(dirty_df)
    amount_col = next(c for c in result["columns"] if c["name"] == "amount")
    assert amount_col["null_count"] == 1

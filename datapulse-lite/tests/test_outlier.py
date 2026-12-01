"""tests/test_outlier.py"""
from core.outlier import detect_outliers


def test_no_outliers_clean(clean_df):
    result = detect_outliers(clean_df)
    amount_col = next(c for c in result["columns"] if c["column"] == "amount")
    # clean_df has no extreme values; outlier count should be 0 or very low
    assert amount_col["outlier_count"] == 0


def test_outliers_detected_dirty(dirty_df):
    result = detect_outliers(dirty_df)
    amount_col = next(c for c in result["columns"] if c["column"] == "amount")
    # We injected 9999 and -5000 into amount
    assert amount_col["outlier_count"] >= 2


def test_outlier_indices_present(dirty_df):
    result = detect_outliers(dirty_df)
    amount_col = next(c for c in result["columns"] if c["column"] == "amount")
    assert len(amount_col["outlier_indices"]) == amount_col["outlier_count"]


def test_fence_values(clean_df):
    result = detect_outliers(clean_df)
    for col in result["columns"]:
        assert col["lower_fence"] < col["upper_fence"]
        assert col["iqr"] >= 0


def test_total_outlier_rows(dirty_df):
    result = detect_outliers(dirty_df)
    assert result["total_outlier_rows"] >= 2

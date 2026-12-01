"""tests/test_quality.py"""
from core.quality import duplicate_rows, missing_values, validate_schema


def test_missing_values_clean(clean_df):
    result = missing_values(clean_df)
    assert result["columns_with_missing"] == 0
    assert result["findings"] == []


def test_missing_values_dirty(dirty_df):
    result = missing_values(dirty_df)
    assert result["columns_with_missing"] >= 1
    cols = [f["column"] for f in result["findings"]]
    assert "amount" in cols


def test_duplicate_rows_clean(clean_df):
    result = duplicate_rows(clean_df)
    assert result["duplicate_count"] == 0


def test_duplicate_rows_dirty(dirty_df):
    result = duplicate_rows(dirty_df)
    assert result["duplicate_count"] >= 11


def test_schema_valid(clean_df):
    expected = {col: str(clean_df[col].dtype) for col in clean_df.columns}
    result = validate_schema(clean_df, expected)
    assert result["valid"] is True
    assert result["missing_columns"] == []
    assert result["type_mismatches"] == []


def test_schema_missing_column(clean_df):
    expected = {"amount": "float64", "nonexistent": "int64"}
    result = validate_schema(clean_df, expected)
    assert "nonexistent" in result["missing_columns"]


def test_schema_type_mismatch(clean_df):
    expected = {col: str(clean_df[col].dtype) for col in clean_df.columns}
    expected["id"] = "float64"   # id is actually int64
    result = validate_schema(clean_df, expected)
    assert any(m["column"] == "id" for m in result["type_mismatches"])
    assert result["valid"] is False

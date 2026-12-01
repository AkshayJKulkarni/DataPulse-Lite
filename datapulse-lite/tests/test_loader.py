"""tests/test_loader.py"""
import pytest
from core.loader import load, schema_from_df


def test_load_csv(csv_bytes):
    df, schema = load(csv_bytes, "csv")
    assert len(df) == 100
    assert "amount" in schema


def test_load_parquet(parquet_bytes):
    df, schema = load(parquet_bytes, "parquet")
    assert len(df) == 100
    assert "amount" in schema


def test_load_unsupported_format(csv_bytes):
    with pytest.raises(ValueError, match="Unsupported format"):
        load(csv_bytes, "xlsx")


def test_schema_from_df(clean_df):
    schema = schema_from_df(clean_df)
    assert set(schema.keys()) == set(clean_df.columns)
    assert schema["category"] == "object"

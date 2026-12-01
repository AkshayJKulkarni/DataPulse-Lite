"""tests/test_versioning.py"""
import pandas as pd
from core.versioning import compare_versions


def test_no_changes_identical(reference_df):
    result = compare_versions(reference_df, reference_df.copy())
    diff = result["schema_diff"]
    assert diff["added_columns"] == []
    assert diff["removed_columns"] == []
    assert diff["type_changes"] == []


def test_added_column_detected(reference_df):
    current = reference_df.copy()
    current["new_col"] = 1
    result = compare_versions(reference_df, current)
    assert "new_col" in result["schema_diff"]["added_columns"]


def test_removed_column_detected(reference_df):
    current = reference_df.drop(columns=["category"])
    result = compare_versions(reference_df, current)
    assert "category" in result["schema_diff"]["removed_columns"]


def test_type_change_detected(reference_df):
    current = reference_df.copy()
    current["amount"] = current["amount"].astype(str)
    result = compare_versions(reference_df, current)
    changes = result["schema_diff"]["type_changes"]
    assert any(c["column"] == "amount" for c in changes)


def test_distribution_drift_in_version(reference_df, drifted_df):
    result = compare_versions(reference_df, drifted_df)
    amount = next(r for r in result["drift"]["results"] if r["column"] == "amount")
    assert amount["drifted"] is True


def test_row_counts_reported(reference_df, drifted_df):
    result = compare_versions(reference_df, drifted_df)
    assert result["row_count_reference"] == len(reference_df)
    assert result["row_count_current"] == len(drifted_df)

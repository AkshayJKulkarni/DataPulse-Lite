"""
api/schemas.py
Pydantic models for all API request bodies and response payloads.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared
# ---------------------------------------------------------------------------

class ColumnStat(BaseModel):
    name: str
    dtype: str
    count: int
    null_count: int
    null_pct: float
    unique_count: int
    # numerical only
    min: float | None = None
    max: float | None = None
    mean: float | None = None
    std: float | None = None
    p25: float | None = None
    p50: float | None = None
    p75: float | None = None
    # categorical only
    top_value: str | None = None
    top_freq: int | None = None


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

class ProfileResponse(BaseModel):
    row_count: int
    column_count: int
    columns: list[ColumnStat]


# ---------------------------------------------------------------------------
# Quality
# ---------------------------------------------------------------------------

class MissingFinding(BaseModel):
    column: str
    missing_count: int
    missing_pct: float


class MissingResponse(BaseModel):
    total_rows: int
    columns_with_missing: int
    findings: list[MissingFinding]


class DuplicateResponse(BaseModel):
    total_rows: int
    duplicate_count: int
    duplicate_pct: float
    duplicate_indices: list[int]


class TypeMismatch(BaseModel):
    column: str
    expected: str
    actual: str


class SchemaValidationRequest(BaseModel):
    expected_schema: dict[str, str] = Field(
        ..., description="Map of column name to expected dtype string, e.g. {'age': 'int64'}"
    )


class SchemaValidationResponse(BaseModel):
    missing_columns: list[str]
    extra_columns: list[str]
    type_mismatches: list[TypeMismatch]
    valid: bool


# ---------------------------------------------------------------------------
# Outlier
# ---------------------------------------------------------------------------

class OutlierColumnResult(BaseModel):
    column: str
    q1: float
    q3: float
    iqr: float
    lower_fence: float
    upper_fence: float
    outlier_count: int
    outlier_pct: float
    outlier_indices: list[int]


class OutlierResponse(BaseModel):
    iqr_multiplier: float
    columns: list[OutlierColumnResult]
    total_outlier_rows: int


# ---------------------------------------------------------------------------
# Drift
# ---------------------------------------------------------------------------

class DriftColumnResult(BaseModel):
    column: str
    test: str
    statistic: float | None
    p_value: float | None
    drifted: bool
    reason: str


class DriftResponse(BaseModel):
    alpha: float
    columns_tested: int
    columns_drifted: int
    results: list[DriftColumnResult]


# ---------------------------------------------------------------------------
# Version comparison
# ---------------------------------------------------------------------------

class TypeChange(BaseModel):
    column: str
    reference_dtype: str
    current_dtype: str


class SchemaDiff(BaseModel):
    added_columns: list[str]
    removed_columns: list[str]
    type_changes: list[TypeChange]


class VersionResponse(BaseModel):
    schema_diff: SchemaDiff
    row_count_reference: int
    row_count_current: int
    drift: DriftResponse


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

class ExportRequest(BaseModel):
    file_format: str = Field("csv", description="'csv' or 'parquet'")
    drop_indices: list[int] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    detail: str

"""
api/routes/quality.py
Quality check endpoints:
  POST /quality/missing   — missing value analysis
  POST /quality/duplicates — duplicate row detection
  POST /quality/schema    — schema validation against a supplied expected schema
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from api.schemas import SchemaValidationRequest
from core.quality import duplicate_rows, missing_values, validate_schema

router = APIRouter()


def _require_df(request: Request):
    df = getattr(request.app.state, "df", None)
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded. Call POST /upload first.")
    return df


@router.post("/quality/missing")
def check_missing(request: Request):
    return missing_values(_require_df(request))


@router.post("/quality/duplicates")
def check_duplicates(request: Request):
    return duplicate_rows(_require_df(request))


@router.post("/quality/schema")
def check_schema(request: Request, body: SchemaValidationRequest):
    return validate_schema(_require_df(request), body.expected_schema)

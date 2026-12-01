"""
api/routes/data.py
GET /data/columns        — list column names and dtypes for primary dataset
GET /data/values/{col}   — return up to max_rows values for a column (primary)
GET /data/ref/values/{col} — same for reference dataset
Used by the frontend to build distribution charts from real data.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

router = APIRouter()

_MAX_ROWS = 2000   # cap to keep payloads small


def _require(request: Request, attr: str, label: str):
    df = getattr(request.app.state, attr, None)
    if df is None:
        raise HTTPException(status_code=400, detail=f"No {label} dataset uploaded.")
    return df


@router.get("/data/columns")
def get_columns(request: Request):
    df = _require(request, "df", "primary")
    return [{"name": c, "dtype": str(df[c].dtype)} for c in df.columns]


@router.get("/data/ref/columns")
def get_ref_columns(request: Request):
    df = _require(request, "ref_df", "reference")
    return [{"name": c, "dtype": str(df[c].dtype)} for c in df.columns]


@router.get("/data/values/{col}")
def get_column_values(request: Request, col: str, max_rows: int = Query(_MAX_ROWS, le=5000)):
    df = _require(request, "df", "primary")
    if col not in df.columns:
        raise HTTPException(status_code=404, detail=f"Column '{col}' not found.")
    series = df[col].dropna().head(max_rows)
    return {"column": col, "dtype": str(df[col].dtype), "values": series.tolist()}


@router.get("/data/ref/values/{col}")
def get_ref_column_values(request: Request, col: str, max_rows: int = Query(_MAX_ROWS, le=5000)):
    df = _require(request, "ref_df", "reference")
    if col not in df.columns:
        raise HTTPException(status_code=404, detail=f"Column '{col}' not found.")
    series = df[col].dropna().head(max_rows)
    return {"column": col, "dtype": str(df[col].dtype), "values": series.tolist()}

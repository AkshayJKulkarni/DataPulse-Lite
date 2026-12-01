"""
api/routes/upload.py
POST /upload  — ingest a CSV or Parquet file.
The parsed DataFrame is stored in app.state for reuse by other routes.
"""
from __future__ import annotations

import os

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from core.loader import load

router = APIRouter()

# Persistent cache directory — survives uvicorn --reload
_CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", ".dataset_cache")
os.makedirs(_CACHE_DIR, exist_ok=True)

PRIMARY_PATH   = os.path.join(_CACHE_DIR, "primary.parquet")
REFERENCE_PATH = os.path.join(_CACHE_DIR, "reference.parquet")


def _save(df: pd.DataFrame, path: str) -> None:
    df.to_parquet(path, index=False, engine="pyarrow")


def _load_cached(path: str):
    """Return (DataFrame, schema) from cache, or (None, None) if not present."""
    if os.path.exists(path):
        try:
            df = pd.read_parquet(path, engine="pyarrow")
            schema = {col: str(df[col].dtype) for col in df.columns}
            return df, schema
        except Exception:
            pass
    return None, None


def restore_from_cache(state) -> None:
    """Called at startup to reload persisted datasets into app.state."""
    if state.df is None:
        df, schema = _load_cached(PRIMARY_PATH)
        if df is not None:
            state.df     = df
            state.schema = schema
    if state.ref_df is None:
        df, schema = _load_cached(REFERENCE_PATH)
        if df is not None:
            state.ref_df     = df
            state.ref_schema = schema


@router.post("/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    file_format: str = Form(...),
):
    if file_format.lower() not in ("csv", "parquet"):
        raise HTTPException(status_code=400, detail="file_format must be 'csv' or 'parquet'.")

    raw = await file.read()
    try:
        df, schema = load(raw, file_format)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    request.app.state.df     = df
    request.app.state.schema = schema
    _save(df, PRIMARY_PATH)

    return {
        "filename":     file.filename,
        "file_format":  file_format,
        "row_count":    len(df),
        "column_count": len(df.columns),
        "columns":      list(df.columns),
        "schema":       schema,
    }


@router.post("/upload/reference")
async def upload_reference(
    request: Request,
    file: UploadFile = File(...),
    file_format: str = Form(...),
):
    if file_format.lower() not in ("csv", "parquet"):
        raise HTTPException(status_code=400, detail="file_format must be 'csv' or 'parquet'.")

    raw = await file.read()
    try:
        df, schema = load(raw, file_format)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    request.app.state.ref_df     = df
    request.app.state.ref_schema = schema
    _save(df, REFERENCE_PATH)

    return {
        "filename":     file.filename,
        "file_format":  file_format,
        "row_count":    len(df),
        "column_count": len(df.columns),
        "columns":      list(df.columns),
        "schema":       schema,
    }

"""
api/routes/outlier.py
POST /outlier — IQR-based outlier detection on the uploaded dataset.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from core.outlier import detect_outliers

router = APIRouter()


def _require_df(request: Request):
    df = getattr(request.app.state, "df", None)
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded. Call POST /upload first.")
    return df


@router.post("/outlier")
def get_outliers(
    request: Request,
    iqr_multiplier: float = Query(1.5, ge=0.1, le=10.0, description="IQR fence multiplier"),
):
    return detect_outliers(_require_df(request), iqr_multiplier=iqr_multiplier)

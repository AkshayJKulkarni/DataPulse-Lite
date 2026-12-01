"""
api/routes/drift.py
POST /drift — detect distribution drift between the reference and current dataset.
Requires both POST /upload and POST /upload/reference to have been called first.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from core.drift import detect_drift

router = APIRouter()


@router.post("/drift")
def get_drift(
    request: Request,
    alpha: float = Query(0.05, ge=0.001, le=0.5, description="Significance level"),
):
    df = getattr(request.app.state, "df", None)
    ref_df = getattr(request.app.state, "ref_df", None)

    if df is None:
        raise HTTPException(status_code=400, detail="No current dataset uploaded. Call POST /upload first.")
    if ref_df is None:
        raise HTTPException(status_code=400, detail="No reference dataset uploaded. Call POST /upload/reference first.")

    return detect_drift(reference=ref_df, current=df, alpha=alpha)

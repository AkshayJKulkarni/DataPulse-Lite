"""
api/routes/version.py
POST /version — full version comparison between reference and current dataset.
Includes schema diff and distribution drift.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from core.versioning import compare_versions

router = APIRouter()


@router.post("/version")
def get_version_comparison(
    request: Request,
    alpha: float = Query(0.05, ge=0.001, le=0.5, description="Significance level for drift"),
):
    df = getattr(request.app.state, "df", None)
    ref_df = getattr(request.app.state, "ref_df", None)

    if df is None:
        raise HTTPException(status_code=400, detail="No current dataset uploaded. Call POST /upload first.")
    if ref_df is None:
        raise HTTPException(status_code=400, detail="No reference dataset uploaded. Call POST /upload/reference first.")

    return compare_versions(reference=ref_df, current=df, alpha=alpha)

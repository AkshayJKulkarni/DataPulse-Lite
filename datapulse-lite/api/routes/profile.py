"""
api/routes/profile.py
POST /profile — return a full statistical profile of the uploaded dataset.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from core.profiler import profile

router = APIRouter()


@router.post("/profile")
def get_profile(request: Request):
    df = _require_df(request)
    return profile(df)


def _require_df(request: Request):
    df = getattr(request.app.state, "df", None)
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded. Call POST /upload first.")
    return df

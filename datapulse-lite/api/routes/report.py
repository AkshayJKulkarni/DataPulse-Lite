"""
api/routes/report.py
POST /report/quality  — generate a consolidated JSON quality report
POST /report/export   — download the cleaned/validated dataset as CSV or Parquet
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from api.schemas import ExportRequest
from core.exporter import export
from core.outlier import detect_outliers
from core.profiler import profile
from core.quality import duplicate_rows, missing_values

router = APIRouter()


def _require_df(request: Request):
    df = getattr(request.app.state, "df", None)
    if df is None:
        raise HTTPException(status_code=400, detail="No dataset uploaded. Call POST /upload first.")
    return df


@router.post("/report/quality")
def quality_report(request: Request):
    """
    Consolidated quality report combining:
      - data profile
      - missing value analysis
      - duplicate detection
      - outlier summary
    """
    df = _require_df(request)
    return {
        "profile": profile(df),
        "missing": missing_values(df),
        "duplicates": duplicate_rows(df),
        "outliers": detect_outliers(df),
    }


@router.post("/report/export")
def export_dataset(request: Request, body: ExportRequest):
    """
    Export the current dataset to CSV or Parquet.
    Optionally drop rows by index (e.g. outlier rows) before export.
    """
    df = _require_df(request)

    try:
        data = export(df, body.file_format, drop_indices=body.drop_indices or None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    media_type = "text/csv" if body.file_format.lower() == "csv" else "application/octet-stream"
    filename = f"export.{body.file_format.lower()}"

    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

"""
api/main.py
FastAPI application entry point.
Run with: uvicorn api.main:app --reload  (from datapulse-lite/)
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import data, drift, outlier, profile, quality, report, upload, version
from api.routes.upload import restore_from_cache


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup: restore any previously uploaded datasets from disk cache ──
    restore_from_cache(app.state)
    yield
    # ── Shutdown: nothing to clean up ──────────────────────────────────────


app = FastAPI(
    title="DataPulse Lite",
    description="Data Quality Assessment and Monitoring Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialise shared state holders
app.state.df         = None
app.state.schema     = None
app.state.ref_df     = None
app.state.ref_schema = None

# Register routers
app.include_router(upload.router,  tags=["Upload"])
app.include_router(profile.router, tags=["Profile"])
app.include_router(quality.router, tags=["Quality"])
app.include_router(outlier.router, tags=["Outlier"])
app.include_router(drift.router,   tags=["Drift"])
app.include_router(version.router, tags=["Version"])
app.include_router(report.router,  tags=["Report"])
app.include_router(data.router,    tags=["Data"])


@app.get("/health", tags=["Health"])
def health():
    loaded = {
        "primary_loaded":   app.state.df is not None,
        "reference_loaded": app.state.ref_df is not None,
    }
    return {"status": "ok", **loaded}

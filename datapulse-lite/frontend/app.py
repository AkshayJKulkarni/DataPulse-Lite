"""
frontend/app.py
DataPulse Lite — Streamlit dashboard entry point.
Run with: streamlit run frontend/app.py  (from datapulse-lite/)
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import httpx
import streamlit as st

st.set_page_config(
    page_title="DataPulse Lite",
    page_icon="📊",
    layout="wide",
)

# ── Resolve API base URL ───────────────────────────────────────────────────
# Priority: Streamlit secrets → environment variable → localhost fallback
def _default_api_url() -> str:
    try:
        return st.secrets["API_BASE_URL"].rstrip("/")
    except Exception:
        pass
    return os.environ.get("API_BASE_URL", "http://localhost:8000").rstrip("/")


# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 DataPulse Lite")
    st.caption("Data Quality Assessment & Monitoring")
    st.divider()

    api_base = st.text_input("API Base URL", value=_default_api_url())
    st.session_state["api_base"] = api_base.rstrip("/")

    try:
        health = httpx.get(f"{st.session_state['api_base']}/health", timeout=5)
        if health.status_code == 200:
            h = health.json()
            st.success("Backend: Online ✅")
            st.caption(
                f"Primary loaded: {'✅' if h.get('primary_loaded') else '❌'}  "
                f"Reference loaded: {'✅' if h.get('reference_loaded') else '❌'}"
            )
        else:
            st.warning("Backend: Unexpected response ⚠️")
    except Exception:
        st.error("Backend: Offline ❌")

    st.divider()
    page = st.radio(
        "Navigate",
        [
            "Upload",
            "Profile",
            "Quality Checks",
            "Outlier Detection",
            "Drift Detection",
            "Version Comparison",
            "Report & Export",
        ],
    )

# ── Session state init ─────────────────────────────────────────────────────
for key in [
    "primary_meta", "ref_meta", "profile_data", "missing_data",
    "dup_data", "schema_data", "outlier_data", "drift_data",
    "version_data", "report_data",
]:
    if key not in st.session_state:
        st.session_state[key] = None

# ── Guard: stop if backend unreachable ────────────────────────────────────
try:
    httpx.get(f"{st.session_state['api_base']}/health", timeout=5)
except Exception:
    st.error(
        "### Backend is not reachable\n\n"
        "**Local:** run `uvicorn api.main:app --reload` from `datapulse-lite/`\n\n"
        "**Deployed:** check your Render service is running and the API Base URL above is correct."
    )
    st.stop()

# ── Page routing ───────────────────────────────────────────────────────────
from frontend.components.drift_view import render_drift
from frontend.components.outlier_view import render_outliers
from frontend.components.profile_view import render_profile
from frontend.components.quality_view import render_quality
from frontend.components.report_view import render_report
from frontend.components.upload_view import render_upload
from frontend.components.version_view import render_version

if page == "Upload":
    render_upload()
elif page == "Profile":
    render_profile()
elif page == "Quality Checks":
    render_quality()
elif page == "Outlier Detection":
    render_outliers()
elif page == "Drift Detection":
    render_drift()
elif page == "Version Comparison":
    render_version()
elif page == "Report & Export":
    render_report()

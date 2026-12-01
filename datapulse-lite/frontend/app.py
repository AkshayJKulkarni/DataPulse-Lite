"""
frontend/app.py
DataPulse Lite — Streamlit dashboard entry point.
Run with: streamlit run frontend/app.py  (from datapulse-lite/)
"""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import httpx

st.set_page_config(
    page_title="DataPulse Lite",
    page_icon="📊",
    layout="wide",
)

with st.sidebar:
    st.title("📊 DataPulse Lite")
    st.caption("Data Quality Assessment & Monitoring")
    st.divider()

    api_base = st.text_input("API Base URL", value="http://localhost:8000")
    st.session_state["api_base"] = api_base.rstrip("/")

    # Backend health indicator
    try:
        health = httpx.get(f"{st.session_state['api_base']}/health", timeout=2)
        if health.status_code == 200:
            st.success("Backend: Online ✅")
        else:
            st.warning("Backend: Unexpected response ⚠️")
    except Exception:
        st.error("Backend: Offline ❌  \nStart it with:  \n`uvicorn api.main:app --reload`")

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

# Initialise session state keys
for key in [
    "primary_meta", "ref_meta", "profile_data", "missing_data",
    "dup_data", "schema_data", "outlier_data", "drift_data",
    "version_data", "report_data",
]:
    if key not in st.session_state:
        st.session_state[key] = None

# Block navigation if backend is offline
try:
    httpx.get(f"{st.session_state['api_base']}/health", timeout=2)
except Exception:
    st.error(
        "### Backend is not running\n"
        "Open a terminal, `cd` into `datapulse-lite/`, and run:\n\n"
        "```\nuvicorn api.main:app --reload\n```\n\n"
        "Then refresh this page."
    )
    st.stop()

# Lazy imports — only after confirming backend is up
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

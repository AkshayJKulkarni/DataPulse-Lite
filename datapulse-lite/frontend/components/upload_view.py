"""
frontend/components/upload_view.py
File upload widget. Handles both primary and reference dataset uploads.
"""
from __future__ import annotations

import streamlit as st
import httpx

def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def render_upload():
    st.header("Upload Dataset")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Primary Dataset")
        primary_file = st.file_uploader(
            "Upload CSV or Parquet", type=["csv", "parquet"], key="primary_upload"
        )
        primary_fmt = st.selectbox("Format", ["csv", "parquet"], key="primary_fmt")

        if st.button("Upload Primary", key="btn_primary") and primary_file:
            with st.spinner("Uploading…"):
                resp = httpx.post(
                    f"{_api_base()}/upload",
                    files={"file": (primary_file.name, primary_file.getvalue(), "application/octet-stream")},
                    data={"file_format": primary_fmt},
                    timeout=30,
                )
            if resp.status_code == 200:
                meta = resp.json()
                st.session_state["primary_meta"] = meta
                st.success(f"Loaded **{meta['filename']}** — {meta['row_count']:,} rows × {meta['column_count']} columns")
                st.json(meta["schema"])
            else:
                st.error(resp.json().get("detail", "Upload failed."))

    with col2:
        st.subheader("Reference Dataset (for Drift / Version)")
        ref_file = st.file_uploader(
            "Upload CSV or Parquet", type=["csv", "parquet"], key="ref_upload"
        )
        ref_fmt = st.selectbox("Format", ["csv", "parquet"], key="ref_fmt")

        if st.button("Upload Reference", key="btn_ref") and ref_file:
            with st.spinner("Uploading…"):
                resp = httpx.post(
                    f"{_api_base()}/upload/reference",
                    files={"file": (ref_file.name, ref_file.getvalue(), "application/octet-stream")},
                    data={"file_format": ref_fmt},
                    timeout=30,
                )
            if resp.status_code == 200:
                meta = resp.json()
                st.session_state["ref_meta"] = meta
                st.success(f"Loaded reference **{meta['filename']}** — {meta['row_count']:,} rows × {meta['column_count']} columns")
                st.json(meta["schema"])
            else:
                st.error(resp.json().get("detail", "Upload failed."))

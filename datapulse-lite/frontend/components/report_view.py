"""
frontend/components/report_view.py
Consolidated quality report with visual scorecard and export.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx
import plotly.graph_objects as go

from frontend.components.charts import (
    missing_bar, duplicate_donut, outlier_summary_bar,
    _apply, GREEN, AMBER, RED, BLUE, GREY, PAPER,
)


def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def _issue_breakdown(missing_cols: int, dup_count: int, outlier_rows: int) -> go.Figure:
    categories = ["Missing Value\nColumns", "Duplicate\nRows", "Outlier\nRows"]
    values     = [missing_cols, dup_count, outlier_rows]
    colours    = [RED if v > 0 else GREEN for v in values]
    fig = go.Figure(go.Bar(
        x=categories, y=values,
        marker_color=colours,
        text=values, textposition="outside",
        hovertemplate="<b>%{x}</b>: %{y}<extra></extra>",
    ))
    fig.update_yaxes(title_text="Count")
    return _apply(fig, "Quality Issues by Category", height=300)


def render_report():
    st.header("📋 Quality Report & Export")

    # ── Generate report ────────────────────────────────────────────────────
    if st.button("Generate Quality Report", type="primary"):
        with st.spinner("Generating report…"):
            resp = httpx.post(f"{_api_base()}/report/quality", timeout=60)
        if resp.status_code == 200:
            st.session_state["report_data"] = resp.json()
        else:
            st.error(resp.json().get("detail", "Failed."))

    report = st.session_state.get("report_data")
    if not report:
        st.info("Upload a dataset and click **Generate Quality Report**.")
    else:
        profile  = report["profile"]
        missing  = report["missing"]
        dups     = report["duplicates"]
        outliers = report["outliers"]

        # ── KPI scorecard ──────────────────────────────────────────────────
        st.subheader("Quality Scorecard")
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Total Rows",          f"{profile['row_count']:,}")
        k2.metric("Total Columns",        profile["column_count"])
        k3.metric("Cols with Missing",    missing["columns_with_missing"])
        k4.metric("Duplicate Rows",       dups["duplicate_count"])
        k5.metric("Outlier Rows",         outliers["total_outlier_rows"])

        # Overall health score (simple heuristic)
        issues = (
            (1 if missing["columns_with_missing"] > 0 else 0) +
            (1 if dups["duplicate_count"] > 0 else 0) +
            (1 if outliers["total_outlier_rows"] > 0 else 0)
        )
        health = ["🟢 HEALTHY", "🟡 NEEDS ATTENTION", "🟡 NEEDS ATTENTION", "🔴 CRITICAL"][issues]
        colour = [GREEN, AMBER, AMBER, RED][issues]
        st.markdown(
            f"<div style='padding:12px;border-radius:8px;background:{colour}22;"
            f"border-left:5px solid {colour};margin:12px 0'>"
            f"<b>Overall Dataset Health: {health}</b> — "
            f"{issues} issue category(ies) detected.</div>",
            unsafe_allow_html=True,
        )

        st.divider()

        # ── Issue breakdown chart ──────────────────────────────────────────
        c1, c2 = st.columns(2)
        with c1:
            fig = _issue_breakdown(
                missing["columns_with_missing"],
                dups["duplicate_count"],
                outliers["total_outlier_rows"],
            )
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = duplicate_donut(dups["total_rows"], dups["duplicate_count"])
            st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # ── Missing values detail ──────────────────────────────────────────
        with st.expander("Missing Value Details"):
            if missing["findings"]:
                fig = missing_bar(missing["findings"])
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                st.dataframe(pd.DataFrame(missing["findings"]),
                             use_container_width=True, hide_index=True)
            else:
                st.success("✅ No missing values.")

        # ── Outlier detail ─────────────────────────────────────────────────
        with st.expander("Outlier Details"):
            cols_with = [c for c in outliers["columns"] if c["outlier_count"] > 0]
            if cols_with:
                fig = outlier_summary_bar(outliers["columns"])
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
                st.dataframe(
                    pd.DataFrame([{
                        "Column":        c["column"],
                        "Outlier Count": c["outlier_count"],
                        "Outlier %":     c["outlier_pct"],
                        "Lower Fence":   c["lower_fence"],
                        "Upper Fence":   c["upper_fence"],
                    } for c in cols_with]),
                    use_container_width=True, hide_index=True,
                )
            else:
                st.success("✅ No outliers detected.")

    st.divider()

    # ── Export ─────────────────────────────────────────────────────────────
    st.subheader("Export Validated Dataset")
    export_fmt = st.selectbox("Export Format", ["csv", "parquet"], key="export_fmt")

    outlier_data = st.session_state.get("outlier_data") or (
        report["outliers"] if report else None
    )
    drop_outliers   = False
    outlier_indices: list[int] = []

    if outlier_data:
        drop_outliers = st.checkbox("Exclude outlier rows from export")
        if drop_outliers:
            for col_result in outlier_data["columns"]:
                outlier_indices.extend(col_result["outlier_indices"])
            outlier_indices = list(set(outlier_indices))
            st.caption(f"{len(outlier_indices)} outlier row(s) will be excluded.")

    if st.button("Prepare Export"):
        with st.spinner("Preparing export…"):
            resp = httpx.post(
                f"{_api_base()}/report/export",
                json={
                    "file_format": export_fmt,
                    "drop_indices": outlier_indices if drop_outliers else [],
                },
                timeout=60,
            )
        if resp.status_code == 200:
            st.download_button(
                label=f"⬇️ Download export.{export_fmt}",
                data=resp.content,
                file_name=f"export.{export_fmt}",
                mime="text/csv" if export_fmt == "csv" else "application/octet-stream",
            )
        else:
            st.error(resp.json().get("detail", "Export failed."))

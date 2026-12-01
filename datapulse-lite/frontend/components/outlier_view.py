"""
frontend/components/outlier_view.py
IQR outlier detection with box plots, histograms, and summary charts.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx

from frontend.components.charts import (
    outlier_box, outlier_histogram, outlier_summary_bar, GREEN, AMBER, RED
)


def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def _fetch_values(col_name: str) -> list:
    try:
        r = httpx.get(f"{_api_base()}/data/values/{col_name}", timeout=15)
        if r.status_code == 200:
            return r.json()["values"]
    except Exception:
        pass
    return []


def render_outliers():
    st.header("📦 Outlier Detection (IQR)")

    multiplier = st.slider(
        "IQR Multiplier", min_value=0.5, max_value=5.0, value=1.5, step=0.5,
        help="Lower = stricter. 1.5 is the standard Tukey fence."
    )

    if st.button("Detect Outliers", type="primary"):
        with st.spinner("Detecting outliers…"):
            resp = httpx.post(
                f"{_api_base()}/outlier",
                params={"iqr_multiplier": multiplier}, timeout=60,
            )
        if resp.status_code == 200:
            st.session_state["outlier_data"] = resp.json()
        else:
            st.error(resp.json().get("detail", "Failed."))

    data = st.session_state.get("outlier_data")
    if not data:
        st.info("Upload a dataset and click **Detect Outliers**.")
        return

    all_cols      = data["columns"]
    cols_with     = [c for c in all_cols if c["outlier_count"] > 0]
    total_outlier = data["total_outlier_rows"]

    # ── KPI row ────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Columns Analysed",    len(all_cols))
    k2.metric("Columns with Outliers", len(cols_with))
    k3.metric("Total Outlier Rows",  total_outlier)
    k4.metric("IQR Multiplier Used", multiplier)

    if not cols_with:
        st.success("✅ No outliers detected with the current IQR multiplier.")
        return

    st.divider()

    # ── Summary bar chart ──────────────────────────────────────────────────
    fig = outlier_summary_bar(all_cols)
    if fig:
        st.plotly_chart(fig, use_container_width=True)

    # ── Summary table ──────────────────────────────────────────────────────
    with st.expander("Outlier Summary Table", expanded=True):
        rows = [{
            "Column":        c["column"],
            "Outlier Count": c["outlier_count"],
            "Outlier %":     c["outlier_pct"],
            "Q1":            c["q1"],
            "Q3":            c["q3"],
            "IQR":           c["iqr"],
            "Lower Fence":   c["lower_fence"],
            "Upper Fence":   c["upper_fence"],
        } for c in cols_with]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.divider()

    # ── Per-column drill-down ──────────────────────────────────────────────
    st.subheader("Column Drill-Down")
    col_names = [c["column"] for c in all_cols]
    selected  = st.selectbox("Select numerical column", col_names, key="outlier_col_select")
    col_result = next(c for c in all_cols if c["column"] == selected)

    with st.spinner(f"Loading values for '{selected}'…"):
        raw_values = _fetch_values(selected)

    tab1, tab2 = st.tabs(["Box Plot", "Histogram"])

    with tab1:
        fig = outlier_box(col_result, raw_values if raw_values else None)
        st.plotly_chart(fig, use_container_width=True)

        # Stats row
        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Q1",           col_result["q1"])
        s2.metric("Q3",           col_result["q3"])
        s3.metric("IQR",          col_result["iqr"])
        s4.metric("Lower Fence",  col_result["lower_fence"])
        s5.metric("Upper Fence",  col_result["upper_fence"])

    with tab2:
        if raw_values:
            fig = outlier_histogram(col_result, raw_values)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
                if col_result["outlier_count"] > 0:
                    st.warning(
                        f"**{col_result['outlier_count']} outlier(s)** detected in "
                        f"**{selected}** ({col_result['outlier_pct']}% of rows). "
                        f"Values outside [{col_result['lower_fence']:.2f}, "
                        f"{col_result['upper_fence']:.2f}] are flagged."
                    )
                else:
                    st.success(f"No outliers in **{selected}**.")
        else:
            st.info("Could not fetch raw values for histogram.")

    if col_result["outlier_indices"]:
        with st.expander(f"Outlier row indices for '{selected}' (first 100)"):
            st.write(col_result["outlier_indices"][:100])

"""
frontend/components/version_view.py
Dataset version comparison with schema diff table, row count bar,
drift summary, and per-column distribution comparison.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx

from frontend.components.charts import (
    version_row_count_bar, schema_change_table,
    drift_summary_donut, drift_pvalue_bar,
    drift_overlaid_histogram, drift_box_comparison, drift_cat_bar,
    GREEN, AMBER, RED,
)


def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def _fetch(endpoint: str) -> list:
    try:
        r = httpx.get(f"{_api_base()}{endpoint}", timeout=15)
        if r.status_code == 200:
            return r.json()["values"]
    except Exception:
        pass
    return []


def render_version():
    st.header("🔄 Dataset Version Comparison")
    st.caption(
        "Compares the **reference** (older version) against the **primary** (newer version). "
        "Shows schema changes and statistically significant distribution shifts."
    )

    alpha = st.select_slider(
        "Significance Level (α)", options=[0.01, 0.05, 0.10], value=0.05, key="version_alpha",
    )

    if st.button("Compare Versions", type="primary"):
        with st.spinner("Comparing dataset versions…"):
            resp = httpx.post(f"{_api_base()}/version", params={"alpha": alpha}, timeout=60)
        if resp.status_code == 200:
            st.session_state["version_data"] = resp.json()
        else:
            st.error(resp.json().get("detail", "Failed."))

    data = st.session_state.get("version_data")
    if not data:
        st.info("Upload both datasets and click **Compare Versions**.")
        return

    diff  = data["schema_diff"]
    drift = data["drift"]

    # ── Row count comparison ───────────────────────────────────────────────
    st.subheader("Row Count")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.metric("Reference Rows", f"{data['row_count_reference']:,}")
        st.metric("Current Rows",   f"{data['row_count_current']:,}")
        delta = data["row_count_current"] - data["row_count_reference"]
        st.metric("Row Δ", f"{delta:+,}")
    with c2:
        fig = version_row_count_bar(data["row_count_reference"], data["row_count_current"])
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Schema diff ────────────────────────────────────────────────────────
    st.subheader("Schema Changes")
    total_changes = (len(diff["added_columns"]) + len(diff["removed_columns"])
                     + len(diff["type_changes"]))

    sc1, sc2, sc3 = st.columns(3)
    sc1.metric("Added Columns",   len(diff["added_columns"]))
    sc2.metric("Removed Columns", len(diff["removed_columns"]))
    sc3.metric("Type Changes",    len(diff["type_changes"]))

    if total_changes == 0:
        st.success("✅ No schema changes detected between versions.")
    else:
        fig = schema_change_table(diff)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Drift summary ──────────────────────────────────────────────────────
    st.subheader("Distribution Changes")
    results = drift["results"]

    d1, d2 = st.columns(2)
    with d1:
        st.plotly_chart(drift_summary_donut(results), use_container_width=True)
    with d2:
        fig = drift_pvalue_bar(results, alpha)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    drifted = [r for r in results if r["drifted"]]
    if drifted:
        st.warning(f"**{len(drifted)} column(s) changed significantly** between versions:")
        for r in drifted:
            st.markdown(f"- **{r['column']}** `{r['test'].upper()}` — {r['reason']}")
    else:
        st.success("✅ No significant distribution changes detected.")

    # Full results table
    with st.expander("Full Version Drift Table", expanded=False):
        rows = [{
            "Column":    r["column"],
            "Test":      r["test"],
            "Statistic": r["statistic"],
            "p-value":   r["p_value"],
            "Drifted":   "🔴 YES" if r["drifted"] else "🟢 NO",
            "Explanation": r["reason"],
        } for r in results]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.divider()

    # ── Per-column distribution comparison ────────────────────────────────
    st.subheader("Column Distribution Comparison")
    col_names = [r["column"] for r in results if r["test"] not in ("skipped",)]
    if not col_names:
        return

    selected = st.selectbox("Select column", col_names, key="version_col_select")
    col_result = next(r for r in results if r["column"] == selected)

    with st.spinner(f"Loading values for '{selected}'…"):
        ref_vals = _fetch(f"/data/ref/values/{selected}")
        cur_vals = _fetch(f"/data/values/{selected}")

    if not ref_vals or not cur_vals:
        st.info("Could not fetch column values for distribution charts.")
        return

    is_numeric = col_result["test"] == "ks"

    if is_numeric:
        tab1, tab2 = st.tabs(["Overlaid Histogram", "Box Plot Comparison"])
        with tab1:
            fig = drift_overlaid_histogram(ref_vals, cur_vals, selected)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        with tab2:
            fig = drift_box_comparison(ref_vals, cur_vals, selected)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
    else:
        fig = drift_cat_bar([str(v) for v in ref_vals], [str(v) for v in cur_vals], selected)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

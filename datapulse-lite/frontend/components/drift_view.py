"""
frontend/components/drift_view.py
Distribution drift detection with overlaid histograms, box comparisons,
categorical grouped bars, p-value chart, and drift summary donut.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx

from frontend.components.charts import (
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


def render_drift():
    st.header("📈 Distribution Drift Detection")
    st.caption(
        "Requires both a **primary** and a **reference** dataset. "
        "Numerical → KS two-sample test.  Categorical → Chi-square (when cell freq ≥ 5)."
    )

    alpha = st.select_slider(
        "Significance Level (α)", options=[0.01, 0.05, 0.10], value=0.05,
    )

    if st.button("Run Drift Detection", type="primary"):
        with st.spinner("Running statistical tests…"):
            resp = httpx.post(f"{_api_base()}/drift", params={"alpha": alpha}, timeout=60)
        if resp.status_code == 200:
            st.session_state["drift_data"] = resp.json()
        else:
            st.error(resp.json().get("detail", "Failed."))

    data = st.session_state.get("drift_data")
    if not data:
        st.info("Upload both datasets and click **Run Drift Detection**.")
        return

    results = data["results"]

    # ── KPI row ────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Columns Tested",    data["columns_tested"])
    k2.metric("Columns Drifted",   data["columns_drifted"])
    k3.metric("Significance (α)",  alpha)
    skipped = sum(1 for r in results if r["test"] in ("skipped", "insufficient_data"))
    k4.metric("Skipped",           skipped)

    st.divider()

    # ── Summary donut + p-value bar ────────────────────────────────────────
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(drift_summary_donut(results), use_container_width=True)
    with c2:
        fig = drift_pvalue_bar(results, alpha)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

    # ── Results table ──────────────────────────────────────────────────────
    with st.expander("Full Drift Results Table", expanded=False):
        rows = [{
            "Column":    r["column"],
            "Test":      r["test"],
            "Statistic": r["statistic"],
            "p-value":   r["p_value"],
            "Drifted":   "🔴 YES" if r["drifted"] else "🟢 NO",
            "Reason":    r["reason"],
        } for r in results]
        df = pd.DataFrame(rows)
        st.dataframe(
            df.style.apply(
                lambda row: ["background-color: #3d1515" if "YES" in str(row["Drifted"]) else ""
                             for _ in row], axis=1,
            ),
            use_container_width=True, hide_index=True,
        )

    # ── Drifted column callouts ────────────────────────────────────────────
    drifted = [r for r in results if r["drifted"]]
    if drifted:
        st.warning(f"**{len(drifted)} column(s) show statistically significant drift** at α={alpha}:")
        for r in drifted:
            st.markdown(f"- **{r['column']}** `{r['test'].upper()}` — {r['reason']}")

    st.divider()

    # ── Per-column drill-down ──────────────────────────────────────────────
    st.subheader("Column Drift Drill-Down")
    col_names = [r["column"] for r in results if r["test"] not in ("skipped",)]
    if not col_names:
        st.info("No columns available for drill-down.")
        return

    selected = st.selectbox("Select column", col_names, key="drift_col_select")
    col_result = next(r for r in results if r["column"] == selected)

    # Status badge
    if col_result["drifted"]:
        st.error(f"🔴 **DRIFT DETECTED** — {col_result['reason']}")
    elif col_result["test"] in ("skipped", "insufficient_data"):
        st.warning(f"⚠️ **SKIPPED** — {col_result['reason']}")
    else:
        st.success(f"🟢 **No drift** — {col_result['reason']}")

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

        # Descriptive stats comparison
        ref_s = pd.Series(ref_vals)
        cur_s = pd.Series(cur_vals)
        stat_df = pd.DataFrame({
            "Statistic": ["Count", "Mean", "Std", "Min", "P25", "Median", "P75", "Max"],
            "Reference": [
                len(ref_s), round(ref_s.mean(), 4), round(ref_s.std(), 4),
                round(ref_s.min(), 4), round(ref_s.quantile(0.25), 4),
                round(ref_s.median(), 4), round(ref_s.quantile(0.75), 4),
                round(ref_s.max(), 4),
            ],
            "Current": [
                len(cur_s), round(cur_s.mean(), 4), round(cur_s.std(), 4),
                round(cur_s.min(), 4), round(cur_s.quantile(0.25), 4),
                round(cur_s.median(), 4), round(cur_s.quantile(0.75), 4),
                round(cur_s.max(), 4),
            ],
        })
        stat_df["Δ (Current − Ref)"] = stat_df["Current"] - stat_df["Reference"]
        with st.expander("Descriptive Statistics Comparison"):
            st.dataframe(stat_df, use_container_width=True, hide_index=True)

    else:
        fig = drift_cat_bar([str(v) for v in ref_vals], [str(v) for v in cur_vals], selected)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

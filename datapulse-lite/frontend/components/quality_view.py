"""
frontend/components/quality_view.py
Data quality checks with visual indicators, bar charts, and donut charts.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx

from frontend.components.charts import missing_bar, duplicate_donut, GREEN, AMBER, RED


def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def _quality_badge(label: str, value, warn_thresh, fail_thresh, unit: str = "") -> None:
    """Render a metric with colour-coded status."""
    if value >= fail_thresh:
        colour, icon = RED,   "🔴"
    elif value >= warn_thresh:
        colour, icon = AMBER, "🟡"
    else:
        colour, icon = GREEN, "🟢"
    st.markdown(
        f"<div style='padding:10px;border-radius:8px;background:{colour}22;"
        f"border-left:4px solid {colour};margin-bottom:8px'>"
        f"<b>{icon} {label}</b><br>"
        f"<span style='font-size:1.4em;font-weight:bold'>{value}{unit}</span></div>",
        unsafe_allow_html=True,
    )


def render_quality():
    st.header("🔍 Data Quality Checks")

    # ── Run all checks at once ─────────────────────────────────────────────
    if st.button("Run All Quality Checks", type="primary"):
        with st.spinner("Running quality checks…"):
            r_miss = httpx.post(f"{_api_base()}/quality/missing",   timeout=30)
            r_dup  = httpx.post(f"{_api_base()}/quality/duplicates", timeout=30)
        if r_miss.status_code == 200:
            st.session_state["missing_data"] = r_miss.json()
        else:
            st.error(r_miss.json().get("detail", "Missing check failed."))
        if r_dup.status_code == 200:
            st.session_state["dup_data"] = r_dup.json()
        else:
            st.error(r_dup.json().get("detail", "Duplicate check failed."))

    missing = st.session_state.get("missing_data")
    dup     = st.session_state.get("dup_data")

    if not missing and not dup:
        st.info("Upload a dataset and click **Run All Quality Checks**.")
        return

    # ── Quality summary banner ─────────────────────────────────────────────
    st.subheader("Quality Summary")
    s1, s2, s3 = st.columns(3)

    with s1:
        if missing:
            _quality_badge(
                "Columns with Missing Values",
                missing["columns_with_missing"],
                warn_thresh=1, fail_thresh=3,
            )
    with s2:
        if dup:
            _quality_badge(
                "Duplicate Row %",
                dup["duplicate_pct"],
                warn_thresh=1.0, fail_thresh=5.0, unit="%",
            )
    with s3:
        if missing and dup:
            issues = missing["columns_with_missing"] + (1 if dup["duplicate_count"] > 0 else 0)
            status = "FAIL ❌" if issues >= 3 else "WARNING ⚠️" if issues >= 1 else "PASS ✅"
            colour = RED if issues >= 3 else AMBER if issues >= 1 else GREEN
            st.markdown(
                f"<div style='padding:10px;border-radius:8px;background:{colour}22;"
                f"border-left:4px solid {colour};margin-bottom:8px'>"
                f"<b>Overall Status</b><br>"
                f"<span style='font-size:1.4em;font-weight:bold'>{status}</span></div>",
                unsafe_allow_html=True,
            )

    st.divider()

    # ── Missing values ─────────────────────────────────────────────────────
    st.subheader("Missing Values")
    if missing:
        if missing["findings"]:
            c1, c2 = st.columns([2, 1])
            with c1:
                fig = missing_bar(missing["findings"])
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
            with c2:
                st.metric("Columns Affected", missing["columns_with_missing"])
                st.metric("Total Rows",        f"{missing['total_rows']:,}")
                st.dataframe(
                    pd.DataFrame(missing["findings"]),
                    use_container_width=True, hide_index=True,
                )
        else:
            st.success("✅ No missing values found.")

    st.divider()

    # ── Duplicates ─────────────────────────────────────────────────────────
    st.subheader("Duplicate Rows")
    if dup:
        c1, c2 = st.columns([1, 2])
        with c1:
            st.metric("Duplicate Rows", f"{dup['duplicate_count']:,}")
            st.metric("Duplicate %",    f"{dup['duplicate_pct']}%")
            if dup["duplicate_count"] == 0:
                st.success("✅ No duplicates found.")
        with c2:
            fig = duplicate_donut(dup["total_rows"], dup["duplicate_count"])
            st.plotly_chart(fig, use_container_width=True)

        if dup["duplicate_indices"]:
            with st.expander("Duplicate row indices (first 100)"):
                st.write(dup["duplicate_indices"][:100])

    st.divider()

    # ── Schema validation ──────────────────────────────────────────────────
    st.subheader("Schema Validation")
    st.caption("Enter expected schema as `column:dtype` pairs, one per line.  e.g.  `amount:float64`")
    schema_input = st.text_area("Expected Schema", height=130, key="schema_input")

    if st.button("Validate Schema") and schema_input.strip():
        expected = {}
        for line in schema_input.strip().splitlines():
            if ":" in line:
                col, dtype = line.split(":", 1)
                expected[col.strip()] = dtype.strip()
        resp = httpx.post(
            f"{_api_base()}/quality/schema",
            json={"expected_schema": expected}, timeout=30,
        )
        if resp.status_code == 200:
            st.session_state["schema_data"] = resp.json()
        else:
            st.error(resp.json().get("detail", "Failed."))

    schema_result = st.session_state.get("schema_data")
    if schema_result:
        if schema_result["valid"]:
            st.success("✅ Schema is valid — all columns match expected types.")
        else:
            st.error("❌ Schema validation failed.")

        cols_info = st.columns(3)
        cols_info[0].metric("Missing Columns", len(schema_result["missing_columns"]))
        cols_info[1].metric("Extra Columns",   len(schema_result["extra_columns"]))
        cols_info[2].metric("Type Mismatches", len(schema_result["type_mismatches"]))

        if schema_result["missing_columns"]:
            st.warning(f"Missing columns: {', '.join(schema_result['missing_columns'])}")
        if schema_result["extra_columns"]:
            st.info(f"Extra columns: {', '.join(schema_result['extra_columns'])}")
        if schema_result["type_mismatches"]:
            st.dataframe(pd.DataFrame(schema_result["type_mismatches"]),
                         use_container_width=True, hide_index=True)

"""
frontend/components/profile_view.py
Dataset overview with KPI cards, dtype distribution, null % chart,
and per-column statistical summaries.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st
import httpx

from frontend.components.charts import (
    dtype_pie, null_pct_bar, _apply, GREEN, AMBER, RED, BLUE, PAPER
)
import plotly.graph_objects as go


def _api_base() -> str:
    return st.session_state.get("api_base", "http://localhost:8000")


def _fetch_col_values(col_name: str) -> list:
    try:
        r = httpx.get(f"{_api_base()}/data/values/{col_name}", timeout=15)
        if r.status_code == 200:
            return r.json()["values"]
    except Exception:
        pass
    return []


def _num_histogram(values: list[float], col: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=values, name=col["name"],
        marker_color=BLUE, opacity=0.8, nbinsx=40,
        hovertemplate="Range: %{x}<br>Count: %{y}<extra></extra>",
    ))
    for stat, val, colour in [
        ("Mean", col.get("mean"), AMBER),
        ("P25",  col.get("p25"),  GREEN),
        ("P75",  col.get("p75"),  GREEN),
    ]:
        if val is not None:
            fig.add_vline(x=val, line_dash="dash", line_color=colour,
                          annotation_text=stat, annotation_font_color=colour,
                          annotation_position="top")
    fig.update_xaxes(title_text=col["name"])
    fig.update_yaxes(title_text="Count")
    return _apply(fig, f"Distribution — {col['name']}", height=300)


def _cat_bar(values: list[str], col: dict) -> go.Figure:
    s = pd.Series(values).value_counts().head(15)
    fig = go.Figure(go.Bar(
        x=s.index.tolist(), y=s.values.tolist(),
        marker_color=BLUE,
        hovertemplate="<b>%{x}</b>: %{y}<extra></extra>",
    ))
    fig.update_xaxes(title_text=col["name"])
    fig.update_yaxes(title_text="Count")
    return _apply(fig, f"Top Values — {col['name']}", height=300)


def render_profile():
    st.header("📊 Dataset Overview")

    if st.button("Run Profiling", type="primary"):
        with st.spinner("Profiling dataset…"):
            resp = httpx.post(f"{_api_base()}/profile", timeout=60)
        if resp.status_code != 200:
            st.error(resp.json().get("detail", "Profiling failed."))
            return
        st.session_state["profile_data"] = resp.json()

    data = st.session_state.get("profile_data")
    if not data:
        st.info("Upload a dataset and click **Run Profiling**.")
        return

    cols = data["columns"]
    total_nulls = sum(c["null_count"] for c in cols)
    num_cols    = [c for c in cols if c.get("mean") is not None]
    cat_cols    = [c for c in cols if c.get("mean") is None]

    # ── KPI cards ──────────────────────────────────────────────────────────
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Rows",    f"{data['row_count']:,}")
    k2.metric("Total Columns", data["column_count"])
    k3.metric("Numerical",     len(num_cols))
    k4.metric("Categorical",   len(cat_cols))
    k5.metric("Total Nulls",   f"{total_nulls:,}")

    st.divider()

    # ── Dtype pie + Null % bar ─────────────────────────────────────────────
    c1, c2 = st.columns(2)
    with c1:
        fig = dtype_pie(cols)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = null_pct_bar(cols)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.success("✅ No null values in any column.")

    st.divider()

    # ── Full stats table ───────────────────────────────────────────────────
    with st.expander("Full Statistics Table", expanded=False):
        rows = []
        for col in cols:
            row = {
                "Column": col["name"], "Type": col["dtype"],
                "Non-Null": col["count"], "Null %": col["null_pct"],
                "Unique": col["unique_count"],
            }
            if col.get("mean") is not None:
                row.update({
                    "Min": col["min"], "Mean": col["mean"], "Max": col["max"],
                    "Std": col["std"], "P25": col["p25"], "P50": col["p50"], "P75": col["p75"],
                })
            else:
                row.update({"Top Value": col.get("top_value"), "Top Freq": col.get("top_freq")})
            rows.append(row)
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

    st.divider()

    # ── Per-column distribution charts ────────────────────────────────────
    st.subheader("Column Distributions")
    all_col_names = [c["name"] for c in cols]
    selected = st.selectbox("Select column to inspect", all_col_names, key="profile_col_select")

    col_meta = next(c for c in cols if c["name"] == selected)
    values = _fetch_col_values(selected)

    if values:
        if col_meta.get("mean") is not None:
            st.plotly_chart(_num_histogram(values, col_meta), use_container_width=True)
        else:
            st.plotly_chart(_cat_bar([str(v) for v in values], col_meta), use_container_width=True)
    else:
        st.info("Could not fetch column values for chart.")

    # Stats card for selected column
    with st.expander(f"Stats for '{selected}'"):
        stat_items = {k: v for k, v in col_meta.items() if v is not None and k != "name"}
        st.json(stat_items)

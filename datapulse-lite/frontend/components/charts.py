"""
frontend/components/charts.py
Shared Plotly chart-building utilities.
All functions return a plotly Figure or None on insufficient data.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

# ── Colour palette ────────────────────────────────────────────────────────────
GREEN  = "#2ecc71"
AMBER  = "#f39c12"
RED    = "#e74c3c"
BLUE   = "#3498db"
PURPLE = "#9b59b6"
GREY   = "#95a5a6"
BG     = "#0e1117"        # Streamlit dark background
PAPER  = "#1a1f2e"

_LAYOUT = dict(
    paper_bgcolor=PAPER,
    plot_bgcolor=PAPER,
    font=dict(color="#e0e0e0", size=12),
    margin=dict(l=40, r=20, t=40, b=40),
    legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
)


def _apply(fig: go.Figure, title: str = "", height: int = 360) -> go.Figure:
    fig.update_layout(title=dict(text=title, font=dict(size=14)), height=height, **_LAYOUT)
    return fig


# ── Missing values ────────────────────────────────────────────────────────────

def missing_bar(findings: list[dict]) -> go.Figure | None:
    if not findings:
        return None
    df = pd.DataFrame(findings).sort_values("missing_pct", ascending=True)
    colours = [RED if p >= 20 else AMBER if p >= 5 else GREEN for p in df["missing_pct"]]
    fig = go.Figure(go.Bar(
        x=df["missing_pct"], y=df["column"],
        orientation="h",
        marker_color=colours,
        text=[f"{p:.1f}%" for p in df["missing_pct"]],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Missing: %{x:.2f}%<extra></extra>",
    ))
    fig.update_xaxes(title_text="Missing %", range=[0, max(df["missing_pct"]) * 1.25])
    fig.update_yaxes(title_text="")
    return _apply(fig, "Missing Values by Column", height=max(280, len(df) * 38))


# ── Duplicates ────────────────────────────────────────────────────────────────

def duplicate_donut(total: int, duplicates: int) -> go.Figure:
    unique = total - duplicates
    colours = [GREEN, RED] if duplicates == 0 else [GREEN, RED]
    fig = go.Figure(go.Pie(
        labels=["Unique", "Duplicate"],
        values=[unique, duplicates],
        hole=0.55,
        marker_colors=[GREEN, RED],
        textinfo="label+percent",
        hovertemplate="<b>%{label}</b>: %{value:,} rows (%{percent})<extra></extra>",
    ))
    fig.update_layout(
        annotations=[dict(text=f"{duplicates:,}<br>dupes", x=0.5, y=0.5,
                          font_size=14, showarrow=False, font_color="#e0e0e0")],
    )
    return _apply(fig, "Unique vs Duplicate Rows", height=320)


# ── Data-type distribution ────────────────────────────────────────────────────

def dtype_pie(columns: list[dict]) -> go.Figure:
    from collections import Counter
    counts = Counter(c["dtype"] for c in columns)
    fig = go.Figure(go.Pie(
        labels=list(counts.keys()),
        values=list(counts.values()),
        hole=0.4,
        textinfo="label+value",
        hovertemplate="<b>%{label}</b>: %{value} column(s)<extra></extra>",
    ))
    return _apply(fig, "Column Data-Type Distribution", height=300)


# ── Numerical distribution histogram ─────────────────────────────────────────

def num_histogram(col: dict) -> go.Figure:
    """Build a histogram from profiler percentile data (no raw data needed)."""
    # Approximate distribution using known stats
    import numpy as np
    rng = np.random.default_rng(0)
    # Reconstruct approximate values from p25/p50/p75/min/max/mean/std
    # We use these as reference lines only; the histogram is built from
    # the actual values when available via the profile endpoint.
    fig = go.Figure()
    for stat, val, colour in [
        ("Min",  col.get("min"),  BLUE),
        ("P25",  col.get("p25"),  GREEN),
        ("Mean", col.get("mean"), AMBER),
        ("P75",  col.get("p75"),  AMBER),
        ("Max",  col.get("max"),  RED),
    ]:
        if val is not None:
            fig.add_vline(x=val, line_dash="dash", line_color=colour,
                          annotation_text=f"{stat}={val:.2f}",
                          annotation_font_color=colour)
    fig.update_xaxes(title_text=col["name"])
    fig.update_yaxes(title_text="")
    return _apply(fig, f"Distribution Reference Lines — {col['name']}", height=260)


def null_pct_bar(columns: list[dict]) -> go.Figure | None:
    cols_with_nulls = [c for c in columns if c["null_pct"] > 0]
    if not cols_with_nulls:
        return None
    df = pd.DataFrame(cols_with_nulls).sort_values("null_pct", ascending=False)
    colours = [RED if p >= 20 else AMBER if p >= 5 else GREEN for p in df["null_pct"]]
    fig = go.Figure(go.Bar(
        x=df["name"], y=df["null_pct"],
        marker_color=colours,
        text=[f"{p:.1f}%" for p in df["null_pct"]],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Null: %{y:.2f}%<extra></extra>",
    ))
    fig.update_xaxes(title_text="Column")
    fig.update_yaxes(title_text="Null %")
    return _apply(fig, "Null % per Column", height=300)


# ── Outlier box plot ──────────────────────────────────────────────────────────

def outlier_box(col_result: dict, raw_values: list[float] | None = None) -> go.Figure:
    """
    Box plot built from IQR statistics.
    If raw_values are provided they are plotted as individual points.
    """
    q1 = col_result["q1"]
    q3 = col_result["q3"]
    p50 = (q1 + q3) / 2          # approximate median
    lo  = col_result["lower_fence"]
    hi  = col_result["upper_fence"]
    col_name = col_result["column"]

    fig = go.Figure()

    if raw_values:
        outlier_idx = set(col_result["outlier_indices"])
        normal_vals = [v for i, v in enumerate(raw_values) if i not in outlier_idx and v is not None]
        outlier_vals = [v for i, v in enumerate(raw_values) if i in outlier_idx and v is not None]

        fig.add_trace(go.Box(
            y=normal_vals, name="Normal",
            marker_color=BLUE, boxpoints=False,
            line_color=BLUE,
        ))
        if outlier_vals:
            fig.add_trace(go.Scatter(
                y=outlier_vals,
                x=["Normal"] * len(outlier_vals),
                mode="markers",
                name=f"Outliers ({len(outlier_vals)})",
                marker=dict(color=RED, size=8, symbol="x"),
            ))
    else:
        # Synthetic box from IQR stats
        fig.add_trace(go.Box(
            q1=[q1], median=[p50], q3=[q3],
            lowerfence=[lo], upperfence=[hi],
            name=col_name,
            marker_color=BLUE,
            line_color=BLUE,
        ))

    # Fence lines
    fig.add_hline(y=lo, line_dash="dot", line_color=RED,
                  annotation_text=f"Lower fence {lo:.2f}", annotation_font_color=RED)
    fig.add_hline(y=hi, line_dash="dot", line_color=RED,
                  annotation_text=f"Upper fence {hi:.2f}", annotation_font_color=RED)

    fig.update_yaxes(title_text=col_name)
    return _apply(fig, f"Box Plot — {col_name}", height=380)


def outlier_histogram(col_result: dict, raw_values: list[float]) -> go.Figure | None:
    if not raw_values:
        return None
    outlier_idx = set(col_result["outlier_indices"])
    normal_vals  = [v for i, v in enumerate(raw_values) if i not in outlier_idx and v is not None]
    outlier_vals = [v for i, v in enumerate(raw_values) if i in outlier_idx and v is not None]

    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=normal_vals, name="Normal",
        marker_color=BLUE, opacity=0.75,
        nbinsx=40,
    ))
    if outlier_vals:
        fig.add_trace(go.Histogram(
            x=outlier_vals, name="Outliers",
            marker_color=RED, opacity=0.9,
            nbinsx=20,
        ))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title_text=col_result["column"])
    fig.update_yaxes(title_text="Count")
    return _apply(fig, f"Distribution with Outliers — {col_result['column']}", height=340)


def outlier_summary_bar(columns: list[dict]) -> go.Figure | None:
    cols_with = [c for c in columns if c["outlier_count"] > 0]
    if not cols_with:
        return None
    df = pd.DataFrame(cols_with).sort_values("outlier_pct", ascending=True)
    fig = go.Figure(go.Bar(
        x=df["outlier_pct"], y=df["column"],
        orientation="h",
        marker_color=[RED if p >= 10 else AMBER for p in df["outlier_pct"]],
        text=[f"{p:.1f}%" for p in df["outlier_pct"]],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Outliers: %{x:.2f}%<extra></extra>",
    ))
    fig.update_xaxes(title_text="Outlier %")
    return _apply(fig, "Outlier % by Column", height=max(260, len(df) * 40))


# ── Drift ─────────────────────────────────────────────────────────────────────

def drift_summary_donut(results: list[dict]) -> go.Figure:
    drifted   = sum(1 for r in results if r["drifted"])
    skipped   = sum(1 for r in results if r["test"] in ("skipped", "insufficient_data"))
    ok        = len(results) - drifted - skipped

    fig = go.Figure(go.Pie(
        labels=["No Drift", "Drifted", "Skipped"],
        values=[ok, drifted, skipped],
        hole=0.55,
        marker_colors=[GREEN, RED, GREY],
        textinfo="label+value",
        hovertemplate="<b>%{label}</b>: %{value} column(s)<extra></extra>",
    ))
    fig.update_layout(
        annotations=[dict(text=f"{drifted}<br>drifted", x=0.5, y=0.5,
                          font_size=14, showarrow=False, font_color="#e0e0e0")],
    )
    return _apply(fig, "Drift Summary", height=320)


def drift_pvalue_bar(results: list[dict], alpha: float) -> go.Figure | None:
    tested = [r for r in results if r["p_value"] is not None]
    if not tested:
        return None
    df = pd.DataFrame(tested).sort_values("p_value", ascending=True)
    colours = [RED if p < alpha else GREEN for p in df["p_value"]]
    fig = go.Figure(go.Bar(
        x=df["column"], y=df["p_value"],
        marker_color=colours,
        text=[f"{p:.4f}" for p in df["p_value"]],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>p-value: %{y:.6f}<extra></extra>",
    ))
    fig.add_hline(y=alpha, line_dash="dash", line_color=AMBER,
                  annotation_text=f"α = {alpha}", annotation_font_color=AMBER)
    fig.update_xaxes(title_text="Column")
    fig.update_yaxes(title_text="p-value", type="log")
    return _apply(fig, "Drift p-values (log scale)", height=340)


def drift_overlaid_histogram(
    ref_values: list[float],
    cur_values: list[float],
    col_name: str,
) -> go.Figure | None:
    if not ref_values or not cur_values:
        return None
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=ref_values, name="Reference",
        marker_color=BLUE, opacity=0.6, nbinsx=40,
    ))
    fig.add_trace(go.Histogram(
        x=cur_values, name="Current",
        marker_color=RED, opacity=0.6, nbinsx=40,
    ))
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(title_text=col_name)
    fig.update_yaxes(title_text="Count")
    return _apply(fig, f"Distribution Comparison — {col_name}", height=360)


def drift_box_comparison(
    ref_values: list[float],
    cur_values: list[float],
    col_name: str,
) -> go.Figure | None:
    if not ref_values or not cur_values:
        return None
    fig = go.Figure()
    fig.add_trace(go.Box(y=ref_values, name="Reference", marker_color=BLUE, boxpoints="outliers"))
    fig.add_trace(go.Box(y=cur_values, name="Current",   marker_color=RED,  boxpoints="outliers"))
    fig.update_yaxes(title_text=col_name)
    return _apply(fig, f"Box Plot Comparison — {col_name}", height=360)


def drift_cat_bar(
    ref_values: list[str],
    cur_values: list[str],
    col_name: str,
) -> go.Figure | None:
    if not ref_values or not cur_values:
        return None
    ref_s = pd.Series(ref_values)
    cur_s = pd.Series(cur_values)
    cats = sorted(set(ref_s.unique()) | set(cur_s.unique()))
    ref_pct = [(ref_s == c).mean() * 100 for c in cats]
    cur_pct = [(cur_s == c).mean() * 100 for c in cats]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Reference", x=cats, y=ref_pct, marker_color=BLUE,
                         hovertemplate="<b>%{x}</b><br>Reference: %{y:.1f}%<extra></extra>"))
    fig.add_trace(go.Bar(name="Current",   x=cats, y=cur_pct, marker_color=RED,
                         hovertemplate="<b>%{x}</b><br>Current: %{y:.1f}%<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text=col_name)
    fig.update_yaxes(title_text="Frequency %")
    return _apply(fig, f"Category Distribution Comparison — {col_name}", height=360)


# ── Version comparison ────────────────────────────────────────────────────────

def version_row_count_bar(ref_count: int, cur_count: int) -> go.Figure:
    delta_pct = ((cur_count - ref_count) / ref_count * 100) if ref_count else 0
    fig = go.Figure(go.Bar(
        x=["Reference", "Current"],
        y=[ref_count, cur_count],
        marker_color=[BLUE, GREEN if delta_pct >= 0 else RED],
        text=[f"{ref_count:,}", f"{cur_count:,}"],
        textposition="outside",
        hovertemplate="<b>%{x}</b>: %{y:,} rows<extra></extra>",
    ))
    fig.update_yaxes(title_text="Row Count")
    return _apply(fig, f"Row Count Comparison  (Δ {delta_pct:+.1f}%)", height=300)


def schema_change_table(diff: dict) -> go.Figure | None:
    rows = []
    for c in diff.get("added_columns", []):
        rows.append({"Column": c, "Change": "Added", "Detail": ""})
    for c in diff.get("removed_columns", []):
        rows.append({"Column": c, "Change": "Removed", "Detail": ""})
    for t in diff.get("type_changes", []):
        rows.append({"Column": t["column"], "Change": "Type Changed",
                     "Detail": f"{t['reference_dtype']} → {t['current_dtype']}"})
    if not rows:
        return None
    df = pd.DataFrame(rows)
    colour_map = {"Added": GREEN, "Removed": RED, "Type Changed": AMBER}
    cell_colours = [[colour_map.get(v, GREY) for v in df["Change"]]]
    fig = go.Figure(go.Table(
        header=dict(values=["Column", "Change", "Detail"],
                    fill_color=PAPER, font_color="#e0e0e0", align="left"),
        cells=dict(values=[df["Column"], df["Change"], df["Detail"]],
                   fill_color=[["#1a1f2e"] * len(df), cell_colours[0], ["#1a1f2e"] * len(df)],
                   font_color="#e0e0e0", align="left"),
    ))
    return _apply(fig, "Schema Changes", height=max(200, len(df) * 35 + 80))

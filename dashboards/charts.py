"""
charts.py — Plotly chart generation for the SCRUB dashboard.
- Sensor time-series charts with threshold lines
- WQI gauge
- Correlation heatmap
- Spatial coverage bar chart
- Remediation effectiveness chart
"""

import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import pandas as pd
from db import THRESHOLDS
from analysis import SENSOR_COLUMNS, SENSOR_LABELS

# ── Dark theme template ──────────────────────────────────────────────────────
DARK_TEMPLATE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#e0e0e0", family="Inter, sans-serif"),
    xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)"),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)"),
    margin=dict(l=40, r=20, t=40, b=40),
)


def apply_dark_theme(fig):
    """Apply dark theme to a plotly figure."""
    fig.update_layout(**DARK_TEMPLATE)
    return fig


# ═══════════════════════════════════════════════════════════════════════════════
# SENSOR TIME-SERIES CHART
# ═══════════════════════════════════════════════════════════════════════════════

def create_sensor_timeseries(df, sensor_col, ts_analysis=None):
    """
    Create a time-series chart for a sensor with:
    - Main value line
    - Threshold lines (upper/lower)
    - Rolling mean overlay
    - Spike markers
    """
    from db import THRESHOLDS, MODERATE_THRESHOLDS
    thresh = THRESHOLDS.get(sensor_col, {})
    label = thresh.get("label", sensor_col)
    unit = thresh.get("unit", "")

    fig = go.Figure()

    # Main trace
    fig.add_trace(go.Scatter(
        x=df["timestamp"],
        y=df[sensor_col],
        mode="lines",
        name=label,
        line=dict(color="#00e5ff", width=1.5),
        fill="tozeroy",
        fillcolor="rgba(0, 229, 255, 0.05)",
    ))

    # Rolling mean
    if ts_analysis and ts_analysis.get("rolling_mean") is not None:
        fig.add_trace(go.Scatter(
            x=df["timestamp"],
            y=ts_analysis["rolling_mean"],
            mode="lines",
            name="Rolling Avg",
            line=dict(color="#ab47bc", width=1.5, dash="dot"),
        ))

    # Spike markers
    if ts_analysis and ts_analysis.get("spike_indices"):
        spike_idx = ts_analysis["spike_indices"]
        if spike_idx:
            fig.add_trace(go.Scatter(
                x=df["timestamp"].iloc[spike_idx],
                y=df[sensor_col].iloc[spike_idx],
                mode="markers",
                name="Spikes",
                marker=dict(color="#ff5252", size=8, symbol="triangle-up"),
            ))

    # Threshold lines
    if thresh.get("high") is not None:
        fig.add_hline(
            y=thresh["high"],
            line_dash="dash",
            line_color="#ff5252",
            annotation_text=f"Critical: {thresh['high']} {unit}",
            annotation_font_color="#ff5252",
            annotation_font_size=10,
        )

    if thresh.get("low") is not None:
        fig.add_hline(
            y=thresh["low"],
            line_dash="dash",
            line_color="#ff5252",
            annotation_text=f"Min: {thresh['low']} {unit}",
            annotation_font_color="#ff5252",
            annotation_font_size=10,
        )

    # Moderate threshold
    mod = MODERATE_THRESHOLDS.get(sensor_col, {})
    if mod.get("high") is not None:
        fig.add_hline(
            y=mod["high"],
            line_dash="dot",
            line_color="#ffca28",
            annotation_text=f"Warning: {mod['high']} {unit}",
            annotation_font_color="#ffca28",
            annotation_font_size=10,
        )

    fig.update_layout(
        title=dict(text=f"{label} {'(' + unit + ')' if unit else ''}", font=dict(size=14)),
        height=280,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=9)),
    )

    return apply_dark_theme(fig)


# ═══════════════════════════════════════════════════════════════════════════════
# WQI GAUGE
# ═══════════════════════════════════════════════════════════════════════════════

def create_wqi_gauge(wqi_score):
    """Create a gauge chart for current WQI score."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=wqi_score,
        number=dict(font=dict(size=48, color="#e0e0e0")),
        gauge=dict(
            axis=dict(range=[0, 100], tickwidth=1, tickcolor="#555"),
            bar=dict(color="#00e5ff", thickness=0.3),
            bgcolor="rgba(30,30,50,0.5)",
            borderwidth=0,
            steps=[
                dict(range=[0, 25],  color="#f44336"),
                dict(range=[25, 50], color="#ff7043"),
                dict(range=[50, 75], color="#ffca28"),
                dict(range=[75, 90], color="#66bb6a"),
                dict(range=[90, 100], color="#00e676"),
            ],
            threshold=dict(
                line=dict(color="#fff", width=3),
                thickness=0.75,
                value=wqi_score,
            ),
        ),
        title=dict(text="Water Quality Index", font=dict(size=16, color="#aaa")),
    ))

    fig.update_layout(height=260)
    return apply_dark_theme(fig)


# ═══════════════════════════════════════════════════════════════════════════════
# CORRELATION HEATMAP
# ═══════════════════════════════════════════════════════════════════════════════

def create_correlation_heatmap(corr_matrix):
    """Create a Pearson correlation heatmap between sensors."""
    labels = SENSOR_LABELS

    fig = go.Figure(data=go.Heatmap(
        z=corr_matrix.values,
        x=labels,
        y=labels,
        colorscale=[
            [0.0, "#1a237e"],
            [0.25, "#283593"],
            [0.5, "#1a1a2e"],
            [0.75, "#e65100"],
            [1.0, "#ff6d00"],
        ],
        zmin=-1,
        zmax=1,
        text=np.round(corr_matrix.values, 2),
        texttemplate="%{text}",
        textfont=dict(size=10, color="#e0e0e0"),
        hovertemplate="<b>%{x}</b> vs <b>%{y}</b><br>r = %{z:.3f}<extra></extra>",
    ))

    fig.update_layout(
        title=dict(text="Sensor Correlation Matrix (Pearson)", font=dict(size=14)),
        height=420,
        xaxis=dict(tickangle=-45, tickfont=dict(size=10)),
        yaxis=dict(tickfont=dict(size=10)),
    )

    return apply_dark_theme(fig)


# ═══════════════════════════════════════════════════════════════════════════════
# REMEDIATION EFFECTIVENESS CHART
# ═══════════════════════════════════════════════════════════════════════════════

def create_remediation_chart(remediation_data):
    """Create a bar chart showing WQI across time segments."""
    segments = remediation_data["segments"]
    improvement = remediation_data["improvement_pct"]

    labels = [f"Seg {s['segment']}" for s in segments]
    avg_wqi = [s["avg_wqi"] for s in segments]
    min_wqi = [s["min_wqi"] for s in segments]
    max_wqi = [s["max_wqi"] for s in segments]

    colors = []
    for wqi in avg_wqi:
        if wqi >= 90:
            colors.append("#00e676")
        elif wqi >= 75:
            colors.append("#66bb6a")
        elif wqi >= 50:
            colors.append("#ffca28")
        elif wqi >= 25:
            colors.append("#ff7043")
        else:
            colors.append("#f44336")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=labels,
        y=avg_wqi,
        marker_color=colors,
        marker_line=dict(color="rgba(255,255,255,0.2)", width=1),
        name="Avg WQI",
        text=[f"{w:.1f}" for w in avg_wqi],
        textposition="outside",
        textfont=dict(color="#e0e0e0", size=11),
    ))

    # Error bars for min/max
    fig.add_trace(go.Scatter(
        x=labels,
        y=max_wqi,
        mode="markers",
        marker=dict(symbol="triangle-up", color="#66bb6a", size=8),
        name="Max WQI",
    ))
    fig.add_trace(go.Scatter(
        x=labels,
        y=min_wqi,
        mode="markers",
        marker=dict(symbol="triangle-down", color="#ff7043", size=8),
        name="Min WQI",
    ))

    arrow = "📈" if improvement > 0 else "📉"
    fig.update_layout(
        title=dict(
            text=f"Remediation Effectiveness {arrow} {improvement:+.1f}%",
            font=dict(size=14),
        ),
        yaxis_title="WQI Score",
        height=320,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=9)),
    )

    return apply_dark_theme(fig)


# ═══════════════════════════════════════════════════════════════════════════════
# WQI TIME SERIES
# ═══════════════════════════════════════════════════════════════════════════════

def create_wqi_timeseries(df, wqi_series):
    """Create a time-series chart for WQI over time."""
    fig = go.Figure()

    # Color-coded scatter by WQI value
    colors = []
    for w in wqi_series:
        if w >= 90:
            colors.append("#00e676")
        elif w >= 75:
            colors.append("#66bb6a")
        elif w >= 50:
            colors.append("#ffca28")
        elif w >= 25:
            colors.append("#ff7043")
        else:
            colors.append("#f44336")

    fig.add_trace(go.Scatter(
        x=df["timestamp"],
        y=wqi_series,
        mode="lines",
        line=dict(color="#00e5ff", width=1.5),
        fill="tozeroy",
        fillcolor="rgba(0, 229, 255, 0.05)",
        name="WQI",
    ))

    # Quality zone backgrounds
    fig.add_hrect(y0=90, y1=100, fillcolor="rgba(0,230,118,0.08)", line_width=0)
    fig.add_hrect(y0=75, y1=90, fillcolor="rgba(102,187,106,0.05)", line_width=0)
    fig.add_hrect(y0=50, y1=75, fillcolor="rgba(255,202,40,0.05)", line_width=0)
    fig.add_hrect(y0=25, y1=50, fillcolor="rgba(255,112,67,0.05)", line_width=0)
    fig.add_hrect(y0=0, y1=25, fillcolor="rgba(244,67,54,0.08)", line_width=0)

    fig.update_layout(
        title=dict(text="Water Quality Index Over Time", font=dict(size=14)),
        yaxis_title="WQI Score",
        yaxis=dict(range=[0, 105]),
        height=300,
    )

    return apply_dark_theme(fig)

"""
app.py — SCRUB Live Dashboard
Smart Cleaning Robot for Urban Bodies — Production-Level Monitoring System
UPGRADED: Single map render, overall WQI, rich alerts/advanced sections.
"""

import streamlit as st
import pandas as pd
import numpy as np
import time
from datetime import datetime
from streamlit_folium import st_folium
import plotly.graph_objects as go

# ── Local modules ────────────────────────────────────────────────────────────
from db import (
    generate_full_dataset, THRESHOLDS, MODERATE_THRESHOLDS,
    get_sensor_status, get_trend_arrow,
)
from analysis import (
    compute_wqi_series, compute_wqi_row, wqi_category,
    compute_overall_wqi, compute_running_overall_wqi,
    detect_anomalies, compute_pollution_centroid,
    compute_correlation_matrix, compute_spatial_coverage,
    analyze_time_series, compute_remediation_effectiveness,
    SENSOR_COLUMNS, SENSOR_LABELS,
)
from maps import create_live_heatmap
from charts import (
    create_sensor_timeseries, create_wqi_gauge,
    create_correlation_heatmap, create_remediation_chart,
    create_wqi_timeseries, apply_dark_theme,
)
from alerts import generate_alerts, format_alert_html, get_alert_summary

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG & CSS
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="SCRUB — Live Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
:root{--bg:#0a0a1a;--card:#111128;--border:#1e1e3a;--cyan:#00e5ff;--green:#00e676;
--yellow:#ffca28;--red:#f44336;--orange:#ff7043;--text:#e0e0e0;--muted:#888;}
html,body,[data-testid="stAppViewContainer"],[data-testid="stApp"]{background:var(--bg)!important;color:var(--text);font-family:'Inter',sans-serif;}
[data-testid="stHeader"]{background:rgba(10,10,26,0.85)!important;backdrop-filter:blur(12px);}
[data-testid="stSidebar"]{background:#0d0d24!important;}
h1,h2,h3{font-weight:700!important;}
.sensor-card{background:linear-gradient(135deg,#111128 0%,#161638 100%);border:1px solid var(--border);
border-radius:14px;padding:18px 16px;text-align:center;position:relative;overflow:hidden;
transition:transform .2s,box-shadow .2s;}
.sensor-card:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(0,229,255,.12);}
.sensor-card .label{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:1.2px;color:var(--muted);margin-bottom:6px;}
.sensor-card .value{font-size:28px;font-weight:800;font-family:'JetBrains Mono',monospace;}
.sensor-card .unit{font-size:12px;color:var(--muted);margin-top:2px;}
.sensor-card .trend{font-size:18px;position:absolute;top:12px;right:14px;}
.sensor-card::after{content:'';position:absolute;bottom:0;left:0;right:0;height:3px;border-radius:0 0 14px 14px;}
.status-normal .value{color:var(--green);}  .status-normal::after{background:var(--green);}
.status-moderate .value{color:var(--yellow);} .status-moderate::after{background:var(--yellow);}
.status-critical .value{color:var(--red);}  .status-critical::after{background:var(--red);}
.glass-panel{background:rgba(17,17,40,0.7);backdrop-filter:blur(10px);border:1px solid var(--border);border-radius:14px;padding:20px;}
.section-header{display:flex;align-items:center;gap:10px;margin-bottom:16px;padding-bottom:10px;border-bottom:1px solid var(--border);}
.section-header h3{margin:0!important;font-size:16px!important;}
.metric-pill{display:inline-flex;align-items:center;gap:6px;background:#161638;border:1px solid var(--border);
border-radius:20px;padding:6px 14px;font-size:12px;font-weight:500;}
.kpi-row{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px;}
.kpi-box{flex:1;min-width:120px;background:linear-gradient(135deg,#111128,#161638);border:1px solid var(--border);
border-radius:12px;padding:14px;text-align:center;}
.kpi-box .kpi-val{font-size:24px;font-weight:800;font-family:'JetBrains Mono',monospace;color:var(--cyan);}
.kpi-box .kpi-label{font-size:10px;text-transform:uppercase;letter-spacing:1px;color:var(--muted);margin-top:4px;}
.stTabs [data-baseweb="tab-list"]{gap:4px;background:transparent;}
.stTabs [data-baseweb="tab"]{background:#161638;border-radius:8px;color:var(--muted);padding:8px 18px;border:1px solid transparent;}
.stTabs [aria-selected="true"]{background:#1e1e3a!important;color:var(--cyan)!important;border:1px solid var(--cyan)!important;}
div[data-testid="stMetric"]{background:#111128;border:1px solid var(--border);border-radius:10px;padding:12px;}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# DATA INITIALIZATION
# ═══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300)
def load_data():
    return generate_full_dataset()

if "df_full" not in st.session_state:
    st.session_state.df_full = load_data()
    st.session_state.pointer = min(30, len(st.session_state.df_full))

df_full = st.session_state.df_full
pointer = st.session_state.pointer
df = df_full.iloc[:pointer].copy()

# ═══════════════════════════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════════════════════════
header_cols = st.columns([6, 2, 2])
with header_cols[0]:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:14px;">
        <div style="font-size:36px;">🤖</div>
        <div>
            <h1 style="margin:0;font-size:28px;background:linear-gradient(90deg,#00e5ff,#ab47bc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">
            SCRUB — Live Dashboard</h1>
            <p style="margin:0;color:#888;font-size:12px;">Smart Cleaning Robot for Urban Bodies · Kengeri Lake Monitoring</p>
        </div>
    </div>""", unsafe_allow_html=True)
with header_cols[1]:
    status_color = "#00e676" if pointer < len(df_full) else "#ffca28"
    st.markdown(f"""
    <div style="text-align:right;margin-top:10px;">
        <span style="color:{status_color};font-size:12px;">● {'LIVE' if pointer < len(df_full) else 'COMPLETE'}</span><br>
        <span style="color:#888;font-size:11px;">{pointer}/{len(df_full)} readings</span>
    </div>""", unsafe_allow_html=True)
with header_cols[2]:
    speed = st.selectbox("Refresh", [3, 5, 10, 0], format_func=lambda x: "Paused" if x == 0 else f"{x}s", label_visibility="collapsed")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# PRECOMPUTE ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════
wqi_per_point = compute_wqi_series(df)
df["wqi"] = wqi_per_point.values
overall_wqi = compute_overall_wqi(df)
overall_cat, overall_color = wqi_category(overall_wqi)
anomalies_df = detect_anomalies(df)
centroid = compute_pollution_centroid(df, wqi_per_point)
corr_matrix = compute_correlation_matrix(df)
coverage = compute_spatial_coverage(df)
remediation = compute_remediation_effectiveness(df, wqi_per_point)
alert_list = generate_alerts(df)
alert_summary = get_alert_summary(alert_list)

# ═══════════════════════════════════════════════════════════════════════════════
# 1. LIVE SENSOR PANEL
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header"><span style="font-size:20px;">📡</span><h3>Live Sensor Readings</h3></div>', unsafe_allow_html=True)

last_row = df.iloc[-1]
prev_row = df.iloc[-2] if len(df) > 1 else None

sensor_keys = ["ph", "turbidity", "tds", "watertemp", "ambitemp", "humidity", "gasCO", "gasCH4"]
cols = st.columns(len(sensor_keys))

for i, key in enumerate(sensor_keys):
    val = last_row[key]
    status = get_sensor_status(key, val)
    prev_val = prev_row[key] if prev_row is not None else None
    arrow = get_trend_arrow(val, prev_val)
    info = THRESHOLDS[key]
    with cols[i]:
        st.markdown(f"""
        <div class="sensor-card status-{status}">
            <div class="trend">{arrow}</div>
            <div class="label">{info['label']}</div>
            <div class="value">{val:.1f}</div>
            <div class="unit">{info['unit']}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════════
# KPI ROW
# ═══════════════════════════════════════════════════════════════════════════════
total_hotspots = int(df["hotspot"].sum())
duration_s = (df["timestamp"].iloc[-1] - df["timestamp"].iloc[0]).total_seconds() if len(df) > 1 else 0
duration_min = duration_s / 60

st.markdown(f"""
<div class="kpi-row">
    <div class="kpi-box"><div class="kpi-val">{len(df)}</div><div class="kpi-label">Total Readings</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color:#f44336;">{total_hotspots}</div><div class="kpi-label">Hotspots Found</div></div>
    <div class="kpi-box"><div class="kpi-val">{coverage['coverage_pct']}%</div><div class="kpi-label">Area Covered</div></div>
    <div class="kpi-box"><div class="kpi-val">{duration_min:.1f}m</div><div class="kpi-label">Duration</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color:{overall_color};">{overall_wqi:.0f}</div><div class="kpi-label">Overall WQI ({overall_cat})</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color:#f44336;">{alert_summary['CRITICAL']}</div><div class="kpi-label">Critical Alerts</div></div>
    <div class="kpi-box"><div class="kpi-val" style="color:#ffca28;">{len(anomalies_df)}</div><div class="kpi-label">Anomalies</div></div>
</div>""", unsafe_allow_html=True)

# Checkbox must live OUTSIDE tabs to avoid double-render with st_folium
show_coverage = st.checkbox("Show Coverage Grid", value=False, key="cov_grid")

# Pre-build map before tabs
_map = create_live_heatmap(df, centroid=centroid, show_path=True,
                           show_coverage=show_coverage, coverage_data=coverage)

# ═══════════════════════════════════════════════════════════════════════════════
# MAIN CONTENT TABS
# ═══════════════════════════════════════════════════════════════════════════════
tabs = st.tabs(["🗺️ Live Map", "📈 Sensors", "🧪 WQI Analysis", "🔬 Advanced", "🚨 Alerts"])

# ── TAB 1: LIVE MAP ──────────────────────────────────────────────────────────
with tabs[0]:
    map_col1, map_col2 = st.columns([3, 1])
    with map_col1:
        st_folium(_map, height=520, use_container_width=True, returned_objects=[])
    with map_col2:
        st.markdown(f"""
        <div class="glass-panel" style="margin-bottom:12px;">
            <div style="font-size:14px;font-weight:600;margin-bottom:8px;">🎯 Pollution Source</div>
            {'<div style="font-size:12px;">Lat: <b>' + f"{centroid['lat']:.5f}" + '</b><br>Lon: <b>' + f"{centroid['lon']:.5f}" + '</b><br>Radius: <b>' + f"{centroid['radius_m']:.0f}" + ' m</b></div>' if centroid else '<div style="color:#888;font-size:12px;">No hotspots detected yet</div>'}
        </div>
        <div class="glass-panel" style="margin-bottom:12px;">
            <div style="font-size:14px;font-weight:600;margin-bottom:8px;">📊 Coverage</div>
            <div style="font-size:12px;">Visited: <b>{coverage['visited_cells']}/{coverage['total_cells']}</b> cells<br>
            Coverage: <b>{coverage['coverage_pct']}%</b></div>
        </div>
        <div class="glass-panel" style="margin-bottom:12px;">
            <div style="font-size:14px;font-weight:600;margin-bottom:8px;">🤖 Robot Status</div>
            <div style="font-size:12px;">
                📍 <b>{last_row['latitude']:.5f}, {last_row['longitude']:.5f}</b><br>
                🕐 <b>{last_row['timestamp'].strftime('%H:%M:%S')}</b><br>
                ⚡ <b>{'Active' if pointer < len(df_full) else 'Mission Complete'}</b>
            </div>
        </div>
        <div class="glass-panel">
            <div style="font-size:14px;font-weight:600;margin-bottom:8px;">🔥 Hotspot Zones</div>
            <div style="font-size:12px;color:#f44336;"><b>{total_hotspots}</b> hotspot readings</div>
            <div style="font-size:11px;color:#888;margin-top:4px;">{round(total_hotspots/max(len(df),1)*100, 1)}% of all data</div>
        </div>
        """, unsafe_allow_html=True)

# ── TAB 2: SENSOR TIME-SERIES ────────────────────────────────────────────────
with tabs[1]:
    st.markdown('<div class="section-header"><span style="font-size:20px;">📈</span><h3>Sensor Time-Series</h3></div>', unsafe_allow_html=True)
    row1 = st.columns(2)
    row2 = st.columns(2)
    row3 = st.columns(2)
    row4 = st.columns(2)
    chart_slots = [row1[0], row1[1], row2[0], row2[1], row3[0], row3[1], row4[0], row4[1]]

    for i, key in enumerate(sensor_keys):
        ts_analysis = analyze_time_series(df, key)
        fig = create_sensor_timeseries(df, key, ts_analysis)
        with chart_slots[i]:
            trend = ts_analysis['trend_label']
            spikes = ts_analysis['spike_count']
            spike_color = "#f44336" if spikes > 5 else "#ffca28" if spikes > 0 else "#00e676"
            st.markdown(f'<span class="metric-pill">Trend: {trend} · <span style="color:{spike_color}">Spikes: {spikes}</span></span>', unsafe_allow_html=True)
            st.plotly_chart(fig, use_container_width=True, key=f"ts_{key}")

# ── TAB 3: WQI ANALYSIS (Overall WQI — lake-wide) ────────────────────────────
with tabs[2]:
    wqi_c1, wqi_c2 = st.columns([1, 2])
    with wqi_c1:
        st.plotly_chart(create_wqi_gauge(overall_wqi), use_container_width=True, key="wqi_gauge")
        st.markdown(f"""
        <div class="glass-panel" style="text-align:center;">
            <div style="font-size:11px;color:#888;text-transform:uppercase;letter-spacing:1px;">Overall Lake Water Quality</div>
            <div style="font-size:28px;font-weight:800;color:{overall_color};margin:8px 0;">{overall_cat}</div>
            <div style="font-size:11px;color:#666;">Based on {len(df)} readings across the lake</div>
            <hr style="border:0.5px solid #1e1e3a;margin:10px 0;">
            <div style="font-size:11px;color:#888;">Per-Point WQI Range</div>
            <div style="font-size:11px;color:#aaa;">Min: {wqi_per_point.min():.1f} · Avg: {wqi_per_point.mean():.1f} · Max: {wqi_per_point.max():.1f}</div>
        </div>""", unsafe_allow_html=True)
    with wqi_c2:
        st.plotly_chart(create_wqi_timeseries(df, wqi_per_point), use_container_width=True, key="wqi_ts")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-header"><span style="font-size:20px;">📉</span><h3>Remediation Effectiveness</h3></div>', unsafe_allow_html=True)
    rem_c1, rem_c2 = st.columns([2, 1])
    with rem_c1:
        st.plotly_chart(create_remediation_chart(remediation), use_container_width=True, key="rem_chart")
    with rem_c2:
        imp = remediation['improvement_pct']
        imp_icon = "📈" if imp > 0 else "📉" if imp < 0 else "➡️"
        imp_color = "#00e676" if imp > 0 else "#f44336" if imp < 0 else "#ffca28"
        segments = remediation['segments']
        st.markdown(f"""
        <div class="glass-panel" style="text-align:center;">
            <div style="font-size:48px;">{imp_icon}</div>
            <div style="font-size:32px;font-weight:800;color:{imp_color};">{imp:+.1f}%</div>
            <div style="color:#888;font-size:12px;margin-top:4px;">Overall WQI Change</div>
            <div style="color:#666;font-size:11px;margin-top:8px;">{len(segments)} time segments analysed</div>
            <hr style="border:0.5px solid #1e1e3a;margin:10px 0;">
            <div style="font-size:11px;color:#888;">Hotspots per segment:</div>
            <div style="font-size:11px;color:#aaa;">{' → '.join(str(s.get('hotspots',0)) for s in segments)}</div>
        </div>""", unsafe_allow_html=True)

# ── TAB 4: ADVANCED ANALYSIS ─────────────────────────────────────────────────
with tabs[3]:
    adv_c1, adv_c2 = st.columns(2)
    with adv_c1:
        st.markdown('<div class="section-header"><span style="font-size:20px;">🔗</span><h3>Sensor Correlation</h3></div>', unsafe_allow_html=True)
        st.plotly_chart(create_correlation_heatmap(corr_matrix), use_container_width=True, key="corr_hm")
    with adv_c2:
        st.markdown('<div class="section-header"><span style="font-size:20px;">🔍</span><h3>Anomaly Summary</h3></div>', unsafe_allow_html=True)
        if len(anomalies_df) > 0:
            anom_counts = anomalies_df["sensor"].value_counts().reset_index()
            anom_counts.columns = ["Sensor", "Anomalies"]
            fig_anom = go.Figure(go.Bar(
                x=anom_counts["Sensor"], y=anom_counts["Anomalies"],
                marker_color=["#f44336" if v > 10 else "#ffca28" if v > 5 else "#00e676" for v in anom_counts["Anomalies"]],
                text=anom_counts["Anomalies"], textposition="outside", textfont=dict(color="#e0e0e0"),
            ))
            fig_anom.update_layout(
                title=dict(text=f"Total Anomalies: {len(anomalies_df)}", font=dict(size=14)),
                height=420, yaxis_title="Count",
            )
            st.plotly_chart(apply_dark_theme(fig_anom), use_container_width=True, key="anom_bar")
        else:
            st.success("No anomalies detected!")

    # ── Anomaly breakdown table ──────────────────────────────────────────
    if len(anomalies_df) > 0:
        st.markdown('<div class="section-header"><span style="font-size:20px;">📊</span><h3>Anomaly Breakdown</h3></div>', unsafe_allow_html=True)
        display_df = anomalies_df[["timestamp", "sensor", "value", "threshold", "direction", "unit"]].head(30).copy()
        display_df["timestamp"] = display_df["timestamp"].dt.strftime("%H:%M:%S")
        display_df.columns = ["Time", "Sensor", "Value", "Threshold", "Direction", "Unit"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    # ── Spike summary across all sensors ─────────────────────────────────
    st.markdown('<div class="section-header"><span style="font-size:20px;">⚡</span><h3>Spike Detection Summary</h3></div>', unsafe_allow_html=True)
    spike_cols = st.columns(4)
    for i, key in enumerate(sensor_keys):
        ts = analyze_time_series(df, key)
        col_idx = i % 4
        with spike_cols[col_idx]:
            spike_c = ts['spike_count']
            color = "#f44336" if spike_c > 10 else "#ffca28" if spike_c > 3 else "#00e676"
            st.markdown(f"""
            <div style="background:#111128;border:1px solid #1e1e3a;border-radius:10px;padding:12px;text-align:center;margin-bottom:8px;">
                <div style="font-size:10px;color:#888;text-transform:uppercase;">{THRESHOLDS[key]['label']}</div>
                <div style="font-size:22px;font-weight:800;color:{color};font-family:'JetBrains Mono';">{spike_c}</div>
                <div style="font-size:9px;color:#555;">spikes · {ts['trend_label']}</div>
            </div>""", unsafe_allow_html=True)

# ── TAB 5: ALERTS ────────────────────────────────────────────────────────────
with tabs[4]:
    st.markdown('<div class="section-header"><span style="font-size:20px;">🚨</span><h3>Real-Time Alert Feed</h3></div>', unsafe_allow_html=True)
    al_c1, al_c2 = st.columns([1, 3])
    with al_c1:
        st.markdown(f"""
        <div class="glass-panel">
            <div style="text-align:center;margin-bottom:16px;">
                <div style="font-size:36px;font-weight:800;color:#f44336;">{alert_summary['CRITICAL']}</div>
                <div style="font-size:10px;color:#888;text-transform:uppercase;">Critical</div>
            </div>
            <div style="text-align:center;margin-bottom:16px;">
                <div style="font-size:36px;font-weight:800;color:#ffca28;">{alert_summary['WARNING']}</div>
                <div style="font-size:10px;color:#888;text-transform:uppercase;">Warning</div>
            </div>
            <div style="text-align:center;margin-bottom:16px;">
                <div style="font-size:36px;font-weight:800;color:#00e5ff;">{len(alert_list)}</div>
                <div style="font-size:10px;color:#888;text-transform:uppercase;">Total Alerts</div>
            </div>
            <hr style="border:0.5px solid #1e1e3a;">
            <div style="text-align:center;margin-top:12px;">
                <div style="font-size:11px;color:#888;">Alert Rate</div>
                <div style="font-size:16px;font-weight:700;color:#ff7043;">{round(len(alert_list)/max(len(df),1)*100, 1)}%</div>
                <div style="font-size:10px;color:#555;">of readings triggered alerts</div>
            </div>
        </div>""", unsafe_allow_html=True)
    with al_c2:
        if alert_list:
            # Show sensor breakdown at top
            alert_sensors = {}
            for a in alert_list:
                s = a["sensor"]
                alert_sensors[s] = alert_sensors.get(s, 0) + 1
            sensor_pills = " ".join(
                f'<span class="metric-pill" style="color:{("#f44336" if c > 5 else "#ffca28")};">{s}: {c}</span>'
                for s, c in sorted(alert_sensors.items(), key=lambda x: -x[1])
            )
            st.markdown(f'<div style="margin-bottom:12px;">{sensor_pills}</div>', unsafe_allow_html=True)

            alerts_html = "".join(format_alert_html(a) for a in alert_list[:50])
            st.markdown(f'<div style="max-height:500px;overflow-y:auto;">{alerts_html}</div>', unsafe_allow_html=True)
        else:
            st.success("✅ All sensors within normal range!")

# ═══════════════════════════════════════════════════════════════════════════════
# AUTO-REFRESH (simulate live streaming)
# ═══════════════════════════════════════════════════════════════════════════════
if speed > 0 and pointer < len(df_full):
    batch = min(5, len(df_full) - pointer)
    st.session_state.pointer = pointer + batch
    time.sleep(speed)
    st.rerun()

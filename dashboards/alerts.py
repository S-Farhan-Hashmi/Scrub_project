"""
alerts.py — Real-time alert system for SCRUB dashboard.
Monitors sensor readings against thresholds and generates alerts.
"""

import pandas as pd
from db import THRESHOLDS


# ── Alert severity levels ────────────────────────────────────────────────────
ALERT_LEVELS = {
    "CRITICAL": {"icon": "🔴", "color": "#f44336", "bg": "rgba(244,67,54,0.15)"},
    "WARNING":  {"icon": "🟡", "color": "#ffca28", "bg": "rgba(255,202,40,0.15)"},
    "INFO":     {"icon": "🟢", "color": "#00e676", "bg": "rgba(0,230,118,0.15)"},
}


def generate_alerts(df, max_alerts=50):
    """
    Scan the DataFrame for threshold violations and generate alert records.
    Returns a list of alert dicts, sorted by timestamp descending.
    """
    alerts = []

    for idx, row in df.iterrows():
        for sensor_name, thresh in THRESHOLDS.items():
            if sensor_name in ("ambitemp", "humidity"):
                # These aren't water quality sensors, lower priority
                continue

            val = row[sensor_name]
            label = thresh["label"]
            unit = thresh["unit"]

            # Critical threshold check
            if thresh.get("high") is not None and val > thresh["high"]:
                severity = classify_severity(val, thresh["high"], "above")
                alerts.append({
                    "timestamp":  row["timestamp"],
                    "level":      severity,
                    "sensor":     label,
                    "message":    f"{label} = {val:.2f} {unit} (threshold: {thresh['high']} {unit})",
                    "value":      val,
                    "threshold":  thresh["high"],
                    "direction":  "above",
                    "latitude":   row["latitude"],
                    "longitude":  row["longitude"],
                })

            if thresh.get("low") is not None and val < thresh["low"]:
                severity = classify_severity(val, thresh["low"], "below")
                alerts.append({
                    "timestamp":  row["timestamp"],
                    "level":      severity,
                    "sensor":     label,
                    "message":    f"{label} = {val:.2f} {unit} (threshold: {thresh['low']} {unit})",
                    "value":      val,
                    "threshold":  thresh["low"],
                    "direction":  "below",
                    "latitude":   row["latitude"],
                    "longitude":  row["longitude"],
                })

    # Sort by timestamp descending, limit
    alerts.sort(key=lambda x: x["timestamp"], reverse=True)
    return alerts[:max_alerts]


def classify_severity(value, threshold, direction):
    """Classify alert severity based on how far value is from threshold."""
    if direction == "above":
        ratio = value / (threshold + 1e-9)
        if ratio > 2.0:
            return "CRITICAL"
        elif ratio > 1.5:
            return "CRITICAL"
        else:
            return "WARNING"
    else:
        ratio = threshold / (value + 1e-9)
        if ratio > 2.0:
            return "CRITICAL"
        else:
            return "WARNING"


def format_alert_html(alert):
    """Format a single alert as styled HTML."""
    level_info = ALERT_LEVELS.get(alert["level"], ALERT_LEVELS["INFO"])
    icon = level_info["icon"]
    color = level_info["color"]
    bg = level_info["bg"]

    return f"""
    <div style="
        background:{bg};
        border-left:3px solid {color};
        border-radius:6px;
        padding:10px 14px;
        margin-bottom:6px;
        font-family:'Inter', monospace;
        font-size:12px;
    ">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="color:{color};font-weight:700;">{icon} {alert['level']}</span>
            <span style="color:#888;font-size:10px;">{alert['timestamp'].strftime('%H:%M:%S')}</span>
        </div>
        <div style="color:#e0e0e0;margin-top:4px;">{alert['message']}</div>
        <div style="color:#888;font-size:10px;margin-top:2px;">
            📍 {alert['latitude']:.5f}, {alert['longitude']:.5f}
        </div>
    </div>
    """


def get_alert_summary(alerts):
    """Get summary counts by level."""
    summary = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
    for a in alerts:
        level = a.get("level", "INFO")
        summary[level] = summary.get(level, 0) + 1
    return summary

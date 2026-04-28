"""
analysis.py — All 7 analytical computations for the SCRUB dashboard.
1. Water Quality Index (WQI)  — OVERALL running average (not per-point)
2. Anomaly Detection (threshold-based)
3. Pollution Source Triangulation
4. Sensor Correlation (Pearson)
5. Spatial Coverage
6. Time Series Analysis — improved spike detection
7. Remediation Effectiveness
"""

import numpy as np
import pandas as pd
from db import WQI_STANDARDS, THRESHOLDS


# ═══════════════════════════════════════════════════════════════════════════════
# 1. WATER QUALITY INDEX (WQI) — per-row AND overall
# ═══════════════════════════════════════════════════════════════════════════════

def compute_wqi_row(row):
    """Compute WQI for a single data row (used for per-point heatmap)."""
    wn_list = []
    qn_list = []

    for sensor, std in WQI_STANDARDS.items():
        actual = row[sensor]
        ideal = std["ideal"]
        standard = std["standard"]

        denom = standard - ideal
        if abs(denom) < 1e-9:
            continue

        qn = ((actual - ideal) / denom) * 100
        qn = max(0, min(qn, 300))
        wn = 1.0 / standard

        wn_list.append(wn)
        qn_list.append(qn)

    if not wn_list:
        return 100.0

    wqi = sum(w * q for w, q in zip(wn_list, qn_list)) / sum(wn_list)
    wqi_score = max(0, 100 - wqi)
    return round(wqi_score, 2)


def compute_wqi_series(df):
    """Compute per-row WQI for the entire DataFrame. Returns a Series."""
    return df.apply(compute_wqi_row, axis=1)


def compute_overall_wqi(df):
    """
    Compute a single OVERALL WQI for the entire lake based on
    MEDIAN sensor values across ALL readings collected so far.
    Median is used instead of mean because it is robust to extreme
    hotspot outliers — it represents the 'typical' water quality.
    """
    if df.empty:
        return 100.0

    wn_list = []
    qn_list = []

    for sensor, std in WQI_STANDARDS.items():
        actual = df[sensor].median()  # median — robust to hotspot outliers
        ideal = std["ideal"]
        standard = std["standard"]

        denom = standard - ideal
        if abs(denom) < 1e-9:
            continue

        qn = ((actual - ideal) / denom) * 100
        qn = max(0, min(qn, 100))  # cap at 100 for overall
        wn = 1.0 / standard

        wn_list.append(wn)
        qn_list.append(qn)

    if not wn_list:
        return 100.0

    wqi = sum(w * q for w, q in zip(wn_list, qn_list)) / sum(wn_list)
    wqi_score = max(0, 100 - wqi)
    return round(wqi_score, 2)


def compute_running_overall_wqi(df, window=50):
    """
    Compute a RUNNING overall WQI — cumulative average up to each point.
    This shows how the overall lake WQI changes as more area is scanned.
    """
    running = []
    for i in range(1, len(df) + 1):
        chunk = df.iloc[:i]
        running.append(compute_overall_wqi(chunk))
    return pd.Series(running, index=df.index)


def wqi_category(score):
    """Return category string and color for a given WQI score."""
    if score >= 91:
        return "Excellent", "#00e676"
    elif score >= 76:
        return "Good", "#66bb6a"
    elif score >= 51:
        return "Medium", "#ffca28"
    elif score >= 26:
        return "Poor", "#ff7043"
    else:
        return "Very Poor", "#f44336"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. ANOMALY DETECTION (Threshold-based)
# ═══════════════════════════════════════════════════════════════════════════════

ANOMALY_THRESHOLDS = {
    "ph":        {"min": 6.5, "max": 8.5},
    "turbidity": {"max": 25},
    "tds":       {"max": 500},
    "watertemp": {"max": 35},
    "gasCO":     {"max": 9},
    "gasCH4":    {"max": 1000},
}


def detect_anomalies(df):
    """Return a DataFrame of anomaly rows with details."""
    anomalies = []

    for idx, row in df.iterrows():
        for sensor, thresh in ANOMALY_THRESHOLDS.items():
            val = row[sensor]
            is_anomaly = False
            direction = ""

            if "min" in thresh and val < thresh["min"]:
                is_anomaly = True
                direction = "below"
            if "max" in thresh and val > thresh["max"]:
                is_anomaly = True
                direction = "above"

            if is_anomaly:
                anomalies.append({
                    "timestamp":  row["timestamp"],
                    "sensor":     THRESHOLDS[sensor]["label"],
                    "value":      round(val, 2),
                    "threshold":  thresh.get("max") if direction == "above" else thresh.get("min"),
                    "direction":  direction,
                    "latitude":   row["latitude"],
                    "longitude":  row["longitude"],
                    "unit":       THRESHOLDS[sensor]["unit"],
                })

    return pd.DataFrame(anomalies)


# ═══════════════════════════════════════════════════════════════════════════════
# 3. POLLUTION SOURCE TRIANGULATION
# ═══════════════════════════════════════════════════════════════════════════════

def compute_pollution_centroid(df, wqi_series=None):
    """
    Compute the weighted centroid of hotspot locations.
    Weight = inverse WQI (lower quality → higher weight).
    Returns (lat, lon, avg_radius) or None if no hotspots.
    """
    hotspots = df[df["hotspot"] == True].copy()
    if hotspots.empty:
        return None

    if wqi_series is not None:
        hotspot_wqi = wqi_series.loc[hotspots.index]
        weights = 1.0 / (hotspot_wqi + 1e-6)
    else:
        weights = pd.Series(1.0, index=hotspots.index)

    total_weight = weights.sum()
    centroid_lat = (hotspots["latitude"] * weights).sum() / total_weight
    centroid_lon = (hotspots["longitude"] * weights).sum() / total_weight

    distances = np.sqrt(
        (hotspots["latitude"] - centroid_lat) ** 2 +
        (hotspots["longitude"] - centroid_lon) ** 2
    )
    avg_radius = distances.mean() * 111000

    return {
        "lat": centroid_lat,
        "lon": centroid_lon,
        "radius_m": max(avg_radius, 20),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 4. SENSOR CORRELATION (Pearson)
# ═══════════════════════════════════════════════════════════════════════════════

SENSOR_COLUMNS = ["ph", "turbidity", "tds", "watertemp", "ambitemp", "humidity", "gasCO", "gasCH4"]
SENSOR_LABELS = ["pH", "Turbidity", "TDS", "Water Temp", "Ambient Temp", "Humidity", "Gas CO", "Gas CH₄"]


def compute_correlation_matrix(df):
    """Compute Pearson correlation matrix for all sensors."""
    corr = df[SENSOR_COLUMNS].corr(method="pearson")
    return corr


# ═══════════════════════════════════════════════════════════════════════════════
# 5. SPATIAL COVERAGE
# ═══════════════════════════════════════════════════════════════════════════════

def compute_spatial_coverage(df, grid_size=0.0002):
    """
    Divide the lake area into grid cells.
    Return coverage % and per-cell reading counts.
    """
    from db import KENGERI_LAKE_BOUNDARY

    lats = [p["lat"] for p in KENGERI_LAKE_BOUNDARY]
    lons = [p["lon"] for p in KENGERI_LAKE_BOUNDARY]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    n_lat_cells = int(np.ceil((max_lat - min_lat) / grid_size))
    n_lon_cells = int(np.ceil((max_lon - min_lon) / grid_size))
    total_cells = n_lat_cells * n_lon_cells

    df_temp = df.copy()
    df_temp["cell_lat"] = ((df_temp["latitude"] - min_lat) / grid_size).astype(int)
    df_temp["cell_lon"] = ((df_temp["longitude"] - min_lon) / grid_size).astype(int)
    df_temp["cell_id"] = df_temp["cell_lat"].astype(str) + "_" + df_temp["cell_lon"].astype(str)

    visited_cells = df_temp["cell_id"].nunique()
    coverage_pct = round((visited_cells / total_cells) * 100, 1) if total_cells > 0 else 0

    cell_counts = df_temp.groupby(["cell_lat", "cell_lon"]).agg(
        count=("timestamp", "count"),
        avg_lat=("latitude", "mean"),
        avg_lon=("longitude", "mean"),
    ).reset_index()

    return {
        "coverage_pct": coverage_pct,
        "visited_cells": visited_cells,
        "total_cells": total_cells,
        "cell_data": cell_counts,
        "min_lat": min_lat,
        "min_lon": min_lon,
        "grid_size": grid_size,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 6. TIME SERIES ANALYSIS — improved spike detection
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_time_series(df, sensor_col, window=10):
    """
    Analyse a time-series column for trend, spikes, and periodicity.
    Uses LOCAL z-score (rolling window) to detect spikes relative to
    recent readings, which works much better with gradient data.
    """
    vals = df[sensor_col].values
    n = len(vals)

    # Rolling mean and std
    s = pd.Series(vals)
    rolling_mean = s.rolling(window=window, min_periods=1).mean()
    rolling_std = s.rolling(window=window, min_periods=1).std().fillna(0)

    # Overall trend (linear fit)
    x = np.arange(n)
    if n > 1:
        slope = np.polyfit(x, vals, 1)[0]
    else:
        slope = 0

    if slope > 0.01:
        trend_label = "Rising ↑"
    elif slope < -0.01:
        trend_label = "Falling ↓"
    else:
        trend_label = "Stable →"

    # Spike detection using LOCAL z-score (relative to rolling window)
    # This catches sudden jumps even in data with gradual trends
    local_z = np.abs(vals - rolling_mean.values) / (rolling_std.values + 1e-9)

    # Also detect absolute threshold breaches as spikes
    thresh = THRESHOLDS.get(sensor_col, {})
    threshold_breach = np.zeros(n, dtype=bool)
    if thresh.get("high") is not None:
        threshold_breach |= (vals > thresh["high"])
    if thresh.get("low") is not None:
        threshold_breach |= (vals < thresh["low"])

    # Combine: local z-score > 1.5 OR threshold breach
    spike_mask = (local_z > 1.5) | threshold_breach
    spike_indices = np.where(spike_mask)[0].tolist()

    return {
        "trend_label":  trend_label,
        "slope":        round(slope, 6),
        "rolling_mean": rolling_mean.values,
        "spike_indices": spike_indices,
        "spike_count":  len(spike_indices),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 7. REMEDIATION EFFECTIVENESS
# ═══════════════════════════════════════════════════════════════════════════════

def compute_remediation_effectiveness(df, wqi_series, n_segments=5):
    """
    Compare WQI across time segments to assess improvement.
    Returns list of dicts with segment info.
    """
    n = len(df)
    segment_size = max(1, n // n_segments)
    segments = []

    for i in range(n_segments):
        start = i * segment_size
        end = min(start + segment_size, n)
        if start >= n:
            break
        seg_wqi = wqi_series.iloc[start:end]
        seg_df = df.iloc[start:end]
        seg_hotspots = seg_df["hotspot"].sum()
        segments.append({
            "segment":    i + 1,
            "time_start": seg_df["timestamp"].iloc[0],
            "time_end":   seg_df["timestamp"].iloc[-1],
            "avg_wqi":    round(seg_wqi.mean(), 2),
            "min_wqi":    round(seg_wqi.min(), 2),
            "max_wqi":    round(seg_wqi.max(), 2),
            "readings":   len(seg_df),
            "hotspots":   int(seg_hotspots),
        })

    if len(segments) >= 2:
        first_wqi = segments[0]["avg_wqi"]
        last_wqi = segments[-1]["avg_wqi"]
        improvement = round(((last_wqi - first_wqi) / (first_wqi + 1e-9)) * 100, 2)
    else:
        improvement = 0.0

    return {
        "segments": segments,
        "improvement_pct": improvement,
    }

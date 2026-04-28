"""
db.py — Data generation & storage layer for SCRUB Dashboard.
Uses synthetic data generator logic (mirrors simulation/data_generator.py).
Provides a DataFrame-based data store that simulates live streaming.

UPGRADED: More hotspot zones, gradient transition zones, random spikes,
          sensor drift, and realistic noise to make data production-quality.
"""

import random
import math
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# ── Lake boundary (Kengeri Lake) ─────────────────────────────────────────────
KENGERI_LAKE_BOUNDARY = [
    {"lat": 12.9183159, "lon": 77.4906387},
    {"lat": 12.9185313, "lon": 77.4904869},
    {"lat": 12.9185826, "lon": 77.4903919},
    {"lat": 12.9185930, "lon": 77.4902793},
    {"lat": 12.9185251, "lon": 77.4901720},
    {"lat": 12.9184268, "lon": 77.4899021},
    {"lat": 12.9184205, "lon": 77.4895765},
    {"lat": 12.9184780, "lon": 77.4894585},
    {"lat": 12.9184519, "lon": 77.4893137},
    {"lat": 12.9183787, "lon": 77.4892439},
    {"lat": 12.9182647, "lon": 77.4891350},
    {"lat": 12.9181904, "lon": 77.4890562},
    {"lat": 12.9180973, "lon": 77.4889258},
    {"lat": 12.9179447, "lon": 77.4888523},
    {"lat": 12.9178558, "lon": 77.4887987},
    {"lat": 12.9177209, "lon": 77.4887166},
    {"lat": 12.9176634, "lon": 77.4886147},
    {"lat": 12.9176362, "lon": 77.4885090},
    {"lat": 12.9176163, "lon": 77.4884162},
    {"lat": 12.9176414, "lon": 77.4880423},
    {"lat": 12.9174898, "lon": 77.4876292},
    {"lat": 12.9174281, "lon": 77.4875096},
    {"lat": 12.9172806, "lon": 77.4873825},
    {"lat": 12.9171395, "lon": 77.4872537},
    {"lat": 12.9171133, "lon": 77.4871679},
    {"lat": 12.9171604, "lon": 77.4870284},
    {"lat": 12.9171447, "lon": 77.4869211},
    {"lat": 12.9171185, "lon": 77.4867924},
    {"lat": 12.9170506, "lon": 77.4867441},
    {"lat": 12.9169408, "lon": 77.4866475},
    {"lat": 12.9158114, "lon": 77.4862720},
    {"lat": 12.9148284, "lon": 77.4859984},
    {"lat": 12.9141643, "lon": 77.4858000},
    {"lat": 12.9139081, "lon": 77.4856551},
    {"lat": 12.9138192, "lon": 77.4855907},
    {"lat": 12.9137094, "lon": 77.4855425},
    {"lat": 12.9135954, "lon": 77.4855462},
    {"lat": 12.9135432, "lon": 77.4856481},
    {"lat": 12.9135578, "lon": 77.4857678},
    {"lat": 12.9136990, "lon": 77.4859609},
    {"lat": 12.9142584, "lon": 77.4864008},
    {"lat": 12.9147447, "lon": 77.4868460},
    {"lat": 12.9153251, "lon": 77.4873664},
    {"lat": 12.9155970, "lon": 77.4876346},
    {"lat": 12.9158114, "lon": 77.4878974},
    {"lat": 12.9160425, "lon": 77.4883894},
    {"lat": 12.9162982, "lon": 77.4888008},
    {"lat": 12.9167682, "lon": 77.4896248},
    {"lat": 12.9169721, "lon": 77.4898340},
    {"lat": 12.9174793, "lon": 77.4903383},
    {"lat": 12.9179342, "lon": 77.4906762},
    {"lat": 12.9181172, "lon": 77.4907352},
    {"lat": 12.9182072, "lon": 77.4907068},
    {"lat": 12.9183159, "lon": 77.4906387},
]

# ── Predefined hotspot zones (expanded — 5 zones for richer data) ────────────
HOTSPOT_ZONES = [
    {"lat": 12.9165, "lon": 77.4885, "radius": 0.0005, "severity": 1.0},   # Sewage inlet zone
    {"lat": 12.9178, "lon": 77.4898, "radius": 0.0004, "severity": 0.85},  # Industrial runoff
    {"lat": 12.9155, "lon": 77.4875, "radius": 0.0004, "severity": 0.7},   # Stagnant corner
    {"lat": 12.9172, "lon": 77.4870, "radius": 0.0003, "severity": 0.6},   # Organic decay
    {"lat": 12.9145, "lon": 77.4863, "radius": 0.0003, "severity": 0.5},   # Waste dump edge
]

# ── Sensor thresholds ────────────────────────────────────────────────────────
THRESHOLDS = {
    "ph":        {"low": 6.5, "high": 8.5,  "unit": "",    "label": "pH"},
    "turbidity": {"low": None, "high": 25,  "unit": "NTU", "label": "Turbidity"},
    "tds":       {"low": None, "high": 500, "unit": "ppm", "label": "TDS"},
    "watertemp": {"low": None, "high": 35,  "unit": "°C",  "label": "Water Temp"},
    "ambitemp":  {"low": None, "high": 40,  "unit": "°C",  "label": "Ambient Temp"},
    "humidity":  {"low": None, "high": 90,  "unit": "%",   "label": "Humidity"},
    "gasCO":     {"low": None, "high": 9,   "unit": "ppm", "label": "Gas CO"},
    "gasCH4":    {"low": None, "high": 1000,"unit": "ppm", "label": "Gas CH₄"},
}

# Moderate thresholds (for yellow warning zone)
MODERATE_THRESHOLDS = {
    "ph":        {"low": 6.8, "high": 8.0},
    "turbidity": {"high": 15},
    "tds":       {"high": 350},
    "watertemp": {"high": 30},
    "ambitemp":  {"high": 36},
    "humidity":  {"high": 80},
    "gasCO":     {"high": 6},
    "gasCH4":    {"high": 700},
}

# WQI standards (Indian Standard IS:10500 / WHO guidelines)
WQI_STANDARDS = {
    "ph":        {"ideal": 7.0,  "standard": 8.5},
    "turbidity": {"ideal": 0.0,  "standard": 5.0},
    "tds":       {"ideal": 0.0,  "standard": 500.0},
    "watertemp": {"ideal": 25.0, "standard": 35.0},
    "gasCO":     {"ideal": 0.0,  "standard": 9.0},
    "gasCH4":    {"ideal": 0.0,  "standard": 1000.0},
}


# ── Point-in-polygon (ray casting) ──────────────────────────────────────────
def point_inside_polygon(point, polygon):
    """Ray-casting algorithm to check if a point is inside a polygon."""
    x, y = point[1], point[0]  # lon, lat
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]["lon"], polygon[i]["lat"]
        xj, yj = polygon[j]["lon"], polygon[j]["lat"]
        intersect = ((yi > y) != (yj > y)) and \
                    (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi)
        if intersect:
            inside = not inside
        j = i
    return inside


def generate_grid_path(step=0.00008):
    """Generate zig-zag grid traversal path inside the lake boundary."""
    lats = [p["lat"] for p in KENGERI_LAKE_BOUNDARY]
    lons = [p["lon"] for p in KENGERI_LAKE_BOUNDARY]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    valid_points = []
    cur_lat = min_lat
    ltr = True

    while cur_lat <= max_lat:
        if ltr:
            cur_lon = min_lon
            while cur_lon <= max_lon:
                if point_inside_polygon((cur_lat, cur_lon), KENGERI_LAKE_BOUNDARY):
                    valid_points.append((cur_lat, cur_lon))
                cur_lon += step
        else:
            cur_lon = max_lon
            while cur_lon >= min_lon:
                if point_inside_polygon((cur_lat, cur_lon), KENGERI_LAKE_BOUNDARY):
                    valid_points.append((cur_lat, cur_lon))
                cur_lon -= step
        ltr = not ltr
        cur_lat += step

    return valid_points


def _hotspot_influence(point):
    """
    Compute the hotspot influence factor (0.0 = clean, 1.0 = severe).
    Uses Gaussian falloff from each hotspot center.
    Returns (influence, nearest_zone_severity).
    """
    max_influence = 0.0
    for hz in HOTSPOT_ZONES:
        dist = math.sqrt((point[0] - hz["lat"]) ** 2 + (point[1] - hz["lon"]) ** 2)
        radius = hz["radius"]
        if dist < radius * 2.5:  # Extended influence zone
            # Gaussian falloff: peak at center, fades to ~0 at 2.5× radius
            influence = hz["severity"] * math.exp(-0.5 * (dist / radius) ** 2)
            max_influence = max(max_influence, influence)
    return max_influence


def generate_sensor_values(point, index, total_points):
    """
    Generate realistic sensor readings for a given GPS point.
    Features: hotspot gradients, random spikes, temporal drift, and noise.
    """
    influence = _hotspot_influence(point)

    # ── Base values (clean water) ────────────────────────────────────────
    base = {
        "ph":        7.15,
        "turbidity": 3.0,
        "tds":       280.0,
        "watertemp": 25.0,
        "ambitemp":  29.0,
        "humidity":  62.0,
        "gasCO":     3.5,
        "gasCH4":    400.0,
    }

    # ── Temporal drift: simulate slight sensor drift over the mission ────
    progress = index / max(total_points - 1, 1)
    drift = {
        "ph":        -0.15 * progress,        # pH drifts slightly acidic
        "turbidity":  2.0 * progress,          # turbidity increases
        "tds":        40.0 * progress,         # TDS increases
        "watertemp":  1.5 * math.sin(progress * math.pi),  # temp peaks mid-mission
        "ambitemp":   2.0 * math.sin(progress * math.pi),
        "humidity":   5.0 * progress,
        "gasCO":      1.0 * progress,
        "gasCH4":     80.0 * progress,
    }

    # ── Hotspot pollution overlay (gradient-based) ───────────────────────
    pollution = {
        "ph":        -2.5 * influence,         # pH drops near hotspots
        "turbidity":  45.0 * influence,        # turbidity spikes
        "tds":        700.0 * influence,        # TDS spikes
        "watertemp":  10.0 * influence,        # warm water discharge
        "ambitemp":   8.0 * influence,
        "humidity":   25.0 * influence,
        "gasCO":      35.0 * influence,        # gas emissions
        "gasCH4":     4500.0 * influence,
    }

    # ── Noise (normal distribution) ──────────────────────────────────────
    noise = {
        "ph":        random.gauss(0, 0.15),
        "turbidity": random.gauss(0, 1.5),
        "tds":       random.gauss(0, 25),
        "watertemp": random.gauss(0, 0.8),
        "ambitemp":  random.gauss(0, 1.2),
        "humidity":  random.gauss(0, 3.0),
        "gasCO":     random.gauss(0, 0.8),
        "gasCH4":    random.gauss(0, 50),
    }

    # ── Random spikes (~4% chance per reading) ───────────────────────────
    spike = {}
    for key in base:
        spike[key] = 0.0

    if random.random() < 0.04:
        # Pick a random sensor to spike
        spike_sensor = random.choice(list(base.keys()))
        spike_magnitudes = {
            "ph":       random.choice([-1.8, -1.5, 1.5, 1.8]),
            "turbidity": random.uniform(20, 40),
            "tds":       random.uniform(200, 500),
            "watertemp": random.uniform(5, 10),
            "ambitemp":  random.uniform(5, 8),
            "humidity":  random.uniform(15, 25),
            "gasCO":     random.uniform(8, 25),
            "gasCH4":    random.uniform(500, 2000),
        }
        spike[spike_sensor] = spike_magnitudes[spike_sensor]

    # ── Combine all components ───────────────────────────────────────────
    vals = {}
    for key in base:
        raw = base[key] + drift[key] + pollution[key] + noise[key] + spike[key]
        # Clamp to realistic ranges
        if key == "ph":
            raw = max(3.0, min(raw, 11.0))
        elif key == "turbidity":
            raw = max(0.5, min(raw, 80.0))
        elif key == "tds":
            raw = max(50, min(raw, 1500))
        elif key == "watertemp":
            raw = max(15, min(raw, 45))
        elif key == "ambitemp":
            raw = max(18, min(raw, 48))
        elif key == "humidity":
            raw = max(30, min(raw, 99))
        elif key == "gasCO":
            raw = max(0.5, min(raw, 60))
        elif key == "gasCH4":
            raw = max(50, min(raw, 8000))
        vals[key] = round(raw, 2)

    return vals


def is_hotspot_reading(vals):
    """Check if sensor values constitute a hotspot based on thresholds."""
    if vals["ph"] < 6.0 or vals["ph"] > 9.0:
        return True
    if vals["turbidity"] > 25:
        return True
    if vals["tds"] > 500:
        return True
    if vals["watertemp"] > 35:
        return True
    if vals["ambitemp"] > 40:
        return True
    if vals["humidity"] > 90:
        return True
    if vals["gasCO"] > 9:
        return True
    if vals["gasCH4"] > 1000:
        return True
    return False


def generate_full_dataset():
    """Generate the complete synthetic sensor dataset and return as DataFrame."""
    random.seed(42)  # Reproducible for demo consistency
    grid_points = generate_grid_path()
    cur_time = datetime.now()
    records = []
    total = len(grid_points)

    for i, pt in enumerate(grid_points):
        vals = generate_sensor_values(pt, i, total)
        hotspot = is_hotspot_reading(vals)
        record = {
            "timestamp": cur_time,
            "latitude":  pt[0],
            "longitude": pt[1],
            **vals,
            "hotspot": hotspot,
        }
        records.append(record)
        cur_time += timedelta(seconds=5)

    df = pd.DataFrame(records)
    return df


def get_sensor_status(sensor_name, value):
    """Return 'normal', 'moderate', or 'critical' for a sensor reading."""
    thresh = THRESHOLDS.get(sensor_name, {})
    mod = MODERATE_THRESHOLDS.get(sensor_name, {})

    # Check critical first
    if thresh.get("low") is not None and value < thresh["low"]:
        return "critical"
    if thresh.get("high") is not None and value > thresh["high"]:
        return "critical"

    # Check moderate
    if mod.get("low") is not None and value < mod["low"]:
        return "moderate"
    if mod.get("high") is not None and value > mod["high"]:
        return "moderate"

    return "normal"


def get_trend_arrow(current, previous):
    """Return trend arrow based on current vs previous value."""
    if previous is None:
        return "→"
    diff = current - previous
    pct = abs(diff) / (abs(previous) + 1e-9)
    if pct < 0.02:
        return "→"
    return "↑" if diff > 0 else "↓"

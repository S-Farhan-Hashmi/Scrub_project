"""
db.py — Data generation & storage layer for SCRUB Dashboard.
Uses synthetic data generator logic (mirrors simulation/data_generator.py).
Provides a DataFrame-based data store that simulates live streaming.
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

# Predefined hotspot zones
HOTSPOT_ZONES = [
    (12.9165, 77.4885),
    (12.9178, 77.4898),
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


def near_hotspot(point, radius=0.0003):
    """Check if a point is near a predefined hotspot zone."""
    for hz in HOTSPOT_ZONES:
        if abs(point[0] - hz[0]) < radius and abs(point[1] - hz[1]) < radius:
            return True
    return False


def generate_sensor_values(point):
    """Generate sensor readings for a given GPS point."""
    if near_hotspot(point):
        return {
            "ph":        round(random.uniform(4.5, 6.0), 2),
            "turbidity": round(random.uniform(30, 60), 2),
            "tds":       round(random.uniform(800, 1200), 2),
            "watertemp": round(random.uniform(32, 38), 2),
            "ambitemp":  round(random.uniform(36, 42), 2),
            "humidity":  round(random.uniform(85, 95), 2),
            "gasCO":     round(random.uniform(20, 50), 2),
            "gasCH4":    round(random.uniform(1500, 6000), 2),
        }
    return {
        "ph":        round(random.uniform(6.8, 7.5), 2),
        "turbidity": round(random.uniform(1, 5), 2),
        "tds":       round(random.uniform(200, 400), 2),
        "watertemp": round(random.uniform(22, 28), 2),
        "ambitemp":  round(random.uniform(25, 33), 2),
        "humidity":  round(random.uniform(50, 75), 2),
        "gasCO":     round(random.uniform(1, 6), 2),
        "gasCH4":    round(random.uniform(100, 800), 2),
    }


def is_hotspot_reading(vals):
    """Check if sensor values constitute a hotspot based on thresholds."""
    if vals["ph"] < 6.0 or vals["ph"] > 9.0:
        return True
    if vals["turbidity"] > 25:
        return True
    if vals["tds"] > 1000:
        return True
    if vals["watertemp"] > 35:
        return True
    if vals["ambitemp"] > 40:
        return True
    if vals["humidity"] > 90:
        return True
    if vals["gasCO"] > 35:
        return True
    if vals["gasCH4"] > 5000:
        return True
    return False


def generate_full_dataset():
    """Generate the complete synthetic sensor dataset and return as DataFrame."""
    grid_points = generate_grid_path()
    cur_time = datetime.now()
    records = []

    for pt in grid_points:
        vals = generate_sensor_values(pt)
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

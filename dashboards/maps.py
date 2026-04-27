"""
maps.py — Map generation for the SCRUB dashboard using Folium.
- Live heatmap with GPS points
- Robot traversal path
- Hotspot markers with popups
- Pollution source centroid
- Spatial coverage overlay
"""

import folium
from folium.plugins import HeatMap
import numpy as np
import streamlit as st
from db import KENGERI_LAKE_BOUNDARY, THRESHOLDS


def get_map_center():
    """Get the center of the lake boundary."""
    lats = [p["lat"] for p in KENGERI_LAKE_BOUNDARY]
    lons = [p["lon"] for p in KENGERI_LAKE_BOUNDARY]
    return [np.mean(lats), np.mean(lons)]


def get_point_color(row):
    """Assign color based on severity."""
    if row["hotspot"]:
        return "red"
    # Check moderate thresholds
    from db import MODERATE_THRESHOLDS
    moderate = False
    for sensor, mod in MODERATE_THRESHOLDS.items():
        val = row[sensor]
        if "low" in mod and val < mod["low"]:
            moderate = True
        if "high" in mod and val > mod["high"]:
            moderate = True
    return "orange" if moderate else "green"


def create_live_heatmap(df, centroid=None, show_path=True, show_coverage=False, coverage_data=None):
    """
    Create a Folium map with:
    - Color-coded GPS point markers
    - Robot traversal path
    - Hotspot markers with popups
    - Heatmap layer
    - Pollution source centroid (if provided)
    """
    center = get_map_center()
    m = folium.Map(
        location=center,
        zoom_start=17,
        tiles="CartoDB dark_matter",
        attr="SCRUB Dashboard",
    )

    # ── Lake boundary polygon ────────────────────────────────────────────
    boundary_coords = [(p["lat"], p["lon"]) for p in KENGERI_LAKE_BOUNDARY]
    folium.Polygon(
        locations=boundary_coords,
        color="#00e5ff",
        weight=2,
        fill=True,
        fill_color="#00e5ff",
        fill_opacity=0.08,
        popup="Kengeri Lake Boundary",
    ).add_to(m)

    # ── Heatmap layer ────────────────────────────────────────────────────
    heat_data = []
    for _, row in df.iterrows():
        # Weight by severity: hotspots get higher weight
        weight = 1.0
        if row["hotspot"]:
            weight = 3.0
        heat_data.append([row["latitude"], row["longitude"], weight])

    if heat_data:
        HeatMap(
            heat_data,
            radius=12,
            blur=8,
            max_zoom=18,
            gradient={0.2: '#00e676', 0.5: '#ffca28', 0.8: '#ff7043', 1.0: '#f44336'},
        ).add_to(m)

    # ── Robot path ───────────────────────────────────────────────────────
    if show_path and len(df) > 1:
        path_coords = list(zip(df["latitude"], df["longitude"]))
        # Sample path to avoid too many points
        step = max(1, len(path_coords) // 300)
        sampled = path_coords[::step]
        folium.PolyLine(
            locations=sampled,
            color="#00bcd4",
            weight=1.5,
            opacity=0.5,
            dash_array="5 5",
        ).add_to(m)

    # ── Hotspot markers ──────────────────────────────────────────────────
    hotspots = df[df["hotspot"] == True]
    # Sample hotspots if too many
    if len(hotspots) > 50:
        hotspots = hotspots.sample(50, random_state=42)

    for _, row in hotspots.iterrows():
        popup_html = f"""
        <div style="font-family:monospace;font-size:11px;min-width:180px;background:#1a1a2e;color:#eee;padding:8px;border-radius:6px;">
            <b style="color:#ff5252;">⚠ HOTSPOT</b><br>
            <hr style="border:0.5px solid #333;margin:4px 0;">
            🕐 {row['timestamp'].strftime('%H:%M:%S')}<br>
            📍 {row['latitude']:.5f}, {row['longitude']:.5f}<br>
            <hr style="border:0.5px solid #333;margin:4px 0;">
            pH: <b>{row['ph']:.2f}</b><br>
            Turbidity: <b>{row['turbidity']:.1f}</b> NTU<br>
            TDS: <b>{row['tds']:.0f}</b> ppm<br>
            Water Temp: <b>{row['watertemp']:.1f}</b>°C<br>
            CO: <b>{row['gasCO']:.1f}</b> ppm<br>
            CH₄: <b>{row['gasCH4']:.0f}</b> ppm
        </div>
        """
        folium.CircleMarker(
            location=[row["latitude"], row["longitude"]],
            radius=6,
            color="#ff5252",
            fill=True,
            fill_color="#ff5252",
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=250),
        ).add_to(m)

    # ── Current robot position (last point) ──────────────────────────────
    if len(df) > 0:
        last = df.iloc[-1]
        folium.Marker(
            location=[last["latitude"], last["longitude"]],
            popup="🤖 SCRUB Robot (Current Position)",
            icon=folium.DivIcon(
                html="""
                <div style="
                    background:#00e5ff;
                    width:14px;height:14px;
                    border-radius:50%;
                    border:3px solid #fff;
                    box-shadow:0 0 10px #00e5ff;
                "></div>""",
                icon_size=(20, 20),
                icon_anchor=(10, 10),
            ),
        ).add_to(m)

    # ── Pollution source centroid ────────────────────────────────────────
    if centroid is not None:
        folium.Circle(
            location=[centroid["lat"], centroid["lon"]],
            radius=centroid["radius_m"],
            color="#ff9800",
            fill=True,
            fill_color="#ff9800",
            fill_opacity=0.2,
            popup=f"🎯 Pollution Source Estimate<br>Radius: {centroid['radius_m']:.0f}m",
        ).add_to(m)
        folium.Marker(
            location=[centroid["lat"], centroid["lon"]],
            popup="🎯 Estimated Pollution Source",
            icon=folium.Icon(color="orange", icon="crosshairs", prefix="fa"),
        ).add_to(m)

    # ── Spatial coverage overlay ─────────────────────────────────────────
    if show_coverage and coverage_data is not None:
        cell_data = coverage_data["cell_data"]
        min_lat = coverage_data["min_lat"]
        min_lon = coverage_data["min_lon"]
        grid_size = coverage_data["grid_size"]

        max_count = cell_data["count"].max() if len(cell_data) > 0 else 1
        for _, cell in cell_data.iterrows():
            intensity = cell["count"] / max_count
            color = f"rgba(0, 229, 255, {min(intensity * 0.5, 0.4):.2f})"
            lat1 = min_lat + cell["cell_lat"] * grid_size
            lon1 = min_lon + cell["cell_lon"] * grid_size
            lat2 = lat1 + grid_size
            lon2 = lon1 + grid_size
            folium.Rectangle(
                bounds=[[lat1, lon1], [lat2, lon2]],
                color=color,
                fill=True,
                fill_color="#00e5ff",
                fill_opacity=min(intensity * 0.4, 0.35),
                weight=0,
            ).add_to(m)

    return m

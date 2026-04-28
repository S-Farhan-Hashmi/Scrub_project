# 🤖 SCRUB — Smart Cleaning Robot for Urban Bodies

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B?style=for-the-badge&logo=streamlit)
![Plotly](https://img.shields.io/badge/Plotly-6.x-3F4F75?style=for-the-badge&logo=plotly)
![Folium](https://img.shields.io/badge/Folium-0.20-77B829?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**A production-level live monitoring dashboard for an autonomous water-cleaning robot operating on Kengeri Lake, Bangalore.**

[Features](#-features) · [Demo](#-dashboard-preview) · [Installation](#-installation) · [Usage](#-usage) · [Project Structure](#-project-structure) · [Analyses](#-7-analyses)

</div>

---

## 📌 Overview

SCRUB is an IoT-based autonomous robot designed to monitor and clean urban water bodies. It traverses a lake using a **zig-zag grid path**, collecting real-time sensor data at every GPS coordinate.

This repository contains:
- **Synthetic Data Generator** — simulates realistic sensor readings across the lake
- **Live Dashboard** — a full Streamlit web app with maps, charts, alerts, and 7 water quality analyses

---

## ✨ Features

| Feature | Description |
|--------|-------------|
| 📡 **Live Sensor Panel** | 8 sensors with color-coded status (green/yellow/red) and trend arrows |
| 🗺️ **Interactive Heatmap** | Folium map with robot path, hotspot markers, and pollution source triangulation |
| 📈 **Time-Series Charts** | Plotly charts with threshold lines, rolling average, and spike markers |
| 🚨 **Alert System** | Real-time critical/warning alerts with GPS location |
| 🧪 **WQI Analysis** | Overall lake Water Quality Index with remediation tracking |
| 🔬 **Advanced Analytics** | Pearson correlation matrix, anomaly breakdown, spike summary |
| ♻️ **Auto-Refresh** | Simulates live data streaming — refreshes every 3–10 seconds |

---

## 🖥️ Dashboard Preview

> The dashboard runs locally at `http://localhost:8501`

**Sensors monitored:**

| Sensor | Unit | Critical Threshold |
|--------|------|--------------------|
| pH | — | < 6.5 or > 8.5 |
| Turbidity | NTU | > 25 |
| TDS | ppm | > 500 |
| Water Temperature | °C | > 35 |
| Ambient Temperature | °C | > 40 |
| Humidity | % | > 90 |
| Gas CO | ppm | > 9 |
| Gas CH₄ | ppm | > 1000 |

---

## 🛠️ Installation

### Prerequisites

Make sure you have the following installed:

- **Python 3.10 or higher** → [Download Python](https://www.python.org/downloads/)
- **Git** → [Download Git](https://git-scm.com/downloads)
- **pip** (comes with Python)

---

### Step 1 — Clone the Repository

```bash
git clone https://github.com/S-Farhan-Hashmi/SCRUB.git
cd SCRUB
```

---

### Step 2 — Create a Virtual Environment (Recommended)

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### Step 3 — Install Dependencies

```bash
pip install -r requirments.txt
```

Or install manually:

```bash
pip install streamlit plotly folium streamlit-folium pandas numpy
```

---

## 🚀 Usage

### Run the Live Dashboard

```bash
cd dashboards
streamlit run app.py
```

Then open your browser and go to:

```
http://localhost:8501
```

The dashboard will:
1. Generate ~1200 GPS readings across Kengeri Lake automatically
2. Start streaming them live (5 readings every 3 seconds by default)
3. Update all charts, maps, and alerts in real time

---

### Run the Data Generator (standalone)

```bash
cd simulation
python data_generator.py
```

This prints the total grid points, hotspot count, and sample readings to the console.

---

### Dashboard Controls

| Control | Location | Function |
|---------|----------|----------|
| Refresh Speed | Top-right dropdown | Set auto-refresh: 3s / 5s / 10s / Paused |
| Show Coverage Grid | Above map | Toggle grid overlay on the lake map |

---

## 📁 Project Structure

```
SCRUB/
│
├── dashboards/                  # Live dashboard modules
│   ├── app.py                   # Main Streamlit application
│   ├── db.py                    # Data generation & sensor logic
│   ├── analysis.py              # All 7 analytical computations
│   ├── charts.py                # Plotly chart builders
│   ├── maps.py                  # Folium map builder
│   └── alerts.py                # Alert system
│
├── simulation/
│   └── data_generator.py        # Original synthetic data generator
│
├── data/                        # (reserved for exported datasets)
├── database/                    # (reserved for MySQL integration)
├── pipeline/                    # (reserved for ML pipeline)
├── reports/                     # (reserved for generated reports)
├── utils/                       # (reserved for utility scripts)
│
├── requirments.txt              # Python dependencies
└── README.md
```

---

## 📊 7 Analyses

### 1. Water Quality Index (WQI)
Computes an overall lake health score (0–100) using the weighted arithmetic method:
```
qₙ = ((actual - ideal) / (standard - ideal)) × 100
Wₙ = 1 / standard
WQI Score = 100 - Σ(Wₙ × qₙ) / Σ(Wₙ)
```
> Uses **median** sensor values for robustness against hotspot outliers.

### 2. Anomaly Detection
Threshold-based binary classification — flags readings that exceed WHO / IS:10500 limits.

### 3. Pollution Source Triangulation
Weighted centroid of all hotspot coordinates (weight = inverse WQI), displayed as a circle on the map.

### 4. Sensor Correlation (Pearson)
Computes `r(X, Y)` for all sensor pairs to identify co-pollutant relationships.

### 5. Spatial Coverage
Divides the lake into 22m × 22m grid cells. Tracks what % of the lake has been scanned.

### 6. Time-Series Analysis
- **Trend**: Linear regression slope → Rising / Falling / Stable
- **Spikes**: Local z-score (rolling window) + threshold breach detection

### 7. Remediation Effectiveness
Splits the mission timeline into 5 segments and tracks WQI improvement over time.

---

## 🌊 Lake Coverage

The robot covers **Kengeri Lake, Bangalore** (coordinates approx. `12.914°N, 77.490°E`) using a zig-zag boustrophedon path with 8cm grid spacing (~1200+ waypoints).

Hotspot zones are pre-defined at known pollution entry points (sewage inlet, industrial runoff areas).

---

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `streamlit` | ≥ 1.30 | Web dashboard framework |
| `plotly` | ≥ 5.18 | Interactive charts |
| `folium` | ≥ 0.15 | Interactive maps |
| `streamlit-folium` | ≥ 0.18 | Folium ↔ Streamlit bridge |
| `pandas` | ≥ 2.1 | Data processing |
| `numpy` | ≥ 1.24 | Numerical computations |

---

## ⚠️ Troubleshooting

**Port already in use:**
```bash
streamlit run app.py --server.port 8502
```

**Module not found:**
```bash
# Make sure you're inside the dashboards/ folder
cd dashboards
streamlit run app.py
```

**Slow loading on first run:**
> Normal — the data generator builds ~1200 GPS grid points on startup. This takes 5–10 seconds. Results are cached for 5 minutes.

**Map not showing / blank:**
> Hard-refresh the browser with `Ctrl + Shift + R`

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

---

## 📄 License

This project is licensed under the MIT License.

---

<div align="center">

Built with ❤️ for SCRUB — Smart Cleaning Robot for Urban Bodies

</div>

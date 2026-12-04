# 🚦 Intelligent Traffic Congestion Detection and Control Using Computer Vision

> **An AI-powered Intelligent Traffic Management System** combining YOLOv8 vehicle detection, ByteTrack object tracking, adaptive traffic signal control, SUMO simulation, real-time analytics, and a live web dashboard.

---

## 📌 Overview

**Intelligent Traffic Congestion Detection and Control Using Computer Vision** is a Python-based traffic management system designed to analyze traffic conditions and optimize signal timings based on traffic demand.

The system provides the following features:

- Uses **YOLOv8** for vehicle detection and classification.
- Uses **ByteTrack** for multi-object vehicle tracking.
- Supports **pre-recorded traffic videos, webcam input, and SUMO simulation**.
- Detects and classifies vehicles such as cars, buses, trucks, and motorcycles.
- Adaptively controls traffic signals based on estimated traffic density.
- Implements a **10-second minimum green time safety lock**.
- Measures speed, occupancy, flow rate, delay, and Level of Service (LOS).
- Provides a real-time web dashboard using Flask and SocketIO.
- Generates CSV reports for traffic analytics.
- Supports emergency vehicle preemption functionality.

The main objective is to reduce traffic congestion, improve traffic flow, and provide an intelligent approach to traffic signal management.

---

## 🗂️ Project Structure

```text
Intelligent-Traffic-Congestion-Detection-and-Control-Using-Computer-Vesion/
│
├── main.py                          # Entry point (camera / video input)
├── main_sumo.py                     # Entry point (SUMO simulation)
├── sumo_source.py                   # SUMO traffic data bridge
├── config.py                        # System configuration
├── requirements.txt                 # Python dependencies
│
├── core/
│   ├── detector.py                  # YOLOv8 + ByteTrack detection
│   ├── speed_estimator.py           # Speed estimation
│   └── zone_manager.py               # Traffic lane / zone management
│
├── signal_control/
│   ├── signal_controller.py         # Adaptive signal timing
│   └── emergency_handler.py         # Emergency vehicle preemption
│
├── analytics/
│   ├── kpi_calculator.py            # LOS, delay, flow, occupancy
│   ├── csv_exporter.py              # CSV report generation
│   └── heatmap.py                   # Traffic density heatmap
│
├── dashboard/
│   ├── app.py                       # Flask + SocketIO backend
│   └── templates/
│       └── index.html               # Web dashboard
│
├── utils/
│   ├── logger.py                    # Timestamped logging
│   └── visualizer.py                # OpenCV visualization
│
├── sumo_traffic/
│   ├── config.sumocfg               # SUMO simulation configuration
│   ├── map.net.xml                  # Road network
│   ├── nodes.nod.xml                # Junction nodes
│   ├── edges.edg.xml                # Road edges
│   ├── vehicles.rou.xml              # Vehicle routes
│   ├── detector.add.xml              # Lane detectors
│   ├── gui-settings.xml              # SUMO GUI settings
│   └── summary.xml                   # Simulation summary
│
├── videos/
│   └── README.md                     # Video input instructions
│
└── data/
    └── logs/                        # Generated CSV reports
```

---

## 🧠 How It Works

```text
Traffic Video / Webcam / SUMO Simulation
                  ↓
          OpenCV Frame Processing
                  ↓
          YOLOv8 Vehicle Detection
                  ↓
          ByteTrack Object Tracking
                  ↓
       Traffic Lane / Zone Assignment
                  ↓
        Traffic Density Calculation
                  ↓
       Adaptive Traffic Signal Control
                  ↓
      RED / YELLOW / GREEN Signal States
                  ↓
       Traffic Analytics & KPI Calculation
                  ↓
         Flask + SocketIO Dashboard
                  ↓
       Real-Time Visualization & CSV Reports
```

The system analyzes incoming traffic data and estimates vehicle density across different directions. Based on the estimated traffic demand, the adaptive signal controller allocates green signal durations.

---

## 🗺️ SUMO Traffic Simulation

The simulation uses a **4-arm signalized intersection (Junction B)**.

| Lane | SUMO Edge | Direction |
|---|---|---|
| West | `AB` | A → B |
| East | `CB` | C → B |
| North | `DB` | D → B |
| South | `EB` | E → B |

### Signal Phases

- Phase 0: West + East green
- Phase 2: North + South green

The simulation includes configurable vehicle flows such as cars, buses, and trucks, along with traffic demand variations.

SUMO provides a virtual traffic environment for testing adaptive traffic signal control without requiring a physical camera or real-world traffic signals.

---

## ⚙️ Configuration

All major settings can be modified in `config.py`.

```python
# Signal Timing
MIN_GREEN_SECONDS = 10
MAX_GREEN_SECONDS = 60
DEFAULT_GREEN = 20
YELLOW_SECONDS = 3
ALL_RED_SECONDS = 2

# Analytics
ANALYTICS_INTERVAL_SEC = 60
SPEED_LIMIT_KMPH = 50

# Input Configuration
INPUT_MODE = "video"  # "video" | "webcam" | "sumo"

WEBCAM_INDEX = 0
VIDEO_SOURCE = "videos/indian_traffic.mp4"
LOOP_VIDEO = True
```

---

## 🚀 Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/ayushawa/Intelligent-Traffic-Congestion-Detection-and-Control-Using-Computer-Vesion.git

cd Intelligent-Traffic-Congestion-Detection-and-Control-Using-Computer-Vesion
```

### 2. Create a Virtual Environment

**Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install SUMO

Download SUMO from:

https://sumo.dlr.de/docs/Downloads.php

Configure the `SUMO_HOME` environment variable according to your installation directory.

Update the SUMO paths in `sumo_source.py` if required.

---

## ▶️ Running the System

### Option A — SUMO Simulation Mode

```bash
python main_sumo.py
```

### Option B — Headless SUMO Mode

```bash
python main_sumo.py --no-gui
```

### Option C — Pre-Recorded Traffic Video Mode

1. Place your traffic video inside the `videos/` folder.
2. Configure `INPUT_MODE = "video"` in `config.py`.
3. Set the appropriate video path.

Example:

```python
INPUT_MODE = "video"
VIDEO_SOURCE = "videos/indian_traffic.mp4"
LOOP_VIDEO = True
```

Run:

```bash
python main.py
```

### Option D — Webcam Mode

```bash
python main.py --input-mode webcam
```

### Option E — Specific Video Source

```bash
python main.py --source videos/indian_traffic.mp4
```

### Option F — Disable Dashboard

```bash
python main_sumo.py --no-dashboard
```

---

## 📊 Real-Time Dashboard

The system provides a web-based dashboard built using Flask and SocketIO.

Dashboard URL:

**http://localhost:5000**

### Dashboard Features

- Real-time traffic signal visualization.
- Vehicle detection and tracking.
- Traffic density monitoring.
- Lane-wise vehicle counts.
- Flow rate charts.
- Current occupancy charts.
- Level of Service (LOS) summary.
- Average vehicle speed.
- Estimated traffic delay.
- Green signal time allocation.
- Traffic analytics and CSV reporting.

---

## 📈 Key Performance Indicators (KPIs)

| Metric | Description |
|---|---|
| Flow Rate (vph) | Vehicles per hour per lane |
| Occupancy | Vehicles currently present in a traffic zone |
| Average Speed (km/h) | Average vehicle speed |
| Estimated Delay (s) | Estimated traffic delay |
| LOS (A–F) | Level of Service |
| Green Time (s) | Allocated green signal duration |
| Cumulative Count | Total tracked or counted vehicles |

---

## 🛡️ Safety Features

- **Minimum Green Time Lock:** Prevents rapid signal switching.
- **Yellow Signal Phase:** Provides transition time between green and red.
- **All-Red Clearance:** Supports an intersection clearance interval.
- **Emergency Vehicle Preemption:** Supports emergency priority functionality.
- **Speed Violation Logging:** Records vehicles exceeding configured speed limits.

These features are intended for software-based traffic simulation and monitoring. The system does not directly control real-world traffic signals.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core programming language |
| YOLOv8 | Vehicle detection and classification |
| ByteTrack | Multi-object tracking |
| OpenCV | Video processing |
| SUMO | Traffic simulation |
| TraCI | Python-SUMO communication |
| Flask | Web backend |
| Flask-SocketIO | Real-time communication |
| HTML, CSS, JavaScript | Frontend dashboard |
| Pandas | CSV analytics |
| NumPy | Numerical computations |

---

## 📁 CSV Reports

### Traffic Summary

Generated reports include traffic analytics such as:

```text
timestamp,
lane,
flow_rate_vph,
occupancy,
avg_speed_kmph,
delay_est_s,
los,
green_time_s,
cumulative_count
```

### Speed Violations

```text
timestamp,
track_id,
lane,
class,
speed_kmph,
limit_kmph,
over_by
```

Reports are generated inside:

```text
data/logs/
```

---

## 🔮 Future Scope

- Integration with real-time CCTV traffic feeds.
- Improved lane-wise congestion estimation.
- Deep learning-based traffic flow prediction.
- Reinforcement learning for adaptive signal optimization.
- Cloud-based traffic monitoring.
- IoT integration with smart traffic infrastructure.
- Improved emergency vehicle detection.
- Multi-intersection coordination.
- Real-world traffic signal hardware integration with appropriate authorization.

---

## 👨‍💻 Project Contributors

This project is developed by students of the Computer Science and Engineering (CSE) branch at GLA University, Mathura.

| Name | Branch | Institution |
|---|---|---|
| Lalit Mohan Agnihotri | CSE | GLA University, Mathura |
| Atul Yadav | CSE | GLA University, Mathura |
| Aryan Upadhyay | CSE | GLA University, Mathura |
| Mayank Bhardwaj | CSE | GLA University, Mathura |
| Kaushiki Mishra | CSE | GLA University, Mathura |

---

## 📌 Project Repository

GitHub:

https://github.com/ayushawa/Intelligent-Traffic-Congestion-Detection-and-Control-Using-Computer-Vesion

---

## ⭐ Acknowledgements

We acknowledge the developers and open-source communities behind YOLOv8, ByteTrack, OpenCV, SUMO, Flask, and other technologies used in this project.

If you find this project useful, consider giving the repository a ⭐ on GitHub.
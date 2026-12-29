# OpenTangibleGIS 🌍🖐️

**Real-time Tangible User Interface (TUI) for Geographic Information Systems powered by open-source computer vision, depth sensing, and dynamic projection.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green.svg)](https://opencv.org/)
[![Intel RealSense](https://img.shields.io/badge/Hardware-RealSense%20D415-orange.svg)](https://www.intelrealsense.com/)

![Demo GIF](docs/demo_sandbox.gif) <!-- Substitua por um GIF ou foto do protótipo projetando curvas de nível em tempo real -->

## Why OpenTangibleGIS?
Geospatial data is traditionally trapped behind flat screens. **OpenTangibleGIS** bridges the gap between physical terrain models and live GIS analysis by transforming low-cost off-the-shelf hardware (depth cameras + standard projectors) into an interactive, real-time **Augmented Reality Sandbox** and spatial simulation tool.

Developed at the **Laboratory of Photogrammetry and Remote Sensing (LabFSR / UFBA)**, this project aims to make spatial cognition, hydrology, and cartographic modeling accessible to classrooms, public agencies, and the open-source geospatial community without proprietary software lock-in.

## Key Features
## Key Features
* **Inverted Pinhole Projector Calibration:** Automated asymmetric-circles calibration pipeline aligning Intel RealSense D415 RGB-depth streams with standard LED projectors (`calib_d415_pj208.npz`).
* **Vectorized Real-Time Heatmaps & Contours:** Low-latency elevation colormaps and dynamic black contour lines computed with NumPy/OpenCV.
* **Shallow Water Simulation (`WaterSimulator`):** Fully vectorized 2D **Virtual Pipe Model** running in real time on CPU to compute surface runoff, pooling, and drainage across physical terrain changes.
* **Hydraulic Erosion & Deposition:** Tracks flow velocity, local slope, and suspended sediment to render **turbid/muddy water** in real time, plus an instant diagnostic overlay highlighting **erosion (red)** and **deposition/silting (green)** zones.
* **Hand Detection as Rain Cloud:** Depth-thresholding automatically detects a user's hand hovering above the sand to trigger localized rainfall with immediate visual feedback.
* **GIS-Ready Architecture:** Designed to interoperate with open geospatial ecosystems such as **QGIS**, **CloudCompare**, and standard `.ply` / raster exports.

## Quick Start

```bash
# Clone the repository
git clone [https://github.com/Alixandrini/OpenTangibleGIS.git](https://github.com/SEU_USUARIO/OpenTangibleGIS.git)
cd OpenTangibleGIS

# Install dependencies
pip install -r requirements.txt

# Step 1: Run camera-projector calibration
python scripts/calibrate_d415_projector.py

# Step 2: Launch real-time tangible elevation & contour projection
python scripts/run_sandbox.py
```
## Hardware Setup
Depth Camera: Intel RealSense D415 (or compatible RGB-D sensor)

Projector: Standard short-throw or fixed LED projector (tested with Havit PJ208)

Compute: Python 3.10+ on Linux or Windows

## Ecosystem & Impact
OpenTangibleGIS is actively used for:

Open Science & Research: Supported by national research funding (CNPq) investigating tangible interfaces for GIS.

Teaching & Extension: Serving as an open educational resource for Cartographic Engineering, Surveying, and Civil Engineering courses.

Participatory Mapping: Enabling non-technical stakeholders and local communities to intuitively visualize terrain, watersheds, and urban interventions.

## Roadmap
[ ] Direct live-link plugin for QGIS (streaming terrain changes as live raster layers)

[ ] WebXR / 3D browser mirror mode

[ ] Hydrological runoff & flood simulation overlay

[ ] Standardized Docker / Conda environment for one-click setup

## Contributing
Contributions are welcome! Whether you are improving calibration accuracy, adding new colormaps, or porting to new depth sensors, please open an Issue or submit a Pull Request.

## Citation & License
If you use this software in your research or teaching, please cite:
```
@software{alixandrini_opentangiblegis_2026,
  author = {Alixandrini Jr., Mauro José},
  title  = {OpenTangibleGIS: Open-Source Tangible Interfaces for GIS},
  year   = {2026},
  url    = {[https://github.com/Alixandrini/OpenTangibleGIS](https://github.com/SEU_USUARIO/OpenTangibleGIS)}
}
```

**Released under the MIT License.**

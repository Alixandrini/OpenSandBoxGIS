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
* **Inverted Pinhole Projector Calibration:** Automated asymmetric-circles calibration pipeline aligning Intel RealSense D415 RGB-depth streams with standard LED projectors.
* **Vectorized Real-Time Heatmaps & Contours:** Low-latency elevation colormaps and dynamic black contour lines computed with NumPy/OpenCV.
* **GIS-Ready Architecture:** Designed to interoperate with open geospatial ecosystems such as **QGIS**, **CloudCompare**, and standard `.ply` / raster exports.
* **Low-Cost & Reproducible:** Built around accessible hardware (e.g., RealSense D415, Havit PJ208 or equivalent projector) to empower universities and labs worldwide.

## Quick Start

```bash
# Clone the repository
git clone [https://github.com/SEU_USUARIO/OpenTangibleGIS.git](https://github.com/SEU_USUARIO/OpenTangibleGIS.git)
cd OpenTangibleGIS

# Install dependencies
pip install -r requirements.txt

# Step 1: Run camera-projector calibration
python scripts/calibrate_d415_projector.py

# Step 2: Launch real-time tangible elevation & contour projection
python scripts/run_sandbox.py

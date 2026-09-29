# V2X-ZTA: Zero-Trust Cooperative Perimeter Architecture & Cyber-Physical Digital Twin for CAVs

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()
[![Zero Trust](https://img.shields.io/badge/Security-NIST%20SP%20800--207-green.svg)]()
[![IIT Roorkee](https://img.shields.io/badge/Institution-IIT%20Roorkee-orange.svg)]()

> **Interactive Cyber-Physical Digital Twin & Real-Time Zero-Trust Verification Framework for Connected & Autonomous Vehicles (CAVs)**  
> Developed as part of Connected Vehicle Cyber-Physical Security Research at the **Indian Institute of Technology Roorkee (IIT Roorkee)**.

---

## 📌 Executive Summary

Modern Connected and Autonomous Vehicles (CAVs) increasingly rely on V2X (Vehicle-to-Everything) wireless communication (5.9 GHz DSRC / C-V2X) for cooperative perception, green wave navigation (GLOSA), and collision warnings. However, wireless messages can be spoofed, forged, or compromised via compromised Roadside Units (RSUs) or Sybil attackers.

**V2X-ZTA** implements a **NIST SP 800-207 Zero-Trust Architecture** for V2X networks:
1. **"Never Trust, Always Verify":** Wireless claims are never trusted merely because they contain valid cryptographic signatures.
2. **Multi-Tier Cross-Examination:** Every wireless packet is corroborated against onboard physical sensors (Optical Cameras, Doppler Radars, and RSU Collective Perception Messages).
3. **Real-Time Actuation & Byzantine Fault Tolerance (BFT):** Malicious transmissions are revoked in microsecond fast-paths ($< 2\text{ ms}$), updating dynamic trust scores and triggering safe actuator responses.

---

## 🚀 Key Features

* **🏎️ Hardware-Accelerated 3D Digital Twin:** Procedural 3D WebGL (Three.js) model of the real IIT Roorkee campus, featuring 1,445 building polygons, asphalt road network, traffic light controllers, and active RSU masts.
* **🔀 Unified Split-Screen Interface:** Side-by-side 3D simulation canvas (left) and real-time Zero-Trust packet stream with 3-tier inspection breakdowns (right).
* **⚡ Seamless Bidirectional Synchronization:**
  * Pausing freezes vehicle trajectories, pedestrians, mid-air flying packets, and the terminal log feed simultaneously.
  * Triggering attacks from either the browser UI or terminal hotkeys reflects immediately across both displays.
* **🛡️ Cyber-Physical Attack Injection Lab:**
  * **Attack 1 (V2I):** RSU Green-Wave Spoof (Claimed Green vs. Optical Red Light Trap).
  * **Attack 2 (V2V):** Sybil Ghost Car Panic Brake (Claimed Decel vs. Doppler Radar Target Cruiser).
  * **Attack 3 (V2P):** False Vulnerable Road User (VRU) Crosswalk Beacon (Claimed Pedestrian vs. Clear Corridor Scan).
  * **Attack 4 (BFT Mesh):** 4-RSU Byzantine Consensus Poisoning with perimeter edge quarantine.
* **💻 100% Pure Python Zero-Dependency Runtime:** Runs out of the box on **Windows**, **macOS**, and **Linux** without requiring heavy external dependencies, pip installations, or simulator wrappers.

---

## 🖥️ System Architecture

```text
       ┌────────────────────────────────────────────────────────┐
       │             5.9 GHz Wireless V2X Claim                 │
       │    (SPaT Signal Phase / DENM Brake / VRU Pedestrian)   │
       └───────────────────────────┬────────────────────────────┘
                                   ▼
┌───────────────────────────────────────────────────────────────────────────────┐
│               Ego CAV Policy Enforcement Point (PEP) IDS                     │
│                                                                               │
│  [Tier 1: Protocol & Freshness] ➔ IEEE 1609.2 Certificate & Timestamp Fresh   │
│  [Tier 2: Kinematic Feasibility] ➔ Speed, Decel & Envelope Physical Bounds    │
│  [Tier 3: Sensor Corroboration]  ➔ Front Optical Cam / Doppler Radar Match    │
└──────────────────────────────────┬────────────────────────────────────────────┘
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
       ┌────────────────────────┐    ┌────────────────────────┐
       │   Verdict: ✔ ALLOW     │    │   Verdict: ✖ REVOKE    │
       │ Trust +0.02, Cruise    │    │ Trust -0.75, Safe Stop │
       └────────────────────────┘    └────────────────────────┘
```

---

## 🏁 Quickstart Guide

### Prerequisites
* Python 3.8 or newer (standard installation). No external `pip` packages required!

### Windows
Double-click `open.bat` or run in Command Prompt / PowerShell:
```cmd
open.bat
```
*(Alternatively: `python run_digital_twin.py`)*

### Linux & macOS
Run in your terminal:
```bash
bash open.sh
```
*(Alternatively: `python3 run_digital_twin.py`)*

The system will start the backend server on `http://localhost:8080` and automatically launch your default browser into the **Unified Split View**.

---

## ⌨️ Interactive Controls & Hotkeys

You can control playback and inject attacks either by clicking buttons in the browser or directly pressing keys in your terminal:

| Key | Browser Action | Description |
| :---: | :---: | :--- |
| **`Space`** | **Pause / Play** | Freezes simulation, 3D packets in flight, and terminal logging simultaneously |
| **`1`** | **Attack 1** | Injects rogue RSU Green Light Trap (V2I SPaT conflict) |
| **`2`** | **Attack 2** | Injects Sybil Ghost Car emergency braking alert (V2V DENM) |
| **`3`** | **Attack 3** | Injects phantom pedestrian on crosswalk (V2P VRU beacon) |
| **`4`** | **Attack 4** | Injects Byzantine consensus poisoning across 4-RSU edge mesh |
| **`0`** | **Normal** | Restores clean Zero-Trust baseline (100% verified authentic) |
| **`q`** | — | Cleanly exits server and releases terminal |

---

## 📂 Project Structure

```text
.
├── open.bat                # Windows double-click launcher
├── open.sh                 # Linux / macOS bash launcher
├── run_digital_twin.py     # Cross-platform HTTP server & decision logger
├── core/
│   ├── ids_engine.py       # 3-Tier Multi-Modal Zero-Trust IDS Engine
│   ├── v2x_generator.py    # Stochastic BSM/DENM/SPaT packet generator
│   ├── v2x_messages.py     # SAE J2735 & ETSI standard packet schemas
│   └── llm_reasoning_stub.py # Slow-path forensics interface contract
├── web/
│   ├── iitr_3d_visualizer.html # Three.js 3D Digital Twin & Split Dashboard
│   ├── campus_assets.js    # Extruded IITR road network & building geometry
│   ├── telemetry_data.js   # Synchronized 10 Hz kinematic trajectory frames
│   ├── OrbitControls.js    # Three.js 3D camera controller
│   └── three.min.js        # Three.js WebGL rendering engine
└── sim/
    ├── iitr_simulation.sumo.cfg # SUMO co-simulation network configuration
    ├── traffic_20cars.rou.xml   # SUMO vehicle route definitions
    └── pedestrians.rou.xml      # SUMO pedestrian walking routes
```

---

## 📜 Citation & Research Acknowledgments

If you utilize this Digital Twin prototype, the 3-Tier Zero-Trust IDS Engine, or the IIT Roorkee simulation network in academic research, please cite:

```bibtex
@article{chaudhary2026v2xzta,
  title={Cooperative Zero-Trust Architecture for Connected and Autonomous Vehicles with Multi-Modal Sensor Corroboration and Cyber-Physical Digital Twin},
  author={Chaudhary, Manpreet and Kumar, Neetesh},
  journal={Department of Computer Science and Engineering, Indian Institute of Technology Roorkee},
  year={2026}
}
```

---
**Maintained by:** Manpreet Chaudhary ([@curlydevguy](https://github.com/curlydevguy)) — IIT Roorkee

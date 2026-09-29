#!/usr/bin/env python3
"""
Simulates 60s of IIT Roorkee campus traffic via SUMO TraCI at 10Hz.
Exports synchronized vehicle, pedestrian, and RSU telemetry to web/telemetry_data.js.
"""

import sys
import os
import json
import math
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = PROJ_ROOT / "sim" / "iitr_simulation.sumo.cfg"
OUT_JS = PROJ_ROOT / "web" / "telemetry_data.js"

SUMO_TOOLS = "/usr/share/sumo/tools"
if SUMO_TOOLS not in sys.path:
    sys.path.append(SUMO_TOOLS)

import traci

print("🚗 [Telemetry Exporter] Running SUMO TraCI Co-Simulation (60s @ 10Hz)...")

cmd = [
    "/usr/share/sumo/bin/sumo",
    "-c", str(CFG_PATH),
    "--step-length", "0.1",
    "--no-step-log", "true"
]

traci.start(cmd)

frames = []
total_steps = 600 # 60.0s
ego_id = None
last_ego_spd = 0.0

# Strategic IIT Roorkee RSU Tower Infrastructure
rsus = [
    {"id": "RSU_THOMASON", "name": "RSU-01 Thomason Memorial", "x": 1720.0, "y": 2550.0, "range": 350.0},
    {"id": "RSU_MAIN_GATE", "name": "RSU-02 Main Gate Entrance", "x": 1650.0, "y": 1300.0, "range": 320.0},
    {"id": "RSU_CENTURY_GATE", "name": "RSU-03 Century Gate Corridor", "x": 2180.0, "y": 1250.0, "range": 320.0},
    {"id": "RSU_CIVIL_DEPT", "name": "RSU-04 Civil Dept Junction", "x": 2088.0, "y": 3118.0, "range": 300.0}
]

for step in range(total_steps):
    traci.simulationStep()
    t = round(step * 0.1, 2)
    
    vehs = traci.vehicle.getIDList()
    peds = traci.person.getIDList()
    
    if vehs and ego_id is None:
        ego_id = vehs[0]
        
    ego_data = None
    if ego_id and ego_id in vehs:
        epos = traci.vehicle.getPosition(ego_id)
        espd = traci.vehicle.getSpeed(ego_id)
        eang = traci.vehicle.getAngle(ego_id)
        eacc = (espd - last_ego_spd) / 0.1
        last_ego_spd = espd
        elane = traci.vehicle.getLaneID(ego_id)
        ego_data = {
            "id": ego_id,
            "x": round(epos[0], 2),
            "y": round(epos[1], 2),
            "speed": round(espd, 2),
            "heading": round(eang, 1),
            "accel": round(eacc, 2),
            "lane": elane
        }
    elif vehs:
        # Switch to active vehicle if prior finished trip
        ego_id = vehs[0]
        epos = traci.vehicle.getPosition(ego_id)
        espd = traci.vehicle.getSpeed(ego_id)
        eang = traci.vehicle.getAngle(ego_id)
        last_ego_spd = espd
        ego_data = {
            "id": ego_id,
            "x": round(epos[0], 2),
            "y": round(epos[1], 2),
            "speed": round(espd, 2),
            "heading": round(eang, 1),
            "accel": 0.0,
            "lane": traci.vehicle.getLaneID(ego_id)
        }
        
    # NPC Vehicles
    npc_list = []
    for vid in vehs:
        if vid == ego_id:
            continue
        vpos = traci.vehicle.getPosition(vid)
        vspd = traci.vehicle.getSpeed(vid)
        vang = traci.vehicle.getAngle(vid)
        vtype = traci.vehicle.getTypeID(vid)
        npc_list.append({
            "id": vid,
            "x": round(vpos[0], 2),
            "y": round(vpos[1], 2),
            "speed": round(vspd, 2),
            "heading": round(vang, 1),
            "type": vtype
        })
        
    # Pedestrians
    ped_list = []
    for pid in peds:
        ppos = traci.person.getPosition(pid)
        pspd = traci.person.getSpeed(pid)
        pang = traci.person.getAngle(pid)
        ped_list.append({
            "id": pid,
            "x": round(ppos[0], 2),
            "y": round(ppos[1], 2),
            "speed": round(pspd, 2),
            "heading": round(pang, 1)
        })
        
    frames.append({
        "t": t,
        "ego": ego_data,
        "traffic": npc_list,
        "pedestrians": ped_list
    })

traci.close()

with open(OUT_JS, "w") as f:
    f.write("// Synchronized 10Hz SUMO TraCI Telemetry for IIT Roorkee Digital Twin\n")
    f.write("window.TELEMETRY_DATA = {\n")
    f.write(f'  rsus: {json.dumps(rsus)},\n')
    f.write(f'  frames: {json.dumps(frames)}\n')
    f.write("};\n")

print(f"✅ Generated {len(frames)} telemetry frames to {OUT_JS} ({os.path.getsize(OUT_JS)/1024:.1f} KB)")

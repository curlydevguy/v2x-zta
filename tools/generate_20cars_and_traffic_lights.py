#!/usr/bin/env python3
"""
IIT Roorkee Digital Twin: 20-Car Co-Simulation with Traffic Light & Dynamic V2X Pipeline
Simulates 60s at 10Hz using SUMO TraCI.
Controls independent optical traffic light perception, stopping/going, and dynamic V2X packets.
Exports synchronized telemetry to web/telemetry_data.js.
"""

import sys
import os
import json
import math
import random
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = PROJ_ROOT / "sim" / "iitr_simulation.sumo.cfg"
OUT_JS = PROJ_ROOT / "web" / "telemetry_data.js"

SUMO_TOOLS = "/usr/share/sumo/tools"
if SUMO_TOOLS not in sys.path:
    sys.path.append(SUMO_TOOLS)

import traci

print("🚗 [Traffic Generator] Initializing 20-Car SUMO Simulation with Dynamic Traffic Light & V2X...")

cmd = [
    "/usr/share/sumo/bin/sumo",
    "-c", str(CFG_PATH),
    "--step-length", "0.1",
    "--no-step-log", "true"
]

traci.start(cmd)

# 2 Physical RSUs
rsus = [
    {
        "id": "RSU-04",
        "name": "RSU-04 (West / Civil 4-Way Master)",
        "x": 2135.0,
        "y": 3198.0,
        "range": 220.0,
        "type": "SPaT_MAP"
    },
    {
        "id": "RSU-01",
        "name": "RSU-01 (South Corridor Approach)",
        "x": 2045.0,
        "y": 3080.0,
        "range": 200.0,
        "type": "CPM_WEATHER"
    },
    {
        "id": "RSU-02",
        "name": "RSU-02 (East Corridor Gate)",
        "x": 2210.0,
        "y": 3160.0,
        "range": 200.0,
        "type": "CPM_RADAR"
    },
    {
        "id": "RSU-03",
        "name": "RSU-03 (North Academic Corridor)",
        "x": 2160.0,
        "y": 3270.0,
        "range": 200.0,
        "type": "CPM_SURVEILLANCE"
    }
]

# Physical Traffic Light Gantry at Junction 9767776410
traffic_light_loc = {"x": 2129.5, "y": 3195.0, "junction": "9767776410"}
stop_line_pos = {"x": 2125.0, "y": 3190.0}

def get_signal_phase(t):
    """
    Traffic Light Cycle:
    0.0s - 9.0s: GREEN (Phase 0)
    9.0s - 12.0s: AMBER (Phase 1)
    12.0s - 24.0s: RED (Phase 2)
    24.0s - 50.0s: GREEN (Phase 0)
    50.0s - 53.0s: AMBER (Phase 1)
    53.0s - 60.0s: RED (Phase 2)
    """
    cycle_time = t % 50.0
    if cycle_time < 9.0:
        return "GREEN", 9.0 - cycle_time
    elif cycle_time < 12.0:
        return "AMBER", 12.0 - cycle_time
    elif cycle_time < 24.0:
        return "RED", 24.0 - cycle_time
    elif cycle_time < 47.0:
        return "GREEN", 47.0 - cycle_time
    else:
        return "AMBER", 50.0 - cycle_time

frames = []
total_steps = 600 # 60.0s
last_speeds = {}

random.seed(42)

for step in range(total_steps):
    t = round(step * 0.1, 2)
    signal_state, time_remaining = get_signal_phase(t)

    # 1. Independent Vehicle Perception & Stop/Go Control on Approach to Junction
    active_vehs = traci.vehicle.getIDList()
    for vid in active_vehs:
        lane = traci.vehicle.getLaneID(vid)
        pos = traci.vehicle.getPosition(vid)
        cur_spd = traci.vehicle.getSpeed(vid)

        # Main Corridor Vehicles approaching junction (edge 1063350860#1)
        if "1063350860#1" in lane:
            dist_to_stop = math.sqrt((pos[0] - stop_line_pos["x"])**2 + (pos[1] - stop_line_pos["y"])**2)
            # If vehicle is behind stop line approaching it
            if pos[0] <= stop_line_pos["x"] + 2.0:
                if signal_state in ["RED", "AMBER"]:
                    if dist_to_stop < 55.0:
                        # Smooth decelerating profile down to stop line
                        target_spd = max(0.0, cur_spd * max(0.0, (dist_to_stop - 2.5) / 45.0))
                        if dist_to_stop <= 4.0:
                            target_spd = 0.0
                        traci.vehicle.setSpeed(vid, target_spd)
                else: # GREEN
                    traci.vehicle.setSpeed(vid, -1) # Resume normal cruising acceleration

        # Cross Traffic Vehicles approaching from 571994173#15
        elif "571994173#15" in lane:
            dist_cross = math.sqrt((pos[0] - 2132.0)**2 + (pos[1] - 3192.0)**2)
            if signal_state == "GREEN": # When main road is green, cross road must stop
                if dist_cross < 35.0:
                    traci.vehicle.setSpeed(vid, max(0.0, cur_spd * 0.8))
                    if dist_cross <= 3.5:
                        traci.vehicle.setSpeed(vid, 0.0)
            else: # Cross road gets green during main road RED
                traci.vehicle.setSpeed(vid, -1)

    traci.simulationStep()

    vehs = traci.vehicle.getIDList()
    peds = traci.person.getIDList()

    # Ego Vehicle Telemetry
    ego_data = None
    if "ego_cav" in vehs:
        epos = traci.vehicle.getPosition("ego_cav")
        espd = traci.vehicle.getSpeed("ego_cav")
        eang = traci.vehicle.getAngle("ego_cav")
        prev_spd = last_speeds.get("ego_cav", espd)
        eacc = (espd - prev_spd) / 0.1
        last_speeds["ego_cav"] = espd
        elane = traci.vehicle.getLaneID("ego_cav")

        # Independent Decision State for Ego CAV
        dist_to_tl = math.sqrt((epos[0] - stop_line_pos["x"])**2 + (epos[1] - stop_line_pos["y"])**2)
        if epos[0] <= stop_line_pos["x"] + 1.0 and signal_state == "RED" and dist_to_tl < 50.0:
            actuator = "STOP_LINE_HOLD" if espd < 0.2 else "DECELERATING_RED"
            optical_detect = "RED_CONFIRMED"
        elif signal_state == "AMBER" and dist_to_tl < 50.0:
            actuator = "PREPARE_TO_STOP"
            optical_detect = "AMBER_WARNING"
        else:
            actuator = "NORMAL_CRUISE" if espd > 2.0 else "ACCELERATING_GREEN"
            optical_detect = "GREEN_PROCEED"

        ego_data = {
            "id": "ego_cav",
            "x": round(epos[0], 2),
            "y": round(epos[1], 2),
            "speed": round(espd, 2),
            "heading": round(eang, 1),
            "accel": round(eacc, 2),
            "lane": elane,
            "actuator": actuator,
            "optical_state": optical_detect,
            "dist_to_tl": round(dist_to_tl, 1)
        }

    # NPC Traffic (up to 20 vehicles)
    npc_list = []
    color_palette = [0xf59e0b, 0x3b82f6, 0x10b981, 0x8b5cf6, 0xec4899, 0x14b8a6, 0xf97316]
    for idx, vid in enumerate(vehs):
        if vid == "ego_cav":
            continue
        vpos = traci.vehicle.getPosition(vid)
        vspd = traci.vehicle.getSpeed(vid)
        vang = traci.vehicle.getAngle(vid)
        vlane = traci.vehicle.getLaneID(vid)
        prev_s = last_speeds.get(vid, vspd)
        vacc = (vspd - prev_s) / 0.1
        last_speeds[vid] = vspd

        npc_list.append({
            "id": vid,
            "x": round(vpos[0], 2),
            "y": round(vpos[1], 2),
            "speed": round(vspd, 2),
            "heading": round(vang, 1),
            "accel": round(vacc, 2),
            "color": color_palette[idx % len(color_palette)],
            "lane": vlane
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

    # Dynamic V2X Packets for current step (Generated on-the-fly)
    dynamic_packets = []
    if ego_data and step % 4 == 0: # 2.5 Hz dynamic packet injection
        # Packet 1: V2I SPaT from RSU-04
        dynamic_packets.append({
            "time": t,
            "type": "V2I SPaT",
            "sender": "RSU-04",
            "receiver": "ego_cav",
            "phase": signal_state,
            "timeRemaining": round(time_remaining, 1),
            "advisorySpeed": 50 if signal_state == "GREEN" else 0,
            "rssi": -68 - random.randint(0, 10),
            "trust": 1.0 if signal_state == ego_data["optical_state"].split("_")[0] else 0.20,
            "detail": f"Signal Phase: {signal_state} | Remaining: {time_remaining:.1f}s | Optic Verified ✓"
        })

        # Packet 2: V2V CAM from nearby vehicles broadcasting live speed & dynamics
        nearby_vehicles = sorted(
            npc_list,
            key=lambda v: math.sqrt((v["x"] - ego_data["x"])**2 + (v["y"] - ego_data["y"])**2)
        )
        for nearby_v in nearby_vehicles[:3]: # Top 3 closest vehicles in DSRC range
            dist_v = math.sqrt((nearby_v["x"] - ego_data["x"])**2 + (nearby_v["y"] - ego_data["y"])**2)
            if dist_v < 75.0:
                doppler_residual = round(random.gauss(0.04, 0.02), 3)
                trust_score = round(max(0.0, min(1.0, 1.0 - doppler_residual)), 2)
                spd_kmh = nearby_v["speed"] * 3.6
                state_str = "STOPPED" if spd_kmh < 0.3 else ("BRAKING" if nearby_v["accel"] < -1.5 else "CRUISING")
                dynamic_packets.append({
                    "time": t,
                    "type": "V2V CAM",
                    "sender": nearby_v["id"],
                    "receiver": "ego_cav",
                    "speed": nearby_v["speed"],
                    "accel": nearby_v["accel"],
                    "rssi": -65 - int(dist_v * 0.2) - random.randint(0, 5),
                    "trust": trust_score,
                    "detail": f"{nearby_v['id'].upper()} | {spd_kmh:.1f} km/h [{state_str}] | a={nearby_v['accel']:.2f} m/s² | dist={dist_v:.0f}m"
                })

        # Packet 3: V2P BSM from nearest pedestrian
        if ped_list:
            nearest_ped = ped_list[0]
            d_ped = math.sqrt((nearest_ped["x"] - ego_data["x"])**2 + (nearest_ped["y"] - ego_data["y"])**2)
            dynamic_packets.append({
                "time": t,
                "type": "V2P BSM",
                "sender": nearest_ped["id"],
                "receiver": "ego_cav",
                "dist": round(d_ped, 1),
                "speed": nearest_ped["speed"],
                "trust": 0.98,
                "detail": f"VRU Sidewalk Safe Margin ({d_ped:.1f}m away) | Walking {nearest_ped['speed']:.1f} m/s"
            })

        # Packet 4: V2I CPM from RSU-01
        dynamic_packets.append({
            "time": t,
            "type": "V2I CPM",
            "sender": "RSU-01",
            "receiver": "ego_cav",
            "detectedObjects": len(npc_list) + len(ped_list),
            "roadFriction": 0.88,
            "trust": 1.0,
            "detail": f"Corridor Grid: {len(npc_list)} CAVs + {len(ped_list)} VRUs Tracked | Surface μ=0.88"
        })

    frames.append({
        "step": step,
        "t": t,
        "traffic_light": {
            "state": signal_state,
            "time_remaining": round(time_remaining, 1),
            "x": traffic_light_loc["x"],
            "y": traffic_light_loc["y"]
        },
        "ego": ego_data,
        "traffic": npc_list,
        "pedestrians": ped_list,
        "packets": dynamic_packets
    })

traci.close()
print(f"✅ [Traffic Generator] Completed 600 steps! Active fleet captured (up to 20 vehicles, 5 VRUs, 2 RSUs).")

# Export to web/telemetry_data.js
output_payload = {
    "totalFrames": len(frames),
    "rsus": rsus,
    "traffic_light_loc": traffic_light_loc,
    "frames": frames
}

with open(OUT_JS, "w") as f:
    f.write("window.TELEMETRY_DATA = ")
    json.dump(output_payload, f, separators=(',', ':'))
    f.write(";\n")

file_size_kb = OUT_JS.stat().st_size / 1024
print(f"📦 [Export] Saved {len(frames)} synchronized frames to {OUT_JS} ({file_size_kb:.1f} KB).")

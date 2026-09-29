#!/usr/bin/env python3
"""
Full Pipeline Execution:
Couples SUMO TraCI traffic with Randomized V2X Generator, Multi-Tier IDS, Closed-Loop Ego Actuator,
and Slow-Path LLM Reasoning Interface. Prints real-time packet decision logs to the terminal.
"""

import os
import sys
import json
import time
import math
import argparse
import dataclasses
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
if str(PROJ_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJ_ROOT))

SUMO_TOOLS = "/usr/share/sumo/tools"
if SUMO_TOOLS not in sys.path:
    sys.path.append(SUMO_TOOLS)

import traci

from core.v2x_messages import BSM, DENM, SPaT, SignalPhase
from core.v2x_generator import V2XMessageGenerator
from core.ids_engine import MultiTierV2XIDS, Verdict, IDSDecision

# Color formatting
RST     = "\033[0m"
BOLD    = "\033[1m"
CYAN    = "\033[96m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
RED     = "\033[91;1m"
PURPLE  = "\033[95m"
WHITE   = "\033[97m"
GREY    = "\033[90m"
BG_RED  = "\033[41;97;1m"
BG_GRN  = "\033[42;97;1m"
BG_YEL  = "\033[43;30;1m"

CFG_PATH = PROJ_ROOT / "sim" / "iitr_simulation.sumo.cfg"
LOG_OUT = PROJ_ROOT / "logs" / "v2x_pipeline_decisions.jsonl"
os.makedirs(os.path.dirname(LOG_OUT), exist_ok=True)

parser = argparse.ArgumentParser(description="IIT Roorkee SUMO V2X Zero Trust Pipeline")
parser.add_argument("--steps", type=int, default=250, help="Total SUMO simulation steps (default 250)")
parser.add_argument("--attacks-only", action="store_true", help="Print only FLAGGED/REVOKED packets")
parser.add_argument("--delay", type=float, default=0.02, help="Pace delay between steps in seconds (default 0.02)")
args = parser.parse_args()

print("=" * 100)
print(f"  {BOLD}IIT ROORKEE V2X ZERO TRUST & IDS SIMULATION PIPELINE{RST}")
print(f"  Coupled SUMO Traffic • Randomized V2X • Multi-Tier IDS • Closed-Loop Actuation")
print("=" * 100)

generator = V2XMessageGenerator(seed=42)
ids = MultiTierV2XIDS()

cmd = [
    "/usr/share/sumo/bin/sumo",
    "-c", str(CFG_PATH),
    "--step-length", "0.1",
    "--no-step-log", "true"
]

traci.start(cmd)

# Fixed RSU Infrastructure
rsus = [
    {"id": "RSU_THOMASON",     "name": "RSU-01 Thomason Memorial",     "x": 1720.0, "y": 2550.0},
    {"id": "RSU_MAIN_GATE",    "name": "RSU-02 Main Gate Entrance",    "x": 1650.0, "y": 1300.0},
    {"id": "RSU_CENTURY_GATE", "name": "RSU-03 Century Gate Corridor", "x": 2180.0, "y": 1250.0},
    {"id": "RSU_CIVIL_DEPT",   "name": "RSU-04 Civil Dept Junction",   "x": 2040.0, "y": 3070.0}
]

ego_id = None
all_decisions = []
pkt_counter = 0


def render_decision_card(pkt_idx: int, sim_time: float, dec: IDSDecision, ego_speed: float):
    w = 98
    verdict = dec.verdict

    if verdict == Verdict.ALLOW:
        badge = f"{BG_GRN}  ✔ ALLOW  {RST}"
        border_col = GREEN
    elif verdict == Verdict.FLAG:
        badge = f"{BG_YEL}  ⚠ FLAG   {RST}"
        border_col = YELLOW
    else:
        badge = f"{BG_RED}  ✖ REVOKE {RST}"
        border_col = RED

    prior = round(dec.trust_score - dec.trust_delta, 3)

    print(f"{border_col}┌{'─' * w}┐{RST}")
    print(
        f"{border_col}│{RST} {BOLD}SUMO PKT #{pkt_idx:<4}{RST} "
        f"│ Sim: {CYAN}{sim_time:5.2f}s{RST} "
        f"│ Type: {PURPLE}{dec.message_type:<10}{RST} "
        f"│ Sender: {WHITE}{dec.source_id:<16}{RST} "
        f"│ Verdict: {badge} "
        f"{border_col}│{RST}"
    )
    print(f"{border_col}├{'─' * w}┤{RST}")
    print(f"{border_col}│{RST}  {BOLD}1. WIRELESS CLAIM:{RST}   {dec.claimed_payload:<75} {border_col}│{RST}")
    print(f"{border_col}│{RST}  {BOLD}2. SENSOR REALITY:{RST}   {CYAN}{dec.sensor_evidence:<75}{RST} {border_col}│{RST}")
    print(f"{border_col}├{'─' * w}┤{RST}")
    print(f"{border_col}│{RST}  {BOLD}3. CODE LOGIC EVALUATED (ids_engine.py):{RST}{' ' * 57} {border_col}│{RST}")
    for tier, status in dec.checks_detail.items():
        stat_str = f"{RED}{status}{RST}" if "FAIL" in status else f"{GREEN}{status}{RST}"
        print(f"{border_col}│{RST}     • {tier.replace('_', ' '):<22}: {stat_str:<79} {border_col}│{RST}")

    print(f"{border_col}├{'─' * w}┤{RST}")
    print(
        f"{border_col}│{RST}  {BOLD}4. TRUST SCORE:{RST} {WHITE}{prior:.3f}{RST} ➔ "
        f"{BOLD}{border_col}{dec.trust_score:.3f}{RST} ({border_col}{dec.trust_delta:+.3f}{RST})  "
        f"│ Ego Speed: {CYAN}{ego_speed*3.6:4.1f} km/h{RST}  "
        f"│ Actuator: {BOLD}{YELLOW}{dec.action_taken:<24}{RST} {border_col}│{RST}"
    )
    print(f"{border_col}│{RST}  {BOLD}5. REASONING:{RST} {dec.explanation:<82} {border_col}│{RST}")
    if dec.llm_reasoning:
        llm = dec.llm_reasoning
        print(
            f"{border_col}│{RST}  {BOLD}6. SLOW-PATH FORENSICS:{RST} {CYAN}Threat: {llm['threat_classification']} "
            f"(Confidence: {llm['confidence']*100:.0f}%) | Policy: {llm['policy_action']}{RST} {border_col}│{RST}"
        )
    print(f"{border_col}└{'─' * w}┘{RST}\n")


try:
    for step in range(args.steps):
        traci.simulationStep()
        t = traci.simulation.getTime()

        # Identify Ego CAV
        all_vehs = traci.vehicle.getIDList()
        if not ego_id:
            for v in all_vehs:
                if "ego" in v or "cav" in v:
                    ego_id = v
                    break
            if not ego_id and all_vehs:
                ego_id = all_vehs[0]

        if not ego_id or ego_id not in all_vehs:
            continue

        # Extract Ground Truth from SUMO
        ego_pos = traci.vehicle.getPosition(ego_id)
        ego_spd = traci.vehicle.getSpeed(ego_id)
        ego_head = traci.vehicle.getAngle(ego_id)
        ego_data = {"id": ego_id, "x": ego_pos[0], "y": ego_pos[1], "speed": ego_spd, "heading": ego_head}

        traffic = []
        for vid in all_vehs:
            if vid == ego_id:
                continue
            pos = traci.vehicle.getPosition(vid)
            spd = traci.vehicle.getSpeed(vid)
            hd = traci.vehicle.getAngle(vid)
            traffic.append({"id": vid, "x": pos[0], "y": pos[1], "speed": spd, "heading": hd})

        pedestrians = []
        for pid in traci.person.getIDList():
            pos = traci.person.getPosition(pid)
            spd = traci.person.getSpeed(pid)
            pedestrians.append({"id": pid, "x": pos[0], "y": pos[1], "speed": spd, "heading": 0.0})

        # Generate dynamic randomized V2X messages
        messages = generator.generate_step_messages(t, ego_data, traffic, pedestrians, rsus)

        # Process each message through Multi-Tier IDS
        for m in messages:
            m_type = m["type"]
            dec: IDSDecision = None

            if m_type == "DENM":
                denm: DENM = m["payload"]
                radar_radial = m["corroboration"]["radar_closing_speed"]
                dec = ids.verify_v2v_brake_alert(denm, t, radar_radial)
                
                # Closed-Loop Actuator Reaction in SUMO:
                if dec.verdict == Verdict.ALLOW:
                    traci.vehicle.slowDown(ego_id, 3.0, 2.0)
                elif dec.verdict == Verdict.REVOKE:
                    traci.vehicle.setSpeed(ego_id, 13.89)

            elif m_type == "SPaT":
                spat: SPaT = m["payload"]
                cam_lamp = m["corroboration"]["camera_detected_lamp"]
                dec = ids.verify_v2i_spat(spat, t, cam_lamp)
                
                if dec.verdict == Verdict.REVOKE:
                    traci.vehicle.slowDown(ego_id, 0.0, 1.5)

            elif m_type == "V2P":
                bsm: BSM = m["payload"]
                rsu_conf = m["corroboration"]["rsu_cpm_confirmed"]
                cam_conf = m["corroboration"]["camera_confirmed"]
                dec = ids.verify_v2p_beacon(bsm, t, rsu_conf, cam_conf)
                
                if dec.verdict == Verdict.ALLOW:
                    traci.vehicle.slowDown(ego_id, 1.5, 2.0)

            elif m_type == "BSM":
                bsm_veh: BSM = m["payload"]
                dec = ids.verify_v2v_bsm(bsm_veh, t, (ego_pos[0], ego_pos[1]))

            if dec:
                pkt_counter += 1
                all_decisions.append(dec)

                if not (args.attacks_only and dec.verdict == Verdict.ALLOW):
                    render_decision_card(pkt_counter, t, dec, ego_spd)

        if args.delay > 0:
            time.sleep(args.delay)

finally:
    traci.close()

# Save decisions to log file
with open(LOG_OUT, "w") as f:
    for d in all_decisions:
        f.write(json.dumps(dataclasses.asdict(d)) + "\n")

print(f"\n{BOLD}{GREEN}✅ SUMO Traffic Simulation & Multi-Tier IDS Complete.{RST}")
print(f"Total Decisions Evaluated: {len(all_decisions)}")
print(f"Log written to: {LOG_OUT}\n")

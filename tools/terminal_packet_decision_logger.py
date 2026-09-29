#!/usr/bin/env python3
"""
IIT Roorkee V2X Zero Trust — Real-Time Terminal Packet Decision Inspector
=========================================================================
Processes every incoming packet to our Ego CAV through the Multi-Tier Zero Trust
IDS Engine and prints an in-depth, code-level forensic breakdown to the terminal:
  - Exact packet payload received
  - Onboard physical sensor ground truth (Radar Doppler, Optical Camera, CPM)
  - Code checks evaluated (Tier 1 Protocol, Tier 2 Kinematics, Tier 3 Sensors)
  - Zero Trust Verdict (ALLOW / FLAG / REVOKE)
  - Dynamic Trust Score Update (Prior -> Delta -> Posterior)
  - Actuator Closed-Loop Reaction (slowDown vs maintain cruise)

Usage:
  python3 tools/terminal_packet_decision_logger.py               # Stream live packets
  python3 tools/terminal_packet_decision_logger.py --attacks-only# Show only flagged/revoked packets
  python3 tools/terminal_packet_decision_logger.py --speed 0.5   # 0.5s pace per batch
  python3 tools/terminal_packet_decision_logger.py --steps 30    # Run 30 steps then stop
"""

from __future__ import annotations
import sys
import os
import time
import math
import random
import argparse
from pathlib import Path

# Add project root to sys.path
PROJ_ROOT = Path(__file__).resolve().parent.parent
if str(PROJ_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJ_ROOT))

from core.ids_engine import MultiTierV2XIDS, Verdict, IDSDecision
from core.v2x_generator import V2XMessageGenerator
from core.v2x_messages import BSM, DENM, SPaT, SignalPhase, StationType, EventCause

# ANSI Color Codes
RST     = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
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

RSUS = [
    {"id": "RSU_THOMASON",     "name": "RSU-01 Thomason Memorial",     "x": 1720.0, "y": 2550.0},
    {"id": "RSU_MAIN_GATE",    "name": "RSU-02 Main Gate Entrance",    "x": 1650.0, "y": 1300.0},
    {"id": "RSU_CENTURY_GATE", "name": "RSU-03 Century Gate Corridor", "x": 2180.0, "y": 1250.0},
    {"id": "RSU_CIVIL_DEPT",   "name": "RSU-04 Civil Dept Junction",   "x": 2040.0, "y": 3070.0}
]


def print_banner():
    w = 100
    print(f"\n{BOLD}{WHITE}{'═' * w}{RST}")
    print(f"{BOLD}{WHITE}  IIT ROORKEE V2X ZERO TRUST IDS — IN-DEPTH TERMINAL PACKET DECISION LOG{RST}")
    print(f"{GREY}  Multi-Tier Defense: Tier 1 (Protocol/ECDSA) • Tier 2 (Kinematics) • Tier 3 (Physical Sensor Agreement){RST}")
    print(f"{BOLD}{WHITE}{'═' * w}{RST}\n")


def print_decision_card(pkt_idx: int, sim_time: float, dec: IDSDecision, ego_state: dict):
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

    delta_sign = f"{dec.trust_delta:+.3f}"
    prior = round(dec.trust_score - dec.trust_delta, 3)

    print(f"{border_col}┌{'─' * w}┐{RST}")
    # Header Line
    print(
        f"{border_col}│{RST} {BOLD}PACKET #{pkt_idx:<4}{RST} "
        f"│ Sim Time: {CYAN}{sim_time:5.2f}s{RST} "
        f"│ Protocol: {PURPLE}{dec.message_type:<10}{RST} "
        f"│ Source: {WHITE}{dec.source_id:<16}{RST} "
        f"│ Decision: {badge} "
        f"{border_col}│{RST}"
    )
    print(f"{border_col}├{'─' * w}┤{RST}")

    # 1. Payload & Physical Sensor Corroboration
    print(f"{border_col}│{RST}  {BOLD}1. WIRELESS CLAIM:{RST}   {dec.claimed_payload:<75} {border_col}│{RST}")
    print(f"{border_col}│{RST}  {BOLD}2. SENSOR REALITY:{RST}   {CYAN}{dec.sensor_evidence:<75}{RST} {border_col}│{RST}")
    print(f"{border_col}├{'─' * w}┤{RST}")

    # 2. Multi-Tier Code Logic Checks
    print(f"{border_col}│{RST}  {BOLD}3. CODE LOGIC EVALUATED (ids_engine.py):{RST}{' ' * 57} {border_col}│{RST}")
    for tier, status in dec.checks_detail.items():
        if "FAIL" in status:
            stat_str = f"{RED}{status}{RST}"
        else:
            stat_str = f"{GREEN}{status}{RST}"
        clean_tier = tier.replace('_', ' ')
        print(f"{border_col}│{RST}     • {clean_tier:<22}: {stat_str:<79} {border_col}│{RST}")

    print(f"{border_col}├{'─' * w}┤{RST}")

    # 3. Dynamic Trust Score & Closed-Loop Actuation
    print(
        f"{border_col}│{RST}  {BOLD}4. TRUST SCORE:{RST} {WHITE}{prior:.3f}{RST} ➔ "
        f"{BOLD}{border_col}{dec.trust_score:.3f}{RST} ({border_col}{delta_sign}{RST})  "
        f"│ Latency: {GREY}{dec.latency_us:5.1f} μs{RST}  "
        f"│ Actuator: {BOLD}{YELLOW}{dec.action_taken:<28}{RST} {border_col}│{RST}"
    )

    # 4. Plain-English Rationale / Attribution
    print(f"{border_col}│{RST}  {BOLD}5. DECISION REASON:{RST} {dec.explanation:<76} {border_col}│{RST}")

    if dec.llm_reasoning:
        llm = dec.llm_reasoning
        print(
            f"{border_col}│{RST}  {BOLD}6. SLOW-PATH FORENSICS:{RST} {CYAN}Threat: {llm['threat_classification']} "
            f"(Confidence: {llm['confidence']*100:.0f}%) | Policy: {llm['policy_action']}{RST} {border_col}│{RST}"
        )

    print(f"{border_col}└{'─' * w}┘{RST}\n")


def generate_synthetic_vehicles(step: int, rng: random.Random) -> list:
    vehicles = []
    for i in range(5):
        angle = (i / 5) * 2 * math.pi + step * 0.03
        vehicles.append({
            "id": f"npc_car_{i:02d}",
            "x": 2000.0 + 130.0 * math.cos(angle),
            "y": 2000.0 + 130.0 * math.sin(angle),
            "speed": rng.uniform(8.0, 15.0),
            "heading": math.degrees(angle) % 360.0
        })
    return vehicles


def generate_synthetic_pedestrians(step: int, rng: random.Random) -> list:
    peds = []
    for i in range(3):
        peds.append({
            "id": f"ped_vru_{i:02d}",
            "x": 1990.0 + rng.uniform(-25, 25),
            "y": 2010.0 + rng.uniform(-25, 25),
            "speed": rng.uniform(1.0, 1.5),
            "heading": rng.uniform(0, 360)
        })
    return peds


def main():
    parser = argparse.ArgumentParser(description="IIT Roorkee V2X Terminal Packet Decision Inspector")
    parser.add_argument("--speed", type=float, default=0.6,
                        help="Seconds delay between simulation steps (default 0.6s)")
    parser.add_argument("--steps", type=int, default=0,
                        help="Number of steps to run (0 = infinite loop, Ctrl+C to stop)")
    parser.add_argument("--attacks-only", action="store_true",
                        help="Display only FLAGGED or REVOKED packets (filter out routine BSM heartbeats)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print_banner()

    rng = random.Random(args.seed)
    generator = V2XMessageGenerator(seed=args.seed)
    ids = MultiTierV2XIDS()

    pkt_count = 0
    step = 0
    stats = {"allow": 0, "flag": 0, "revoke": 0, "total": 0}

    print(f"  {GREEN}● LIVE INSPECTION ACTIVE{RST}")
    print(f"  Pace: {args.speed}s/step  |  Filter: {'ATTACKS & ANOMALIES ONLY' if args.attacks_only else 'ALL PACKETS'}")
    print(f"  Press {BOLD}Ctrl+C{RST} at any time to exit and view final audit summary.\n")

    ego_data = {"id": "ego_cav", "x": 2000.0, "y": 2000.0, "speed": 13.89, "heading": 36.4}

    try:
        while True:
            if args.steps > 0 and step >= args.steps:
                break

            sim_time = round(step * 0.1, 2)
            traffic = generate_synthetic_vehicles(step, rng)
            pedestrians = generate_synthetic_pedestrians(step, rng)

            # Generate stochastic dynamic messages arriving at our vehicle
            messages = generator.generate_step_messages(sim_time, ego_data, traffic, pedestrians, RSUS)

            for m in messages:
                m_type = m["type"]
                dec: IDSDecision = None

                if m_type == "DENM":
                    denm: DENM = m["payload"]
                    radar_radial = m["corroboration"]["radar_closing_speed"]
                    dec = ids.verify_v2v_brake_alert(denm, sim_time, radar_radial)

                elif m_type == "SPaT":
                    spat: SPaT = m["payload"]
                    cam_lamp = m["corroboration"]["camera_detected_lamp"]
                    dec = ids.verify_v2i_spat(spat, sim_time, cam_lamp)

                elif m_type == "V2P":
                    bsm_vru: BSM = m["payload"]
                    rsu_conf = m["corroboration"]["rsu_cpm_confirmed"]
                    cam_conf = m["corroboration"]["camera_confirmed"]
                    dec = ids.verify_v2p_beacon(bsm_vru, sim_time, rsu_conf, cam_conf)

                elif m_type == "BSM":
                    bsm_veh: BSM = m["payload"]
                    dec = ids.verify_v2v_bsm(bsm_veh, sim_time, (ego_data["x"], ego_data["y"]))

                if dec:
                    pkt_count += 1
                    stats["total"] += 1
                    if dec.verdict == Verdict.ALLOW:
                        stats["allow"] += 1
                    elif dec.verdict == Verdict.FLAG:
                        stats["flag"] += 1
                    else:
                        stats["revoke"] += 1

                    # Apply filter
                    if args.attacks_only and dec.verdict == Verdict.ALLOW:
                        continue

                    print_decision_card(pkt_count, sim_time, dec, ego_data)

            step += 1
            time.sleep(args.speed)

    except KeyboardInterrupt:
        print(f"\n{YELLOW}● Inspection paused by user (Ctrl+C).{RST}")

    # Summary
    print(f"\n{BOLD}{WHITE}{'═' * 100}{RST}")
    print(f"{BOLD}{WHITE}  AUDIT SUMMARY{RST}")
    print(f"  Total Packets Evaluated: {WHITE}{stats['total']}{RST}")
    print(f"  Allowed: {GREEN}{stats['allow']}{RST}  |  Flagged: {YELLOW}{stats['flag']}{RST}  |  Revoked (Attacks Quarantined): {RED}{stats['revoke']}{RST}")
    trust_summary = {k: round(v, 2) for k, v in ids.trust_scores.items()}
    print(f"  Final Node Trust Scores: {CYAN}{trust_summary}{RST}")
    print(f"{BOLD}{WHITE}{'═' * 100}{RST}\n")


if __name__ == "__main__":
    main()

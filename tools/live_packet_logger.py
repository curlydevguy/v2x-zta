#!/usr/bin/env python3
"""
IIT Roorkee V2X ZTA — Live Packet Processing Logger
====================================================
Runs alongside the browser simulation and prints real-time colour-coded logs
of every packet the IDS engine receives and processes.

No SUMO required — uses the same V2XMessageGenerator and MultiTierV2XIDS engine
that backs the full pipeline, driven by synthetic traffic so it always works.

Usage:
    python3 tools/live_packet_logger.py
    python3 tools/live_packet_logger.py --speed 0.5   # faster (0.5s per step)
    python3 tools/live_packet_logger.py --steps 500   # run for N steps then stop
"""

from __future__ import annotations
import sys
import os
import time
import math
import random
import argparse
import dataclasses
from pathlib import Path

# ── project root on sys.path ─────────────────────────────────────────────────
PROJ = Path(__file__).resolve().parent.parent
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from core.v2x_generator import V2XMessageGenerator
from core.v2x_messages  import BSM, DENM, SPaT, SignalPhase
from core.ids_engine     import MultiTierV2XIDS, Verdict

# ── ANSI colours ──────────────────────────────────────────────────────────────
RST    = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91;1m"
PURPLE = "\033[95m"
WHITE  = "\033[97m"
GREY   = "\033[90m"

# ── Fixed RSU / campus layout (mirrors run_v2x_zta_pipeline.py) ───────────────
RSUS = [
    {"id": "RSU_THOMASON",    "name": "RSU-01 Thomason Memorial",    "x": 1720.0, "y": 2550.0},
    {"id": "RSU_MAIN_GATE",   "name": "RSU-02 Main Gate Entrance",   "x": 1650.0, "y": 1300.0},
    {"id": "RSU_CENTURY_GATE","name": "RSU-03 Century Gate Corridor","x": 2180.0, "y": 1250.0},
    {"id": "RSU_CIVIL_DEPT",  "name": "RSU-04 Civil Dept Junction",  "x": 2040.0, "y": 3070.0},
]

VERDICT_COLOUR = {
    Verdict.ALLOW:  GREEN,
    Verdict.FLAG:   YELLOW,
    Verdict.REVOKE: RED,
}

VERDICT_ICON = {
    Verdict.ALLOW:  "✔ ALLOW ",
    Verdict.FLAG:   "⚠ FLAG  ",
    Verdict.REVOKE: "✖ REVOKE",
}

MSG_COLOUR = {
    "V2V_DENM": YELLOW,
    "V2I_SPAT": CYAN,
    "V2P_BSM":  PURPLE,
}


def header():
    w = 110
    print(f"\n{BOLD}{WHITE}{'═' * w}{RST}")
    print(f"{BOLD}{WHITE}  IIT ROORKEE V2X ZERO TRUST — LIVE PACKET PROCESSING LOG{RST}")
    print(f"{GREY}  Multi-Tier IDS Engine  •  Tier 1: Protocol  •  Tier 2: Kinematics  •  Tier 3: Sensor Cross-Validation{RST}")
    print(f"{BOLD}{WHITE}{'═' * w}{RST}")
    print(
        f"{BOLD}"
        f"{'TIME':>6}  "
        f"{'PKT#':>5}  "
        f"{'MSG TYPE':<10}  "
        f"{'SOURCE':<18}  "
        f"{'VERDICT':<10}  "
        f"{'TRUST':>7}  "
        f"{'Δ':>6}  "
        f"{'LAT(μs)':>8}  "
        f"ACTION / DETAILS"
        f"{RST}"
    )
    print(f"{'─' * w}")


def verdict_line(t: float, pkt_num: int, dec, msg_type_display: str):
    vc  = VERDICT_COLOUR.get(dec.verdict, WHITE)
    mc  = MSG_COLOUR.get(dec.message_type, WHITE)
    icon = VERDICT_ICON.get(dec.verdict, dec.verdict)
    delta_str = f"{dec.trust_delta:+.3f}"

    print(
        f"{GREY}{t:>6.2f}s{RST}  "
        f"{GREY}{pkt_num:>5}{RST}  "
        f"{mc}{msg_type_display:<10}{RST}  "
        f"{WHITE}{dec.source_id:<18}{RST}  "
        f"{vc}{BOLD}{icon}{RST}  "
        f"{vc}{dec.trust_score:>7.3f}{RST}  "
        f"{vc}{delta_str:>6}{RST}  "
        f"{GREY}{dec.latency_us:>7.1f}μs{RST}  "
        f"{dec.action_taken}"
    )

    # failed checks inline
    if dec.failed_checks:
        checks = "  ".join(dec.failed_checks)
        print(f"         {GREY}└─ Failed: {RED}{checks}{RST}")

    # LLM slow-path reasoning
    if dec.llm_reasoning:
        llm = dec.llm_reasoning
        print(
            f"         {CYAN}└─ [SLOW-PATH LLM]  "
            f"Class: {llm['threat_classification']}  "
            f"Conf: {llm['confidence']*100:.0f}%  "
            f"Policy: {llm['policy_action']}{RST}"
        )
        reason = llm['reasoning'][:90]
        print(f"         {GREY}   Reason: {reason}...{RST}")

    # explanation on REVOKE
    if dec.verdict == Verdict.REVOKE:
        expl = dec.explanation[:95]
        print(f"         {RED}└─ ⚡ {expl}{RST}")


def stats_bar(ids_engine: MultiTierV2XIDS, total: int, step: int, sim_t: float):
    trust_vals = list(ids_engine.trust_scores.values())
    avg_trust  = sum(trust_vals) / len(trust_vals) if trust_vals else 1.0
    revokes    = sum(1 for d in ids_engine.decisions_log if d.verdict == Verdict.REVOKE)
    flags      = sum(1 for d in ids_engine.decisions_log if d.verdict == Verdict.FLAG)
    allows     = sum(1 for d in ids_engine.decisions_log if d.verdict == Verdict.ALLOW)

    bar = (
        f"{BOLD}{GREY}  ── STATS ──  {RST}"
        f"Pkts: {WHITE}{total}{RST}  "
        f"Allows: {GREEN}{allows}{RST}  "
        f"Flags: {YELLOW}{flags}{RST}  "
        f"Revokes: {RED}{revokes}{RST}  "
        f"AvgTrust: {CYAN}{avg_trust:.3f}{RST}  "
        f"SimT: {GREY}{sim_t:.1f}s  Step: {step}{RST}"
    )
    print(f"\n{bar}\n{'─' * 110}")


def synthetic_traffic(step: int, rng: random.Random):
    """Generate a synthetic traffic list without SUMO."""
    vehicles = []
    for i in range(6):
        angle = (i / 6) * 2 * math.pi + step * 0.02
        vehicles.append({
            "id":      f"car_{i:02d}",
            "x":       2000 + 120 * math.cos(angle),
            "y":       2000 + 120 * math.sin(angle),
            "speed":   rng.uniform(8.0, 16.0),
            "heading": math.degrees(angle) % 360,
        })
    return vehicles


def synthetic_pedestrians(step: int, rng: random.Random):
    peds = []
    for i in range(3):
        peds.append({
            "id":      f"ped_{i:02d}",
            "x":       1980 + rng.uniform(-30, 30),
            "y":       2010 + rng.uniform(-30, 30),
            "speed":   rng.uniform(0.8, 1.6),
            "heading": rng.uniform(0, 360),
        })
    return peds


# ── main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="IIT Roorkee V2X Live Packet Logger")
    parser.add_argument("--speed",      type=float, default=1.0,
                        help="Seconds to wait between simulation steps (default 1.0)")
    parser.add_argument("--steps",      type=int,   default=0,
                        help="Total steps to run (0 = infinite, Ctrl+C to stop)")
    parser.add_argument("--seed",       type=int,   default=42)
    parser.add_argument("--no-attacks", dest="no_attacks", action="store_true",
                        help="Clean baseline — zero attack injections (mirrors Normal Mesh Baseline in browser)")
    parser.add_argument("--fast",       action="store_true", help="Shortcut for --speed=0.3")
    args = parser.parse_args()

    if args.fast:
        args.speed = 0.3

    rng       = random.Random(args.seed)
    generator = V2XMessageGenerator(seed=args.seed)
    ids       = MultiTierV2XIDS()
    pkt_num   = 0
    step      = 0
    stats_every = 10   # print stats bar every N steps

    mode_label = (f"{GREEN}● NORMAL MESH BASELINE  (no attacks){RST}"
                  if args.no_attacks else
                  f"{YELLOW}● MIXED MODE  (stochastic attack injection active){RST}")

    header()
    print(f"  {mode_label}")
    print(f"  Speed: {args.speed}s/step  "
          f"{'Running until Ctrl+C' if args.steps == 0 else f'Steps: {args.steps}'}\n")

    try:
        while True:
            if args.steps > 0 and step >= args.steps:
                break

            sim_t    = round(step * 0.1, 2)
            traffic  = synthetic_traffic(step, rng)
            peds     = synthetic_pedestrians(step, rng)
            ego_data = traffic[0] if traffic else {"id": "car_00", "x": 2000, "y": 2000,
                                                    "speed": 13.89, "heading": 0.0}

            # Generate V2X messages for this step
            messages = generator.generate_step_messages(sim_t, ego_data, traffic, peds, RSUS)

            for m in messages:
                m_type = m["type"]
                dec    = None

                # In --no-attacks mode: skip any packet the generator marked as a spoof/ghost
                if args.no_attacks and m.get("is_spoof", False):
                    continue

                if m_type == "DENM":
                    dec = ids.verify_v2v_brake_alert(
                        m["payload"], sim_t,
                        m["corroboration"]["radar_closing_speed"]
                    )
                    is_spoof = m.get("is_spoof", False)
                    ctx = f"{'[SPOOF] ' if is_spoof else ''}" \
                          f"decel={m['payload'].decel_rate} m/s²  " \
                          f"radar_Δv={m['corroboration']['radar_closing_speed']:+.2f} m/s"
                    verdict_line(sim_t, pkt_num := pkt_num + 1, dec, "V2V_DENM")
                    print(f"         {GREY}   ctx: {ctx}{RST}")

                elif m_type == "SPaT":
                    dec = ids.verify_v2i_spat(
                        m["payload"], sim_t,
                        m["corroboration"]["camera_detected_lamp"]
                    )
                    is_spoof = m.get("is_spoof", False)
                    claimed  = str(m["payload"].phase).split(".")[-1]
                    camera   = str(m["corroboration"]["camera_detected_lamp"]).split(".")[-1]
                    ctx = f"{'[SPOOF] ' if is_spoof else ''}" \
                          f"RSU_claimed={claimed}  camera_sees={camera}"
                    verdict_line(sim_t, pkt_num := pkt_num + 1, dec, "V2I_SPAT")
                    print(f"         {GREY}   ctx: {ctx}{RST}")

                elif m_type == "V2P":
                    dec = ids.verify_v2p_beacon(
                        m["payload"], sim_t,
                        m["corroboration"]["rsu_cpm_confirmed"],
                        m["corroboration"]["camera_confirmed"]
                    )
                    is_ghost  = m.get("is_spoof", False)
                    rsu_ok    = m["corroboration"]["rsu_cpm_confirmed"]
                    cam_ok    = m["corroboration"]["camera_confirmed"]
                    ctx = f"{'[GHOST] ' if is_ghost else ''}" \
                          f"RSU_CPM={'✔' if rsu_ok else '✖'}  camera={'✔' if cam_ok else '✖'}"
                    verdict_line(sim_t, pkt_num := pkt_num + 1, dec, "V2P_BSM")
                    print(f"         {GREY}   ctx: {ctx}{RST}")

                elif m_type == "BSM":
                    # Regular vehicle heartbeat — show lightweight tick
                    bsm: BSM = m["payload"]
                    pkt_num += 1
                    print(
                        f"{GREY}{sim_t:>6.2f}s  "
                        f"{pkt_num:>5}  "
                        f"{'BSM':<10}  "
                        f"{bsm.station_id:<18}  "
                        f"{'─ heartbeat ─':<20}  "
                        f"spd={bsm.speed:5.1f}m/s  "
                        f"pos=({bsm.pos_x:.1f},{bsm.pos_y:.1f}){RST}"
                    )

            # Stats bar every N steps
            if (step + 1) % stats_every == 0:
                stats_bar(ids, pkt_num, step + 1, sim_t)

            step += 1
            time.sleep(args.speed)

    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}● Stopped by user (Ctrl+C){RST}")

    # Final summary
    print(f"\n{BOLD}{WHITE}{'═' * 110}{RST}")
    print(f"  {BOLD}FINAL SUMMARY{RST}")
    print(f"  Steps: {step}   Total packets: {pkt_num}   IDS decisions: {len(ids.decisions_log)}")
    print(f"  Trust scores: { {k: round(v,3) for k, v in ids.trust_scores.items()} }")
    print(f"{BOLD}{WHITE}{'═' * 110}{RST}\n")


if __name__ == "__main__":
    main()

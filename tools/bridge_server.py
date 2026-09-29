#!/usr/bin/env python3
"""
IIT Roorkee V2X — Browser↔Terminal Live Bridge Server
======================================================
Runs a lightweight HTTP server on localhost:8765.
The browser simulator POSTs every V2X event here.
This server processes it through the real Python IDS engine
and prints colour-coded logs to the VS Code terminal — live,
in sync with exactly what the browser is doing.

Usage:
    python3 tools/bridge_server.py
    (then open the browser simulator — logs appear automatically)
"""

from __future__ import annotations
import sys, os, json, time, threading
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

PROJ = Path(__file__).resolve().parent.parent
if str(PROJ) not in sys.path:
    sys.path.insert(0, str(PROJ))

from core.ids_engine     import MultiTierV2XIDS, Verdict, IDSDecision
from core.v2x_messages   import BSM, DENM, SPaT, SignalPhase, StationType, EventCause

# ── ANSI colours ──────────────────────────────────────────────────────────────
RST    = "\033[0m";  BOLD  = "\033[1m";  DIM   = "\033[2m"
CYAN   = "\033[96m"; GREEN = "\033[92m"; YELLOW= "\033[93m"
RED    = "\033[91;1m"; PURPLE="\033[95m"; WHITE = "\033[97m"; GREY = "\033[90m"

VERDICT_COLOUR = {Verdict.ALLOW: GREEN, Verdict.FLAG: YELLOW, Verdict.REVOKE: RED}
VERDICT_ICON   = {Verdict.ALLOW: "✔ ALLOW ", Verdict.FLAG: "⚠ FLAG  ", Verdict.REVOKE: "✖ REVOKE"}

# Shared IDS engine & state
ids     = MultiTierV2XIDS()
pkt_num = 0
lock    = threading.Lock()
current_scenario = "normal"

# ── Scenario → IDS call mapping ───────────────────────────────────────────────
SCENARIO_LABEL = {
    "normal":       "Normal Mesh Baseline",
    "v2i_spoof":    "Attack 1: RSU Green Wave Spoof (V2I)",
    "v2v_brake":    "Attack 2: Sybil Ghost Car Braking (V2V)",
    "v2p_cross":    "Attack 3: False VRU Crosswalk (V2P)",
    "mesh_poison":  "Attack 4: 4-RSU Mesh Poisoning (BFT)",
}

def print_header():
    w = 110
    print(f"\n{BOLD}{WHITE}{'═'*w}{RST}")
    print(f"{BOLD}{WHITE}  IIT ROORKEE V2X ZERO TRUST — BROWSER-LINKED TERMINAL LOG{RST}")
    print(f"{GREY}  All events mirror the browser simulator in real time via localhost:8765{RST}")
    print(f"{BOLD}{WHITE}{'═'*w}{RST}")
    print(f"{BOLD}{'TIME':>7}  {'PKT#':>5}  {'MSG TYPE':<12}  {'SOURCE':<18}  "
          f"{'VERDICT':<10}  {'TRUST':>7}  {'Δ':>6}  {'LAT':>8}  ACTION{RST}")
    print(f"{'─'*w}")

def print_verdict(t: float, pnum: int, dec: IDSDecision, msg_display: str, ctx: str = ""):
    vc   = VERDICT_COLOUR.get(dec.verdict, WHITE)
    icon = VERDICT_ICON.get(dec.verdict, dec.verdict)
    ds   = f"{dec.trust_delta:+.3f}"
    print(f"{GREY}{t:>7.2f}s{RST}  {GREY}{pnum:>5}{RST}  "
          f"{CYAN}{msg_display:<12}{RST}  {WHITE}{dec.source_id:<18}{RST}  "
          f"{vc}{BOLD}{icon}{RST}  {vc}{dec.trust_score:>7.3f}{RST}  "
          f"{vc}{ds:>6}{RST}  {GREY}{dec.latency_us:>6.1f}μs{RST}  "
          f"{dec.action_taken}")
    if dec.failed_checks:
        print(f"         {GREY}└─ Failed: {RED}{'  '.join(dec.failed_checks)}{RST}")
    if ctx:
        print(f"         {GREY}   context: {ctx}{RST}")
    if dec.llm_reasoning:
        llm = dec.llm_reasoning
        print(f"         {CYAN}└─ [SLOW-PATH LLM]  "
              f"Class: {llm['threat_classification']}  "
              f"Conf: {llm['confidence']*100:.0f}%  "
              f"Policy: {llm['policy_action']}{RST}")
    if dec.verdict == Verdict.REVOKE:
        print(f"         {RED}└─ ⚡ {dec.explanation[:95]}{RST}")

def process_event(event: dict) -> None:
    """Map a browser event to an IDS engine call and print the result."""
    global pkt_num, current_scenario
    t = round(time.time() % 10000, 2)
    ev_type = event.get("type", "")

    with lock:
        # ── Scenario change notification ───────────────────────────────────
        if ev_type == "scenario_change":
            scen = event.get("scenario", "normal")
            current_scenario = scen
            label = SCENARIO_LABEL.get(scen, scen)
            col = GREEN if scen == "normal" else RED
            w = 110
            print(f"\n{col}{'─'*w}")
            print(f"  ▶  SCENARIO CHANGED → {BOLD}{label}{RST}{col}")
            print(f"{'─'*w}{RST}\n")
            return

        # ── V2I SPaT event (RSU Green Wave Spoof) ────────────────────────
        if ev_type in ("v2i_spoof", "v2i_spat"):
            is_spoof      = event.get("is_spoof", False)
            rsu_id        = event.get("source", "RSU_04")
            claimed_phase = SignalPhase.GREEN if event.get("claimed", "GREEN") == "GREEN" else SignalPhase.RED
            camera_lamp   = SignalPhase.RED  if event.get("camera",  "RED")   == "RED"   else SignalPhase.GREEN

            spat = SPaT(
                msg_id=f"SPAT-{pkt_num:04d}",
                rsu_id=rsu_id,
                intersection_id=f"JUNC-{rsu_id}",
                timestamp=t,
                phase=claimed_phase,
                time_to_change_s=8.5,
                glosa_advisory_speed=0.0 if claimed_phase == SignalPhase.RED else 13.5,
                signature_valid=True,
            )
            dec = ids.verify_v2i_spat(spat, t, camera_lamp)
            pkt_num += 1
            claimed_str = str(claimed_phase).split(".")[-1]
            camera_str  = str(camera_lamp).split(".")[-1]
            ctx = f"{'[SPOOF] ' if is_spoof else ''}RSU_claimed={claimed_str}  camera_sees={camera_str}"
            print_verdict(t, pkt_num, dec, "V2I_SPAT", ctx)

        # ── V2V DENM event (Sybil Ghost Brake) ───────────────────────────
        elif ev_type in ("v2v_brake", "v2v_denm"):
            is_spoof     = event.get("is_spoof", False)
            sender       = event.get("source", "npc_01")
            decel        = float(event.get("decel", 6.5))
            radar_radial = float(event.get("radar_radial", 0.2 if is_spoof else -6.0))

            denm = DENM(
                msg_id=f"DENM-{pkt_num:04d}",
                sender_id=sender,
                timestamp=t,
                event_cause=EventCause.EMERGENCY_BRAKE,
                event_pos_x=2100.0, event_pos_y=3170.0,
                decel_rate=decel,
                signature_valid=True,
            )
            dec = ids.verify_v2v_brake_alert(denm, t, radar_radial)
            pkt_num += 1
            ctx = f"{'[SPOOF] ' if is_spoof else ''}decel={decel} m/s²  radar_Δv={radar_radial:+.2f} m/s"
            print_verdict(t, pkt_num, dec, "V2V_DENM", ctx)

        # ── V2P BSM event (Ghost VRU / Crosswalk) ────────────────────────
        elif ev_type in ("v2p_cross", "v2p_bsm"):
            is_ghost      = event.get("is_spoof", False)
            station_id    = event.get("source", "GHOST_VRU_01" if is_ghost else "ped_01")
            rsu_confirmed = not is_ghost
            cam_confirmed = not is_ghost

            bsm = BSM(
                msg_id=f"BSM-{pkt_num:04d}",
                station_id=station_id,
                station_type=StationType.PEDESTRIAN_VRU,
                timestamp=t,
                pos_x=2112.0, pos_y=3171.0,
                speed=1.2, heading=0.0, accel=0.0,
                signature_valid=True,
            )
            dec = ids.verify_v2p_beacon(bsm, t, rsu_confirmed, cam_confirmed)
            pkt_num += 1
            ctx = (f"{'[GHOST] ' if is_ghost else ''}"
                   f"RSU_CPM={'✔' if rsu_confirmed else '✖'}  "
                   f"camera={'✔' if cam_confirmed else '✖'}")
            print_verdict(t, pkt_num, dec, "V2P_BSM", ctx)

        # ── Mesh Poisoning event (BFT consensus) ─────────────────────────
        elif ev_type == "mesh_poison":
            # Treat as a V2I SPaT from all 4 RSUs simultaneously (adversarial unanimous)
            for rsu_id in ["RSU_THOMASON", "RSU_MAIN_GATE", "RSU_CENTURY_GATE", "RSU_CIVIL_DEPT"]:
                spat = SPaT(
                    msg_id=f"MESH-{pkt_num:04d}",
                    rsu_id=rsu_id,
                    intersection_id=f"JUNC-{rsu_id}",
                    timestamp=t,
                    phase=SignalPhase.GREEN,   # All 4 RSUs falsely claim GREEN
                    time_to_change_s=30.0,
                    glosa_advisory_speed=18.0,
                    signature_valid=False,    # BFT: signature is invalid
                )
                dec = ids.verify_v2i_spat(spat, t, SignalPhase.RED)
                pkt_num += 1
                ctx = f"[MESH-POISON]  RSU={rsu_id}  sig_valid=False  BFT=consensus_invalid"
                print_verdict(t, pkt_num, dec, "V2I_SPAT", ctx)

        # ── Regular heartbeat BSM (normal baseline comm log entries) ───────
        elif ev_type == "bsm_heartbeat":
            sender = event.get("source", "npc_01")
            spd    = event.get("speed", 12.0)
            pkt_num += 1
            print(f"{GREY}{t:>7.2f}s  {pkt_num:>5}  "
                  f"{'BSM':<12}  {sender:<18}  "
                  f"{'─ heartbeat ─':<20}  spd={spd:.1f}m/s{RST}")

        # ── Unknown event type — just echo it ─────────────────────────────
        else:
            pkt_num += 1
            print(f"{GREY}{t:>7.2f}s  {pkt_num:>5}  {ev_type:<12}  "
                  f"{event.get('source','?'):<18}  "
                  f"{event.get('verdict','?'):<10}  {json.dumps(event)[:60]}{RST}")


# ── HTTP Request Handler ───────────────────────────────────────────────────────
class BridgeHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass   # suppress HTTP access log — we do our own printing

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        length  = int(self.headers.get("Content-Length", 0))
        body    = self.rfile.read(length)
        try:
            event = json.loads(body)
            process_event(event)
            self.send_response(200)
            self._cors()
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        except Exception as e:
            self.send_response(400)
            self._cors()
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())

    def do_GET(self):
        """Health check endpoint so browser can confirm server is alive."""
        self.send_response(200)
        self._cors()
        self.end_headers()
        self.wfile.write(b'{"status":"bridge_online","port":8765}')


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5050)
    a = ap.parse_args()
    PORT = a.port
    print_header()
    print(f"\n  {GREEN}● BRIDGE ONLINE{RST}  Listening on {WHITE}localhost:{PORT}{RST}")
    print(f"  {GREY}Waiting for browser events... Open the simulator and start clicking scenarios.{RST}\n")

    server = HTTPServer(("localhost", PORT), BridgeHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}● Bridge stopped (Ctrl+C){RST}")
        print(f"\n{BOLD}{WHITE}{'═'*110}{RST}")
        print(f"  Total packets processed: {pkt_num}")
        trust = {k: round(v, 3) for k, v in ids.trust_scores.items()}
        print(f"  Final trust scores: {trust}")
        print(f"{BOLD}{WHITE}{'═'*110}{RST}\n")

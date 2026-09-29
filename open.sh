#!/usr/bin/env bash
# ============================================================
#  IIT Roorkee V2X Digital Twin — Unified Launcher
#
#  Usage:
#    bash open.sh              → Launches browser + live synced terminal packet inspector
#    bash open.sh --port 8080  → Custom port
#    bash open.sh --no-browser → Server & terminal logs only
# ============================================================

PROJ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJ" || exit 1

python3 "${PROJ}/run_digital_twin.py" "$@"

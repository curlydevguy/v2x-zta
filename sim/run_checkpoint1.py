#!/usr/bin/env python3
"""
Checkpoint 1 Runner:
Executes SUMO simulation with vehicle traffic + pedestrian flows on IIT Roorkee network.
Monitors memory usage (enforcing < 3.0 GB constraint) and captures visual screenshot.
"""

import os
import sys
import time
import resource

SUMO_TOOLS = "/usr/share/sumo/tools"
if SUMO_TOOLS not in sys.path:
    sys.path.append(SUMO_TOOLS)

import traci

CFG_PATH = "/home/manpreetchaudhary/iitr-v2x-prototype/sim/iitr_simulation.sumo.cfg"
OUT_IMG = "/home/manpreetchaudhary/iitr-v2x-prototype/checkpoints/checkpoint1_sumo_traffic.png"
os.makedirs(os.path.dirname(OUT_IMG), exist_ok=True)

print("🚦 [Checkpoint 1] Launching SUMO with Real Campus Traffic & Pedestrians...")

cmd = [
    "/usr/share/sumo/bin/sumo-gui",
    "-c", CFG_PATH,
    "--step-length", "0.1",
    "--start", "true",
    "--quit-on-end", "true",
    "--window-size", "1280,720"
]

traci.start(cmd)
time.sleep(1.0)

views = traci.gui.getIDList()
view_id = views[0] if views else "View #0"

traci.gui.setZoom(view_id, 1200)

max_ram_mb = 0.0
total_steps = 150  # 15 seconds

print(f"{'Time (s)':<10} | {'Active Vehicles':<16} | {'Active Pedestrians':<18} | {'Self RAM (MB)':<15}")
print("-" * 65)

ego_id = None

for step in range(total_steps):
    traci.simulationStep()
    t = step * 0.1
    
    vehs = traci.vehicle.getIDList()
    peds = traci.person.getIDList()
    
    if vehs and ego_id is None:
        ego_id = vehs[0]
        traci.gui.trackVehicle(view_id, ego_id)
        traci.vehicle.setColor(ego_id, (0, 255, 128, 255))
    
    # Self RSS memory in MB
    self_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    child_rss_mb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
    total_rss_mb = self_rss_mb + child_rss_mb
    
    if total_rss_mb > max_ram_mb:
        max_ram_mb = total_rss_mb
        
    if step % 20 == 0:
        print(f"{t:<10.1f} | {len(vehs):<16} | {len(peds):<18} | {total_rss_mb:<15.1f}")
        
    if total_rss_mb > 3000:
        print(f"⚠️ [RAM ALERT] Memory exceeded 3000 MB ({total_rss_mb:.1f} MB)! Halting!")
        break

# Capture screenshot at end of test run
traci.gui.screenshot(view_id, OUT_IMG)
traci.simulationStep()
time.sleep(1.0)
traci.close()

print("-" * 65)
print(f"✅ Checkpoint 1 Complete!")
print(f"📸 Screenshot saved to: {OUT_IMG}")
print(f"📊 Peak RSS Memory during run: {max_ram_mb:.2f} MB (Limit: 3000 MB)")

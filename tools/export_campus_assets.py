#!/usr/bin/env python3
"""
Extracts 3D extruded building polygons and road network lanes for IIT Roorkee Campus.
Outputs web/campus_assets.js for direct Zero-CORS Three.js rendering.
"""

import sys
import os
import xml.etree.ElementTree as ET
import random
import json
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
POLY_FILE = "/home/manpreetchaudhary/veins/examples/veins_iitr/iitr_campus.poly.xml"
OSM_FILE = "/home/manpreetchaudhary/veins/examples/veins_iitr/iitr_clean.osm.xml"
NET_FILE = "/home/manpreetchaudhary/veins/examples/veins_iitr/iitr_campus.net.xml"
OUT_JS = PROJ_ROOT / "web" / "campus_assets.js"

print("🏛️ [Asset Exporter] Parsing IIT Roorkee Buildings & Road Geometry...")

# 1. Parse OSM for height tags
osm_tree = ET.parse(OSM_FILE)
osm_root = osm_tree.getroot()
osm_meta = {}
for elem in osm_root.findall("way"):
    wid = elem.get("id")
    tags = {t.get("k"): t.get("v") for t in elem.findall("tag")}
    height = None
    name = tags.get("name", "")
    b_type = tags.get("building", "")
    
    if "height" in tags:
        try:
            height = float(tags["height"].replace("m", "").strip())
        except Exception:
            pass
    elif "building:levels" in tags:
        try:
            levels = float(tags["building:levels"])
            height = levels * 3.5
        except Exception:
            pass
            
    if height or name or b_type:
        osm_meta[wid] = {"height": height, "name": name, "type": b_type}

# 2. Parse poly.xml buildings
poly_tree = ET.parse(POLY_FILE)
poly_root = poly_tree.getroot()

buildings = []
skipped = 0

for p in poly_root.findall("poly"):
    ptype = p.get("type", "")
    if ptype not in ("building", "amenity", "university", "research_institute", "college", "school", "residential"):
        continue
        
    pid = p.get("id")
    shape_str = p.get("shape", "").strip()
    if not shape_str:
        skipped += 1
        continue
        
    pts = []
    for pair in shape_str.split(" "):
        if not pair:
            continue
        try:
            parts = pair.split(",")
            pts.append([round(float(parts[0]), 2), round(float(parts[1]), 2)])
        except Exception:
            pass
            
    if len(pts) < 3:
        skipped += 1
        continue
        
    meta = osm_meta.get(pid, {})
    h = meta.get("height")
    name = meta.get("name", "")
    
    # Building height logic: use OSM height if present; fallback to 8.5 - 14.5m (approx 3 stories)
    if h is None:
        rnd = random.Random(int(pid) if pid.isdigit() else hash(pid))
        h = round(rnd.uniform(8.5, 14.5), 1)
        if any(term in name.lower() for term in ["thomason", "main building", "senate", "library"]):
            h = 24.0 # Iconic tall campus buildings
            
    cx = sum(pt[0] for pt in pts) / len(pts)
    cy = sum(pt[1] for pt in pts) / len(pts)
    
    # Palette assignment
    palette = "academic"
    if "hostel" in name.lower() or "bhawan" in name.lower():
        palette = "brick_red"
    elif any(term in name.lower() for term in ["thomason", "main"]):
        palette = "neoclassical"
    elif h > 13.0:
        palette = "modern_concrete"
        
    buildings.append({
        "id": pid,
        "name": name,
        "type": ptype,
        "height": round(h, 1),
        "centroid": [round(cx, 2), round(cy, 2)],
        "palette": palette,
        "points": pts
    })

print(f"Extracted {len(buildings)} 3D building polygons (Skipped: {skipped}).")

# 3. Extract Road Network Segments from net.xml
SUMO_TOOLS = "/usr/share/sumo/tools"
if SUMO_TOOLS not in sys.path:
    sys.path.append(SUMO_TOOLS)
import sumolib

net = sumolib.net.readNet(NET_FILE)
roads = []
for edge in net.getEdges():
    if edge.getID().startswith(":"):
        continue
    lanes = edge.getLanes()
    if not lanes:
        continue
    shape = lanes[0].getShape()
    if len(shape) >= 2:
        roads.append({
            "id": edge.getID(),
            "width": round(lanes[0].getWidth(), 1),
            "points": [[round(p[0], 2), round(p[1], 2)] for p in shape]
        })

print(f"Extracted {len(roads)} road network segments.")

# Write JavaScript file
os.makedirs(PROJ_ROOT / "web", exist_ok=True)
with open(OUT_JS, "w") as f:
    f.write("// IIT Roorkee 3D Campus Assets (Extruded Buildings & Road Ribbons)\n")
    f.write("window.CAMPUS_ASSETS = {\n")
    f.write(f'  buildings: {json.dumps(buildings)},\n')
    f.write(f'  roads: {json.dumps(roads)}\n')
    f.write("};\n")

print(f"✅ Successfully written to {OUT_JS} ({os.path.getsize(OUT_JS) / 1024:.1f} KB)")

import re

path = "/home/manpreetchaudhary/iitr-v2x-prototype/web/iitr_3d_visualizer.html"
with open(path, "r") as f:
    html = f.read()

# 1. Add URL parameter handling
old_init = 'let currentCamMode = "chase"; // CRITICAL REQUIREMENT: Default on load is Chase Cam'
new_init = '''const urlParams = new URLSearchParams(window.location.search);
    let currentCamMode = urlParams.get("mode") || "chase";
    const initialT = parseFloat(urlParams.get("t") || "3.5");'''

html = html.replace(old_init, new_init)

# 2. Make RSU masts slender and offset to sidewalk
html = html.replace(
    'const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.7, 14.0, 8), towerMat);',
    'const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.28, 14.0, 8), towerMat);'
)

# 3. Handle initial t and orbit angle
old_setup = 'updateSimulation(0);'
new_setup = '''const startFrame = Math.min(frames.length - 1, Math.max(0, Math.round(initialT * 10)));
    currentFrameIdx = startFrame;
    updateSimulation(startFrame);
    setCamMode(currentCamMode);
    if (currentCamMode === "orbit") {
      const e = frames[startFrame]?.ego || { x: 2040, y: 3100, heading: 35 };
      camera.position.set(e.x + 110.0, 75.0, -e.y + 110.0);
      controls.target.set(e.x, 8.0, -e.y);
      controls.update();
    }'''

html = html.replace(old_setup, new_setup)

with open(path, "w") as f:
    f.write(html)

print("Updated iitr_3d_visualizer.html successfully!")

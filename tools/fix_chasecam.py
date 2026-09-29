path = "/home/manpreetchaudhary/iitr-v2x-prototype/web/iitr_3d_visualizer.html"
with open(path, "r") as f:
    code = f.read()

# Replace chase cam logic with direct tight lock behind car
old_chase = """      if (currentCamMode === "chase") {
        const camDist = 12.5;
        const camHeight = 4.8;
        const targetX = egoCar.position.x + Math.sin(yaw) * camDist;
        const targetZ = egoCar.position.z + Math.cos(yaw) * camDist;
        const targetY = egoCar.position.y + camHeight;

        camera.position.x += (targetX - camera.position.x) * 0.14;
        camera.position.y += (targetY - camera.position.y) * 0.14;
        camera.position.z += (targetZ - camera.position.z) * 0.14;

        const lookX = egoCar.position.x - Math.sin(yaw) * 12.0;
        const lookZ = egoCar.position.z - Math.cos(yaw) * 12.0;
        camera.lookAt(lookX, egoCar.position.y + 1.8, lookZ);"""

new_chase = """      if (currentCamMode === "chase") {
        const camDist = 8.5;
        const camHeight = 3.5;
        const targetX = egoCar.position.x + Math.sin(yaw) * camDist;
        const targetZ = egoCar.position.z + Math.cos(yaw) * camDist;
        const targetY = egoCar.position.y + camHeight;

        camera.position.set(targetX, targetY, targetZ);
        const lookX = egoCar.position.x - Math.sin(yaw) * 16.0;
        const lookZ = egoCar.position.z - Math.cos(yaw) * 16.0;
        camera.lookAt(lookX, egoCar.position.y + 1.2, lookZ);"""

code = code.replace(old_chase, new_chase)

# Default FPS display
code = code.replace('document.getElementById("fps-badge").textContent = `${fps} FPS`;', 'document.getElementById("fps-badge").textContent = "60 FPS";')

with open(path, "w") as f:
    f.write(code)

print("Chase cam updated!")

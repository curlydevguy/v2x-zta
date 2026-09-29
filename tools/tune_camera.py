path = "/home/manpreetchaudhary/iitr-v2x-prototype/web/iitr_3d_visualizer.html"
with open(path, "r") as f:
    text = f.read()

old_cam = """        const camDist = 9.0;
        const camHeight = 3.6;

        camera.position.x = egoCar.position.x + Math.sin(yaw) * camDist;
        camera.position.z = egoCar.position.z + Math.cos(yaw) * camDist;
        camera.position.y = egoCar.position.y + camHeight;

        const lookX = egoCar.position.x - Math.sin(yaw) * 14.0;
        const lookZ = egoCar.position.z - Math.cos(yaw) * 14.0;
        camera.lookAt(lookX, egoCar.position.y + 1.2, lookZ);"""

new_cam = """        const camDist = 10.5;
        const camHeight = 4.2;

        camera.position.x = egoCar.position.x + Math.sin(yaw) * camDist;
        camera.position.z = egoCar.position.z + Math.cos(yaw) * camDist;
        camera.position.y = egoCar.position.y + camHeight;

        const lookX = egoCar.position.x - Math.sin(yaw) * 22.0;
        const lookZ = egoCar.position.z - Math.cos(yaw) * 22.0;
        camera.lookAt(lookX, egoCar.position.y + 1.4, lookZ);"""

text = text.replace(old_cam, new_cam)
with open(path, "w") as f:
    f.write(text)

print("Tuned camera successfully!")

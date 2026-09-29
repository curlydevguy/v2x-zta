path = "/home/manpreetchaudhary/iitr-v2x-prototype/tools/export_telemetry.py"
with open(path, "r") as f:
    text = f.read()

# Update RSU_CIVIL_DEPT coordinates to be right at this corridor's junction
text = text.replace(
    '{"id": "RSU_CIVIL_DEPT", "name": "RSU-04 Civil Dept Junction", "x": 2040.0, "y": 3070.0, "range": 300.0}',
    '{"id": "RSU_CIVIL_DEPT", "name": "RSU-04 Civil Dept Junction", "x": 2078.0, "y": 3125.0, "range": 300.0}'
)

with open(path, "w") as f:
    f.write(text)

print("Updated export_telemetry.py!")

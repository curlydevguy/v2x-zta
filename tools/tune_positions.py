# 1. Update pedestrians.rou.xml with lead car positioned ahead and pedestrian on sidewalk
rou_xml = """<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd">
    <vType id="ped_type" vClass="pedestrian" maxSpeed="1.4" color="0.2,0.8,1.0"/>
    <vType id="npc_passenger" vClass="passenger" accel="2.6" decel="4.5" length="4.5" maxSpeed="12.0" color="1,0.6,0"/>

    <!-- Lead vehicle ahead of ego along the exact same road corridor -->
    <vehicle id="npc_lead_01" type="npc_passenger" depart="0.0" departPos="68.0" departSpeed="12.0">
        <route edges="1063350860#1 571994173#16 571994173#17 571994173#18"/>
    </vehicle>

    <!-- Pedestrian walking along the sidewalk of the exact same corridor -->
    <person id="ped_corridor_01" type="ped_type" depart="0.0" departPos="54.0">
        <walk edges="1063350860#1 571994173#16"/>
    </person>
</routes>
"""
with open("/home/manpreetchaudhary/iitr-v2x-prototype/sim/pedestrians.rou.xml", "w") as f:
    f.write(rou_xml)

# 2. Update RSU_CIVIL_DEPT in export_telemetry.py to be on the right sidewalk verge
with open("/home/manpreetchaudhary/iitr-v2x-prototype/tools/export_telemetry.py", "r") as f:
    tel_code = f.read()

# Position at x=2088.0, y=3118.0 (on sidewalk 7m right of road centerline)
tel_code = tel_code.replace(
    '{"id": "RSU_CIVIL_DEPT", "name": "RSU-04 Civil Dept Junction", "x": 2078.0, "y": 3125.0, "range": 300.0}',
    '{"id": "RSU_CIVIL_DEPT", "name": "RSU-04 Civil Dept Junction", "x": 2088.0, "y": 3118.0, "range": 300.0}'
)
with open("/home/manpreetchaudhary/iitr-v2x-prototype/tools/export_telemetry.py", "w") as f:
    f.write(tel_code)

print("Tuned positions successfully!")

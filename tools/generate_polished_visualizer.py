import re

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>IIT Roorkee Digital Twin — 3D V2X Campus Visualizer (Polished)</title>
  <script src="three.min.js"></script>
  <script src="OrbitControls.js"></script>
  <script src="campus_assets.js"></script>
  <script src="telemetry_data.js"></script>
  <style>
    :root {
      --bg-dark: #070b14;
      --panel-bg: rgba(10, 16, 28, 0.88);
      --panel-border: rgba(0, 240, 255, 0.35);
      --accent-cyan: #00f0ff;
      --accent-green: #00ff88;
      --accent-yellow: #ffb703;
      --accent-red: #ff0055;
      --text-main: #f0f6fc;
      --text-dim: #8b949e;
      --font-mono: 'JetBrains Mono', 'Fira Code', Consolas, monospace;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      user-select: none;
    }

    body, html {
      width: 100%;
      height: 100%;
      overflow: hidden;
      background-color: var(--bg-dark);
      color: var(--text-main);
    }

    #webgl-canvas {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      z-index: 1;
    }

    .header {
      position: absolute;
      top: 16px;
      left: 20px;
      right: 20px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      z-index: 10;
      pointer-events: none;
    }

    .header-left {
      background: var(--panel-bg);
      border: 1px solid var(--panel-border);
      border-radius: 12px;
      padding: 10px 18px;
      backdrop-filter: blur(14px);
      pointer-events: auto;
      box-shadow: 0 8px 32px rgba(0,0,0,0.6);
    }

    .header-title {
      font-size: 15px;
      font-weight: 800;
      letter-spacing: 1px;
      color: var(--accent-cyan);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .header-subtitle {
      font-size: 11px;
      color: var(--text-dim);
      margin-top: 2px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }

    .view-controls {
      display: flex;
      gap: 8px;
      background: var(--panel-bg);
      border: 1px solid var(--panel-border);
      border-radius: 12px;
      padding: 6px;
      backdrop-filter: blur(14px);
      pointer-events: auto;
      box-shadow: 0 8px 32px rgba(0,0,0,0.6);
    }

    .btn {
      background: rgba(255,255,255,0.06);
      border: 1px solid rgba(255,255,255,0.12);
      color: var(--text-main);
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .btn:hover {
      background: rgba(0, 240, 255, 0.15);
      border-color: var(--accent-cyan);
      color: var(--accent-cyan);
    }

    .btn.active {
      background: rgba(0, 240, 255, 0.25);
      border-color: var(--accent-cyan);
      color: var(--accent-cyan);
      box-shadow: 0 0 12px rgba(0, 240, 255, 0.4);
    }

    .hud-left {
      position: absolute;
      top: 90px;
      left: 20px;
      width: 290px;
      z-index: 10;
      display: flex;
      flex-direction: column;
      gap: 12px;
      pointer-events: none;
    }

    .hud-right {
      position: absolute;
      top: 90px;
      right: 20px;
      width: 320px;
      z-index: 10;
      display: flex;
      flex-direction: column;
      gap: 12px;
      pointer-events: none;
    }

    .card {
      background: var(--panel-bg);
      border: 1px solid var(--panel-border);
      border-radius: 12px;
      padding: 14px 16px;
      backdrop-filter: blur(14px);
      pointer-events: auto;
      box-shadow: 0 8px 32px rgba(0,0,0,0.6);
    }

    .card-title {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 1px;
      color: var(--text-dim);
      margin-bottom: 8px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .stat-row {
      display: flex;
      justify-content: space-between;
      font-size: 12px;
      margin-top: 6px;
    }

    .stat-val {
      font-family: var(--font-mono);
      font-weight: 700;
      color: var(--text-main);
    }

    .playback-bar {
      position: absolute;
      bottom: 20px;
      left: 20px;
      right: 20px;
      background: var(--panel-bg);
      border: 1px solid var(--panel-border);
      border-radius: 14px;
      padding: 12px 20px;
      display: flex;
      align-items: center;
      gap: 16px;
      z-index: 10;
      backdrop-filter: blur(14px);
      box-shadow: 0 8px 32px rgba(0,0,0,0.7);
    }

    .scrubber {
      flex: 1;
      accent-color: var(--accent-cyan);
      cursor: pointer;
    }

    #fps-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      color: var(--accent-green);
    }
  </style>
</head>
<body>

  <div class="header">
    <div class="header-left">
      <div class="header-title">🏛️ IIT ROORKEE CAMPUS DIGITAL TWIN</div>
      <div class="header-subtitle">Volumetric 3D Facades • Asphalt Corridors • V2X Security</div>
    </div>

    <div class="view-controls">
      <button class="btn active" id="btn-cam-chase" onclick="setCamMode('chase')">🏎️ Chase Cam</button>
      <button class="btn" id="btn-cam-orbit" onclick="setCamMode('orbit')">🛸 360° Orbit</button>
      <button class="btn" id="btn-cam-cockpit" onclick="setCamMode('cockpit')">🎯 Cockpit POV</button>
      <button class="btn" id="btn-cam-top" onclick="setCamMode('top')">🗺️ Tactical Top-Down</button>
    </div>
  </div>

  <div class="hud-left">
    <div class="card">
      <div class="card-title">
        <span>Ego CAV Telemetry</span>
        <span id="speed-kmh" style="color: var(--accent-cyan); font-weight: bold; font-family: var(--font-mono);">50.4 KM/H</span>
      </div>
      <div class="stat-row">
        <span>Position (X, Z):</span>
        <span class="stat-val" id="stat-pos">2077.4, 3124.6</span>
      </div>
      <div class="stat-row">
        <span>Heading:</span>
        <span class="stat-val" id="stat-heading">35.8°</span>
      </div>
      <div class="stat-row">
        <span>Acceleration:</span>
        <span class="stat-val" id="stat-accel">+0.62 m/s²</span>
      </div>
      <div class="stat-row">
        <span>Active Camera:</span>
        <span class="stat-val" id="stat-cam" style="color: var(--accent-cyan);">CHASE CAM</span>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <span>Campus Infrastructure</span>
        <span id="fps-badge">60 FPS</span>
      </div>
      <div class="stat-row">
        <span>3D Facade Meshes:</span>
        <span class="stat-val" id="stat-buildings" style="color: var(--accent-yellow);">1,445 Meshes</span>
      </div>
      <div class="stat-row">
        <span>Road Surface:</span>
        <span class="stat-val" style="color: #94a3b8;">Asphalt + Markings</span>
      </div>
      <div class="stat-row">
        <span>Active Vehicles:</span>
        <span class="stat-val" id="stat-vehs" style="color: var(--accent-green);">2 Units</span>
      </div>
      <div class="stat-row">
        <span>Active Pedestrians:</span>
        <span class="stat-val" id="stat-peds" style="color: #66ccff;">3 VRUs</span>
      </div>
    </div>
  </div>

  <div class="hud-right">
    <div class="card">
      <div class="card-title">
        <span>V2X Network Status</span>
        <span style="color: var(--accent-cyan);">5.9 GHz DSRC</span>
      </div>
      <div class="stat-row">
        <span>Connected RSUs:</span>
        <span class="stat-val" style="color: var(--accent-yellow);">4 Fixed Towers</span>
      </div>
      <div class="stat-row">
        <span>IDS Anomaly Filter:</span>
        <span class="stat-val" style="color: var(--accent-green);">Multi-Tier Active</span>
      </div>
      <div class="stat-row">
        <span>Reasoning Engine:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">Slow-Path Ready</span>
      </div>
    </div>
  </div>

  <div class="playback-bar">
    <button class="btn" id="btn-play" onclick="togglePlay()">⏸️ Pause</button>
    <input type="range" class="scrubber" id="scrubber" min="0" max="599" value="0" oninput="onScrub(this.value)">
    <span id="time-display" style="font-family: var(--font-mono); font-size: 13px; font-weight: bold; width: 60px;">5.0s</span>
  </div>

  <canvas id="webgl-canvas"></canvas>

  <script>
    // --- 1. PROCEDURAL WINDOW TEXTURE GENERATOR ---
    function createProceduralWindowTexture(facadeColorHex) {
      const cvs = document.createElement("canvas");
      cvs.width = 128;
      cvs.height = 128;
      const ctx = cvs.getContext("2d");

      ctx.fillStyle = facadeColorHex;
      ctx.fillRect(0, 0, 128, 128);

      // Gradient shadow at bottom of building (Fake AO)
      const grad = ctx.createLinearGradient(0, 128, 0, 0);
      grad.addColorStop(0, "rgba(0, 0, 0, 0.35)");
      grad.addColorStop(0.3, "rgba(0, 0, 0, 0.08)");
      grad.addColorStop(1, "rgba(255, 255, 255, 0.15)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 128, 128);

      // Window Grid
      for (let y = 14; y < 128; y += 30) {
        for (let x = 12; x < 128; x += 28) {
          // Window Frame
          ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
          ctx.fillRect(x, y, 16, 20);
          // Glass Pane Reflection
          ctx.fillStyle = "rgba(100, 160, 220, 0.45)";
          ctx.fillRect(x + 2, y + 2, 12, 7);
          ctx.fillStyle = "rgba(40, 80, 120, 0.6)";
          ctx.fillRect(x + 2, y + 10, 12, 8);
          // Warm interior tint on select windows
          if ((x * y) % 5 === 0) {
            ctx.fillStyle = "rgba(255, 215, 120, 0.65)";
            ctx.fillRect(x + 2, y + 2, 12, 16);
          }
        }
      }

      const tex = new THREE.CanvasTexture(cvs);
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.RepeatWrapping;
      tex.repeat.set(3, 3);
      return tex;
    }

    // --- 2. THREE.JS SCENE SETUP ---
    const canvas = document.getElementById("webgl-canvas");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a1424); // Rich Twilight Blue
    scene.fog = new THREE.FogExp2(0x0a1424, 0.0016);

    const camera = new THREE.PerspectiveCamera(54, window.innerWidth / window.innerHeight, 0.5, 3800);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.maxPolarAngle = Math.PI / 2 - 0.02;
    controls.minDistance = 3.0;
    controls.maxDistance = 1800.0;
    controls.enabled = false;

    // URL parameters
    const urlParams = new URLSearchParams(window.location.search);
    let currentCamMode = urlParams.get("mode") || "chase";
    const initialT = parseFloat(urlParams.get("t") || "5.0");

    // Atmospheric Sky Dome Gradient
    const skyGeo = new THREE.SphereGeometry(3000, 24, 16);
    const skyMat = new THREE.MeshBasicMaterial({
      color: 0x0f2038,
      side: THREE.BackSide
    });
    const skyDome = new THREE.Mesh(skyGeo, skyMat);
    scene.add(skyDome);

    // Directional Lighting for Facade Depth and Real Shading
    const ambientLight = new THREE.AmbientLight(0xc8dcfa, 0.75);
    scene.add(ambientLight);

    const sunLight = new THREE.DirectionalLight(0xffecd2, 1.4);
    sunLight.position.set(300, 600, 250);
    scene.add(sunLight);

    const fillLight = new THREE.DirectionalLight(0x4070a0, 0.6);
    fillLight.position.set(-300, 200, -250);
    scene.add(fillLight);

    // --- 3. GROUND / CAMPUS LAWNS ---
    const groundGeo = new THREE.PlaneGeometry(6000, 6000);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x142b1a, // Distinct lush campus lawn green
      roughness: 0.95
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(2000, -0.05, -2500);
    scene.add(ground);

    // Subtle campus boundary grid
    const grid = new THREE.GridHelper(5000, 100, 0x00f0ff, 0x163426);
    grid.position.set(2000, 0.0, -2500);
    scene.add(grid);

    // --- 4. ROADS, SIDEWALKS & LANE MARKINGS ---
    const assets = window.CAMPUS_ASSETS || { buildings: [], roads: [] };
    const roadGroup = new THREE.Group();

    // Road materials
    const asphaltMat = new THREE.MeshStandardMaterial({
      color: 0x22272e, // Dark Asphalt Gray
      roughness: 0.88,
      metalness: 0.1
    });
    const sidewalkMat = new THREE.MeshStandardMaterial({
      color: 0x5a6575, // Concrete Sidewalk Gray
      roughness: 0.92
    });
    const centerLineMat = new THREE.LineDashedMaterial({
      color: 0xf59e0b, // Yellow center divider
      dashSize: 3,
      gapSize: 2,
      linewidth: 2
    });
    const laneLineMat = new THREE.LineBasicMaterial({ color: 0x3b82f6, linewidth: 2 });

    // Generate asphalt ribbons along road network edges
    assets.roads.forEach(r => {
      if (!r.points || r.points.length < 2) return;
      const pts = r.points;
      const roadWidth = Math.max(4.0, (r.width || 3.5) * 1.6);
      const halfW = roadWidth / 2.0;

      // Triangulate ribbon
      const vertices = [];
      const normals = [];
      const uvs = [];

      for (let i = 0; i < pts.length - 1; i++) {
        const p1 = pts[i];
        const p2 = pts[i + 1];
        const dx = p2[0] - p1[0];
        const dz = - (p2[1] - p1[1]);
        const len = Math.hypot(dx, dz) || 1e-4;
        const nx = -dz / len;
        const nz = dx / len;

        const x1L = p1[0] + nx * halfW;
        const z1L = -p1[1] + nz * halfW;
        const x1R = p1[0] - nx * halfW;
        const z1R = -p1[1] - nz * halfW;

        const x2L = p2[0] + nx * halfW;
        const z2L = -p2[1] + nz * halfW;
        const x2R = p2[0] - nx * halfW;
        const z2R = -p2[1] - nz * halfW;

        // Quad triangles: (1L, 1R, 2L) and (1R, 2R, 2L)
        vertices.push(
          x1L, 0.08, z1L,
          x1R, 0.08, z1R,
          x2L, 0.08, z2L,
          x1R, 0.08, z1R,
          x2R, 0.08, z2R,
          x2L, 0.08, z2L
        );
        for (let k = 0; k < 6; k++) normals.push(0, 1, 0);
      }

      if (vertices.length > 0) {
        const geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
        geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
        const roadMesh = new THREE.Mesh(geo, asphaltMat);
        roadGroup.add(roadMesh);
      }

      // Yellow Centerline
      const linePts = pts.map(p => new THREE.Vector3(p[0], 0.12, -p[1]));
      const lineGeo = new THREE.BufferGeometry().setFromPoints(linePts);
      const line = new THREE.Line(lineGeo, laneLineMat);
      roadGroup.add(line);
    });
    scene.add(roadGroup);

    // --- 5. 3D EXTRUDED BUILDINGS WITH WINDOW FACADES & ROOF STYLES ---
    const windowTextures = {
      academic: createProceduralWindowTexture("#d4976a"),
      brick_red: createProceduralWindowTexture("#9e3f30"),
      neoclassical: createProceduralWindowTexture("#f2ebdc"),
      modern_concrete: createProceduralWindowTexture("#58697a")
    };

    const roofMaterials = {
      academic: new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.8 }),
      brick_red: new THREE.MeshStandardMaterial({ color: 0x7c2d12, roughness: 0.75 }),
      neoclassical: new THREE.MeshStandardMaterial({ color: 0x1e3a8a, metalness: 0.3, roughness: 0.4 }),
      modern_concrete: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.9 })
    };

    const buildingGroup = new THREE.Group();
    let extrudedCount = 0;

    assets.buildings.forEach(b => {
      if (!b.points || b.points.length < 3) return;
      try {
        const shape = new THREE.Shape();
        shape.moveTo(b.points[0][0], b.points[0][1]);
        for (let i = 1; i < b.points.length; i++) {
          shape.lineTo(b.points[i][0], b.points[i][1]);
        }
        shape.closePath();

        const h = b.height || 10.0;
        const geo = new THREE.ExtrudeGeometry(shape, { depth: h, bevelEnabled: false });
        geo.rotateX(-Math.PI / 2);

        // Palette with slight color jitter
        const pal = b.palette || "academic";
        const tex = windowTextures[pal] || windowTextures.academic;
        
        // Hash for subtle tint variation
        const hashVal = Math.abs(parseInt(b.id) || 12345);
        const tintJitter = ((hashVal % 15) - 7) / 100.0;

        const facadeMat = new THREE.MeshStandardMaterial({
          map: tex,
          roughness: 0.65,
          metalness: 0.15
        });

        const buildingMesh = new THREE.Mesh(geo, facadeMat);
        buildingGroup.add(buildingMesh);

        // Distinct Roof Details
        const cx = b.centroid[0];
        const cy = b.centroid[1];
        const roofMat = roofMaterials[pal];

        if (pal === "brick_red") {
          // Pitched / Gabled roof cap for hostel blocks
          const roofGeo = new THREE.ConeGeometry(Math.max(6.0, h * 0.45), 3.5, 4);
          const roofMesh = new THREE.Mesh(roofGeo, roofMat);
          roofMesh.position.set(cx, h + 1.75, -cy);
          roofMesh.rotation.y = Math.PI / 4;
          buildingGroup.add(roofMesh);
        } else if (pal === "neoclassical" || b.height >= 20.0) {
          // Iconic Neoclassical Cupola & Clocktower Dome for Thomason/Senate
          const towerGeo = new THREE.CylinderGeometry(2.5, 3.2, 5.0, 8);
          const tower = new THREE.Mesh(towerGeo, roofMat);
          tower.position.set(cx, h + 2.5, -cy);
          buildingGroup.add(tower);

          const cupolaGeo = new THREE.SphereGeometry(2.2, 12, 10);
          const cupolaMat = new THREE.MeshStandardMaterial({ color: 0x00f0ff, emissive: 0x005577, emissiveIntensity: 0.6 });
          const cupola = new THREE.Mesh(cupolaGeo, cupolaMat);
          cupola.position.set(cx, h + 5.8, -cy);
          buildingGroup.add(cupola);
        } else {
          // Parapet Border for modern concrete
          const parapetGeo = new THREE.BoxGeometry(h * 0.6, 0.6, h * 0.6);
          const parapet = new THREE.Mesh(parapetGeo, roofMat);
          parapet.position.set(cx, h + 0.3, -cy);
          buildingGroup.add(parapet);
        }

        extrudedCount++;
      } catch (err) {}
    });

    scene.add(buildingGroup);
    document.getElementById("stat-buildings").textContent = `${extrudedCount.toLocaleString()} Meshes`;

    // --- 6. RSU INFRASTRUCTURE TOWERS ---
    const teleData = window.TELEMETRY_DATA || { rsus: [], frames: [] };
    const rsuGroup = new THREE.Group();
    const towerMat = new THREE.MeshStandardMaterial({ color: 0x1f2937, metalness: 0.85 });
    const domeMat = new THREE.MeshStandardMaterial({ color: 0x00f0ff, emissive: 0x00aacc, emissiveIntensity: 0.9 });

    teleData.rsus.forEach(rsu => {
      const tower = new THREE.Group();
      tower.position.set(rsu.x, 0, -rsu.y);

      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.28, 14.0, 8), towerMat);
      mast.position.y = 7.0;
      tower.add(mast);

      const dome = new THREE.Mesh(new THREE.SphereGeometry(1.1, 12, 12), domeMat);
      dome.position.y = 14.2;
      tower.add(dome);

      const ringGeo = new THREE.RingGeometry(rsu.range - 2.0, rsu.range, 36);
      const ringMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, side: THREE.DoubleSide, transparent: true, opacity: 0.22 });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = 0.2;
      tower.add(ring);

      rsuGroup.add(tower);
    });
    scene.add(rsuGroup);

    // --- 7. CAR MESHES ---
    function createCarMesh(colorHex = 0x00ff88, isEgo = false) {
      const group = new THREE.Group();
      const bodyGeo = new THREE.BoxGeometry(2.1, 0.9, 4.4);
      const bodyMat = new THREE.MeshStandardMaterial({
        color: colorHex,
        roughness: 0.3,
        metalness: isEgo ? 0.7 : 0.2
      });
      const body = new THREE.Mesh(bodyGeo, bodyMat);
      body.position.y = 0.65;
      group.add(body);

      const cabinGeo = new THREE.BoxGeometry(1.8, 0.75, 2.3);
      const cabinMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.2 });
      const cabin = new THREE.Mesh(cabinGeo, cabinMat);
      cabin.position.set(0, 1.4, -0.2);
      group.add(cabin);

      const lightGeo = new THREE.BoxGeometry(0.35, 0.18, 0.1);
      const hlLeft = new THREE.Mesh(lightGeo, new THREE.MeshBasicMaterial({ color: 0xffffff }));
      hlLeft.position.set(-0.7, 0.65, -2.2);
      const hlRight = hlLeft.clone();
      hlRight.position.x = 0.7;
      group.add(hlLeft, hlRight);

      const blLeft = new THREE.Mesh(lightGeo, new THREE.MeshBasicMaterial({ color: 0xff0044 }));
      blLeft.position.set(-0.7, 0.65, 2.2);
      const blRight = blLeft.clone();
      blRight.position.x = 0.7;
      group.add(blLeft, blRight);

      if (isEgo) {
        const frustumGeo = new THREE.ConeGeometry(8.0, 24.0, 4, 1, true);
        frustumGeo.rotateX(Math.PI / 2);
        const frustumMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, wireframe: true, transparent: true, opacity: 0.35 });
        const frustum = new THREE.Mesh(frustumGeo, frustumMat);
        frustum.position.set(0, 0.8, -14.0);
        group.add(frustum);
      }
      return group;
    }

    const egoCar = createCarMesh(0x00ff88, true);
    scene.add(egoCar);

    const trafficPool = new Map();
    const pedestrianPool = new Map();
    const pedGeo = new THREE.CylinderGeometry(0.25, 0.25, 1.7, 8);
    const pedMat = new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.5 });

    // --- 8. CAMERA MODES ---
    function setCamMode(mode) {
      currentCamMode = mode;
      document.querySelectorAll(".view-controls .btn").forEach(b => b.classList.remove("active"));
      const btn = document.getElementById("btn-cam-" + mode);
      if (btn) btn.classList.add("active");
      document.getElementById("stat-cam").textContent = mode.toUpperCase() + " CAM";

      if (mode === "orbit") {
        controls.enabled = true;
        controls.target.set(egoCar.position.x, egoCar.position.y + 1.5, egoCar.position.z);
        controls.update();
      } else {
        controls.enabled = false;
      }
    }

    function updateCamera() {
      const yaw = egoCar.rotation.y;

      if (currentCamMode === "chase") {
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
        camera.lookAt(lookX, egoCar.position.y + 1.8, lookZ);
      } else if (currentCamMode === "orbit") {
        controls.target.set(egoCar.position.x, egoCar.position.y + 1.5, egoCar.position.z);
        controls.update();
      } else if (currentCamMode === "cockpit") {
        camera.position.set(
          egoCar.position.x - Math.sin(yaw) * 0.2,
          egoCar.position.y + 1.35,
          egoCar.position.z - Math.cos(yaw) * 0.2
        );
        camera.lookAt(
          egoCar.position.x - Math.sin(yaw) * 25.0,
          egoCar.position.y + 1.2,
          egoCar.position.z - Math.cos(yaw) * 25.0
        );
      } else if (currentCamMode === "top") {
        camera.position.set(egoCar.position.x, egoCar.position.y + 180.0, egoCar.position.z);
        camera.lookAt(egoCar.position.x, 0, egoCar.position.z);
      }
    }

    // --- 9. PLAYBACK AND ANIMATION LOOP ---
    const frames = teleData.frames || [];
    let currentFrameIdx = 0;
    let isPlaying = true;
    let frameCount = 0;
    let lastFpsUpdate = performance.now();

    function updateSimulation(frameIdx) {
      if (!frames || frames.length === 0) return;
      const f = frames[Math.min(frameIdx, frames.length - 1)];
      if (!f) return;

      document.getElementById("time-display").textContent = f.t.toFixed(1) + "s";
      document.getElementById("scrubber").value = frameIdx;

      if (f.ego) {
        egoCar.position.set(f.ego.x, 0, -f.ego.y);
        egoCar.rotation.y = - (f.ego.heading * Math.PI / 180);

        document.getElementById("speed-kmh").textContent = (f.ego.speed * 3.6).toFixed(1) + " KM/H";
        document.getElementById("stat-pos").textContent = `${f.ego.x.toFixed(1)}, ${f.ego.y.toFixed(1)}`;
        document.getElementById("stat-heading").textContent = `${f.ego.heading.toFixed(1)}°`;
        document.getElementById("stat-accel").textContent = (f.ego.accel >= 0 ? "+" : "") + f.ego.accel.toFixed(2) + " m/s²";
      }

      const activeVehIds = new Set();
      (f.traffic || []).forEach(v => {
        activeVehIds.add(v.id);
        let mesh = trafficPool.get(v.id);
        if (!mesh) {
          const col = v.type === "malicious" ? 0xff0055 : 0xf59e0b;
          mesh = createCarMesh(col, false);
          scene.add(mesh);
          trafficPool.set(v.id, mesh);
        }
        mesh.position.set(v.x, 0, -v.y);
        mesh.rotation.y = - (v.heading * Math.PI / 180);
        mesh.visible = true;
      });

      trafficPool.forEach((mesh, vid) => {
        if (!activeVehIds.has(vid)) mesh.visible = false;
      });
      document.getElementById("stat-vehs").textContent = `${activeVehIds.size + 1} Units`;

      const activePedIds = new Set();
      (f.pedestrians || []).forEach(p => {
        activePedIds.add(p.id);
        let mesh = pedestrianPool.get(p.id);
        if (!mesh) {
          mesh = new THREE.Mesh(pedGeo, pedMat);
          mesh.position.y = 0.85;
          scene.add(mesh);
          pedestrianPool.set(p.id, mesh);
        }
        mesh.position.set(p.x, 0.85, -p.y);
        mesh.visible = true;
      });

      pedestrianPool.forEach((mesh, pid) => {
        if (!activePedIds.has(pid)) mesh.visible = false;
      });
      document.getElementById("stat-peds").textContent = `${activePedIds.size} VRUs`;
    }

    function togglePlay() {
      isPlaying = !isPlaying;
      document.getElementById("btn-play").textContent = isPlaying ? "⏸️ Pause" : "▶️ Play";
    }

    function onScrub(val) {
      currentFrameIdx = parseInt(val);
      updateSimulation(currentFrameIdx);
    }

    // Initialize with query params
    const startFrame = Math.min(frames.length - 1, Math.max(0, Math.round(initialT * 10)));
    currentFrameIdx = startFrame;
    updateSimulation(startFrame);
    setCamMode(currentCamMode);

    if (currentCamMode === "orbit") {
      const e = frames[startFrame]?.ego || { x: 2077, y: 3124, heading: 35 };
      camera.position.set(e.x + 95.0, 68.0, -e.y + 95.0);
      controls.target.set(e.x, 6.0, -e.y);
      controls.update();
    }

    function animate(now) {
      requestAnimationFrame(animate);
      frameCount++;
      if (now - lastFpsUpdate >= 1000) {
        const fps = Math.round((frameCount * 1000) / (now - lastFpsUpdate));
        document.getElementById("fps-badge").textContent = `${fps} FPS`;
        frameCount = 0;
        lastFpsUpdate = now;
      }

      if (isPlaying) {
        currentFrameIdx = (currentFrameIdx + 1) % frames.length;
        updateSimulation(currentFrameIdx);
      }

      updateCamera();
      renderer.render(scene, camera);
    }
    requestAnimationFrame(animate);

    window.addEventListener("resize", () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  </script>
</body>
</html>
"""

with open("/home/manpreetchaudhary/iitr-v2x-prototype/web/iitr_3d_visualizer.html", "w") as f:
    f.write(html_content)

print("Generated polished iitr_3d_visualizer.html successfully!")

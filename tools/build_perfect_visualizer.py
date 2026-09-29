html_code = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>IIT Roorkee Digital Twin — 3D V2X Campus Visualizer</title>
  <script src="three.min.js"></script>
  <script src="OrbitControls.js"></script>
  <script src="campus_assets.js"></script>
  <script src="telemetry_data.js"></script>
  <style>
    :root {
      --bg-dark: #0a1120;
      --panel-bg: rgba(13, 21, 38, 0.88);
      --panel-border: rgba(0, 240, 255, 0.35);
      --accent-cyan: #00f0ff;
      --accent-green: #00ff88;
      --accent-yellow: #ffb703;
      --accent-red: #ff0055;
      --text-main: #f0f6fc;
      --text-dim: #94a3b8;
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
      width: 310px;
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
      <div class="header-subtitle">3D Car Silhouettes • Real Asphalt Corridors • V2X Security</div>
    </div>

    <div class="view-controls">
      <button class="btn active" id="btn-cam-chase" onclick="setCamMode('chase')">🏎️ Chase Cam</button>
      <button class="btn" id="btn-cam-orbit" onclick="setCamMode('orbit')">🛸 360° Orbit</button>
      <button class="btn" id="btn-cam-cockpit" onclick="setCamMode('cockpit')">🎯 Cockpit POV</button>
      <button class="btn" id="btn-cam-top" onclick="setCamMode('top')">🗺️ Tactical Top-Down</button>
      <button class="btn" id="btn-frustum" onclick="toggleFrustum()">📡 Sensor Cone: OFF</button>
    </div>
  </div>

  <div class="hud-left">
    <div class="card">
      <div class="card-title">
        <span>Ego CAV Telemetry</span>
        <span id="speed-kmh" style="color: var(--accent-cyan); font-weight: bold; font-family: var(--font-mono);">50.1 KM/H</span>
      </div>
      <div class="stat-row">
        <span>Position:</span>
        <span class="stat-val" id="stat-pos">2069.3, 3113.2</span>
      </div>
      <div class="stat-row">
        <span>Heading:</span>
        <span class="stat-val" id="stat-heading">35.8°</span>
      </div>
      <div class="stat-row">
        <span>Actuator Action:</span>
        <span class="stat-val" style="color: var(--accent-green);">NORMAL_CRUISE</span>
      </div>
      <div class="stat-row">
        <span>Active Camera:</span>
        <span class="stat-val" id="stat-cam" style="color: var(--accent-cyan);">CHASE CAM</span>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <span>Campus Elements In Frame</span>
        <span id="fps-badge">60 FPS</span>
      </div>
      <div class="stat-row">
        <span>Road Surface:</span>
        <span class="stat-val" style="color: #94a3b8;">Dark Asphalt + Markings</span>
      </div>
      <div class="stat-row">
        <span>Ego Vehicle:</span>
        <span class="stat-val" style="color: var(--accent-green);">Aerodynamic CAV (4 Wheels)</span>
      </div>
      <div class="stat-row">
        <span>NPC Traffic:</span>
        <span class="stat-val" id="stat-vehs" style="color: var(--accent-yellow);">1 Lead Vehicle In View</span>
      </div>
      <div class="stat-row">
        <span>Pedestrians:</span>
        <span class="stat-val" id="stat-peds" style="color: #66ccff;">1 VRU On Sidewalk</span>
      </div>
      <div class="stat-row">
        <span>RSU Infrastructure:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">RSU-04 Mast At Junction</span>
      </div>
    </div>
  </div>

  <div class="hud-right">
    <div class="card">
      <div class="card-title">
        <span>Zero Trust IDS Status</span>
        <span style="color: var(--accent-green);">100% ONLINE</span>
      </div>
      <div class="stat-row">
        <span>DSRC Transceiver:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">5.9 GHz (Ch 172)</span>
      </div>
      <div class="stat-row">
        <span>Multi-Modal IDS:</span>
        <span class="stat-val" style="color: var(--accent-green);">Doppler + Vision Active</span>
      </div>
      <div class="stat-row">
        <span>Slow-Path LLM:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">JSON Contract Ready</span>
      </div>
    </div>
  </div>

  <div class="playback-bar">
    <button class="btn" id="btn-play" onclick="togglePlay()">⏸️ Pause</button>
    <input type="range" class="scrubber" id="scrubber" min="0" max="599" value="40" oninput="onScrub(this.value)">
    <span id="time-display" style="font-family: var(--font-mono); font-size: 13px; font-weight: bold; width: 60px;">4.0s</span>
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

      const grad = ctx.createLinearGradient(0, 128, 0, 0);
      grad.addColorStop(0, "rgba(0, 0, 0, 0.4)");
      grad.addColorStop(0.3, "rgba(0, 0, 0, 0.08)");
      grad.addColorStop(1, "rgba(255, 255, 255, 0.15)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 128, 128);

      for (let y = 14; y < 128; y += 30) {
        for (let x = 12; x < 128; x += 28) {
          ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
          ctx.fillRect(x, y, 16, 20);
          ctx.fillStyle = "rgba(90, 150, 220, 0.55)";
          ctx.fillRect(x + 2, y + 2, 12, 7);
          ctx.fillStyle = "rgba(40, 70, 110, 0.7)";
          ctx.fillRect(x + 2, y + 10, 12, 8);
          if ((x * y) % 5 === 0) {
            ctx.fillStyle = "rgba(255, 220, 130, 0.75)";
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

    // --- 2. THREE.JS INITIALIZATION ---
    const canvas = document.getElementById("webgl-canvas");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0e1726); // Rich Dusk Horizon
    scene.fog = new THREE.FogExp2(0x0e1726, 0.0015);

    const camera = new THREE.PerspectiveCamera(54, window.innerWidth / window.innerHeight, 0.5, 4000);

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
    const initialT = parseFloat(urlParams.get("t") || "4.0");

    // Atmospheric Sky Dome
    const skyGeo = new THREE.SphereGeometry(3200, 24, 16);
    const skyMat = new THREE.MeshBasicMaterial({ color: 0x111c30, side: THREE.BackSide });
    const skyDome = new THREE.Mesh(skyGeo, skyMat);
    scene.add(skyDome);

    // Directional & Ambient Sun Lighting for Real Facade Depth
    const ambientLight = new THREE.AmbientLight(0xd4e4fc, 0.85);
    scene.add(ambientLight);

    const sunLight = new THREE.DirectionalLight(0xfff1db, 1.5);
    sunLight.position.set(350, 650, 280);
    scene.add(sunLight);

    const fillLight = new THREE.DirectionalLight(0x4070a0, 0.65);
    fillLight.position.set(-300, 250, -250);
    scene.add(fillLight);

    // --- 3. CAMPUS LAWN GROUND PLANE ---
    const groundGeo = new THREE.PlaneGeometry(6000, 6000);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x162c1d, // Vibrant campus grass green
      roughness: 0.95
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(2000, 0.0, -2500);
    scene.add(ground);

    // --- 4. REAL ASPHALT ROAD CORRIDORS WITH LANE MARKINGS ---
    const assets = window.CAMPUS_ASSETS || { buildings: [], roads: [] };
    const roadGroup = new THREE.Group();

    const asphaltMat = new THREE.MeshStandardMaterial({
      color: 0x22262e, // Crisp Dark Asphalt Gray
      roughness: 0.85,
      metalness: 0.15,
      side: THREE.DoubleSide
    });

    const curbMat = new THREE.MeshStandardMaterial({
      color: 0xdde3ea, // Clean White Concrete Curb
      roughness: 0.8,
      side: THREE.DoubleSide
    });

    const yellowCenterMat = new THREE.MeshBasicMaterial({
      color: 0xf59e0b, // Indian/Campus Yellow Centerline
      side: THREE.DoubleSide
    });

    assets.roads.forEach(r => {
      if (!r.points || r.points.length < 2) return;
      const pts = r.points;
      const roadW = 8.5; // Two wide vehicle lanes
      const halfW = roadW / 2.0;
      const curbW = 0.4;
      const centerW = 0.25;

      const asphaltVerts = [];
      const curbVerts = [];
      const centerVerts = [];

      for (let i = 0; i < pts.length - 1; i++) {
        const p1 = pts[i];
        const p2 = pts[i + 1];

        // 2D vector in XZ plane
        const dx = p2[0] - p1[0];
        const dz = - (p2[1] - p1[1]);
        const len = Math.hypot(dx, dz) || 1e-4;
        const nx = -dz / len;
        const nz = dx / len;

        // Asphalt corners (at y = 0.12)
        const x1L = p1[0] + nx * halfW;
        const z1L = -p1[1] + nz * halfW;
        const x1R = p1[0] - nx * halfW;
        const z1R = -p1[1] - nz * halfW;

        const x2L = p2[0] + nx * halfW;
        const z2L = -p2[1] + nz * halfW;
        const x2R = p2[0] - nx * halfW;
        const z2R = -p2[1] - nz * halfW;

        // Triangles with CCW winding: (1L, 2L, 1R) and (1R, 2L, 2R)
        asphaltVerts.push(
          x1L, 0.12, z1L,  x2L, 0.12, z2L,  x1R, 0.12, z1R,
          x1R, 0.12, z1R,  x2L, 0.12, z2L,  x2R, 0.12, z2R
        );

        // Left Curb (y = 0.14)
        const x1CL = p1[0] + nx * (halfW + curbW);
        const z1CL = -p1[1] + nz * (halfW + curbW);
        const x2CL = p2[0] + nx * (halfW + curbW);
        const z2CL = -p2[1] + nz * (halfW + curbW);
        curbVerts.push(
          x1CL, 0.14, z1CL,  x2CL, 0.14, z2CL,  x1L, 0.14, z1L,
          x1L, 0.14, z1L,   x2CL, 0.14, z2CL,  x2L, 0.14, z2L
        );

        // Right Curb (y = 0.14)
        const x1CR = p1[0] - nx * (halfW + curbW);
        const z1CR = -p1[1] - nz * (halfW + curbW);
        const x2CR = p2[0] - nx * (halfW + curbW);
        const z2CR = -p2[1] - nz * (halfW + curbW);
        curbVerts.push(
          x1R, 0.14, z1R,  x2R, 0.14, z2R,  x1CR, 0.14, z1CR,
          x1CR, 0.14, z1CR, x2R, 0.14, z2R,  x2CR, 0.14, z2CR
        );

        // Yellow Centerline (y = 0.15)
        const c1L = p1[0] + nx * (centerW / 2);
        const c1Z = -p1[1] + nz * (centerW / 2);
        const c1R = p1[0] - nx * (centerW / 2);
        const c1ZR = -p1[1] - nz * (centerW / 2);

        const c2L = p2[0] + nx * (centerW / 2);
        const c2Z = -p2[1] + nz * (centerW / 2);
        const c2R = p2[0] - nx * (centerW / 2);
        const c2ZR = -p2[1] - nz * (centerW / 2);

        centerVerts.push(
          c1L, 0.15, c1Z,  c2L, 0.15, c2Z,  c1R, 0.15, c1ZR,
          c1R, 0.15, c1ZR, c2L, 0.15, c2Z,  c2R, 0.15, c2ZR
        );
      }

      if (asphaltVerts.length > 0) {
        const ag = new THREE.BufferGeometry();
        ag.setAttribute("position", new THREE.Float32BufferAttribute(asphaltVerts, 3));
        ag.computeVertexNormals();
        roadGroup.add(new THREE.Mesh(ag, asphaltMat));

        const cg = new THREE.BufferGeometry();
        cg.setAttribute("position", new THREE.Float32BufferAttribute(curbVerts, 3));
        cg.computeVertexNormals();
        roadGroup.add(new THREE.Mesh(cg, curbMat));

        const cng = new THREE.BufferGeometry();
        cng.setAttribute("position", new THREE.Float32BufferAttribute(centerVerts, 3));
        cng.computeVertexNormals();
        roadGroup.add(new THREE.Mesh(cng, yellowCenterMat));
      }
    });
    scene.add(roadGroup);

    // --- 5. 3D EXTRUDED BUILDINGS WITH FACADES ---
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

        const pal = b.palette || "academic";
        const tex = windowTextures[pal] || windowTextures.academic;
        const facadeMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.65, metalness: 0.15 });
        buildingGroup.add(new THREE.Mesh(geo, facadeMat));

        // Roof Styles
        const cx = b.centroid[0];
        const cy = b.centroid[1];
        const roofMat = roofMaterials[pal];

        if (pal === "brick_red") {
          const roofGeo = new THREE.ConeGeometry(Math.max(6.0, h * 0.45), 3.5, 4);
          const roofMesh = new THREE.Mesh(roofGeo, roofMat);
          roofMesh.position.set(cx, h + 1.75, -cy);
          roofMesh.rotation.y = Math.PI / 4;
          buildingGroup.add(roofMesh);
        } else if (pal === "neoclassical" || b.height >= 20.0) {
          const tower = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 3.2, 5.0, 8), roofMat);
          tower.position.set(cx, h + 2.5, -cy);
          buildingGroup.add(tower);

          const cupola = new THREE.Mesh(new THREE.SphereGeometry(2.2, 12, 10), new THREE.MeshStandardMaterial({ color: 0x00f0ff, emissive: 0x006688 }));
          cupola.position.set(cx, h + 5.8, -cy);
          buildingGroup.add(cupola);
        }
      } catch (err) {}
    });
    scene.add(buildingGroup);

    // --- 6. RSU INFRASTRUCTURE TOWER MODEL ---
    function createRSUTower() {
      const g = new THREE.Group();
      const mastMat = new THREE.MeshStandardMaterial({ color: 0x374151, metalness: 0.9, roughness: 0.3 });

      // Concrete Foundation Base
      const base = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.4, 0.6, 8), new THREE.MeshStandardMaterial({ color: 0x9ca3af, roughness: 0.9 }));
      base.position.y = 0.3;
      g.add(base);

      // Steel Telecom Mast
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.38, 12.0, 10), mastMat);
      mast.position.y = 6.3;
      g.add(mast);

      // Crossbar Antenna Arm
      const crossbar = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.15, 0.15), mastMat);
      crossbar.position.y = 11.2;
      g.add(crossbar);

      // DSRC Transceiver Box
      const box = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.75, 0.35), new THREE.MeshStandardMaterial({ color: 0xf3f4f6, roughness: 0.3 }));
      box.position.set(0.65, 11.2, 0.1);
      g.add(box);

      // Status Blinker LED
      const led = new THREE.Mesh(new THREE.SphereGeometry(0.08, 8, 8), new THREE.MeshBasicMaterial({ color: 0x00ff88 }));
      led.position.set(0.65, 11.0, 0.3);
      g.add(led);

      // Radar Dome on Apex
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.65, 16, 12), new THREE.MeshStandardMaterial({ color: 0x00f0ff, emissive: 0x00aacc, emissiveIntensity: 0.85 }));
      dome.position.y = 12.5;
      g.add(dome);

      return g;
    }

    const teleData = window.TELEMETRY_DATA || { rsus: [], frames: [] };
    teleData.rsus.forEach(r => {
      const tower = createRSUTower();
      tower.position.set(r.x, 0, -r.y);
      scene.add(tower);
    });

    // --- 7. GENUINE CAR SILHOUETTE MODEL (CHASSIS, SLOPED GREENHOUSE, WHEELS, LIGHTS) ---
    function createRealisticCar(colorHex = 0x00ff88, isEgo = false) {
      const group = new THREE.Group();

      const bodyPaintMat = new THREE.MeshStandardMaterial({
        color: colorHex,
        roughness: 0.25,
        metalness: isEgo ? 0.75 : 0.4
      });
      const glassMat = new THREE.MeshStandardMaterial({
        color: 0x0f1c2e,
        roughness: 0.1,
        metalness: 0.8
      });
      const tireMat = new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.9 });
      const rimMat = new THREE.MeshStandardMaterial({ color: 0xd4d4d8, metalness: 0.9, roughness: 0.2 });

      // 1. Lower Aerodynamic Body (Chassis)
      const body = new THREE.Mesh(new THREE.BoxGeometry(2.05, 0.48, 4.3), bodyPaintMat);
      body.position.y = 0.52;
      group.add(body);

      // Front Hood Wedge
      const hood = new THREE.Mesh(new THREE.BoxGeometry(1.95, 0.18, 1.3), bodyPaintMat);
      hood.position.set(0, 0.65, -1.3);
      group.add(hood);

      // 2. Cabin / Greenhouse with Sloped Windshield
      const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.58, 2.3), glassMat);
      cabin.position.set(0, 1.05, 0.2);
      group.add(cabin);

      // Sloped Front Windshield
      const windshield = new THREE.Mesh(new THREE.BoxGeometry(1.68, 0.08, 0.8), glassMat);
      windshield.rotation.x = Math.PI / 4.8;
      windshield.position.set(0, 0.98, -0.95);
      group.add(windshield);

      // Painted Roof
      const roof = new THREE.Mesh(new THREE.BoxGeometry(1.58, 0.06, 1.7), bodyPaintMat);
      roof.position.set(0, 1.36, 0.2);
      group.add(roof);

      // 3. Side Mirrors
      const mirrorGeo = new THREE.BoxGeometry(0.24, 0.12, 0.14);
      const mLeft = new THREE.Mesh(mirrorGeo, bodyPaintMat);
      mLeft.position.set(-1.12, 0.92, -0.6);
      const mRight = new THREE.Mesh(mirrorGeo, bodyPaintMat);
      mRight.position.set(1.12, 0.92, -0.6);
      group.add(mLeft, mRight);

      // 4. 4 Articulated Wheels with Silver Rims
      const wheelPos = [
        [-1.06, 0.35, -1.35],
        [1.06, 0.35, -1.35],
        [-1.06, 0.35, 1.35],
        [1.06, 0.35, 1.35]
      ];

      wheelPos.forEach(([wx, wy, wz]) => {
        const wheelGroup = new THREE.Group();
        wheelGroup.position.set(wx, wy, wz);

        // Dark Tire
        const tire = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.26, 16), tireMat);
        tire.rotation.z = Math.PI / 2;
        wheelGroup.add(tire);

        // Silver Metallic Rim
        const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.23, 0.27, 12), rimMat);
        rim.rotation.z = Math.PI / 2;
        wheelGroup.add(rim);

        group.add(wheelGroup);
      });

      // 5. Dual Headlights
      const hlMat = new THREE.MeshStandardMaterial({ color: 0xf0f9ff, emissive: 0xe0f2fe, emissiveIntensity: 1.5 });
      const hlL = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.12, 0.08), hlMat);
      hlL.position.set(-0.72, 0.65, -2.16);
      const hlR = hlL.clone();
      hlR.position.x = 0.72;
      group.add(hlL, hlR);

      // 6. Glowing Red LED Taillight Lightbar
      const tlMat = new THREE.MeshStandardMaterial({ color: 0xff0033, emissive: 0xff0033, emissiveIntensity: 2.0 });
      const taillightBar = new THREE.Mesh(new THREE.BoxGeometry(1.85, 0.1, 0.08), tlMat);
      taillightBar.position.set(0, 0.72, 2.16);
      group.add(taillightBar);

      return group;
    }

    // --- 8. HUMANOID PEDESTRIAN MODEL ---
    function createHumanoidPedestrian() {
      const g = new THREE.Group();

      const jacketMat = new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.6 });
      const pantsMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.8 });
      const skinMat = new THREE.MeshStandardMaterial({ color: 0xfcd34d, roughness: 0.5 });

      // Torso / Jacket
      const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.16, 0.65, 8), jacketMat);
      torso.position.y = 1.05;
      g.add(torso);

      // Head
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.15, 10, 8), skinMat);
      head.position.y = 1.52;
      g.add(head);

      // Legs
      const legL = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.72, 6), pantsMat);
      legL.position.set(-0.1, 0.36, 0);
      const legR = legL.clone();
      legR.position.x = 0.1;
      g.add(legL, legR);

      return g;
    }

    // Create Ego CAV & Frustum
    const egoCar = createRealisticCar(0x00f0ff, true);
    scene.add(egoCar);

    // Subtle flat radar sweep on asphalt (Toggled OFF by default)
    const frustumGeo = new THREE.RingGeometry(2.0, 22.0, 24, 1, -Math.PI / 4, Math.PI / 2);
    frustumGeo.rotateX(-Math.PI / 2);
    const frustumMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.18, side: THREE.DoubleSide });
    const frustumMesh = new THREE.Mesh(frustumGeo, frustumMat);
    frustumMesh.position.set(0, 0.16, 0);
    frustumMesh.visible = false; // OFF BY DEFAULT per User Requirement
    egoCar.add(frustumMesh);

    function toggleFrustum() {
      frustumMesh.visible = !frustumMesh.visible;
      document.getElementById("btn-frustum").textContent = `📡 Sensor Cone: ${frustumMesh.visible ? 'ON' : 'OFF'}`;
      document.getElementById("btn-frustum").classList.toggle("active", frustumMesh.visible);
    }

    // Pools for Traffic & Pedestrians
    const trafficPool = new Map();
    const pedestrianPool = new Map();

    // --- 9. CAMERA CONTROLLER ---
    function setCamMode(mode) {
      currentCamMode = mode;
      document.querySelectorAll(".view-controls .btn").forEach(b => {
        if (b.id.startsWith("btn-cam-")) b.classList.remove("active");
      });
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
        // Direct, robust chase camera positioned behind vehicle along heading
        const camDist = 9.0;
        const camHeight = 3.6;

        camera.position.x = egoCar.position.x + Math.sin(yaw) * camDist;
        camera.position.z = egoCar.position.z + Math.cos(yaw) * camDist;
        camera.position.y = egoCar.position.y + camHeight;

        const lookX = egoCar.position.x - Math.sin(yaw) * 14.0;
        const lookZ = egoCar.position.z - Math.cos(yaw) * 14.0;
        camera.lookAt(lookX, egoCar.position.y + 1.2, lookZ);
      } else if (currentCamMode === "orbit") {
        controls.target.set(egoCar.position.x, egoCar.position.y + 1.5, egoCar.position.z);
        controls.update();
      } else if (currentCamMode === "cockpit") {
        camera.position.set(
          egoCar.position.x - Math.sin(yaw) * 0.2,
          egoCar.position.y + 1.15,
          egoCar.position.z - Math.cos(yaw) * 0.2
        );
        camera.lookAt(
          egoCar.position.x - Math.sin(yaw) * 25.0,
          egoCar.position.y + 1.0,
          egoCar.position.z - Math.cos(yaw) * 25.0
        );
      } else if (currentCamMode === "top") {
        camera.position.set(egoCar.position.x, egoCar.position.y + 160.0, egoCar.position.z);
        camera.lookAt(egoCar.position.x, 0, egoCar.position.z);
      }
    }

    // --- 10. SIMULATION PLAYBACK ---
    const frames = teleData.frames || [];
    let currentFrameIdx = 0;
    let isPlaying = false; // Paused at initial frame for crisp inspection

    function updateSimulation(frameIdx) {
      if (!frames || frames.length === 0) return;
      const f = frames[Math.min(frameIdx, frames.length - 1)];
      if (!f) return;

      document.getElementById("time-display").textContent = f.t.toFixed(1) + "s";
      document.getElementById("scrubber").value = frameIdx;

      // Update Ego Vehicle
      if (f.ego) {
        egoCar.position.set(f.ego.x, 0, -f.ego.y);
        egoCar.rotation.y = - (f.ego.heading * Math.PI / 180);

        document.getElementById("speed-kmh").textContent = (f.ego.speed * 3.6).toFixed(1) + " KM/H";
        document.getElementById("stat-pos").textContent = `${f.ego.x.toFixed(1)}, ${f.ego.y.toFixed(1)}`;
        document.getElementById("stat-heading").textContent = `${f.ego.heading.toFixed(1)}°`;
      }

      // Update NPC Traffic
      const activeVehIds = new Set();
      (f.traffic || []).forEach(v => {
        activeVehIds.add(v.id);
        let mesh = trafficPool.get(v.id);
        if (!mesh) {
          // Proper car model for NPC (Amber orange)
          mesh = createRealisticCar(0xf59e0b, false);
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

      // Update Pedestrians
      const activePedIds = new Set();
      (f.pedestrians || []).forEach(p => {
        activePedIds.add(p.id);
        let mesh = pedestrianPool.get(p.id);
        if (!mesh) {
          mesh = createHumanoidPedestrian();
          scene.add(mesh);
          pedestrianPool.set(p.id, mesh);
        }
        mesh.position.set(p.x, 0, -p.y);
        mesh.rotation.y = - (p.heading * Math.PI / 180);
        mesh.visible = true;
      });

      pedestrianPool.forEach((mesh, pid) => {
        if (!activePedIds.has(pid)) mesh.visible = false;
      });
    }

    function togglePlay() {
      isPlaying = !isPlaying;
      document.getElementById("btn-play").textContent = isPlaying ? "⏸️ Pause" : "▶️ Play";
    }

    function onScrub(val) {
      currentFrameIdx = parseInt(val);
      updateSimulation(currentFrameIdx);
    }

    // Initialize at requested timestamp
    const startFrame = Math.min(frames.length - 1, Math.max(0, Math.round(initialT * 10)));
    currentFrameIdx = startFrame;
    updateSimulation(startFrame);
    setCamMode(currentCamMode);

    if (currentCamMode === "orbit") {
      const e = frames[startFrame]?.ego || { x: 2069, y: 3113, heading: 35.8 };
      camera.position.set(e.x + 45.0, 32.0, -e.y + 45.0);
      controls.target.set(e.x, 2.0, -e.y);
      controls.update();
    }

    function animate() {
      requestAnimationFrame(animate);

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
    f.write(html_code)

print("Perfect visualizer generated successfully!")

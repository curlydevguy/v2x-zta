import re

path = "/home/manpreetchaudhary/iitr-v2x-prototype/web/iitr_3d_visualizer.html"
with open(path, "r") as f:
    html = f.read()

# 1. Add CSS for Live Message Log and Speed Controls
extra_css = """
    /* Speed Control Buttons */
    .speed-btn-group {
      display: flex;
      gap: 4px;
      margin-left: 8px;
    }
    .speed-btn {
      background: rgba(255,255,255,0.08);
      border: 1px solid rgba(255,255,255,0.15);
      color: var(--text-dim);
      padding: 4px 8px;
      border-radius: 6px;
      font-size: 11px;
      cursor: pointer;
      font-family: var(--font-mono);
      font-weight: bold;
    }
    .speed-btn.active {
      background: var(--accent-cyan);
      color: #060911;
      border-color: var(--accent-cyan);
    }

    /* Live V2X Log Container */
    .log-container {
      max-height: 180px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 6px;
      scrollbar-width: thin;
      scrollbar-color: var(--accent-cyan) rgba(0,0,0,0.3);
    }
    .log-card {
      background: rgba(15, 23, 42, 0.7);
      border-left: 3px solid var(--accent-cyan);
      border-radius: 6px;
      padding: 6px 10px;
      font-size: 11px;
      animation: fadeIn 0.25s ease-out;
    }
    .log-card.allow { border-left-color: var(--accent-green); }
    .log-card.revoke { border-left-color: var(--accent-red); background: rgba(255, 0, 85, 0.12); }
    .log-card.flag { border-left-color: var(--accent-yellow); }
    .log-header {
      display: flex;
      justify-content: space-between;
      font-weight: 700;
      margin-bottom: 2px;
    }
    .log-body {
      color: var(--text-dim);
      font-size: 10px;
      font-family: var(--font-mono);
    }
    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(-4px); }
      to { opacity: 1; transform: translateY(0); }
    }
"""

html = html.replace("</style>", extra_css + "\n  </style>")

# 2. Update Playback bar with Speed Control buttons
playback_find = '<button class="btn" id="btn-play" onclick="togglePlay()">⏸️ Pause</button>'
playback_replace = """<button class="btn" id="btn-play" onclick="togglePlay()">⏸️ Pause</button>
    <div class="speed-btn-group">
      <button class="speed-btn active" id="spd-05" onclick="setSpeed(0.5)">0.5x (Slow)</button>
      <button class="speed-btn" id="spd-10" onclick="setSpeed(1.0)">1.0x</button>
      <button class="speed-btn" id="spd-20" onclick="setSpeed(2.0)">2.0x</button>
    </div>"""

html = html.replace(playback_find, playback_replace)

# 3. Add Live V2X Communication Feed into Right HUD
hud_right_find = """      <div class="stat-row">
        <span>Slow-Path LLM:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">JSON Contract Ready</span>
      </div>
    </div>
  </div>"""

hud_right_replace = """      <div class="stat-row">
        <span>Slow-Path LLM:</span>
        <span class="stat-val" style="color: var(--accent-cyan);">JSON Contract Ready</span>
      </div>
    </div>

    <!-- Live V2X Message Feed -->
    <div class="card" style="margin-top: 10px;">
      <div class="card-title">
        <span>Live V2X Packet Feed</span>
        <span style="color: var(--accent-green); font-size: 10px;" id="comm-status">🟢 ACTIVE DIALOGUE</span>
      </div>
      <div class="log-container" id="log-container">
        <!-- Live communication cards dynamically inserted here -->
      </div>
    </div>
  </div>"""

html = html.replace(hud_right_find, hud_right_replace)

# 4. Add V2X Transmission Beams, Radio Waves, and Slow Deliberate Pacing to JavaScript
js_additions = """
    // --- V2X WIRELESS BEAMS & ACTIVE DIALOGUE SYSTEM ---
    let playbackSpeed = 0.5; // Deliberate, smooth, unhurried pace per user requirement
    function setSpeed(spd) {
      playbackSpeed = spd;
      document.querySelectorAll(".speed-btn").forEach(b => b.classList.remove("active"));
      if (spd === 0.5) document.getElementById("spd-05")?.classList.add("active");
      else if (spd === 1.0) document.getElementById("spd-10")?.classList.add("active");
      else if (spd === 2.0) document.getElementById("spd-20")?.classList.add("active");
    }

    // 12 Recyclable Laser Beams & Flying Data Packets
    const v2xBeams = [];
    const beamGeo = new THREE.CylinderGeometry(0.06, 0.06, 1.0, 8);
    const packetGeo = new THREE.SphereGeometry(0.22, 10, 8);

    for (let i = 0; i < 16; i++) {
      const bMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.0 });
      const bMesh = new THREE.Mesh(beamGeo, bMat);
      bMesh.visible = false;
      scene.add(bMesh);

      const pMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.0 });
      const pMesh = new THREE.Mesh(packetGeo, pMat);
      pMesh.visible = false;
      scene.add(pMesh);

      v2xBeams.push({
        beamMesh: bMesh, beamMat: bMat,
        packetMesh: pMesh, packetMat: pMat,
        active: false,
        from: new THREE.Vector3(),
        to: new THREE.Vector3(),
        progress: 0,
        life: 0,
        maxLife: 0.75
      });
    }

    function emitV2XBeam(fromPos, toPos, colorHex = 0x00f0ff) {
      const b = v2xBeams.find(item => !item.active);
      if (!b) return;
      b.active = true;
      b.progress = 0;
      b.life = 0;
      b.from.copy(fromPos);
      b.to.copy(toPos);
      b.beamMat.color.setHex(colorHex);
      b.packetMat.color.setHex(colorHex);
      b.beamMesh.visible = true;
      b.packetMesh.visible = true;
      b.beamMat.opacity = 0.85;
      b.packetMat.opacity = 1.0;
    }

    function updateV2XBeams(dt) {
      v2xBeams.forEach(b => {
        if (!b.active) return;
        b.life += dt;
        b.progress += dt * 1.6; // Smooth packet travel speed

        if (b.life >= b.maxLife || b.progress >= 1.0) {
          b.active = false;
          b.beamMesh.visible = false;
          b.packetMesh.visible = false;
        } else {
          const mid = new THREE.Vector3().addVectors(b.from, b.to).multiplyScalar(0.5);
          const dist = b.from.distanceTo(b.to);
          b.beamMesh.position.copy(mid);
          b.beamMesh.scale.set(1, dist, 1);
          b.beamMesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3().subVectors(b.to, b.from).normalize());

          const curPos = new THREE.Vector3().lerpVectors(b.from, b.to, b.progress);
          b.packetMesh.position.copy(curPos);

          const fade = 1.0 - (b.life / b.maxLife);
          b.beamMat.opacity = fade * 0.85;
          b.packetMat.opacity = fade;
        }
      });
    }

    // Expanding Radio Rings from RSU Dome and Ego Antenna
    const radioRings = [];
    for (let r = 0; r < 4; r++) {
      const ringGeo = new THREE.RingGeometry(0.5, 0.7, 32);
      const ringMat = new THREE.MeshBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.0, side: THREE.DoubleSide });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      ringMesh.rotation.x = -Math.PI / 2;
      ringMesh.visible = false;
      scene.add(ringMesh);
      radioRings.push({ mesh: ringMesh, mat: ringMat, scale: 1.0, active: false, maxScale: 35.0 });
    }

    function pulseRadioRing(centerPos, colorHex = 0x00f0ff) {
      const r = radioRings.find(item => !item.active);
      if (!r) return;
      r.active = true;
      r.scale = 1.0;
      r.mesh.position.copy(centerPos);
      r.mesh.position.y = 0.2;
      r.mesh.visible = true;
      r.mat.color.setHex(colorHex);
      r.mat.opacity = 0.6;
    }

    function updateRadioRings(dt) {
      radioRings.forEach(r => {
        if (!r.active) return;
        r.scale += dt * 18.0;
        r.mesh.scale.set(r.scale, r.scale, r.scale);
        r.mat.opacity = Math.max(0.0, 0.6 * (1.0 - r.scale / r.maxScale));
        if (r.scale >= r.maxScale) {
          r.active = false;
          r.mesh.visible = false;
        }
      });
    }

    // Append to Live Log Feed
    const logContainer = document.getElementById("log-container");
    function appendCommLog(type, sender, receiver, info, verdict = "allow") {
      if (!logContainer) return;
      const card = document.createElement("div");
      card.className = "log-card " + verdict.toLowerCase();
      card.innerHTML = `
        <div class="log-header">
          <span>[${type}] ${sender} &rarr; ${receiver}</span>
          <span style="color: ${verdict === 'allow' ? 'var(--accent-green)' : (verdict === 'revoke' ? 'var(--accent-red)' : 'var(--accent-yellow)')};">${verdict.toUpperCase()}</span>
        </div>
        <div class="log-body">${info}</div>
      `;
      logContainer.insertBefore(card, logContainer.firstChild);
      while (logContainer.children.length > 5) {
        logContainer.removeChild(logContainer.lastChild);
      }
    }

    // Dialogue Event Sequencer (Ego converses with Lead Car, Pedestrian, and RSU)
    let lastCommEmit = 0;
"""

# Replace the animate function with delta-time based smooth slow playback and comm beam updates
old_anim = """    function animate() {
      requestAnimationFrame(animate);

      if (isPlaying) {
        currentFrameIdx = (currentFrameIdx + 1) % frames.length;
        updateSimulation(currentFrameIdx);
      }

      updateCamera();
      renderer.render(scene, camera);
    }
    requestAnimationFrame(animate);"""

new_anim = js_additions + """
    let lastNow = performance.now();
    let simAccumulator = 0;

    function animate(now) {
      requestAnimationFrame(animate);

      const dt = Math.min(0.1, (now - lastNow) / 1000.0);
      lastNow = now;

      // Controlled, unhurried simulation step advance
      if (isPlaying && frames.length > 0) {
        simAccumulator += dt * playbackSpeed;
        while (simAccumulator >= 0.1) {
          currentFrameIdx = (currentFrameIdx + 1) % frames.length;
          updateSimulation(currentFrameIdx);
          simAccumulator -= 0.1;
        }
      }

      // Visual communication beams & radio wave pulses
      if (now - lastCommEmit >= 850) { // Every 0.85s, active dialogue exchange
        lastCommEmit = now;
        const egoPos = egoCar.position.clone().add(new THREE.Vector3(0, 1.2, 0));

        // 1. Dialogue with Lead Vehicle (V2V CAM / DENM)
        const leadMesh = trafficPool.get("npc_lead_01");
        if (leadMesh && leadMesh.visible) {
          const leadPos = leadMesh.position.clone().add(new THREE.Vector3(0, 1.2, 0));
          emitV2XBeam(leadPos, egoPos, 0x00f0ff);
          appendCommLog("V2V CAM", "Lead Car (npc_01)", "Ego CAV", "Speed: 12.0 m/s | Decel: 0.1 m/s² | Trust: 1.00", "allow");
        }

        // 2. Dialogue with Pedestrian (V2P BSM Crosswalk Beacon)
        const pedMesh = pedestrianPool.get("ped_corridor_01");
        if (pedMesh && pedMesh.visible) {
          const pedPos = pedMesh.position.clone().add(new THREE.Vector3(0, 1.4, 0));
          emitV2XBeam(pedPos, egoPos, 0x38bdf8);
          appendCommLog("V2P BSM", "Pedestrian (ped_01)", "Ego CAV", "VRU Crosswalk Proximity Beacon (Active Sidewalk)", "allow");
        }

        // 3. Dialogue with RSU Tower (V2I SPaT Green Wave Broadcast)
        const rsuTowerPos = new THREE.Vector3(2088.0, 11.2, -3118.0);
        emitV2XBeam(rsuTowerPos, egoPos, 0x00ff88);
        pulseRadioRing(new THREE.Vector3(2088.0, 0, -3118.0), 0x00ff88);
        appendCommLog("V2I SPaT", "RSU-04 Civil Dept", "Ego CAV", "Signal Phase: GREEN | GLOSA Speed: 50 km/h (Verified ✓)", "allow");
      }

      updateV2XBeams(dt);
      updateRadioRings(dt);
      updateCamera();
      renderer.render(scene, camera);
    }
    requestAnimationFrame(animate);"""

html = html.replace(old_anim, new_anim)

with open(path, "w") as f:
    f.write(html)

print("Added V2X communication dialogue, beams, and slow playback successfully!")

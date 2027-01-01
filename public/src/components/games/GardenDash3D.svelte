<script>
  /* ============================================================
     GARDEN DASH 3D — porch-to-garden-bed endless runner.
     three.js island: low-poly runner, 3 lanes, jump/dodge hazards,
     collectibles with streak multiplier, flamingo judge, 3 lives,
     localStorage top-5. Hydrated on scroll; degrades without JS
     (title screen + controls text render server-side).
     ============================================================ */
  import { onMount } from 'svelte';
  import {
    Scene, PerspectiveCamera, WebGLRenderer, Group, Mesh,
    BoxGeometry, CylinderGeometry, ConeGeometry, SphereGeometry, PlaneGeometry,
    MeshLambertMaterial, MeshBasicMaterial, Fog,
    HemisphereLight, DirectionalLight, MathUtils,
  } from 'three';

  const LANES = [-2.2, 0, 2.2];
  const CHUNK_LEN = 14;
  const N_CHUNKS = 8;
  const SLOTS = [-4.5, 0, 4.5]; // entity slots within a chunk (local z)
  const SPEED0 = 9, SPEEDMAX = 24, RAMP = 0.18;
  const GRAV = -18, JUMP_V = 7.2;
  const HS_KEY = 'garden-dash-3d-scores';
  const MEDALS = [
    { at: 6000, m: '🥇' },
    { at: 3000, m: '🥈' },
    { at: 1200, m: '🥉' },
  ];
  const FLOWERS = [0xd94f3a, 0xe0a33f, 0xc95577, 0xe8e2d2, 0x9b6fb0];

  // --- reactive UI state -------------------------------------
  let phase = $state('title'); // title | playing | over
  let score = $state(0);
  let lives = $state(3);
  let mult = $state(1);
  let toast = $state('');
  let scores = $state([]);
  let runMedal = $state('');
  let stageEl = $state(null);

  let toastTimer = null;

  // --- pure helpers -------------------------------------------
  function medalFor(s) {
    for (const m of MEDALS) if (s >= m.at) return m.m;
    return '';
  }
  function loadScores() {
    try {
      const raw = JSON.parse(localStorage.getItem(HS_KEY) || '[]');
      return Array.isArray(raw) ? raw.slice(0, 5) : [];
    } catch { return []; }
  }
  function rand(a, b) { return a + Math.random() * (b - a); }
  function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

  // --- game core (built in onMount) ---------------------------
  const G = {
    renderer: null, scene: null, camera: null, clock: null, raf: 0,
    player: null, hipL: null, hipR: null, armL: null, armR: null,
    chunks: [], farCenter: 0,
    pools: { sprinkler: [], mouse: [], flamingo: [], tomato: [], carrot: [], zucchini: [] },
    clouds: [],
    geos: {}, mats: new Map(), basicMats: new Map(),
    lane: 1, py: 0, vy: 0, invuln: 0, shakeT: 0,
    tPlay: 0, speed: SPEED0, streak: 0, score: 0, aliveLives: 3,
    reduced: false, mq: null, hudT: 0, ro: null, disposed: false,
  };

  function matL(hex) {
    if (!G.mats.has(hex)) G.mats.set(hex, new MeshLambertMaterial({ color: hex }));
    return G.mats.get(hex);
  }
  function matB(hex, opacity) {
    const key = hex + '|' + opacity;
    if (!G.basicMats.has(key)) {
      G.basicMats.set(key, new MeshBasicMaterial({ color: hex, transparent: opacity < 1, opacity }));
    }
    return G.basicMats.get(key);
  }
  function box(w, h, d, m) { const x = new Mesh(G.geos.box, m); x.scale.set(w, h, d); return x; }
  function sph(r, m) { const x = new Mesh(G.geos.sph, m); x.scale.setScalar(r); return x; }
  function cyl(rt, rb, h, m) { const x = new Mesh(G.geos.cyl, m); x.scale.set(rt, h, rb); return x; }

  // --- entity builders -----------------------------------------
  function buildSprinkler() {
    const g = new Group();
    const base = cyl(0.34, 0.4, 0.16, matL(0x8a8f98)); base.position.y = 0.08;
    const post = cyl(0.05, 0.05, 0.5, matL(0x9aa0a8)); post.position.y = 0.38;
    const head = cyl(0.13, 0.13, 0.1, matL(0x7fb2d9)); head.position.y = 0.64;
    const water = cyl(0.6, 0.6, 0.02, matB(0x7fb2d9, 0.35)); water.position.y = 0.03;
    g.add(base, post, head, water);
    g.userData = { kind: 'hazard', clearH: 0.55 };
    return g;
  }
  function buildMouse() {
    const g = new Group();
    const body = box(0.5, 0.24, 0.34, matL(0x6d6577)); body.position.y = 0.14;
    const head = box(0.2, 0.18, 0.2, matL(0x7d7587)); head.position.set(0.3, 0.16, 0);
    const earL = sph(0.07, matL(0xb9a8b5)); earL.position.set(0.28, 0.3, 0.09);
    const earR = sph(0.07, matL(0xb9a8b5)); earR.position.set(0.28, 0.3, -0.09);
    const tail = box(0.22, 0.03, 0.03, matL(0xb9a8b5)); tail.position.set(-0.34, 0.18, 0);
    g.add(body, head, earL, earR, tail);
    g.userData = { kind: 'hazard', clearH: 0.34 };
    return g;
  }
  function buildFlamingo() {
    const g = new Group();
    const legL = cyl(0.03, 0.03, 0.5, matL(0xb4552d)); legL.position.set(0.1, 0.25, 0);
    const legR = cyl(0.03, 0.03, 0.5, matL(0xb4552d)); legR.position.set(-0.1, 0.25, 0);
    const body = sph(0.34, matL(0xef7d8d)); body.scale.set(1, 0.82, 0.85); body.position.y = 0.66;
    const wing = sph(0.2, matL(0xe06a7c)); wing.position.set(-0.18, 0.66, 0);
    const neck = cyl(0.045, 0.045, 0.52, matL(0xef7d8d)); neck.position.set(0.12, 1.06, 0); neck.rotation.z = -0.18;
    const head = sph(0.11, matL(0xef7d8d)); head.position.set(0.2, 1.32, 0);
    const beak = new Mesh(G.geos.cone, matL(0xd98e4a));
    beak.scale.set(0.06, 0.2, 0.06); beak.position.set(0.32, 1.28, 0); beak.rotation.z = -1.4;
    g.add(legL, legR, body, wing, neck, head, beak);
    g.userData = { kind: 'hazard', clearH: 1.5 };
    return g;
  }
  function buildTomato() {
    const g = new Group();
    const body = sph(0.26, matL(0xd94f3a)); body.position.y = 0.5;
    const stem = new Mesh(G.geos.cone, matL(0x6f9350));
    stem.scale.set(0.06, 0.14, 0.06); stem.position.y = 0.8;
    g.add(body, stem);
    g.userData = { kind: 'veg' };
    return g;
  }
  function buildCarrot() {
    const g = new Group();
    const body = new Mesh(G.geos.cone, matL(0xe07b3f));
    body.scale.set(0.15, 0.55, 0.15); body.position.y = 0.45; body.rotation.x = Math.PI;
    const leaf = box(0.05, 0.22, 0.05, matL(0x6f9350)); leaf.position.y = 0.82;
    const leaf2 = box(0.05, 0.18, 0.05, matL(0x7ea356)); leaf2.position.set(0.08, 0.78, 0.05);
    g.add(body, leaf, leaf2);
    g.userData = { kind: 'veg' };
    return g;
  }
  function buildZucchini() {
    const g = new Group();
    const body = cyl(0.14, 0.14, 0.6, matL(0x6f9b4f)); body.position.y = 0.5; body.rotation.z = 0.35;
    const tip = sph(0.09, matL(0x5d8a42)); tip.position.set(0.12, 0.78, 0);
    g.add(body, tip);
    g.userData = { kind: 'veg' };
    return g;
  }
  const BUILDERS = { sprinkler: buildSprinkler, mouse: buildMouse, flamingo: buildFlamingo, tomato: buildTomato, carrot: buildCarrot, zucchini: buildZucchini };

  function takeEntity(type) {
    const pool = G.pools[type];
    if (pool.length) return pool.pop();
    const g = BUILDERS[type]();
    G.scene.add(g);
    return g;
  }
  function releaseEntity(chunk) {
    for (const e of chunk.ents) {
      e.visible = true;
      G.scene.add(e); // reparent to scene root (pooled)
      G.pools[e.userData.type].push(e);
    }
    chunk.ents = [];
  }

  // --- chunk construction ---------------------------------------
  function buildChunk() {
    const chunk = new Group();
    // lane strips (dirt path)
    for (let i = 0; i < 3; i++) {
      const strip = new Mesh(G.geos.lane, matL(0xc08a5c));
      strip.rotation.x = -Math.PI / 2;
      strip.position.set(LANES[i], 0, 0);
      chunk.add(strip);
    }
    // grass borders
    for (const sx of [-1, 1]) {
      const border = new Mesh(G.geos.border, matL(0x7ea356));
      border.rotation.x = -Math.PI / 2;
      border.position.set(sx * 5.0, -0.01, 0);
      chunk.add(border);
      // fence: rail + posts
      const rail = box(0.08, 0.08, CHUNK_LEN, matL(0xa8896a));
      rail.position.set(sx * 5.6, 0.62, 0);
      chunk.add(rail);
      for (let p = 0; p < 7; p++) {
        const post = box(0.12, 0.9, 0.12, matL(0x9c7f60));
        post.position.set(sx * 5.6, 0.45, -6.5 + p * 2.2);
        chunk.add(post);
      }
    }
    chunk.ents = [];
    chunk.decor = [];
    G.scene.add(chunk);
    return chunk;
  }

  function addDecor(chunk) {
    for (const sx of [-1, 1]) {
      for (let f = 0; f < 2; f++) {
        const fg = new Group();
        const bed = box(0.85, 0.3, 0.85, matL(0x8a6a4c)); bed.position.y = 0.15;
        fg.add(bed);
        for (let i = 0; i < 3; i++) {
          const fl = sph(0.14, matL(pick(FLOWERS)));
          fl.position.set(rand(-0.28, 0.28), 0.38, rand(-0.28, 0.28));
          fg.add(fl);
        }
        fg.position.set(sx * 4.55, 0, rand(-6, 6));
        chunk.add(fg);
        chunk.decor.push(fg);
      }
    }
  }

  function fillChunk(chunk, d) {
    addDecor(chunk);
    let prevHazardLane = -1;
    for (let s = 0; s < 3; s++) {
      const r = Math.random();
      if (r < 0.3 + 0.28 * d) {
        // hazard slot
        let type;
        const hr = Math.random();
        if (d > 0.35 && hr < 0.16) type = 'flamingo';
        else type = hr < 0.5 ? 'sprinkler' : 'mouse';
        let lane = Math.floor(rand(0, 3));
        if (lane === prevHazardLane) lane = (lane + 1 + Math.floor(rand(0, 2))) % 3;
        prevHazardLane = lane;
        spawnEnt(chunk, type, lane, SLOTS[s]);
      } else if (r < 0.78) {
        // collectible slot — 40% continues the previous lane for trails
        const lane = Math.random() < 0.4 && prevHazardLane >= 0
          ? prevHazardLane
          : Math.floor(rand(0, 3));
        spawnEnt(chunk, pick(['tomato', 'carrot', 'zucchini']), lane, SLOTS[s]);
      }
    }
  }

  function spawnEnt(chunk, type, lane, z) {
    const group = takeEntity(type);
    group.userData.type = type;
    group.userData.lane = lane;
    group.userData.laneX = LANES[lane];
    group.userData.z = z;
    group.userData.done = false;
    group.userData.hitFlag = false;
    group.userData.hopT = rand(0.8, 1.6);
    group.position.set(LANES[lane], 0, z);
    chunk.add(group);
    chunk.ents.push(group);
  }

  function recycle(chunk) {
    releaseEntity(chunk);
    G.farCenter -= CHUNK_LEN;
    chunk.position.z = G.farCenter;
    fillChunk(chunk, difficulty());
  }
  function difficulty() {
    return Math.min(1, G.score / 1400);
  }

  // --- player -----------------------------------------------------
  function buildPlayer() {
    const p = new Group();
    const torso = box(0.5, 0.62, 0.36, matL(0xb4552d)); torso.position.y = 0.95;
    const head = sph(0.24, matL(0xe9b98d)); head.position.y = 1.5;
    const hair = box(0.44, 0.16, 0.42, matL(0x4a3226)); hair.position.y = 1.66;
    p.add(torso, head, hair);
    // hips + legs (run cycle pivots at hip)
    const hipL = new Group(); hipL.position.set(0.14, 0.62, 0);
    const legL = box(0.15, 0.55, 0.15, matL(0x55704a)); legL.position.y = -0.28;
    const shoeL = box(0.17, 0.12, 0.24, matL(0x3d2b20)); shoeL.position.set(0, -0.56, 0.04);
    hipL.add(legL, shoeL);
    const hipR = new Group(); hipR.position.set(-0.14, 0.62, 0);
    const legR = box(0.15, 0.55, 0.15, matL(0x55704a)); legR.position.y = -0.28;
    const shoeR = box(0.17, 0.12, 0.24, matL(0x3d2b20)); shoeR.position.set(0, -0.56, 0.04);
    hipR.add(legR, shoeR);
    // shoulders + arms
    const armL = new Group(); armL.position.set(0.33, 1.22, 0);
    const armM = box(0.12, 0.5, 0.12, matL(0xb4552d)); armM.position.y = -0.25;
    armL.add(armM);
    const armR = new Group(); armR.position.set(-0.33, 1.22, 0);
    const armM2 = box(0.12, 0.5, 0.12, matL(0xb4552d)); armM2.position.y = -0.25;
    armR.add(armM2);
    p.add(hipL, hipR, armL, armR);
    p.position.set(0, 0, 0);
    G.scene.add(p);
    G.player = p; G.hipL = hipL; G.hipR = hipR; G.armL = armL; G.armR = armR;
  }

  function buildClouds() {
    for (let i = 0; i < 4; i++) {
      const c = new Group();
      for (let b = 0; b < 3; b++) {
        const puff = box(rand(1.2, 2.2), 0.55, rand(0.7, 1.1), matL(0xfff6e8));
        puff.position.set(rand(-0.9, 0.9), rand(-0.15, 0.15), rand(-0.3, 0.3));
        c.add(puff);
      }
      c.position.set(rand(-11, 11), rand(6.5, 9), rand(-58, -34));
      G.scene.add(c);
      G.clouds.push(c);
    }
  }

  // --- input ----------------------------------------------------------
  function moveLane(dir) {
    if (phase !== 'playing') return;
    G.lane = MathUtils.clamp(G.lane + dir, 0, 2);
  }
  function jump() {
    if (phase !== 'playing') return;
    if (G.py <= 0.01 && G.vy === 0) { G.vy = JUMP_V; }
  }
  function start() {
    phase = 'playing';
    G.tPlay = 0; G.speed = SPEED0; G.score = 0; G.streak = 0;
    G.aliveLives = 3; G.invuln = 0; G.shakeT = 0;
    G.lane = 1; G.py = 0; G.vy = 0;
    lives = 3; mult = 1; score = 0;
    // reset chunks
    G.farCenter = -7 - CHUNK_LEN * (N_CHUNKS - 1);
    for (let i = 0; i < G.chunks.length; i++) {
      const chunk = G.chunks[i];
      releaseEntity(chunk);
      for (const d of chunk.decor) chunk.remove(d);
      chunk.decor = [];
      chunk.position.z = -7 - CHUNK_LEN * i;
      fillChunk(chunk, 0);
    }
    showToast('GO!');
  }
  function gameOver() {
    phase = 'over';
    const s = Math.floor(G.score);
    runMedal = medalFor(s);
    const list = loadScores();
    list.push({ score: s, medal: runMedal, when: new Date().toISOString().slice(0, 10) });
    list.sort((a, b) => b.score - a.score);
    scores = list.slice(0, 5);
    try { localStorage.setItem(HS_KEY, JSON.stringify(scores)); } catch { /* private mode */ }
  }
  function showToast(txt) {
    toast = txt;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast = ''; }, 1800);
  }

  // --- simulation ------------------------------------------------------
  function collect(e) {
    e.userData.done = true;
    e.visible = false;
    G.streak += 1;
    mult = Math.min(5, 1 + Math.floor(G.streak / 4));
    G.score += 10 * mult;
  }
  function hitHazard(e) {
    e.userData.done = true;
    e.userData.hitFlag = true;
    e.visible = false;
    G.streak = 0;
    mult = 1;
    G.aliveLives -= 1;
    lives = G.aliveLives;
    G.invuln = 1.6;
    if (!G.reduced) G.shakeT = 0.3;
    if (G.aliveLives <= 0) { gameOver(); }
    else { showToast('OUCH — ' + G.aliveLives + ' LEFT'); }
  }

  function stepWorld(dt) {
    G.tPlay += dt;
    G.speed = Math.min(SPEEDMAX, SPEED0 + G.tPlay * RAMP);
    const dz = G.speed * dt;
    G.score += dz;

    for (const chunk of G.chunks) {
      chunk.position.z += dz;
      if (chunk.position.z + CHUNK_LEN / 2 > 10) recycle(chunk);
    }

    const px = G.player.position.x;
    for (const chunk of G.chunks) {
      for (const e of chunk.ents) {
        const u = e.userData;
        const wz = chunk.position.z + u.z;
        // per-type animation
        if (u.clearH === 1.5) {
          // flamingo: hop lanes when far away
          if (wz < -6) {
            u.hopT -= dt;
            if (u.hopT <= 0) {
              u.hopT = rand(1.1, 2.0);
              u.lane = MathUtils.clamp(u.lane + (Math.random() < 0.5 ? -1 : 1), 0, 2);
              u.laneX = LANES[u.lane];
            }
          }
          e.position.x = MathUtils.lerp(e.position.x, u.laneX, Math.min(1, dt * 2.2));
        } else if (u.kind === 'veg') {
          e.position.y = Math.sin(G.tPlay * 3 + u.z) * 0.07;
          e.rotation.y += 2.2 * dt;
        } else if (u.clearH === 0.34) {
          // mouse scurry
          e.position.x = u.laneX + Math.sin(G.tPlay * 9 + u.z) * 0.14;
        }
        // collision / judge pass
        if (!u.done) {
          if (Math.abs(wz) < 0.85 && Math.abs(u.laneX - px) < 1.15) {
            if (u.kind === 'veg') collect(e);
            else if (G.py < u.clearH && G.invuln <= 0) hitHazard(e);
          }
          if (wz > 0.9) {
            u.done = true;
            if (u.clearH === 1.5 && !u.hitFlag && G.streak >= 3) {
              G.score += 100;
              showToast('THE JUDGE APPROVES +100');
            }
          }
        }
      }
    }

    // player lane + jump
    G.player.position.x = MathUtils.lerp(G.player.position.x, LANES[G.lane], Math.min(1, dt * 12));
    if (G.vy !== 0 || G.py > 0) {
      G.py += G.vy * dt;
      G.vy += GRAV * dt;
      if (G.py <= 0) { G.py = 0; G.vy = 0; }
    }
    G.player.position.y = G.py;
    // run cycle
    const swing = phase === 'playing' ? Math.sin(G.tPlay * 11) : Math.sin(G.tPlay * 2) * 0.15;
    G.hipL.rotation.x = swing * 0.55;
    G.hipR.rotation.x = -swing * 0.55;
    G.armL.rotation.x = -swing * 0.5;
    G.armR.rotation.x = swing * 0.5;
    // invulnerability blink
    if (G.invuln > 0) {
      G.invuln -= dt;
      G.player.visible = !G.reduced || (G.tPlay * 8) % 2 > 0.5;
      if (G.invuln <= 0) G.player.visible = true;
    }
  }

  // --- mount ----------------------------------------------------------------
  function onKey(e) {
    if (phase === 'playing') {
      if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') { moveLane(-1); e.preventDefault(); }
      else if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') { moveLane(1); e.preventDefault(); }
      else if (e.key === 'ArrowUp' || e.key === ' ' || e.key === 'w' || e.key === 'W') { jump(); e.preventDefault(); }
    } else if (e.key === ' ' || e.key === 'Enter') {
      if (e.target.closest?.('button')) return; // a focused button activates itself
      start(); e.preventDefault();
    }
  }

  onMount(() => {
    scores = loadScores();
    G.geos.box = new BoxGeometry(1, 1, 1);
    G.geos.sph = new SphereGeometry(1, 10, 8);
    G.geos.cyl = new CylinderGeometry(1, 1, 1, 10);
    G.geos.cone = new ConeGeometry(1, 1, 10);
    G.geos.lane = new PlaneGeometry(2.2, CHUNK_LEN);
    G.geos.border = new PlaneGeometry(3.4, CHUNK_LEN);

    G.scene = new Scene();
    G.scene.fog = new Fog(0xf2cda2, 34, 80);
    G.camera = new PerspectiveCamera(58, 1, 0.1, 120);
    G.camera.position.set(0, 3.4, 7.6);
    G.camera.lookAt(0, 1.1, -6);

    const hemi = new HemisphereLight(0xffe9c9, 0x7ea356, 1.0);
    const sun = new DirectionalLight(0xffd9a0, 1.3);
    sun.position.set(6, 12, 5);
    G.scene.add(hemi, sun);

    try {
      G.renderer = new WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      // no WebGL — the title screen stays as the fallback
      return;
    }
    G.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    stageEl.insertBefore(G.renderer.domElement, stageEl.firstChild);

    buildPlayer();
    buildClouds();
    G.farCenter = -7 - CHUNK_LEN * (N_CHUNKS - 1);
    for (let i = 0; i < N_CHUNKS; i++) {
      const chunk = buildChunk();
      chunk.position.z = -7 - CHUNK_LEN * i;
      fillChunk(chunk, 0);
      G.chunks.push(chunk);
    }

    // reduced motion
    G.mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    G.reduced = G.mq.matches;
    const onMQ = (ev) => { G.reduced = ev.matches; };
    G.mq.addEventListener('change', onMQ);

    // input
    window.addEventListener('keydown', onKey);
    let tX = 0, tY = 0, tT = 0, moved = false;
    const onPD = (e) => {
      if (e.target.closest?.('button')) return; // pad/overlay buttons handle themselves
      tX = e.clientX; tY = e.clientY; tT = performance.now(); moved = false;
    };
    const onPM = (e) => {
      if (Math.abs(e.clientX - tX) > 12 || Math.abs(e.clientY - tY) > 12) moved = true;
    };
    const onPU = (e) => {
      if (e.target.closest?.('button')) return;
      const dx = e.clientX - tX, dy = e.clientY - tY;
      if (Math.abs(dx) > 30 && Math.abs(dx) >= Math.abs(dy)) {
        moveLane(dx > 0 ? 1 : -1);
      } else if (!moved && performance.now() - tT < 350) {
        if (phase === 'playing') jump();
        else start();
      }
    };
    stageEl.addEventListener('pointerdown', onPD);
    stageEl.addEventListener('pointermove', onPM);
    stageEl.addEventListener('pointerup', onPU);

    // resize
    const size = () => {
      const w = stageEl.clientWidth, h = stageEl.clientHeight;
      if (!w || !h) return;
      G.renderer.setSize(w, h, false);
      G.camera.aspect = w / h;
      G.camera.updateProjectionMatrix();
    };
    size();
    G.ro = new ResizeObserver(size);
    G.ro.observe(stageEl);

    // loop
    G.clock = { last: performance.now() };
    const frame = () => {
      if (G.disposed) return;
      G.raf = requestAnimationFrame(frame);
      const now = performance.now();
      const dt = Math.min((now - G.clock.last) / 1000, 0.05);
      G.clock.last = now;
      // clouds drift (skip under reduced motion)
      if (!G.reduced) {
        for (const c of G.clouds) {
          c.position.x += 0.35 * dt;
          if (c.position.x > 14) c.position.x = -14;
        }
      }
      if (phase === 'playing') stepWorld(dt);
      // camera bob + shake
      let cy = 3.4;
      if (phase === 'playing' && !G.reduced) cy += Math.sin(G.tPlay * 9) * 0.045;
      let cx = 0;
      if (G.shakeT > 0 && !G.reduced) {
        G.shakeT -= dt;
        cx = (Math.random() - 0.5) * 0.22 * (G.shakeT / 0.3);
      }
      G.camera.position.set(cx, cy, 7.6);
      G.camera.lookAt(cx * 0.5, 1.1, -6);
      G.renderer.render(G.scene, G.camera);
      // HUD throttle (~8 Hz)
      G.hudT += dt;
      if (G.hudT > 0.12) { G.hudT = 0; score = Math.floor(G.score); }
    };
    frame();

    return onDestroy2(onMQ, onPD, onPM, onPU);
  });

  function onDestroy2(onMQ, onPD, onPM, onPU) {
    return () => {
      G.disposed = true;
      cancelAnimationFrame(G.raf);
      if (toastTimer) clearTimeout(toastTimer);
      window.removeEventListener('keydown', onKey);
      stageEl.removeEventListener('pointerdown', onPD);
      stageEl.removeEventListener('pointermove', onPM);
      stageEl.removeEventListener('pointerup', onPU);
      G.mq.removeEventListener('change', onMQ);
      G.ro.disconnect();
      for (const g of Object.values(G.geos)) g.dispose();
      for (const m of G.mats.values()) m.dispose();
      for (const m of G.basicMats.values()) m.dispose();
      G.renderer.dispose();
      G.renderer.domElement.remove();
    };
  }
</script>

<div class="gd">
  <div class="stage" bind:this={stageEl}>
    <div class="hud">
      <span class="hud-score">SCORE {score}</span>
      <span class="hud-right">
        <span class="hud-mult">&times;{mult}</span>
        <span class="hud-lives" aria-label={`${lives} lives remaining`}>{'♥'.repeat(lives)}</span>
      </span>
    </div>
    <div class="toast" aria-live="polite">{toast}</div>

    {#if phase === 'title'}
      <div class="overlay" role="region" aria-label="Start screen">
        <h2 class="ov-title">GARDEN DASH 3D</h2>
        <p class="ov-sub">
          Dash the fence line from the porch to the garden beds. Grab the harvest,
          jump the sprinklers, dodge the mice — and the flamingo judges your streak.
        </p>
        <p class="ov-keys">← → / A D lanes · ↑ / Space jump · touch: swipe lanes, tap to jump</p>
        <button class="ov-btn" onclick={start}>&#9654; START</button>
      </div>
    {:else if phase === 'over'}
      <div class="overlay" role="region" aria-label="Score screen">
        <h2 class="ov-title">GARDEN OVER</h2>
        <p class="ov-score">{score} pts {runMedal}</p>
        {#if scores.length}
          <ol class="hs">
            {#each scores as s, i}
              <li>
                <span class="hs-rank">#{i + 1}</span>
                <span class="hs-score">{s.score}</span>
                <span class="hs-medal">{s.medal}</span>
                <span class="hs-when">{s.when}</span>
              </li>
            {/each}
          </ol>
        {/if}
        <button class="ov-btn" onclick={start}>&#8635; PLAY AGAIN</button>
      </div>
    {/if}

    <div class="pad">
      <button onclick={() => moveLane(-1)} aria-label="Move one lane left">&#9664;</button>
      <button onclick={jump} aria-label="Jump">&#10514;</button>
      <button onclick={() => moveLane(1)} aria-label="Move one lane right">&#9654;</button>
    </div>
  </div>
  <p class="sr">
    Garden Dash 3D: a three-lane runner from the porch to the garden beds. Collect
    tomatoes, carrots and zucchini for a streak multiplier; jump sprinklers and mice;
    three lives; the flamingo approves your streak. High scores stay on this device.
  </p>
</div>

<style>
  .gd { position: relative; }

  .stage {
    position: relative;
    height: clamp(320px, 52vw, 460px);
    border-radius: var(--radius);
    overflow: hidden;
    background: linear-gradient(180deg, #7fb0d8 0%, #b8d8c8 42%, #f6cf9d 74%, #f0b98a 100%);
    touch-action: pan-y;
    user-select: none;
    -webkit-user-select: none;
  }
  .stage :global(canvas) {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
  }

  /* HUD */
  .hud {
    position: absolute;
    top: 0.7rem;
    left: 0.9rem;
    right: 0.9rem;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    pointer-events: none;
    font-family: 'VT323', ui-monospace, monospace;
    font-size: 1.35rem;
    color: #f7f1e4;
    text-shadow: 0 1px 0 rgba(0, 0, 0, 0.45), 0 0 10px rgba(0, 0, 0, 0.25);
    z-index: 3;
  }
  .hud-right { display: flex; gap: 0.9rem; align-items: baseline; }
  .hud-mult { color: #ffd9a0; }
  .hud-lives { color: #e2593c; letter-spacing: 0.15em; }

  .toast {
    position: absolute;
    top: 3.2rem;
    left: 50%;
    transform: translateX(-50%);
    z-index: 3;
    pointer-events: none;
    font-family: 'Press Start 2P', 'VT323', monospace;
    font-size: clamp(0.55rem, 1.6vw, 0.8rem);
    color: #fff3d9;
    background: rgba(23, 20, 31, 0.72);
    border: 1px solid rgba(255, 217, 160, 0.5);
    border-radius: var(--radius);
    padding: 0.45rem 0.8rem;
    white-space: nowrap;
    animation: toast-in 160ms ease-out;
  }
  .toast:empty { display: none; }
  @keyframes toast-in {
    from { opacity: 0; transform: translateX(-50%) translateY(-6px); }
    to { opacity: 1; transform: translateX(-50%) translateY(0); }
  }

  /* Overlays (title / game-over) */
  .overlay {
    position: absolute;
    inset: 0;
    z-index: 4;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 0.6rem;
    padding: 1.25rem;
    text-align: center;
    background: rgba(23, 20, 31, 0.55);
    backdrop-filter: blur(2px);
  }
  .ov-title {
    margin: 0;
    font-family: 'Press Start 2P', 'VT323', monospace;
    font-size: clamp(0.95rem, 3.4vw, 1.6rem);
    color: #f2ecdc;
    text-shadow: 0 0 16px rgba(224, 106, 74, 0.6);
    letter-spacing: 0.06em;
  }
  .ov-sub {
    margin: 0;
    max-width: 46ch;
    font-family: 'VT323', ui-monospace, monospace;
    font-size: 1.2rem;
    line-height: 1.35;
    color: #e8dfc9;
  }
  .ov-keys {
    margin: 0;
    font-family: 'VT323', ui-monospace, monospace;
    font-size: 1.05rem;
    color: #cfc6b4;
  }
  .ov-score {
    margin: 0;
    font-family: 'Press Start 2P', monospace;
    font-size: clamp(0.8rem, 2.6vw, 1.2rem);
    color: #ffd9a0;
  }
  .hs {
    margin: 0;
    padding: 0;
    list-style: none;
    font-family: 'VT323', ui-monospace, monospace;
    font-size: 1.15rem;
    color: #e8dfc9;
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
  }
  .hs-rank { color: #9a8f78; margin-right: 0.5rem; }
  .hs-score { color: #ffd9a0; }
  .hs-medal { margin-left: 0.4rem; }
  .hs-when { margin-left: 0.6rem; color: #9a8f78; font-size: 0.95rem; }
  .ov-btn {
    margin-top: 0.4rem;
    padding: 0.6rem 1.3rem;
    font-family: 'Press Start 2P', monospace;
    font-size: clamp(0.6rem, 1.8vw, 0.8rem);
    color: #17141f;
    background: #ffd9a0;
    border: 2px solid #b4552d;
    border-radius: var(--radius);
    cursor: pointer;
    box-shadow: 0 4px 0 #b4552d;
    transition: transform 90ms ease, box-shadow 90ms ease;
  }
  .ov-btn:hover { background: #ffe4b8; }
  .ov-btn:active { transform: translateY(3px); box-shadow: 0 1px 0 #b4552d; }

  /* Touch pad — coarse pointers / small screens */
  .pad {
    position: absolute;
    bottom: 0.8rem;
    left: 50%;
    transform: translateX(-50%);
    z-index: 3;
    display: none;
    gap: 0.7rem;
  }
  .pad button {
    width: 3.2rem;
    height: 3.2rem;
    font-size: 1.2rem;
    color: #f7f1e4;
    background: rgba(23, 20, 31, 0.66);
    border: 1px solid rgba(255, 217, 160, 0.45);
    border-radius: 50%;
    cursor: pointer;
    touch-action: manipulation;
  }
  .pad button:active { background: rgba(180, 85, 45, 0.7); }
  @media (pointer: coarse), (max-width: 640px) {
    .pad { display: flex; }
  }

  .sr {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
    border: 0;
  }

  @media (prefers-reduced-motion: reduce) {
    .toast { animation: none; }
    .ov-btn { transition: none; }
  }
</style>
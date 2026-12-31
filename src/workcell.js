/* Two-link analytic inverse kinematics on a rotating base, with a level vacuum tool.
   Distances are metres. The supported tote follows the tool only while attached. */
(function () {
  'use strict';
  const PI = Math.PI,
    L1 = 1.65,
    L2 = 1.55,
    shoulder = 1.12,
    tool = 0.62,
    top = 0.88;
  const radius = Math.hypot(1.65, 1.8),
    sweep = Math.atan2(1.65, 1.8);
  const clamp = (n) => Math.min(1, Math.max(0, n));
  function ease(v, from, to) {
    const t = clamp((v - from) / (to - from));
    return t * t * t * (10 - 15 * t + 6 * t * t);
  }
  function pose(t, reverse = false) {
    const move = ease(t, 0.32, 0.66),
      angle = PI / 2 + (reverse ? -1 : 1) * sweep * (1 - 2 * move);
    const y =
      top +
      tool +
      0.93 * (1 - ease(t, 0, 0.14) + ease(t, 0.19, 0.32) - ease(t, 0.69, 0.82) + ease(t, 0.86, 1));
    const dy = y - shoulder;
    const elbow = -Math.acos((radius * radius + dy * dy - L1 * L1 - L2 * L2) / (2 * L1 * L2));
    const upper = Math.atan2(dy, radius) - Math.atan2(L2 * Math.sin(elbow), L1 + L2 * Math.cos(elbow));
    return {
      upper,
      elbow,
      angle,
      y,
      gripped: t >= 0.16 && t < 0.84,
      box: t > 0.16 && t < 0.84 ? y - tool : top,
      x: radius * Math.cos(angle),
      z: radius * Math.sin(angle) - 0.8,
    };
  }
  if (typeof module === 'object') module.exports = { pose };
  if (typeof window === 'undefined') return;
  function threeView(host) {
    const T = window.THREE;
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2', { antialias: true });
    if (!gl) return fallbackView(host);
    const renderer = new T.WebGLRenderer({ canvas, context: gl, antialias: true });
    renderer.setPixelRatio(Math.min(2, devicePixelRatio));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    host.append(canvas);
    const scene = new T.Scene(),
      camera = new T.PerspectiveCamera(34, 1, 0.05, 90);
    scene.background = new T.Color(0x171c23);
    scene.fog = new T.FogExp2(0x1b222b, 0.047);
    const group = (parent, x = 0, y = 0, z = 0) => {
      const object = new T.Group();
      parent.add(object);
      object.position.set(x, y, z);
      return object;
    };
    const material = (color, metalness = 0.28, roughness = 0.42) =>
      new T.MeshStandardMaterial({ color, metalness, roughness });
    const iron = material(0x303641, 0.64),
      black = material(0x14181d),
      gray = material(0x8993a1, 0.55),
      ivory = material(0xf1eee9),
      orange = material(0xff5610, 0.22, 0.3),
      rubber = material(0x080a0b),
      blue = material(0x16849b, 0.16),
      bright = material(0x39bdd0),
      yellow = material(0xffad25);
    const lamp = new T.MeshBasicMaterial({ color: 0x7dfada });
    function mesh(parent, geo, mat, x, y, z) {
      const o = new T.Mesh(geo, mat);
      o.position.set(x, y, z);
      parent.add(o);
      o.castShadow = true;
      o.receiveShadow = true;
      return o;
    }
    const block = (p, m, w, h, d, x, y, z) => mesh(p, new T.BoxGeometry(w, h, d), m, x, y, z);
    const cylinder = (p, m, r, h, x, y, z, rt = r) =>
      mesh(p, new T.CylinderGeometry(rt, r, h, 40), m, x, y, z);
    function axle(p, m, r, d, x, y, z) {
      const a = cylinder(p, m, r, d, x, y, z);
      a.rotation.x = PI / 2;
      return a;
    }
    function bolts(p, r, z, n = 8) {
      for (let i = 0; i < n; i++)
        axle(p, gray, 0.019, 0.018, r * Math.sin((i * PI * 2) / n), r * Math.cos((i * PI * 2) / n), z);
    }
    function joint(p, r, d) {
      axle(p, orange, r, d, 0, 0, 0);
      for (const side of [-1, 1]) {
        axle(p, black, r * 0.84, 0.05, 0, 0, (side * d) / 2);
        axle(p, iron, r * 0.63, 0.073, 0, 0, (side * d) / 2);
        axle(p, gray, r * 0.33, 0.085, 0, 0, (side * d) / 2);
        bolts(p, r * 0.74, side * (d / 2 + 0.03));
      }
    }
    function link(p, length, r, depth) {
      const body = cylinder(p, orange, r, length, length / 2, 0, 0, r * 0.72);
      body.rotation.z = -PI / 2;
      for (const side of [-1, 1]) {
        block(p, orange, length * 0.76, r * 1.45, depth, length * 0.47, 0, 0);
        block(p, iron, length * 0.44, 0.065, 0.014, length * 0.48, -0.025, side * (depth / 2 + 0.005));
        block(p, ivory, length * 0.18, 0.064, 0.016, length * 0.38, -0.025, side * (depth / 2 + 0.006));
        for (let i = 0; i < 4; i++)
          block(
            p,
            black,
            0.02,
            0.06,
            0.018,
            length * 0.53 + i * 0.041,
            -0.025,
            side * (depth / 2 + 0.01),
          );
      }
      const points = [
        [0, r * 0.75, 0],
        [0.1, r + 0.12, 0],
        [length * 0.44, r + 0.08, 0],
        [length * 0.85, r + 0.055, 0],
        [length, r * 0.7, 0],
      ];
      mesh(
        p,
        new T.TubeGeometry(
          new T.CatmullRomCurve3(points.map((v) => new T.Vector3(...v))),
          32,
          0.038,
          10,
          false,
        ),
        rubber,
        0,
        0,
        0,
      );
      block(p, iron, 0.056, 0.14, 0.115, length * 0.43, r + 0.048, 0);
    }
    const floor = block(scene, material(0x343b46, 0.14, 0.68), 42, 0.04, 42, 0, -0.03, 0);
    floor.castShadow = false;
    const grid = new T.GridHelper(32, 32, 0x48525c, 0x424b54);
    grid.position.y = -0.004;
    scene.add(grid);
    for (const k of [-1, 1]) {
      block(scene, yellow, 0.038, 0.004, 5.7, 2.94 * k, 0, 0);
      block(scene, yellow, 5.92, 0.004, 0.038, 0, 0, 2.84 * k);
      const stand = group(scene, k * 1.65, 0, 1);
      for (const side of [-1, 1]) {
        block(stand, iron, 0.09, 0.16, 2.4, side * 0.52, 0.305, 0);
        block(stand, gray, 0.04, 0.03, 2.4, side * 0.52, 0.389, 0);
        for (const z of [-0.96, 0.96]) block(stand, iron, 0.1, 0.3, 0.13, side * 0.52, 0.15, z);
      }
      for (let j = -7; j <= 7; j++)
        cylinder(stand, j % 2 ? gray : iron, 0.071, 0.96, 0, 0.349, j * 0.158).rotation.z = PI / 2;
      block(stand, black, 0.94, 0.16, 0.08, 0, 0.27, 1.15);
      block(stand, k === 1 ? lamp : yellow, 0.4, 0.032, 0.01, 0, 0.29, 1.192);
    }
    for (let x = -10; x <= 10; x += 2) {
      block(scene, iron, 0.065, 2.4, 0.065, x, 1.2, -4);
      for (let j = 0; j < 10; j++) block(scene, black, 0.01, 1.85, 0.012, x + j * 0.2, 1.2, -4);
    }
    for (const y of [0.28, 2.14]) block(scene, iron, 24, 0.05, 0.05, 0, y, -4);
    const payload = group(scene);
    block(payload, blue, 0.77, 0.42, 0.6, 0, -0.24, 0);
    block(payload, bright, 0.8, 0.055, 0.63, 0, -0.0275, 0);
    for (const side of [-1, 1]) {
      block(payload, iron, 0.18, 0.05, 0.012, 0, -0.115, side * 0.303);
      for (let j = -3; j <= 3; j++)
        block(payload, blue, 0.018, 0.23, 0.02, j * 0.105, -0.31, side * 0.3);
    }
    block(payload, ivory, 0.215, 0.115, 0.018, 0.16, -0.25, 0.315);
    for (let j = 0; j < 10; j++)
      block(payload, black, 0.005 + (j % 3) * 0.003, 0.078, 0.005, 0.081 + j * 0.017, -0.25, 0.326);
    const base = group(scene, 0, 0, -0.8);
    block(base, iron, 1.12, 0.13, 1.12, 0, 0.065, 0);
    for (let i = 0; i < 8; i++)
      cylinder(
        base,
        gray,
        0.035,
        0.04,
        0.49 * Math.cos((i * PI) / 4),
        0.14,
        0.49 * Math.sin((i * PI) / 4),
      );
    cylinder(base, black, 0.49, 0.13, 0, 0.195, 0);
    cylinder(base, orange, 0.46, 0.47, 0, 0.495, 0, 0.35);
    cylinder(base, iron, 0.37, 0.095, 0, 0.75, 0);
    const turret = group(base);
    block(turret, orange, 0.51, 0.35, 0.53, 0, 0.945, 0);
    const upper = group(turret, 0, shoulder),
      fore = group(upper, L1),
      wrist = group(fore, L2);
    joint(upper, 0.34, 0.6);
    link(upper, L1, 0.24, 0.376);
    joint(fore, 0.265, 0.5);
    link(fore, L2, 0.18, 0.31);
    joint(wrist, 0.18, 0.36);
    cylinder(wrist, iron, 0.116, 0.18, 0, -0.205, 0);
    cylinder(wrist, gray, 0.1, 0.095, 0, -0.335, 0);
    cylinder(wrist, black, 0.125, 0.07, 0, -0.39, 0);
    cylinder(wrist, lamp, 0.127, 0.022, 0, -0.404, 0);
    block(wrist, iron, 0.35, 0.07, 0.285, 0, -0.456, 0);
    for (const x of [-0.115, 0.115])
      for (const z of [-0.085, 0.085]) {
        cylinder(wrist, gray, 0.023, 0.09, x, -0.531, z);
        cylinder(wrist, rubber, 0.061, 0.05, x, -0.595, z, 0.028);
      }
    const marker = block(scene, material(0xec4b29), 1.03, 0.025, 1.03, 1.65, 0.44, 1);
    scene.add(new T.HemisphereLight(0xe7f2ff, 0x888ba1, 1.55));
    const key = new T.DirectionalLight(0xfff2df, 3.4);
    key.position.set(3, 7, 4);
    key.castShadow = true;
    Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 0.1, far: 18 });
    key.shadow.mapSize.set(1536, 1536);
    key.shadow.normalBias = 0.012;
    scene.add(key);
    const rim = new T.DirectionalLight(0xa3d9ff, 3.1);
    rim.position.set(-4, 4, -5);
    scene.add(rim);
    const front = new T.DirectionalLight(0xffe7ce, 1.1);
    front.position.set(-4, 1, 2);
    scene.add(front);
    let az = 0.27,
      alt = 0.4,
      last;
    canvas.onpointerdown = (e) => {
      last = [e.clientX, e.clientY];
      canvas.setPointerCapture(e.pointerId);
    };
    canvas.onpointerup = canvas.onpointercancel = () => {
      last = null;
    };
    canvas.onpointermove = (e) => {
      if (!last) return;
      az -= (e.clientX - last[0]) * 0.009;
      alt = Math.max(0.13, Math.min(1.25, alt + (e.clientY - last[1]) * 0.007));
      last = [e.clientX, e.clientY];
      render();
    };
    function render() {
      const d = Math.max(7.9, 10.1 / camera.aspect);
      camera.position.set(
        d * Math.sin(az) * Math.cos(alt),
        1.43 + d * Math.sin(alt),
        d * Math.cos(az) * Math.cos(alt),
      );
      camera.lookAt(0, 1.38, 0.13);
      renderer.render(scene, camera);
    }
    const resize = new ResizeObserver(() => {
      const w = host.clientWidth,
        h = host.clientHeight;
      if (!w || !h) return;
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      render();
    });
    resize.observe(host);
    return {
      update(p, blocked, reverse) {
        turret.rotation.y = -p.angle;
        upper.rotation.z = p.upper;
        fore.rotation.z = p.elbow;
        wrist.rotation.z = -p.upper - p.elbow;
        payload.position.set(p.x, p.box, p.z);
        marker.position.x = reverse ? -1.65 : 1.65;
        marker.visible = blocked;
        lamp.color.set(blocked ? 0xff4733 : p.gripped ? 0x76ffcc : 0x74ccff);
        render();
      },
      close() {
        resize.disconnect();
        scene.traverse((o) => {
          o.geometry?.dispose();
          o.material?.dispose();
        });
        renderer.dispose();
      },
    };
  }
  function fallbackView(host) {
    host.innerHTML = '<canvas width="1140" height="780"></canvas>';
    const ctx = host.firstChild.getContext('2d');
    function line(x, y, u, v, c, d) {
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(u, v);
      ctx.strokeStyle = c;
      ctx.lineWidth = d;
      ctx.lineCap = 'round';
      ctx.stroke();
    }
    return {
      update(p, blocked, reverse) {
        ctx.clearRect(0, 0, 1140, 780);
        ctx.fillStyle = '#b3bcc7';
        ctx.font = '24px sans-serif';
        ctx.fillText('Front view · WebGL unavailable', 30, 48);
        const x = 570 + p.x * 220,
          y = 700 - p.y * 180;
        const u = 570 + Math.cos(p.angle) * Math.cos(p.upper) * L1 * 220,
          v = 700 - (shoulder + Math.sin(p.upper) * L1) * 180;
        line(570, 695, 570, 500, '#56626e', 103);
        line(570, 500, u, v, '#ff702a', 67);
        line(u, v, x, y, '#fe8c34', 54);
        for (const [a, b] of [
          [570, 500],
          [u, v],
          [x, y],
        ])
          line(a, b, a, b, '#101315', 51);
        line(x, y, x, y + 110, '#a7b1c5', 22);
        for (const k of [-1, 1])
          line(
            480 + k * 363,
            645,
            660 + k * 363,
            645,
            blocked && k === (reverse ? -1 : 1) ? '#ff4a32' : '#626b76',
            42,
          );
        ctx.fillStyle = '#20b5c8';
        ctx.fillRect(x - 80, 700 - p.box * 180, 160, 83);
      },
      close() {},
    };
  }
  window.kineticWorkcell = (reduced, icon) => {
    const el = (id) => document.getElementById('ka-' + id);
    const view = threeView(el('viewport'));
    const phases = [
      [0.14, 'Approach', 'Align the tool above the tote and descend with the wrist level.'],
      [0.19, 'Confirm grip', 'The simulated vacuum switch must confirm contact before lift.'],
      [0.32, 'Lift', 'Clear the rollers before turning the base.'],
      [0.66, 'Transfer', 'The tool follows a circular path at constant height.'],
      [0.69, 'Check destination', 'Check that the receiving position is clear before lowering.'],
      [0.82, 'Lower', 'Keep the tool level and decelerate as the tote meets the rollers.'],
      [0.86, 'Release', 'Release the simulated grip after the receiver supports the tote.'],
      [
        2,
        'Retract',
        'Leave the tote in place and lift the tool clear. The next trip reverses direction.',
      ],
    ];
    let t = 0,
      reverse = false,
      playing = !reduced,
      frame,
      last = 0,
      phase = '',
      blocked = false;
    function draw() {
      const hold = blocked && t >= 0.66;
      if (hold) {
        t = 0.66;
        playing = false;
      }
      const [, headline, body] = phases.find(([end]) => t < end);
      const name = hold ? 'Transfer held' : headline;
      if (phase !== name) {
        phase = name;
        el('phase').textContent = name;
        el('explain').textContent = hold
          ? 'The destination is occupied. Clear the obstruction and press Play to continue.'
          : body;
      }
      el('seek').value = Math.round(t * 1000);
      el('play').disabled = hold;
      if (el('play').dataset.running !== String(playing)) {
        el('play').dataset.running = String(playing);
        el('play').innerHTML = playing ? icon('pause') + 'Pause' : icon('play') + 'Play';
      }
      view.update(pose(t, reverse), blocked, reverse);
    }
    function tick(now) {
      if (!playing) return;
      t += last ? Math.min(100, now - last) / 9500 : 0;
      last = now;
      if (t >= 1) {
        t = 0;
        reverse = !reverse;
      }
      draw();
      if (playing) frame = requestAnimationFrame(tick);
    }
    function start() {
      cancelAnimationFrame(frame);
      last = 0;
      draw();
      if (playing) frame = requestAnimationFrame(tick);
    }
    el('play').onclick = () => {
      playing = !playing;
      start();
    };
    el('seek').oninput = (e) => {
      playing = false;
      t = +e.target.value / 1000;
      start();
    };
    el('reset').onclick = () => {
      t = 0;
      reverse = false;
      playing = false;
      start();
    };
    el('block').onchange = (e) => {
      blocked = e.target.checked;
      if (blocked && t > 0.66) {
        t = 0;
        reverse = false;
      }
      el('fault').textContent = blocked
        ? 'Obstruction active. The arm will hold above the receiver.'
        : '';
      start();
    };
    start();
    return () => {
      cancelAnimationFrame(frame);
      view.close();
    };
  };
})();

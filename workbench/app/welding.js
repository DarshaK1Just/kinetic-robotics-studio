import { mountArm, swapModel } from './robot-models';
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export function welding(scene) {
  const pi = Math.PI;
  const metal = (color, metalness = 0.55, roughness = 0.35) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const orange = metal(0xff5809, 0.26, 0.26),
    graphite = metal(0x303137),
    rubber = metal(0x111215, 0.05, 0.58);
  const steel = metal(0xaeb6bf, 0.71, 0.27),
    alloy = metal(0x545d69),
    copper = metal(0xd69761),
    yellow = metal(0xf2a429, 0.2);
  const white = new T.MeshBasicMaterial({ color: 0xecf6ff });
  function add(p, o, x = 0, y = 0, z = 0) {
    p.add(o);
    o.position.set(x, y, z);
    return o;
  }
  const joint = (p, ...pos) => add(p, new T.Group(), ...pos);
  function shape(p, geo, m, ...pos) {
    const o = add(p, new T.Mesh(geo, m), ...pos);
    o.castShadow = o.receiveShadow = true;
    return o;
  }
  const box = (p, m, x, y, z, w, h, d, r = 0) =>
    shape(p, r ? new RoundedBoxGeometry(w, h, d, 3, r) : new T.BoxGeometry(w, h, d), m, x, y, z);
  const cyl = (p, m, x, y, z, r, h, rt = r, n = 48) =>
    shape(p, new T.CylinderGeometry(rt, r, h, n), m, x, y, z);
  function axle(p, m, z, r, d, n) {
    const o = cyl(p, m, 0, 0, z, r, d, r, n);
    o.rotation.x = pi / 2;
    return o;
  }
  function hose(p, points, r, m = rubber) {
    return shape(
      p,
      new T.TubeGeometry(new T.CatmullRomCurve3(points.map((v) => new T.Vector3(...v))), 36, r, 10, false),
      m,
    );
  }
  const floor = box(scene, metal(0x292d34, 0.23, 0.68), 0, -0.081, 0, 48, 0.16, 48);
  floor.castShadow = false;
  for (let j = -6; j <= 6; j++) {
    box(scene, rubber, j * 1.8, 0, 0, 0.009, 0.002, 22);
    box(scene, rubber, 0, 0, j * 1.8, 22, 0.002, 0.009);
  }
  for (const side of [-1, 1]) {
    box(scene, yellow, 0, 0.003, side * 1.66, 5, 0.005, 0.044);
    box(scene, yellow, side * 2.5, 0.003, 0, 0.044, 0.005, 3.36);
  }
  const cell = joint(scene);
  cell.userData.keep = true;
  // Weld curtains, frame, extraction trunk and light battens.
  for (let i = -6; i <= 6; i++) {
    const x = i * 1.24;
    box(cell, graphite, x, 2.3, -4, 1.235, 4.6, 0.12);
    box(cell, rubber, x - 0.59, 2.3, -3.89, 0.07, 4.6, 0.14);
    for (const h of [0.32, 1.72, 3.02]) box(cell, alloy, x, h, -3.91, 1.2, 0.033, 0.055);
    if (i % 2 === 0) {
      box(cell, graphite, x, 2.67, -3.8, 0.99, 0.115, 0.19);
      box(cell, white, x, 2.67, -3.695, 0.91, 0.036, 0.025);
    }
  }
  for (const h of [2.11, 2.22, 3.45]) box(cell, alloy, 0, h, -3.69, 18, 0.054, 0.061);
  for (const x of [-3.45, 3.45]) {
    box(cell, graphite, x, 0.86, -2.32, 1.1, 1.72, 0.73, 0.032);
    box(cell, alloy, x, 0.88, -1.93, 1, 1.54, 0.032);
    for (let j = 0; j < 7; j++) box(cell, rubber, x, 1.38 - j * 0.05, -1.9, 0.57, 0.024, 0.04);
    box(cell, yellow, x + 0.31, 0.92, -1.89, 0.13, 0.12, 0.045);
  }
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = shadowCanvas.height = 128;
  const paint = shadowCanvas.getContext('2d'),
    fade = paint.createRadialGradient(64, 64, 0, 64, 64, 64);
  fade.addColorStop(0, '#000e');
  fade.addColorStop(0.48, '#0008');
  fade.addColorStop(1, '#0000');
  paint.fillStyle = fade;
  paint.fillRect(0, 0, 128, 128);
  const shade = new T.MeshBasicMaterial({
    map: new T.CanvasTexture(shadowCanvas),
    transparent: true,
    depthWrite: false,
  });
  function shadow(x, z, w, d) {
    const o = add(scene, new T.Mesh(new T.PlaneGeometry(w, d), shade), x, 0.006, z);
    o.rotation.x = -pi / 2;
  }
  shadow(-1, 0, 2.45, 2.45);
  shadow(1, 0, 3.2, 2.25);
  for (const x of [0.15, 1.85]) for (const z of [-0.46, 0.46]) shadow(x, z, 0.6, 0.6);
  const base = joint(scene, -1.0, 0, 0);
  box(base, graphite, 0, 0.074, 0, 1.03, 0.148, 1.03, 0.04);
  for (let i = 0; i < 8; i++)
    cyl(
      base,
      steel,
      0.44 * Math.cos((i * pi) / 4),
      0.16,
      0.44 * Math.sin((i * pi) / 4),
      0.036,
      0.042,
      0.036,
      6,
    );
  cyl(base, rubber, 0, 0.196, 0, 0.437, 0.102);
  cyl(base, orange, 0, 0.365, 0, 0.419, 0.26, 0.345);
  cyl(base, graphite, 0, 0.505, 0, 0.356, 0.065);
  cyl(base, steel, 0, 0.54, 0, 0.34, 0.016);
  const yaw = joint(base, 0, 0.55, 0);
  box(yaw, orange, 0, 0.135, 0, 0.55, 0.36, 0.51, 0.1);
  const shoulder = joint(yaw, 0, 0.32, 0),
    upper = 1.31,
    lower = 1.47;
  const elbow = joint(shoulder, upper),
    wrist = joint(elbow, lower);
  function servo(p, r, d) {
    axle(p, orange, 0, r, d);
    for (const s of [-1, 1]) {
      axle(p, graphite, s * d * 0.5, r * 0.83, 0.052);
      axle(p, rubber, s * (d * 0.5 + 0.031), r * 0.65, 0.025);
      axle(p, alloy, s * (d * 0.5 + 0.049), r * 0.48, 0.034);
      axle(p, graphite, s * (d * 0.5 + 0.071), r * 0.4, 0.025);
      for (let i = 0; i < 8; i++) {
        const bolt = axle(p, steel, s * (d * 0.5 + 0.032), r * 0.058, 0.027, 6);
        bolt.position.x = r * 0.732 * Math.sin((i * pi) / 4);
        bolt.position.y = r * 0.732 * Math.cos((i * pi) / 4);
      }
    }
  }
  function link(p, l, w, d) {
    box(p, orange, l * 0.5, 0, 0, l, w, d, 0.082);
    box(p, orange, l * 0.5, 0.044, 0, l * 0.81, w * 0.94, d * 1.055, 0.055);
    box(p, graphite, l * 0.5, 0.055, d * 0.54, l * 0.36, 0.074, 0.016, 0.006);
    for (let i = 0; i < 4; i++) box(p, steel, l * 0.38 + i * 0.044, 0.055, d * 0.56, 0.018, 0.047, 0.008);
    for (const z of [-0.046, 0.046]) {
      hose(
        p,
        [
          [0, 0.12, z],
          [0.05, 0.32, z],
          [l * 0.45, 0.31, z],
          [l * 0.86, 0.29, z],
          [l, 0.13, z],
        ],
        0.036,
      );
    }
    for (const x of [0.34, 0.74]) box(p, graphite, l * x, 0.255, 0, 0.06, 0.17, 0.19, 0.018);
  }
  link(shoulder, upper, 0.39, 0.32);
  link(elbow, lower, 0.29, 0.26);
  servo(shoulder, 0.305, 0.53);
  servo(elbow, 0.24, 0.41);
  servo(wrist, 0.174, 0.29);
  box(elbow, orange, -0.145, -0.018, -0.055, 0.51, 0.305, 0.32, 0.07);
  hose(
    elbow,
    [
      [-0.15, 0.02, -0.15],
      [-0.34, 0.31, -0.15],
      [-0.1, 0.43, -0.08],
      [0.28, 0.33, 0],
    ],
    0.044,
  );
  const torchHead = joint(wrist);
  cyl(torchHead, graphite, 0, -0.19, 0, 0.1, 0.164);
  cyl(torchHead, steel, 0, -0.282, 0, 0.09, 0.035);
  cyl(torchHead, rubber, 0, -0.354, 0, 0.082, 0.116);
  hose(
    torchHead,
    [
      [-0.08, 0.09, -0.1],
      [-0.24, 0.09, -0.08],
      [-0.26, -0.27, -0.04],
      [0, -0.37, 0],
    ],
    0.03,
  );
  cyl(torchHead, copper, 0, -0.46, 0, 0.042, 0.11, 0.06);
  cyl(torchHead, steel, 0, -0.549, 0, 0.028, 0.07, 0.041);
  cyl(torchHead, copper, 0, -0.59, 0, 0.009, 0.032);
  // Keep only the torch from the stand-in arm; the KUKA carries it.
  const torch = new Set(torchHead.children);
  const standIn = [];
  base.traverse((o) => { if (o.isMesh || o.isLine) standIn.push(o); });
  const aim = mountArm(scene, scene, [-1, -0.174, 0], standIn.filter((o) => !torch.has(o)));
  const bed = joint(scene, 1, 0, 0);
  bed.userData.keep = true;
  for (const x of [-0.85, 0.85])
    for (const z of [-0.46, 0.46]) {
      box(bed, alloy, x, 0.35, z, 0.12, 0.66, 0.12, 0.007);
      cyl(bed, graphite, x, 0.038, z, 0.112, 0.073);
    }
  for (const z of [-0.46, 0.46]) box(bed, graphite, 0, 0.23, z, 1.76, 0.1, 0.1);
  box(bed, graphite, 0, 0.66, 0, 2.1, 0.17, 1.25, 0.025);
  for (let i = -5; i <= 5; i++) box(bed, alloy, i * 0.185, 0.763, 0, 0.17, 0.05, 1.23, 0.006);
  for (const s of [-1, 1]) {
    box(bed, steel, 0, 0.854, 0.162 * s, 1.76, 0.132, 0.318, 0.008);
    for (const x of [-0.73, 0.73]) {
      box(bed, graphite, x, 0.852, s * 0.438, 0.154, 0.133, 0.19, 0.01);
      cyl(bed, steel, x, 0.967, s * 0.437, 0.038, 0.19);
      box(bed, orange, x, 1.006, s * 0.347, 0.094, 0.059, 0.327, 0.016);
      cyl(bed, rubber, x, 0.947, s * 0.208, 0.035, 0.058);
      cyl(bed, alloy, x, 1.055, s * 0.437, 0.053, 0.048, 0.053, 6);
    }
  }
  swapModel('robots/cell.glb', { torch: torchHead, table: bed, cell });
  const bead = box(scene, alloy, 0, 0.923, 0, 1, 0.014, 0.026);
  const arc = joint(scene),
    light = add(arc, new T.PointLight(0x9bdaff, 3, 1.9), 0, 0.038);
  shape(arc, new T.SphereGeometry(0.038, 16, 12), white);
  const glowCanvas = document.createElement('canvas');
  glowCanvas.width = glowCanvas.height = 128;
  const ctx = glowCanvas.getContext('2d'),
    grad = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  for (const [pos, color] of [
    [0, '#fff'],
    [0.1, '#d4f7ff'],
    [0.28, '#75baff95'],
    [1, '#3080ff00'],
  ])
    grad.addColorStop(pos, color);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 128, 128);
  const glow = add(
    arc,
    new T.Sprite(
      new T.SpriteMaterial({
        map: new T.CanvasTexture(glowCanvas),
        transparent: true,
        depthWrite: false,
        blending: T.AdditiveBlending,
      }),
    ),
    0,
    0.025,
    0.046,
  );
  const sparks = new T.BufferGeometry(),
    positions = new T.BufferAttribute(new Float32Array(6 * 84), 3);
  sparks.setAttribute('position', positions);
  const streaks = add(
    arc,
    new T.LineSegments(
      sparks,
      new T.LineBasicMaterial({
        color: 0xffbd64,
        transparent: true,
        opacity: 0.91,
        blending: T.AdditiveBlending,
      }),
    ),
  );
  streaks.frustumCulled = false;
  const smooth = (t, a, b) => T.MathUtils.smootherstep(t, a, b);
  return (t, fault, {reach=1,offset=0}={}) => {
    const progress = smooth(t, 0.23, 0.76),
      x = 0.32 + progress * reach * 1.36 - 0.58 * smooth(t, 0.76, 0.99);
    const lift = (0.61+offset*.4) * (1 - smooth(t, 0.02, 0.23) + smooth(t, 0.76, 0.94));
    const z = 0.46 * lift,
      dy = 0.925 + 0.606 + lift - 0.87,
      r = Math.hypot(x + 1.0, z);
    const b = -Math.acos(
      T.MathUtils.clamp((r * r + dy * dy - upper ** 2 - lower ** 2) / (2 * upper * lower), -1, 1),
    );
    const a = Math.atan2(dy, r) - Math.atan2(lower * Math.sin(b), upper + lower * Math.cos(b));
    yaw.rotation.y = -Math.atan2(z, x + 1.0);
    shoulder.rotation.z = a;
    elbow.rotation.z = b;
    wrist.rotation.z = -a - b;
    // The flange sits just behind the torch, which stays on the wrist point.
    aim(x, 0.925 + 0.606 + lift - 0.15, z);
    bead.scale.x = Math.max(0.0001, 1.36 * reach * progress);
    bead.position.x = 0.32 + progress * reach * 0.68;
    arc.position.x = x;
    arc.position.y = 0.928;
    arc.visible = t >= 0.23 && t < 0.76 && !(fault && t >= 0.58);
    if (!arc.visible) return;
    glow.scale.setScalar(0.49 + 0.08 * Math.sin(t * 399));
    light.intensity = 2.2 + 0.4 * Math.cos(t * 522);
    for (let i = 0; i < 84; i++) {
      const age = (t * 23 + i * 0.61803) % 1,
        angle = i * 2.39996;
      const speed = 0.16 + 0.6 * Math.sin(i * 13.42) ** 4;
      for (let j = 0; j < 2; j++) {
        const u = Math.max(0, age - j * 0.061);
        positions.setXYZ(
          i * 2 + j,
          Math.cos(angle) * speed * u,
          Math.max(0, (0.8 + 0.6 * Math.sin(i)) * u - 1.6 * u * u),
          Math.sin(angle) * speed * u,
        );
      }
    }
    positions.needsUpdate = true;
  };
}

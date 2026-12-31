import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// One original press sheet. The carriage lays down this artwork in alternating swaths.
function printArtwork() {
  const canvas = document.createElement('canvas');
  canvas.width = 2160;
  canvas.height = 1200;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#eddfbf';
  ctx.fillRect(0, 0, 2160, 1200);
  ctx.save();
  ctx.beginPath();
  ctx.rect(40, 40, 2080, 1120);
  ctx.clip();
  ctx.fillStyle = '#f35824';
  ctx.beginPath();
  ctx.arc(1540, 442, 340, 0, Math.PI * 2);
  ctx.fill();
  for (const [row, color] of ['#d38b5b', '#58777a', '#214556', '#14252d'].entries()) {
    ctx.beginPath();
    ctx.moveTo(0, 1200);
    for (let x = 0; x <= 2160; x += 4) {
      const crest =
        112 * Math.cos(x * 0.007 + row * 2.2) +
        65 * Math.sin(x * 0.012 + row) +
        13 * Math.sin(x * 0.06) +
        6 * Math.cos(x * 0.31);
      ctx.lineTo(x, 450 + row * 175 + crest + 140 * Math.cos(x * 0.002));
    }
    ctx.lineTo(2160, 1200);
    ctx.fillStyle = color;
    ctx.fill();
  }
  ctx.fillStyle = '#f4e7cd';
  ctx.font = 'bold 215px sans-serif';
  ctx.fillText('ALPINE', 100, 1090);
  ctx.font = 'bold 40px monospace';
  ctx.fillStyle = '#14252d';
  ctx.fillText('46° 31′ N    12° 03′ E', 100, 142);
  ctx.restore();
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

export function press(scene) {
  const steel = (color, metalness = 0.42, roughness = 0.38) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const black = steel(0x15171b);
  const body = steel(0x404348);
  const rail = steel(0xbec4c8, 0.66, 0.28);
  const enamel = steel(0xe7e5df, 0.2);
  const orange = steel(0xfa591a, 0.18);
  const led = new T.MeshBasicMaterial({ color: 0x8fd3ff });
  const cube = new T.BoxGeometry();
  const round = new T.CylinderGeometry(1, 1, 1, 24);
  function attach(parent, object, x, y, z) {
    object.position.set(x, y, z);
    parent.add(object);
    return object;
  }
  function part(parent, material, x, y, z, w, h, d, radius = 0) {
    const geo = radius ? new RoundedBoxGeometry(w, h, d, 2, radius) : cube;
    const mesh = attach(parent, new T.Mesh(geo, material), x, y, z);
    if (!radius) mesh.scale.set(w, h, d);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  }
  function post(parent, material, x, y, z, r, height) {
    const mesh = attach(parent, new T.Mesh(round, material), x, y, z);
    mesh.scale.set(r, height, r);
    mesh.castShadow = true;
    return mesh;
  }
  part(scene, steel(0x26292d, 0.12, 0.82), 0, -0.06, 0, 45, 0.12, 45).castShadow = false;
  const base = attach(scene, new T.Group(), 0, 0, 0);
  part(base, black, 0, 0.58, 0, 4.32, 0.72, 2.51, 0.065);
  for (const side of [-1, 1]) {
    for (const end of [-1, 1]) {
      post(base, black, side * 1.91, 0.07, end * 1.04, 0.135, 0.14);
      post(base, rail, side * 1.91, 0.18, end * 1.04, 0.061, 0.17);
      part(base, body, side * 1.92, 0.49, end * 1.04, 0.37, 0.65, 0.36, 0.04);
    }
    for (let i = -1; i <= 1; i++) {
      part(base, body, i * 1.21, 0.55, 1.263 * side, 1.19, 0.57, 0.065, 0.025);
      part(base, black, i * 1.21, 0.76, 1.307 * side, 0.29, 0.044, 0.023, 0.01);
    }
    for (let j = 0; j < 9; j++) part(base, black, side * 2.165, 0.56, 0.63 - j * 0.13, 0.026, 0.27, 0.042);
  }
  part(base, orange, 0, 0.883, 0, 4.47, 0.058, 2.66, 0.018);
  part(base, body, 0, 0.99, 0, 4.55, 0.17, 2.74, 0.032);
  part(base, rail, 0, 1.079, 0, 4.32, 0.04, 2.57, 0.013);
  for (let n = -12; n <= 12; n++) part(base, black, n * 0.155, 1.1, 0, 0.012, 0.002, 2.43);
  for (const s of [-1, 1]) {
    part(base, black, 2.06 * s, 1.114, 0, 0.21, 0.11, 2.76, 0.023);
    part(base, rail, 2.06 * s, 1.18, 0, 0.075, 0.04, 2.71);
    for (let i = -5; i <= 5; i++) post(base, body, 2.06 * s, 1.202, 0.237 * i, 0.014, 0.006);
    part(base, orange, 2.06 * s, 1.14, 1.377, 0.212, 0.115, 0.05, 0.012);
  }

  const width = 3.6,
    depth = 2,
    rows = 10,
    swath = depth / rows;
  part(base, enamel, 0, 1.115, 0, width, 0.024, depth);
  const map = printArtwork();
  const ink = new T.MeshStandardMaterial({ map, roughness: 0.74 });
  ink.addEventListener('dispose', () => map.dispose());
  const passes = Array.from({ length: rows }, (_, i) => {
    const plane = new T.PlaneGeometry(1, swath);
    const row = attach(base, new T.Mesh(plane, ink), 0, 1.129, depth / 2 - (i + 0.5) * swath);
    row.receiveShadow = true;
    row.rotation.x = -Math.PI / 2;
    const uv = plane.getAttribute('uv');
    for (let j = 0; j < uv.count; j++) uv.setY(j, (i + uv.getY(j)) / rows);
    return row;
  });
  const bridge = attach(base, new T.Group(), 0, 0, 0);
  for (const s of [-1, 1]) {
    part(bridge, body, s * 2.06, 1.36, -0.15, 0.33, 0.32, 0.46, 0.042);
    part(bridge, orange, s * 2.06, 1.61, -0.15, 0.34, 0.37, 0.445, 0.042);
    part(bridge, black, s * 2.06, 1.64, 0.076, 0.21, 0.16, 0.023, 0.01);
    for (let i = -1; i <= 1; i++) part(bridge, rail, s * 2.06, 1.64 + 0.035 * i, 0.093, 0.145, 0.01, 0.008);
  }
  part(bridge, body, 0, 1.59, -0.18, 4.1, 0.316, 0.28, 0.03);
  for (const y of [1.485, 1.694]) part(bridge, rail, 0, y, -0.035, 4.1, 0.031, 0.042);
  const head = attach(bridge, new T.Group(), 0, 0, 0);
  part(head, black, 0, 1.346, 0.023, 0.46, 0.37, 0.286, 0.026);
  part(head, orange, 0, 1.607, 0.12, 0.514, 0.508, 0.315, 0.055);
  part(head, body, 0, 1.84, 0.12, 0.4, 0.11, 0.23, 0.025);
  part(head, black, 0, 1.57, 0.281, 0.4, 0.069, 0.01);
  part(head, led, 0, 1.57, 0.29, 0.256, 0.018, 0.012);
  for (const s of [-1, 1]) part(head, rail, 0.178 * s, 1.216, 0, 0.085, 0.14, 0.22, 0.018);
  const light = attach(head, new T.PointLight(0x679dff, 0.12, 0.56), 0, 1.17, 0.066);
  const mix = T.MathUtils.lerp;
  const ramp = (v) => T.MathUtils.smootherstep(v, 0, 1);
  return (t, fault, {reach=1,offset=0}={}) => {
    const progress = T.MathUtils.clamp((t - 0.08) / 0.8, 0, 1) * rows;
    const active = Math.min(rows - 1, Math.floor(progress));
    const f = progress - active;
    const travel = ramp(f / 0.84);
    const carriage = (active % 2 ? 1 : -1) * (width / 2 + 0.095) * (1 - 2 * travel);
    const index = active + Math.min(rows - 1 - active, ramp((f - 0.84) / 0.16));
    head.position.x = carriage*reach;
    bridge.position.z = offset*.17 + mix(depth / 2 - (index + 0.5) * swath, -1.13, ramp((t - 0.88) / 0.12));
    light.visible = t > 0.08 && t < 0.88 && f < 0.84 && !(fault && t >= 0.58);
    led.color.setHex(fault ? 0xff4316 : 0x8fd3ff);
    passes.forEach((row, i) => {
      const partial = T.MathUtils.clamp(0.5 + carriage / width, 0, 1);
      const length = i < active ? 1 : i > active ? 0 : i % 2 ? 1 - partial : partial;
      row.visible = length > 0; row.position.z = depth / 2 - (i+.5)*swath + offset*.17;
      row.scale.x = width * reach * length;
      row.position.x = ((i % 2 ? 1 : -1) * (width*reach - row.scale.x)) / 2;
      const uv = row.geometry.getAttribute('uv');
      const left = i % 2 ? 1 - length : 0;
      for (let j = 0; j < 4; j++) uv.setX(j, left + (j % 2) * length);
      uv.needsUpdate = true;
    });
  };
}

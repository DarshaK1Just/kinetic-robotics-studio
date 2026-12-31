// Industry surroundings and task props. Everything sits behind or beside the
// working area so it never crosses the robot's path or the default camera.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { paletteFor } from './palette';

// Swap the builders' orange paint and lights for the industry's own colours.
function repaint(scene, [paint, light]) {
  const hsl = {};
  const isOrange = color => {
    color.getHSL(hsl, T.SRGBColorSpace);
    return hsl.h > 0.02 && hsl.h < 0.09 && hsl.s > 0.65 && hsl.l > 0.32 && hsl.l < 0.7;
  };
  scene.traverse(mesh => {
    for (const material of [mesh.material].flat()) {
      if (!material?.color) continue;
      if (material.emissive && isOrange(material.emissive)) material.emissive.setHex(light);
      if (isOrange(material.color)) material.color.setHex(paint);
    }
  });
}

// A draped operating theatre. The head sits behind the anaesthesia screen, as in
// a real theatre, so no mannequin face is shown.
function theatre(k, scene) {
  const root = new T.Group();
  root.userData.label = 'Draped patient and theatre equipment';
  scene.add(root);
  const cloth = new T.MeshStandardMaterial({ color: 0x17606b, roughness: 0.96, metalness: 0, side: T.DoubleSide });
  const sheet = new T.PlaneGeometry(2.5, 1.2, 160, 80);
  sheet.rotateX(-Math.PI / 2);
  const bump = (v, centre, width) => Math.exp(-(((v - centre) / width) ** 2));
  const at = sheet.attributes.position;
  for (let i = 0; i < at.count; i++) {
    const x = at.getX(i), z = at.getZ(i);
    const chest = 0.36 * bump(x, -0.45, 0.42) * bump(z, 0, 0.27);
    const hips = 0.25 * bump(x, 0.08, 0.3) * bump(z, 0, 0.25);
    const legs = 0.2 * T.MathUtils.smoothstep(x, 0.05, 0.4) * (bump(z, -0.11, 0.085) + bump(z, 0.11, 0.085)) * (1 - 0.35 * T.MathUtils.smoothstep(x, 0.5, 1.1));
    const feet = 0.15 * bump(x, 1.04, 0.09) * bump(z, 0, 0.19);
    const folds = 0.008 * Math.sin(x * 17 + z * 9) * Math.sin(z * 23 - x * 5) + 0.004 * Math.sin(x * 41) * Math.sin(z * 37);
    const hang = Math.max(0, Math.abs(z) - 0.45);
    at.setY(i, 0.705 + Math.max(chest, hips, legs + feet) + folds - hang * 2.4 + hang * 0.3 * Math.sin(x * 26));
    at.setZ(i, z + 0.2 + Math.sign(z) * hang * 0.06 * Math.sin(x * 26));
  }
  sheet.computeVertexNormals();
  k.add(root, sheet, cloth, 0.05, 0, 0);
  // operative window in the drape
  const frame = k.mat(0xd8e4e8, 0.6);
  for (const [w, d, x, z] of [[0.34, 0.02, -0.02, 0.09], [0.34, 0.02, -0.02, 0.31], [0.02, 0.22, -0.18, 0.2], [0.02, 0.22, 0.14, 0.2]]) k.box(root, frame, w, 0.012, d, x, 1.0, z, 0.004);
  // anaesthesia screen and its posts
  k.box(root, cloth, 0.035, 0.42, 1.05, -1.42, 1.09, 0.2, 0.015);
  for (const z of [-0.36, 0.76]) k.cyl(root, k.mat(0xc9ced4, 0.2, 0.9), 0.018, 0.75, -1.42, 1.02, z);
  // two surgical lamps on jointed arms
  const steel = k.mat(0xd5dae0, 0.25, 0.8), shell = k.mat(0xf1f4f6, 0.35, 0.1);
  const glow = k.mat(0xffffff, 0.3, 0, { emissive: 0xfff4dc, emissiveIntensity: 1.1 });
  k.cyl(root, steel, 0.05, 2.7, 0.3, 1.35, -1.55);
  for (const [x, y, z, lean] of [[-0.75, 2.2, -0.2, 0.3], [0.85, 2.4, -0.35, -0.28]]) {
    const from = new T.Vector3(0.3, 2.68, -1.55), to = new T.Vector3(x, y + 0.14, z);
    const arm = k.cyl(root, steel, 0.026, from.distanceTo(to), 0, 0, 0);
    arm.position.copy(from).add(to).multiplyScalar(0.5);
    arm.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), to.sub(from).normalize());
    const head = new T.Group();
    head.position.set(x, y, z);
    head.rotation.set(0.35, 0, lean);
    root.add(head);
    k.cyl(head, shell, 0.27, 0.09, 0, 0, 0, 0.17);
    for (let i = 0; i < 7; i++) {
      const a = (i / 6) * Math.PI * 2, r = i === 6 ? 0 : 0.16;
      k.cyl(head, glow, 0.052, 0.012, Math.cos(a) * r, -0.049, Math.sin(a) * r);
    }
    k.cyl(head, steel, 0.025, 0.14, 0, 0.1, 0);
  }
  // vital signs monitor with a live trace
  const screen = typeof document === 'undefined' ? null : document.createElement('canvas');
  const pen = screen?.getContext('2d');
  let map = null;
  if (pen) {
    screen.width = 384;
    screen.height = 256;
    map = new T.CanvasTexture(screen);
    map.colorSpace = T.SRGBColorSpace;
  }
  const stand = new T.Group();
  stand.position.set(-2.35, 0, -0.55);
  stand.rotation.y = 0.5;
  stand.userData.label = 'Vital signs monitor';
  root.add(stand);
  k.cyl(stand, steel, 0.03, 1.35, 0, 0.68, 0);
  k.cyl(stand, steel, 0.24, 0.05, 0, 0.03, 0);
  k.box(stand, k.mat(0x22272e, 0.4), 0.72, 0.5, 0.09, 0, 1.55, 0, 0.03);
  const face = new T.Mesh(new T.PlaneGeometry(0.66, 0.44), new T.MeshBasicMaterial({ map, color: map ? 0xffffff : 0x07251c, toneMapped: false }));
  face.position.set(0, 1.55, 0.048);
  stand.add(face);
  let last = 0;
  face.onBeforeRender = () => {
    const now = performance.now();
    if (!pen || now - last < 60) return;
    last = now;
    pen.fillStyle = '#04141a';
    pen.fillRect(0, 0, 384, 256);
    const rows = [['#3dff88', 'HR 72', 62], ['#37c6ff', 'SpO2 98', 140], ['#ffd34d', 'RESP 14', 214]];
    rows.forEach(([colour, text, y], row) => {
      pen.strokeStyle = pen.fillStyle = colour;
      pen.lineWidth = 3;
      pen.beginPath();
      for (let x = 0; x <= 250; x += 3) {
        const phase = ((x + now * 0.09) % 110) / 110;
        const wave = row === 0
          ? -34 * bump(phase, 0.32, 0.018) + 12 * bump(phase, 0.36, 0.02) - 7 * bump(phase, 0.55, 0.05)
          : -18 * Math.max(0, Math.sin(phase * Math.PI * (row === 1 ? 2 : 1))) ** 2;
        if (x) pen.lineTo(x + 8, y + wave);
        else pen.moveTo(x + 8, y + wave);
      }
      pen.stroke();
      pen.font = '600 26px system-ui';
      pen.fillText(text, 268, y);
    });
    map.needsUpdate = true;
  };
  // instrument trolley
  const cart = new T.Group();
  cart.position.set(2.45, 0, 0.35);
  cart.userData.label = 'Sterile instrument trolley';
  root.add(cart);
  for (const y of [0.45, 0.86]) k.box(cart, steel, 0.62, 0.03, 0.46, 0, y, 0);
  for (const x of [-0.29, 0.29]) for (const z of [-0.2, 0.2]) {
    k.cyl(cart, steel, 0.015, 0.86, x, 0.45, z);
    k.ball(cart, k.mat(0x20242a, 0.6), 0.035, x, 0.035, z);
  }
  k.box(cart, cloth, 0.58, 0.012, 0.42, 0, 0.882, 0, 0.004);
  for (let i = 0; i < 6; i++) k.box(cart, steel, 0.035, 0.014, 0.26 - (i % 3) * 0.04, -0.2 + i * 0.08, 0.897, 0, 0.006);
}

function kit(root) {
  const cache = new Map();
  const mat = (color, roughness = 0.55, metalness = 0.15, extra) => {
    const key = color + ':' + roughness + ':' + metalness + ':' + JSON.stringify(extra ?? '');
    if (!cache.has(key)) cache.set(key, new T.MeshStandardMaterial({ color, roughness, metalness, ...extra }));
    return cache.get(key);
  };
  const add = (parent, geometry, material, x = 0, y = 0, z = 0) => {
    const mesh = new T.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  };
  const box = (p, color, w, h, d, x, y, z, r = 0.02) =>
    add(p, new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.1, h / 2.1, d / 2.1)), typeof color === 'number' ? mat(color) : color, x, y, z);
  const cyl = (p, color, r, h, x, y, z, top = r) =>
    add(p, new T.CylinderGeometry(top, r, h, 28), typeof color === 'number' ? mat(color) : color, x, y, z);
  const ball = (p, color, r, x, y, z) => add(p, new T.IcosahedronGeometry(r, 1), typeof color === 'number' ? mat(color, 0.85) : color, x, y, z);
  // A labelled prop: hovering or tapping it shows the label.
  const prop = (label, x, z, turn = 0) => {
    const g = new T.Group();
    g.position.set(x, 0, z);
    g.rotation.y = turn;
    g.userData.label = label;
    root.add(g);
    return g;
  };
  return { mat, add, box, cyl, ball, prop };
}

const ORANGE = 0xe8641f, DARK = 0x23262c, STEEL = 0x9aa1ab, WHITE = 0xdfe2e6, WOOD = 0x9a7148,
  CARTON = 0xb88a58, BLUE = 0x24527a, GREEN = 0x3f7a3c, LEAF = 0x5f9b45, ROCK = 0x77706a, RED = 0xa8352a, YELLOW = 0xd9a516, SOIL = 0x5a4232;

const parts = {
  machine(k, g) {
    k.box(g, WHITE, 1.7, 1.55, 1, 0, 0.8, 0, 0.08);
    k.box(g, DARK, 0.95, 0.75, 0.04, -0.2, 1.02, 0.52);
    k.box(g, k.mat(0x0b1620, 0.1, 0.6), 0.85, 0.65, 0.03, -0.2, 1.02, 0.545);
    k.box(g, DARK, 0.32, 0.5, 0.08, 0.58, 1.1, 0.52);
    k.box(g, k.mat(0x103319, 0.4, 0.2, { emissive: 0x3dff88, emissiveIntensity: 0.9 }), 0.08, 0.08, 0.03, 0.58, 1.45, 0.52);
    k.box(g, ORANGE, 1.72, 0.09, 1.02, 0, 0.13, 0);
  },
  column(k, g) {
    k.box(g, STEEL, 0.2, 4.2, 0.2, 0, 2.1, 0);
    k.box(g, YELLOW, 0.3, 0.7, 0.3, 0, 0.35, 0);
    k.box(g, STEEL, 0.16, 0.18, 1.6, 0, 4.1, 0);
  },
  fence(k, g) {
    for (let i = -3; i <= 3; i++) k.box(g, YELLOW, 0.06, 1.1, 0.06, i * 0.5, 0.55, 0);
    for (const y of [0.45, 1.05]) k.box(g, DARK, 3.05, 0.05, 0.04, 0, y, 0);
  },
  rack(k, g) {
    for (const x of [-1.3, 0, 1.3]) k.box(g, BLUE, 0.09, 3, 0.09, x, 1.5, 0);
    for (let l = 0; l < 3; l++) {
      k.box(g, ORANGE, 2.7, 0.08, 0.8, 0, 0.35 + l * 1, 0);
      for (let i = 0; i < 4; i++) k.box(g, i % 2 ? CARTON : WOOD, 0.52, 0.42 + ((i + l) % 3) * 0.08, 0.62, -0.99 + i * 0.66, 0.62 + l * 1, 0);
    }
  },
  dock(k, g) {
    k.box(g, DARK, 2.4, 2.7, 0.16, 0, 1.35, 0);
    for (let i = 0; i < 8; i++) k.box(g, STEEL, 2, 0.26, 0.05, 0, 0.3 + i * 0.29, 0.11);
    for (const x of [-1.25, 1.25]) k.box(g, YELLOW, 0.14, 1.2, 0.3, x, 0.6, 0.15);
  },
  containers(k, g) {
    for (const [c, x, y] of [[RED, -1.25, 0.55], [BLUE, 1.2, 0.55], [GREEN, -0.4, 1.68], [ORANGE, 1.6, 1.68]]) {
      k.box(g, c, 2.3, 1.08, 1.05, x, y, 0);
      for (let i = -5; i <= 5; i++) k.box(g, c, 0.07, 0.96, 0.05, x + i * 0.2, y, 0.54);
    }
  },
  crane(k, g) {
    for (const x of [-1.6, 1.6]) k.box(g, ORANGE, 0.2, 4.6, 0.2, x, 2.3, 0);
    k.box(g, ORANGE, 5.4, 0.28, 0.32, 0.6, 4.6, 0);
    k.cyl(g, DARK, 0.015, 1.8, 2.2, 3.6, 0);
    k.box(g, YELLOW, 0.5, 0.16, 0.3, 2.2, 2.65, 0);
  },
  scaffold(k, g) {
    for (const x of [-1.2, 0, 1.2]) for (const z of [-0.35, 0.35]) k.cyl(g, STEEL, 0.03, 3.3, x, 1.65, z);
    for (let l = 1; l <= 3; l++) k.box(g, WOOD, 2.6, 0.07, 0.8, 0, l * 1.05, 0);
  },
  cones(k, g) {
    for (let i = 0; i < 4; i++) {
      k.cyl(g, ORANGE, 0.14, 0.45, i * 0.55 - 0.8, 0.25, 0, 0.025);
      k.box(g, DARK, 0.32, 0.04, 0.32, i * 0.55 - 0.8, 0.02, 0);
      k.cyl(g, WHITE, 0.091, 0.07, i * 0.55 - 0.8, 0.28, 0, 0.074);
    }
  },
  concrete(k, g) {
    for (const x of [-1.5, 1.5]) k.box(g, 0x8b8a86, 0.4, 3, 0.4, x, 1.5, 0);
    k.box(g, 0x8b8a86, 3.8, 0.3, 0.7, 0, 3.1, 0);
    for (let i = 0; i < 6; i++) k.box(g, RED, 0.34, 0.16, 0.18, -0.5 + (i % 3) * 0.36, 0.09 + Math.floor(i / 3) * 0.17, 0.3);
  },
  crops(k, g) {
    for (let r = 0; r < 3; r++) {
      k.box(g, SOIL, 4.4, 0.12, 0.42, 0, 0.06, -r * 0.75);
      for (let i = 0; i < 14; i++) k.ball(g, i % 3 ? LEAF : GREEN, 0.14 + ((i + r) % 3) * 0.025, -2 + i * 0.31, 0.24, -r * 0.75);
    }
  },
  trees(k, g) {
    for (let i = 0; i < 5; i++) {
      const x = -2 + i, z = (i % 2) * 0.7, h = 1 + ((i * 7) % 3) * 0.3;
      k.cyl(g, WOOD, 0.08, h, x, h / 2, z);
      for (let j = 0; j < 3; j++) k.ball(g, j % 2 ? LEAF : GREEN, 0.5 - j * 0.08, x, h + j * 0.35, z);
    }
  },
  barn(k, g) {
    k.box(g, RED, 2.6, 1.6, 1.4, 0, 0.8, 0);
    for (const s of [-1, 1]) k.box(g, DARK, 1.55, 0.1, 1.55, s * 0.66, 1.93, 0).rotation.z = -s * 0.5;
    k.box(g, WHITE, 0.8, 1, 0.05, 0, 0.5, 0.71);
    k.cyl(g, STEEL, 0.45, 2.8, 2, 1.4, 0);
    k.ball(g, STEEL, 0.46, 2, 2.8, 0);
  },
  solar(k, g) {
    for (let i = 0; i < 3; i++) {
      const panel = k.box(g, k.mat(0x0d2a52, 0.12, 0.75), 1.25, 0.05, 0.85, -1.4 + i * 1.4, 0.85, 0);
      panel.rotation.x = 0.55;
      k.cyl(g, STEEL, 0.045, 0.8, -1.4 + i * 1.4, 0.4, 0);
    }
  },
  turbine(k, g) {
    k.cyl(g, WHITE, 0.17, 5, 0, 2.5, 0, 0.09);
    k.box(g, WHITE, 0.45, 0.26, 0.26, 0, 5, 0.05, 0.1);
    for (let i = 0; i < 3; i++) {
      const arm = new T.Group();
      arm.position.set(0, 5, 0.22);
      arm.rotation.z = (i * Math.PI * 2) / 3 + 0.3;
      g.add(arm);
      k.box(arm, WHITE, 0.14, 2, 0.04, 0, 1, 0, 0.02);
    }
  },
  transformer(k, g) {
    k.box(g, 0x6d7680, 1.4, 1.1, 0.9, 0, 0.65, 0);
    for (let i = 0; i < 9; i++) k.box(g, DARK, 0.05, 0.85, 0.12, -0.56 + i * 0.14, 0.65, 0.51);
    for (const x of [-0.4, 0, 0.4]) for (let j = 0; j < 4; j++) k.cyl(g, 0x7a3f2a, 0.11 - j * 0.012, 0.07, x, 1.27 + j * 0.11, 0);
  },
  pipes(k, g) {
    for (let i = 0; i < 3; i++) {
      const pipe = k.cyl(g, i === 1 ? ORANGE : STEEL, 0.17, 4.2, 0, 0.55 + i * 0.6, 0);
      pipe.rotation.z = Math.PI / 2;
      for (const x of [-1.5, 0, 1.5]) k.cyl(g, DARK, 0.205, 0.09, x, 0.55 + i * 0.6, 0).rotation.z = Math.PI / 2;
    }
    for (const x of [-1.9, 1.9]) k.box(g, DARK, 0.12, 2.1, 0.12, x, 1.05, -0.2);
  },
  rocks(k, g) {
    for (let i = 0; i < 18; i++) {
      const r = 0.22 + ((i * 13) % 5) * 0.09;
      k.ball(g, i % 4 ? ROCK : 0x5f5850, r, -2 + ((i * 7) % 18) * 0.23, r * 0.55 + (i > 11 ? 0.5 : 0), -((i * 5) % 4) * 0.28).rotation.set(i, i * 2, i * 3);
    }
  },
  tracks(k, g) {
    for (let i = -10; i <= 10; i++) k.box(g, WOOD, 0.18, 0.07, 1.3, i * 0.42, 0.04, 0);
    for (const z of [-0.45, 0.45]) k.box(g, STEEL, 8.8, 0.09, 0.08, 0, 0.12, z);
  },
  railcar(k, g) {
    k.box(g, BLUE, 3.8, 1.35, 1, 0, 1.25, 0, 0.18);
    k.box(g, ORANGE, 3.82, 0.12, 1.02, 0, 0.85, 0);
    for (let i = -3; i <= 3; i++) k.box(g, k.mat(0x0b1620, 0.1, 0.6), 0.34, 0.4, 0.04, i * 0.48, 1.45, 0.51);
    for (const x of [-1.3, 1.3]) k.cyl(g, DARK, 0.27, 1.1, x, 0.35, 0).rotation.x = Math.PI / 2;
  },
  aircraft(k, g) {
    k.cyl(g, WHITE, 0.75, 4.6, 0, 1.75, 0).rotation.z = Math.PI / 2;
    k.ball(g, WHITE, 0.75, 2.3, 1.75, 0);
    for (let i = -6; i <= 6; i++) k.ball(g, k.mat(0x0b1620, 0.1, 0.6), 0.085, i * 0.3, 1.95, 0.72);
    k.box(g, STEEL, 0.9, 0.09, 1.9, -0.3, 1.45, 1.1).rotation.y = 0.35;
    k.box(g, ORANGE, 0.8, 1.3, 0.08, -2.1, 2.7, 0).rotation.z = 0.4;
    k.cyl(g, DARK, 0.3, 0.65, -0.1, 1.05, 1.25).rotation.z = Math.PI / 2;
  },
  car(k, g) {
    k.box(g, STEEL, 2.6, 0.55, 1.15, 0, 0.65, 0, 0.24);
    k.box(g, STEEL, 1.35, 0.5, 1.05, -0.15, 1.12, 0, 0.22);
    k.box(g, k.mat(0x0b1620, 0.08, 0.7), 1.2, 0.34, 1.07, -0.15, 1.14, 0, 0.12);
    for (const x of [-0.85, 0.85]) for (const z of [-0.55, 0.55]) k.cyl(g, DARK, 0.3, 0.2, x, 0.32, z).rotation.x = Math.PI / 2;
  },
  hull(k, g) {
    k.box(g, 0x6e2f27, 5, 2.4, 0.7, 0, 1.35, 0, 0.35);
    k.box(g, DARK, 5.02, 0.6, 0.72, 0, 2.75, 0, 0.2);
    for (let i = -4; i <= 4; i++) k.box(g, 0x4d221d, 0.03, 2.2, 0.03, i * 0.55, 1.35, 0.37);
    for (const x of [-1.8, 0, 1.8]) k.box(g, WOOD, 0.4, 0.22, 0.9, x, 0.11, 0.1);
  },
  water(k, g) {
    k.box(g, k.mat(0x124a63, 0.06, 0.7, { transparent: true, opacity: 0.9 }), 6, 0.03, 3, 0, 0.02, 0);
    for (let i = -2; i <= 2; i++) k.cyl(g, DARK, 0.11, 0.42, i * 1.1, 0.21, 1.65);
  },
  vats(k, g) {
    for (const x of [-1.2, 0, 1.2]) {
      k.cyl(g, k.mat(0xc9ced4, 0.18, 0.9), 0.48, 1.5, x, 1.1, 0);
      k.ball(g, k.mat(0xc9ced4, 0.18, 0.9), 0.48, x, 1.82, 0).scale.y = 0.45;
      for (const s of [-0.28, 0.28]) k.cyl(g, DARK, 0.035, 0.4, x + s, 0.2, 0);
    }
    k.cyl(g, STEEL, 0.05, 2.6, 0, 2.2, 0).rotation.z = Math.PI / 2;
  },
  rolls(k, g) {
    for (let i = 0; i < 9; i++) {
      const roll = k.cyl(g, [BLUE, RED, WHITE, GREEN, ORANGE][i % 5], 0.2, 1.5, -0.8 + (i % 3) * 0.8, 0.45 + Math.floor(i / 3) * 0.55, 0);
      roll.rotation.x = Math.PI / 2;
      k.cyl(g, WOOD, 0.06, 1.62, roll.position.x, roll.position.y, 0).rotation.x = Math.PI / 2;
    }
    for (const x of [-1.25, 1.25]) k.box(g, STEEL, 0.09, 1.9, 0.09, x, 0.95, 0);
  },
  bench(k, g) {
    k.box(g, WHITE, 2.4, 0.08, 0.75, 0, 0.82, 0);
    for (const x of [-1.1, 1.1]) k.box(g, STEEL, 0.07, 0.8, 0.65, x, 0.4, 0);
    for (const x of [-0.65, 0.55]) {
      k.box(g, DARK, 0.62, 0.42, 0.04, x, 1.22, -0.18);
      k.box(g, k.mat(0x0a1a2a, 0.15, 0.4, { emissive: 0x2a7bd0, emissiveIntensity: 0.55 }), 0.56, 0.36, 0.02, x, 1.22, -0.155);
    }
    for (let i = 0; i < 5; i++) k.box(g, GREEN, 0.22, 0.02, 0.16, -0.9 + i * 0.44, 0.87, 0.17);
  },
  bed(k, g) {
    k.box(g, STEEL, 1.9, 0.14, 0.9, 0, 0.55, 0);
    k.box(g, WHITE, 1.8, 0.2, 0.82, 0, 0.72, 0, 0.09);
    k.box(g, 0x3b7f86, 1.15, 0.07, 0.86, 0.3, 0.84, 0, 0.03);
    k.box(g, WHITE, 0.4, 0.13, 0.6, -0.65, 0.88, 0, 0.06);
    for (const x of [-0.85, 0.85]) k.box(g, STEEL, 0.06, 0.9, 0.9, x, 0.55, 0);
    k.cyl(g, STEEL, 0.02, 1.9, -1.15, 0.95, 0.2);
    k.box(g, k.mat(0x9fd8e8, 0.1, 0.1, { transparent: true, opacity: 0.7 }), 0.17, 0.27, 0.07, -1.15, 1.75, 0.2);
  },
  cabinets(k, g) {
    for (let i = 0; i < 3; i++) {
      k.box(g, WHITE, 0.9, 2, 0.55, -0.95 + i * 0.95, 1, 0);
      k.box(g, STEEL, 0.03, 0.4, 0.04, -0.7 + i * 0.95, 1.2, 0.29);
    }
    k.box(g, RED, 0.3, 0.09, 0.03, -0.95, 1.7, 0.29);
    k.box(g, RED, 0.09, 0.3, 0.03, -0.95, 1.7, 0.29);
  },
  shelves(k, g) {
    for (const x of [-1.4, 1.4]) k.box(g, DARK, 0.08, 2.2, 0.55, x, 1.1, 0);
    for (let l = 0; l < 4; l++) {
      k.box(g, STEEL, 2.8, 0.05, 0.55, 0, 0.25 + l * 0.55, 0);
      for (let i = 0; i < 9; i++) {
        const c = [BLUE, ORANGE, WHITE, GREEN, RED, YELLOW][(i + l * 2) % 6];
        if (i % 2) k.cyl(g, c, 0.09, 0.32, -1.2 + i * 0.3, 0.45 + l * 0.55, 0);
        else k.box(g, c, 0.2, 0.3, 0.24, -1.2 + i * 0.3, 0.44 + l * 0.55, 0);
      }
    }
  },
  windows(k, g) {
    for (let i = -2; i <= 2; i++) {
      k.box(g, k.mat(0x6fa8c8, 0.08, 0.35, { emissive: 0x2a5874, emissiveIntensity: 0.55 }), 0.95, 1.9, 0.04, i * 1.05, 1.75, 0);
      k.box(g, WHITE, 0.06, 2.1, 0.09, i * 1.05 + 0.52, 1.75, 0);
    }
    k.box(g, WOOD, 5.4, 0.09, 0.25, 0, 0.75, 0);
  },
  sofa(k, g) {
    k.box(g, 0x4a5568, 2, 0.42, 0.8, 0, 0.32, 0, 0.14);
    k.box(g, 0x4a5568, 2, 0.6, 0.24, 0, 0.75, -0.3, 0.11);
    for (const x of [-1, 1]) k.box(g, 0x4a5568, 0.24, 0.5, 0.82, x, 0.5, 0, 0.11);
    for (const x of [-0.45, 0.45]) k.box(g, ORANGE, 0.5, 0.36, 0.14, x, 0.72, -0.12, 0.07).rotation.x = -0.2;
  },
  table(k, g) {
    k.cyl(g, WHITE, 0.62, 0.06, 0, 0.78, 0);
    k.cyl(g, STEEL, 0.06, 0.76, 0, 0.39, 0);
    k.cyl(g, STEEL, 0.32, 0.04, 0, 0.02, 0);
    for (const x of [-0.25, 0.2]) k.cyl(g, k.mat(0xbfe3ee, 0.05, 0.2, { transparent: true, opacity: 0.65 }), 0.05, 0.2, x, 0.91, 0);
    k.ball(g, RED, 0.09, 0, 0.98, -0.1);
  },
  plants(k, g) {
    for (const x of [-0.6, 0.5]) {
      k.cyl(g, DARK, 0.2, 0.5, x, 0.25, 0, 0.27);
      for (let j = 0; j < 5; j++) k.ball(g, j % 2 ? LEAF : GREEN, 0.2, x + Math.sin(j * 2.4) * 0.16, 0.66 + j * 0.13, Math.cos(j * 2.4) * 0.14);
    }
  },
  lamps(k, g) {
    for (const x of [-1.6, 1.6]) {
      k.cyl(g, DARK, 0.05, 3.2, x, 1.6, 0);
      k.box(g, k.mat(0xfff1d0, 0.3, 0.1, { emissive: 0xffd58a, emissiveIntensity: 1.6 }), 0.42, 0.12, 0.2, x, 3.25, 0);
    }
  },
  stagelights(k, g) {
    for (const y of [3.2, 3.6]) k.box(g, STEEL, 5, 0.05, 0.05, 0, y, 0);
    for (const x of [-2.5, 2.5]) k.box(g, STEEL, 0.1, 3.6, 0.1, x, 1.8, 0);
    for (let i = -3; i <= 3; i++) {
      k.cyl(g, DARK, 0.17, 0.3, i * 0.68, 2.98, 0.05).rotation.x = 0.6;
      k.ball(g, k.mat(0x331a40, 0.3, 0.1, { emissive: [0xff6b2c, 0x6aa8ff, 0xd66bff][(i + 3) % 3], emissiveIntensity: 2 }), 0.09, i * 0.68, 2.86, 0.16);
    }
  },
  tents(k, g) {
    for (const x of [-1.3, 1.3]) {
      for (const s of [-1, 1]) k.box(g, x < 0 ? ORANGE : 0x4c6b52, 1.15, 0.05, 1.5, x + s * 0.45, 0.62, 0).rotation.z = -s * 0.93;
      k.box(g, RED, 0.3, 0.09, 0.02, x, 0.75, 0.76);
      k.box(g, RED, 0.09, 0.3, 0.02, x, 0.75, 0.76);
    }
  },
  bales(k, g) {
    for (let i = 0; i < 8; i++) {
      const x = -1.2 + (i % 4) * 0.8, y = 0.32 + Math.floor(i / 4) * 0.62;
      k.box(g, [BLUE, WHITE, GREEN, STEEL][(i * 3) % 4], 0.74, 0.58, 0.74, x, y, 0, 0.09);
      for (const s of [-0.2, 0.2]) k.box(g, DARK, 0.03, 0.6, 0.76, x + s, y, 0);
    }
  },
  press(k, g) {
    k.box(g, DARK, 2.8, 0.75, 0.9, 0, 0.45, 0);
    for (let i = -2; i <= 2; i++) {
      k.box(g, WHITE, 0.46, 0.85, 0.86, i * 0.52, 1.22, 0, 0.07);
      k.cyl(g, [0x19a7ce, 0xd6348a, 0xf2c21a, 0x202228, ORANGE][i + 2], 0.13, 0.9, i * 0.52, 1.72, 0).rotation.x = Math.PI / 2;
    }
  },
};

const sectors = {
  Manufacturing: ['machine', 'column', 'fence', 'rack'], Electronics: ['bench', 'cabinets', 'bench', 'column'],
  Automotive: ['car', 'column', 'car', 'fence'], Textiles: ['rolls', 'column', 'rolls', 'bench'],
  'Food processing': ['vats', 'cabinets', 'vats', 'fence'], Aerospace: ['aircraft', 'scaffold', 'column', 'bench'],
  Shipbuilding: ['hull', 'crane', 'pipes', 'scaffold'], Metalworking: ['machine', 'machine', 'column', 'rack'],
  Plastics: ['machine', 'vats', 'rack', 'column'], Printing: ['press', 'rolls', 'press', 'column'],
  Logistics: ['rack', 'dock', 'rack', 'dock'], Construction: ['concrete', 'scaffold', 'cones', 'crane'],
  Agriculture: ['barn', 'crops', 'trees', 'crops'], Energy: ['turbine', 'solar', 'transformer', 'pipes'],
  Mining: ['rocks', 'crane', 'rocks', 'pipes'], Maritime: ['containers', 'crane', 'water', 'hull'],
  Rail: ['railcar', 'tracks', 'lamps', 'column'], Aviation: ['aircraft', 'lamps', 'cones', 'dock'],
  Environment: ['trees', 'water', 'rocks', 'trees'], Utilities: ['pipes', 'transformer', 'pipes', 'lamps'],
  Healthcare: ['bed', 'cabinets', 'windows', 'bench'], Retail: ['shelves', 'shelves', 'plants', 'rack'],
  Hospitality: ['windows', 'table', 'sofa', 'plants'], Education: ['bench', 'windows', 'shelves', 'table'],
  Home: ['sofa', 'windows', 'plants', 'table'], Accessibility: ['windows', 'sofa', 'table', 'plants'],
  'Public spaces': ['trees', 'lamps', 'windows', 'plants'], 'Emergency response': ['tents', 'cones', 'lamps', 'rocks'],
  Recycling: ['bales', 'machine', 'bales', 'column'], Entertainment: ['stagelights', 'lamps', 'stagelights', 'sofa'],
};
// Floor finish per sector: [kind, base colour].
const floors = {
  soil: ['Agriculture', 'Mining', 'Environment', 'Emergency response'],
  tile: ['Healthcare', 'Retail', 'Food processing', 'Electronics'],
  wood: ['Home', 'Hospitality', 'Education', 'Accessibility'],
  asphalt: ['Construction', 'Rail', 'Aviation', 'Utilities', 'Maritime', 'Public spaces', 'Energy'],
};
const finishes = { soil: '#55442f', tile: '#4d5560', wood: '#6a4a31', asphalt: '#34373c', concrete: '#474b52' };

function floorTexture(kind) {
  const size = 512, canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const c = canvas.getContext('2d');
  if (!c) return null;
  c.fillStyle = finishes[kind];
  c.fillRect(0, 0, size, size);
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 5000; i++) {
    c.fillStyle = 'rgba(' + (random() > 0.5 ? '255,255,255' : '0,0,0') + ',' + (0.03 + random() * (kind === 'soil' ? 0.16 : 0.07)) + ')';
    const s = 1 + random() * (kind === 'soil' ? 7 : 3);
    c.fillRect(random() * size, random() * size, s, s);
  }
  c.strokeStyle = 'rgba(0,0,0,.28)';
  c.lineWidth = 2;
  const lines = kind === 'tile' ? 4 : kind === 'concrete' ? 2 : kind === 'wood' ? 8 : 0;
  for (let i = 0; i <= lines; i++) {
    const at = (i * size) / lines;
    c.beginPath(); c.moveTo(0, at); c.lineTo(size, at); c.stroke();
    if (kind !== 'wood') { c.beginPath(); c.moveTo(at, 0); c.lineTo(at, size); c.stroke(); }
  }
  const texture = new T.CanvasTexture(canvas);
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.colorSpace = T.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

// The item named in the use case, shown on a staging pallet.
const items = [
  [/carton|box|parcel|package|case/, 'cartons'], [/pipe|tube|rod|bar\b|billet|shaft/, 'tubes'],
  [/panel|sheet|board|plate|glass|wall|skin/, 'sheets'], [/bottle|vial|can\b|cans|jar|beverage|liquid|milk/, 'bottles'],
  [/fabric|garment|linen|towel|cloth|denim|textile|yarn|shirt|sock/, 'fabric'], [/wheel|tyre|tire|coil|cable|spool/, 'coils'],
  [/fruit|produce|crop|vegetable|tomato|apple|berry|bread|bakery|food|meal/, 'produce'], [/plant|seed|seedling|flower|tree|weed/, 'plants'],
  [/brick|tile|block|stone|rock|ore|core|sample/, 'bricks'], [/tote|bin|tray|crate|kit|tool|supply|supplies|book|luggage|bag/, 'totes'],
  [/bracket|casting|gear|part|component|fastener|fitting|motor|hub|frame|joint|seam|weld/, 'gears'],
];
function stage(k, task) {
  const text = task.title.toLowerCase();
  const found = items.find(([pattern]) => pattern.test(text))?.[1];
  // Inspection and survey tasks act on the asset itself, so nothing is staged.
  if (!found) return;
  const g = k.prop('Staged for this task: ' + task.title.toLowerCase(), -3.35, 0.75, 0.25);
  for (let i = -2; i <= 2; i++) k.box(g, WOOD, 0.19, 0.05, 0.95, i * 0.23, 0.14, 0);
  for (const z of [-0.4, 0, 0.4]) k.box(g, WOOD, 1.1, 0.1, 0.1, 0, 0.06, z);
  for (let i = 0; i < 6; i++) {
    const x = -0.34 + (i % 3) * 0.34, z = i < 3 ? -0.2 : 0.22;
    if (found === 'cartons') { k.box(g, CARTON, 0.31, 0.3, 0.36, x, 0.32, z); k.box(g, WHITE, 0.1, 0.07, 0.005, x, 0.33, z + 0.183); }
    else if (found === 'tubes') k.cyl(g, STEEL, 0.07, 0.95, x, 0.24 + (i < 3 ? 0 : 0.01), z * 0.6).rotation.x = Math.PI / 2;
    else if (found === 'sheets') k.box(g, i % 2 ? STEEL : WHITE, 0.98, 0.04, 0.82, 0, 0.19 + i * 0.047, 0);
    else if (found === 'bottles') { k.cyl(g, k.mat(0x8fd3ea, 0.08, 0.2, { transparent: true, opacity: 0.75 }), 0.09, 0.34, x, 0.34, z); k.cyl(g, ORANGE, 0.035, 0.06, x, 0.54, z); }
    else if (found === 'fabric') k.cyl(g, [BLUE, RED, WHITE][i % 3], 0.11, 0.8, x, 0.28, 0).rotation.x = Math.PI / 2;
    else if (found === 'coils') k.add(g, new T.TorusGeometry(0.14, 0.065, 14, 28), k.mat(DARK, 0.7), x, 0.24 + (i % 2) * 0.01, z).rotation.x = Math.PI / 2;
    else if (found === 'produce') { k.box(g, WOOD, 0.31, 0.2, 0.36, x, 0.27, z); for (let j = 0; j < 4; j++) k.ball(g, [ORANGE, RED, LEAF][i % 3], 0.075, x + (j % 2 ? 0.07 : -0.07), 0.42, z + (j < 2 ? 0.08 : -0.08)); }
    else if (found === 'plants') { k.cyl(g, 0x9c5334, 0.09, 0.18, x, 0.26, z, 0.12); k.ball(g, LEAF, 0.13, x, 0.47, z); }
    else if (found === 'bricks') { k.box(g, i % 2 ? RED : ROCK, 0.3, 0.13, 0.36, x, 0.23, z); k.box(g, i % 2 ? ROCK : RED, 0.3, 0.13, 0.36, x, 0.37, z); }
    else if (found === 'totes') { k.box(g, i % 2 ? BLUE : STEEL, 0.31, 0.26, 0.38, x, 0.3, z, 0.05); k.box(g, DARK, 0.26, 0.02, 0.32, x, 0.44, z); }
    else { const gear = k.cyl(g, k.mat(0xb9bfc7, 0.28, 0.9), 0.14, 0.09, x, 0.22, z); k.cyl(g, DARK, 0.05, 0.1, gear.position.x, 0.225, z); }
  }
}

export function dressWorld(scene, task) {
  const water = task.robot === 'Underwater robot';
  const floorKind = Object.keys(floors).find(kind => floors[kind].includes(task.sector)) ?? 'concrete';
  // Re-finish the builder's own ground plane instead of laying a second one over it.
  scene.updateMatrixWorld(true);
  const size = new T.Vector3(), bounds = new T.Box3(), texture = water ? null : floorTexture(floorKind);
  if (texture) {
    scene.traverse(mesh => {
      if (!mesh.isMesh || mesh.isInstancedMesh) return;
      bounds.setFromObject(mesh).getSize(size);
      if (size.x < 8 || size.z < 8 || size.y > 0.4 || bounds.max.y > 0.12) return;
      const map = texture.clone();
      map.repeat.set(size.x / 2.6, size.z / 2.6);
      mesh.material = new T.MeshStandardMaterial({ map, roughness: floorKind === 'tile' || floorKind === 'wood' ? 0.45 : 0.85, metalness: 0.05 });
    });
  }
  const root = new T.Group();
  root.name = 'world';
  scene.add(root);
  const k = kit(root);
  const list = sectors[task.sector] ?? sectors.Manufacturing;
  // Each workflow gets its own arrangement of its industry's surroundings.
  let shift = 0;
  for (const ch of task.group) shift = (shift + ch.charCodeAt(0)) % list.length;
  const spots = [[-3.3, -4.7, 0], [2.6, -5, 0], [-7.2, -2.2, Math.PI / 2], [7.4, -3.4, -Math.PI / 2]];
  spots.forEach(([x, z, turn], i) => {
    const name = list[(i + shift) % list.length];
    const g = k.prop(name[0].toUpperCase() + name.slice(1) + ' · ' + task.sector.toLowerCase() + ' surroundings', x, z, turn);
    parts[name](k, g);
  });
  if (!water) stage(k, task);
  repaint(scene, paletteFor(task.sector));
  if (task.sector === 'Healthcare' && task.robot === 'Assisted device' && /surg|examin|scope|patient|light/i.test(task.title))
    theatre(k, scene);
}

// Kinetic's own robot designs, built in code. Builders keep their motion paths;
// these helpers make the named joints follow them after every animation step.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// Detailed shapes are modelled in Blender (tools/*.py). Each named part of a file
// replaces the code-built meshes under one group, so joints and motion are unchanged.
// Uneven gloss and faint grime, fixed to each part, so no surface looks factory-flat.
const GRAIN = `
varying vec3 vWear;
float wearHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float wearNoise(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(wearHash(i), wearHash(i + vec3(1,0,0)), f.x), mix(wearHash(i + vec3(0,1,0)), wearHash(i + vec3(1,1,0)), f.x), f.y),
    mix(mix(wearHash(i + vec3(0,0,1)), wearHash(i + vec3(1,0,1)), f.x), mix(wearHash(i + vec3(0,1,1)), wearHash(i + vec3(1,1,1)), f.x), f.y), f.z);
}`;
function weather(material) {
  if (material.userData.weathered || material.emissive?.getHex()) return;
  material.userData.weathered = true;
  material.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 vWear;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvWear = position;');
    shader.fragmentShader = GRAIN + '\n' + shader.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        float blotch = wearNoise(vWear * 7.0) * 0.65 + wearNoise(vWear * 23.0) * 0.35;
        float speck = wearNoise(vWear * 160.0);
        diffuseColor.rgb *= 0.84 + 0.24 * blotch + 0.08 * speck;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = clamp(roughnessFactor + (blotch - 0.5) * 0.5 + (speck - 0.5) * 0.18, 0.05, 1.0);`);
  };
  material.needsUpdate = true;
}

const files = new Map();
export function swapModel(url, targets, paints, clear = []) {
  if (typeof window === 'undefined') return;
  if (!files.has(url)) files.set(url, new GLTFLoader().loadAsync(url));
  files.get(url).then(gltf => {
    const old = [];
    [...Object.values(targets), ...clear].forEach(target => target.traverse(o => { if (o.isMesh && !o.userData.model) old.push(o); }));
    old.forEach(o => o.removeFromParent());
    const model = gltf.scene.clone(true);
    for (const [name, target] of Object.entries(targets)) {
      for (const mesh of [...model.getObjectByName(name).children]) {
        if (paints) mesh.material = paints[mesh.material.name];
        weather(mesh.material);
        mesh.castShadow = mesh.receiveShadow = true;
        mesh.userData.model = true;
        target.add(mesh);
      }
    }
  }).catch(() => files.delete(url)); // The code-built shapes stay.
}

function kit() {
  const paint = (color, extra) => new T.MeshPhysicalMaterial({ color, roughness: 0.28, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.18, ...extra });
  const M = {
    orange: paint(0xff6418),
    white: paint(0xe9ebee, { metalness: 0.1 }),
    yellow: paint(0xf2b01e),
    black: paint(0x15171a, { roughness: 0.4, clearcoat: 0.5 }),
    steel: new T.MeshStandardMaterial({ color: 0xaeb4bd, roughness: 0.25, metalness: 0.95 }),
    rubber: new T.MeshStandardMaterial({ color: 0x0c0d0f, roughness: 0.85 }),
    visor: new T.MeshPhysicalMaterial({ color: 0x05070a, roughness: 0.04, metalness: 0.7, clearcoat: 1 }),
    glow: new T.MeshStandardMaterial({ color: 0x2a1005, emissive: 0xff7a2a, emissiveIntensity: 2.4 }),
  };
  const add = (parent, geometry, material, x = 0, y = 0, z = 0) => {
    const mesh = new T.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  };
  const group = (parent, x = 0, y = 0, z = 0) => {
    const g = new T.Group();
    g.position.set(x, y, z);
    parent.add(g);
    return g;
  };
  const box = (parent, material, w, h, d, x, y, z, r = Math.min(w, h, d) * 0.34) =>
    add(parent, new RoundedBoxGeometry(w, h, d, 5, r), material, x, y, z);
  const ball = (parent, material, r, x, y, z) => add(parent, new T.SphereGeometry(r, 40, 28), material, x, y, z);
  // Turned profile: [[radius, height], ...] with bevelled ends.
  const lathe = (parent, material, profile, x = 0, y = 0, z = 0) =>
    add(parent, new T.LatheGeometry(profile.map(([r, h]) => new T.Vector2(r, h)), 56), material, x, y, z);
  const disc = (parent, material, r, width, x, y, z, axis = 'z') => {
    const h = width / 2, b = Math.min(r, width) * 0.18;
    const mesh = lathe(parent, material, [[0, -h], [r - b, -h], [r, -h + b], [r, h - b], [r - b, h], [0, h]], x, y, z);
    if (axis === 'z') mesh.rotation.x = Math.PI / 2;
    if (axis === 'x') mesh.rotation.z = Math.PI / 2;
    return mesh;
  };
  // A motorised joint: black core, painted caps, light ring and bolts.
  const actuator = (parent, r, width, shell, x = 0, y = 0, z = 0, axis = 'z') => {
    const g = group(parent, x, y, z);
    if (axis === 'x') g.rotation.y = Math.PI / 2;
    disc(g, M.black, r, width * 0.72, 0, 0, 0);
    for (const s of [-1, 1]) {
      disc(g, shell, r * 0.94, width * 0.2, 0, 0, s * width * 0.45);
      disc(g, M.steel, r * 0.46, width * 0.05, 0, 0, s * width * 0.57);
      add(g, new T.TorusGeometry(r * 0.66, r * 0.035, 10, 56), M.glow, 0, 0, s * width * 0.556);
      for (let i = 0; i < 8; i++)
        disc(g, M.steel, r * 0.055, width * 0.04, Math.cos((i * Math.PI) / 4) * r * 0.8, Math.sin((i * Math.PI) / 4) * r * 0.8, s * width * 0.56);
    }
    return g;
  };
  const cable = (parent, points, r = 0.022) =>
    add(parent, new T.TubeGeometry(new T.CatmullRomCurve3(points.map(p => new T.Vector3(...p))), 40, r, 10), M.rubber);
  // Tapered shell hanging along +y (up = true) or -y from its joint.
  const limb = (parent, material, length, start, end, up = true) => {
    const mesh = lathe(parent, material, [
      [0, 0], [start * 0.72, 0.004], [start, length * 0.12], [start * 1.04, length * 0.3],
      [end * 0.94, length * 0.78], [end, length * 0.9], [end * 0.7, length], [0, length],
    ]);
    if (!up) mesh.rotation.z = Math.PI;
    return mesh;
  };
  return { M, add, group, box, ball, lathe, disc, actuator, cable, limb };
}

// Joints are registered by name with the local axis they turn about.
function mount(scene, parent, { position, hide = [], label, build, posed }) {
  const holder = new T.Group();
  holder.userData = { label, robot: true };
  holder.position.set(...position);
  parent.add(holder);
  const joints = new Map();
  const joint = (name, node, axis) => { joints.set(name, { node, axis: new T.Vector3(...axis) }); return node; };
  build(holder, kit(), joint);
  hide.forEach(object => { object.visible = false; });
  const set = (name, angle) => {
    const found = joints.get(name);
    if (found) found.node.quaternion.setFromAxisAngle(found.axis, angle);
  };
  (scene.userData.syncs ??= []).push(() => posed(set));
}

// Six-axis industrial arm: shoulder height, link lengths and tool length in scene units.
const SHOULDER = 1.044, UPPER = 1.218, FORE = 1.16, FLANGE = 0.365;
export function mountArm(scene, parent, base, hide) {
  const target = new T.Vector3();
  let aimed = false;
  mount(scene, parent, {
    position: base,
    hide,
    label: 'Six-axis industrial arm',
    build: (root, { M, group, box, lathe, disc, actuator, cable, limb, add }, joint) => {
      lathe(root, M.black, [[0, 0], [0.5, 0], [0.5, 0.07], [0.46, 0.1], [0, 0.1]]);
      for (let i = 0; i < 8; i++) disc(root, M.steel, 0.028, 0.03, Math.cos((i * Math.PI) / 4) * 0.43, 0.112, Math.sin((i * Math.PI) / 4) * 0.43, 'y');
      lathe(root, M.orange, [[0, 0.1], [0.4, 0.1], [0.38, 0.2], [0.29, 0.5], [0.3, 0.6], [0, 0.6]]);
      const yaw = joint('joint1', group(root), [0, 1, 0]);
      lathe(yaw, M.black, [[0, 0.6], [0.31, 0.6], [0.31, 0.68], [0.28, 0.7], [0, 0.7]]);
      box(yaw, M.orange, 0.46, 0.4, 0.5, 0, 0.84, 0, 0.14);
      const shoulder = joint('joint2', group(yaw, 0, SHOULDER, 0), [0, 0, -1]);
      actuator(shoulder, 0.29, 0.66, M.orange);
      limb(shoulder, M.orange, UPPER, 0.215, 0.17);
      box(shoulder, M.black, 0.05, UPPER * 0.55, 0.19, -0.19, UPPER * 0.5, 0, 0.02);
      cable(shoulder, [[-0.2, 0.1, 0.2], [-0.34, UPPER * 0.4, 0.19], [-0.3, UPPER * 0.85, 0.2], [-0.12, UPPER + 0.1, 0.22]], 0.035);
      const elbow = joint('joint4', group(shoulder, 0, UPPER, 0), [0, 0, -1]);
      actuator(elbow, 0.23, 0.54, M.orange);
      limb(elbow, M.orange, FORE, 0.175, 0.105);
      box(elbow, M.orange, 0.26, 0.42, 0.34, -0.08, 0.08, 0, 0.1);
      add(elbow, new T.TorusGeometry(0.145, 0.012, 10, 64), M.glow, 0, FORE * 0.62, 0).rotation.x = Math.PI / 2;
      cable(elbow, [[-0.12, -0.05, 0.22], [-0.27, FORE * 0.35, 0.17], [-0.18, FORE * 0.8, 0.13], [-0.1, FORE, 0.14]], 0.03);
      const wrist = joint('joint6', group(elbow, 0, FORE, 0), [0, 0, -1]);
      actuator(wrist, 0.135, 0.34, M.white);
      limb(wrist, M.white, FLANGE - 0.05, 0.095, 0.075);
      disc(wrist, M.steel, 0.095, 0.05, 0, FLANGE - 0.025, 0, 'y');
      swapModel('robots/arm.glb', { base: root, yaw, shoulder, elbow, wrist }, M);
    },
    posed: set => {
      if (!aimed) return;
      const x = target.x - base[0], z = target.z - base[2], r = Math.hypot(x, z),
        dy = target.y + FLANGE - base[1] - SHOULDER;
      const bend = Math.acos(T.MathUtils.clamp((r * r + dy * dy - UPPER ** 2 - FORE ** 2) / (2 * UPPER * FORE), -1, 1));
      const lean = Math.atan2(r, dy) - Math.atan2(FORE * Math.sin(bend), UPPER + FORE * Math.cos(bend));
      set('joint1', Math.atan2(-z, x));
      set('joint2', lean);
      set('joint4', bend);
      set('joint6', Math.PI - lean - bend);
    },
  });
  return (x, y, z) => { target.set(x, y, z); aimed = true; };
}

// Four-legged inspection robot, facing +x, hips at hipHeight.
const LEG = 0.38;
export function mountQuadruped(scene, rig, legs, hipHeight, hide) {
  mount(scene, rig, {
    position: [0, hipHeight, 0],
    hide,
    label: 'Four-legged inspection robot',
    build: (root, { M, group, box, ball, disc, actuator, limb }, joint) => {
      const parts = { body: root };
      box(root, M.orange, 0.86, 0.2, 0.34, 0, 0.04, 0, 0.09);
      box(root, M.black, 0.62, 0.1, 0.36, -0.02, -0.04, 0, 0.04);
      box(root, M.black, 0.44, 0.06, 0.24, -0.06, 0.165, 0, 0.025);
      box(root, M.orange, 0.2, 0.19, 0.28, 0.51, 0.06, 0, 0.08);
      box(root, M.visor, 0.03, 0.09, 0.22, 0.615, 0.07, 0, 0.014);
      for (const z of [-0.055, 0.055]) disc(root, M.glow, 0.018, 0.012, 0.633, 0.07, z, 'x');
      disc(root, M.black, 0.075, 0.07, -0.2, 0.23, 0, 'y');
      disc(root, M.steel, 0.058, 0.035, -0.2, 0.28, 0, 'y');
      for (const [name, x, z] of [['FL', 0.33, -0.2], ['FR', 0.33, 0.2], ['RL', -0.33, -0.2], ['RR', -0.33, 0.2]]) {
        const side = Math.sign(z);
        actuator(root, 0.1, 0.11, M.black, x, 0, z * 0.95);
        const thigh = joint(name + '_thigh_joint', group(root, x, 0, z + side * 0.06), [0, 0, -1]);
        actuator(thigh, 0.085, 0.1, M.orange);
        limb(thigh, M.orange, LEG, 0.07, 0.042, false).scale.z = 0.62;
        const calf = joint(name + '_calf_joint', group(thigh, 0, -LEG, 0), [0, 0, -1]);
        actuator(calf, 0.052, 0.09, M.black);
        limb(calf, M.black, LEG - 0.03, 0.036, 0.022, false);
        ball(calf, M.rubber, 0.044, 0, -LEG + 0.01, 0);
        parts['thigh_' + name] = thigh;
        parts['calf_' + name] = calf;
      }
      swapModel('robots/quad.glb', parts, M);
    },
    posed: set => {
      for (const { hip, knee } of legs) {
        const id = (hip.position.x > 0 ? 'F' : 'R') + (hip.position.z < 0 ? 'L' : 'R');
        const bend = T.MathUtils.clamp(Math.abs(knee.rotation.z) / 2, 0.5, 0.9);
        const swing = hip.rotation.z + knee.rotation.z / 2;
        set(id + '_thigh_joint', bend - swing);
        set(id + '_calf_joint', -2 * bend);
      }
    },
  });
}

// Humanoid facing +z, standing on floor.
export function mountHumanoid(scene, rig, hands, floor, hide) {
  mount(scene, rig, {
    position: [0, floor, 0],
    hide,
    label: 'Humanoid robot',
    build: (root, { M, add, group, box, ball, lathe, disc, actuator, cable, limb }, joint) => {
      const torso = group(root, 0, 0, 0);
      torso.userData.keep = true;
      for (const s of [-1, 1]) {
        const x = s * 0.16;
        box(torso, M.white, 0.17, 0.09, 0.32, x, 0.075, 0.04, 0.042);
        box(torso, M.rubber, 0.18, 0.035, 0.33, x, 0.018, 0.04, 0.015);
        actuator(torso, 0.062, 0.12, M.white, x, 0.16, 0, 'x');
        const shin = group(torso, x, 0.17, 0);
        limb(shin, M.white, 0.43, 0.062, 0.092);
        box(shin, M.black, 0.04, 0.26, 0.04, 0, 0.22, -0.09, 0.015);
        actuator(torso, 0.082, 0.15, M.white, x, 0.62, 0, 'x');
        const thigh = group(torso, x, 0.65, 0);
        limb(thigh, M.white, 0.42, 0.082, 0.112);
        add(thigh, new T.TorusGeometry(0.097, 0.006, 8, 48), M.glow, 0, 0.3, 0).rotation.x = Math.PI / 2;
        actuator(torso, 0.1, 0.16, M.white, x, 1.08, 0, 'x');
      }
      box(torso, M.black, 0.34, 0.15, 0.22, 0, 1.11, 0, 0.065);
      lathe(torso, M.black, [[0, 1.16], [0.11, 1.16], [0.09, 1.21], [0.115, 1.24], [0.095, 1.27], [0.13, 1.31], [0, 1.31]]);
      const chest = lathe(torso, M.white, [[0, 1.27], [0.14, 1.28], [0.19, 1.37], [0.25, 1.52], [0.26, 1.61], [0.21, 1.68], [0.09, 1.71], [0, 1.71]]);
      chest.scale.z = 0.66;
      box(torso, M.black, 0.2, 0.13, 0.04, 0, 1.5, 0.155, 0.018);
      disc(torso, M.glow, 0.032, 0.012, 0, 1.5, 0.182);
      lathe(torso, M.black, [[0, 1.69], [0.072, 1.69], [0.056, 1.76], [0.066, 1.82], [0, 1.82]]);
      for (const s of [-1, 1]) cable(torso, [[s * 0.07, 1.68, 0.05], [s * 0.095, 1.76, 0.02], [s * 0.06, 1.84, -0.01]], 0.012);
      const head = group(torso, 0, 1.93, 0);
      ball(head, M.white, 0.16, 0, 0, -0.012).scale.set(0.94, 1.08, 1.03);
      const visor = add(head, new T.SphereGeometry(0.163, 48, 24, Math.PI * 0.12, Math.PI * 0.76, Math.PI * 0.34, Math.PI * 0.27), M.visor, 0, 0, 0.012);
      visor.scale.set(0.96, 1.08, 1.04);
      box(head, M.white, 0.15, 0.06, 0.1, 0, -0.115, 0.09, 0.028);
      for (const s of [-1, 1]) {
        disc(head, M.black, 0.062, 0.035, s * 0.152, 0, -0.01, 'x');
        add(head, new T.TorusGeometry(0.043, 0.007, 10, 48), M.glow, s * 0.172, 0, -0.01).rotation.y = Math.PI / 2;
      }
      for (const { s } of hands) {
        const side = s > 0 ? 'left' : 'right';
        ball(torso, M.black, 0.078, s * 0.29, 1.59, 0);
        const roll = joint(side + '_shoulder_roll_joint', group(root, s * 0.34, 1.6, 0), [0, 0, 1]);
        const pitch = joint(side + '_shoulder_pitch_joint', group(roll), [1, 0, 0]);
        ball(pitch, M.white, 0.108, s * 0.015, 0, 0).scale.set(1, 0.94, 1);
        limb(pitch, M.white, 0.36, 0.066, 0.052, false);
        const elbow = joint(side + '_elbow_joint', group(pitch, 0, -0.37, 0), [-1, 0, 0]);
        actuator(elbow, 0.052, 0.12, M.white, 0, 0, 0, 'x');
        limb(elbow, M.white, 0.31, 0.058, 0.038, false);
        disc(elbow, M.black, 0.038, 0.035, 0, -0.325, 0, 'y');
        box(elbow, M.black, 0.072, 0.092, 0.038, 0, -0.39, 0, 0.018);
        for (let f = 0; f < 4; f++) box(elbow, M.white, 0.014, 0.085, 0.022, (f - 1.5) * 0.019, -0.474, 0.003, 0.007);
        box(elbow, M.white, 0.018, 0.064, 0.022, -s * 0.05, -0.41, 0.018, 0.009).rotation.z = -s * 0.5;
        pitch.userData.keep = elbow.userData.keep = true;
        const tag = side[0];
        swapModel('robots/humanoid.glb', { ['upper_' + tag]: pitch }, M);
        swapModel('robots/humanoid.glb', { ['fore_' + tag]: elbow }, M);
      }
      swapModel('robots/humanoid.glb', { body: torso }, M);
    },
    posed: set => {
      for (const { shoulder, elbow, s } of hands) {
        const side = s > 0 ? 'left' : 'right';
        set(side + '_shoulder_roll_joint', s * Math.abs(shoulder.rotation.z));
        set(side + '_shoulder_pitch_joint', shoulder.rotation.x);
        set(side + '_elbow_joint', Math.abs(elbow.rotation.z));
      }
    },
  });
}

// Vehicles return their wheel or propeller groups so each scene keeps spinning them.
export function makeRover(parent, { length, width, top, radius, wx, wz, model = 'rover' }) {
  const { M, group, box, disc, lathe, add } = kit();
  const bottom = radius * 0.55, height = top - bottom;
  parent.userData = { ...parent.userData, label: 'Autonomous mobile robot', robot: true };
  const hull = group(parent, 0, 0, 0);
  hull.userData.keep = true;
  box(hull, M.black, length * 0.99, height * 0.42, width * 0.86, 0, bottom + height * 0.21, 0, height * 0.16);
  box(hull, M.orange, length, height * 0.6, width * 0.82, 0, bottom + height * 0.62, 0, height * 0.24);
  box(hull, M.black, length * 0.9, 0.028, width * 0.76, 0, top - 0.012, 0, 0.012);
  for (const end of [-1, 1]) {
    box(hull, M.visor, 0.024, height * 0.34, width * 0.6, end * (length / 2 - 0.004), bottom + height * 0.55, 0, 0.011);
    for (const z of [-0.2, 0.2])
      box(hull, M.glow, 0.012, 0.022, width * 0.15, end * (length / 2 + 0.009), bottom + height * 0.55, z * width, 0.005);
  }
  for (const side of [-1, 1]) box(hull, M.glow, length * 0.34, 0.011, 0.008, 0, bottom + height * 0.45, side * width * 0.412, 0.003);
  // Lidar puck on the front corner, below the deck so loads stay clear.
  const lidar = group(hull, length / 2 - 0.05, bottom + 0.03, width / 2 - 0.06);
  disc(lidar, M.black, 0.05, 0.07, 0, 0, 0, 'y');
  add(lidar, new T.TorusGeometry(0.047, 0.006, 8, 40), M.glow).rotation.x = Math.PI / 2;
  const wheels = [];
  for (const x of [-wx, wx])
    for (const side of [-1, 1]) {
      const wheel = group(parent, x, radius, side * wz);
      wheel.userData.keep = true;
      lathe(wheel, M.rubber, [[radius * 0.62, -0.052], [radius * 0.92, -0.058], [radius, -0.035], [radius, 0.035], [radius * 0.92, 0.058], [radius * 0.62, 0.052]]).rotation.x = Math.PI / 2;
      disc(wheel, M.steel, radius * 0.64, 0.104, 0, 0, 0);
      for (let i = 0; i < 5; i++)
        box(wheel, M.black, radius * 0.42, radius * 0.13, 0.012, Math.cos(i * 1.2566) * radius * 0.3, Math.sin(i * 1.2566) * radius * 0.3, side * 0.054, 0.005).rotation.z = i * 1.2566;
      disc(wheel, M.orange, radius * 0.17, 0.03, 0, 0, side * 0.055);
      const arch = add(parent, new T.TorusGeometry(radius * 1.13, 0.022, 10, 40, Math.PI), M.black, x, radius, side * wz * 0.99);
      arch.scale.z = 2.2;
      wheels.push(wheel);
    }
  // The Blender hull is modelled at length 1.16, width 0.786 and top 0.478, from its underside up.
  const skin = group(parent, 0, bottom, 0);
  skin.scale.set(length / 1.16, height / 0.395, width / 0.786);
  swapModel(`robots/${model}.glb`, { body: skin }, M, [hull]);
  for (const wheel of wheels) {
    const tyre = group(wheel, 0, 0, 0);
    tyre.scale.set(radius / 0.151, radius / 0.151, 1);
    swapModel(`robots/${model}.glb`, { wheel: tyre }, M, [wheel]);
  }
  return wheels;
}

// Quadcopter: x and z are the motor offsets, y the propeller height.
export function makeDrone(parent, { x: span, z: depth, y }) {
  const { M, add, group, box, ball, disc, lathe, cable } = kit();
  parent.userData = { ...parent.userData, label: 'Inspection drone', robot: true };
  const body = group(parent, 0, 0, 0);
  body.userData.keep = true;
  ball(body, M.orange, 0.22, 0, 0.035, 0).scale.set(1.5, 0.5, 0.95);
  ball(body, M.black, 0.2, 0, -0.035, 0).scale.set(1.45, 0.45, 0.92);
  box(body, M.visor, 0.07, 0.07, 0.2, 0.3, 0.015, 0, 0.03);
  box(body, M.black, 0.24, 0.05, 0.17, -0.04, 0.14, 0, 0.022);
  disc(body, M.steel, 0.038, 0.03, 0.09, 0.15, 0, 'y');
  swapModel('robots/drone.glb', { body }, M);
  const rotors = [];
  for (const sx of [-1, 1])
    for (const sz of [-1, 1]) {
      const end = [sx * span, y - 0.085, sz * depth];
      const from = new T.Vector3(sx * 0.16, 0.02, sz * 0.09), reach = new T.Vector3(...end).sub(from);
      const spar = group(parent, from.x, from.y, from.z);
      spar.quaternion.setFromUnitVectors(new T.Vector3(1, 0, 0), reach.clone().normalize());
      const boom = group(spar, 0, 0, 0), pod = group(parent, ...end);
      cable(boom, [[0, 0, 0], [0.5, 0, 0], [1, 0, 0]], 0.028);
      boom.scale.x = reach.length();
      boom.userData.keep = pod.userData.keep = true;
      lathe(pod, M.black, [[0, -0.05], [0.05, -0.05], [0.066, -0.02], [0.066, 0.04], [0.04, 0.062], [0, 0.062]]);
      swapModel('robots/drone.glb', { boom }, M);
      swapModel('robots/drone.glb', { pod }, M);
      add(parent, new T.TorusGeometry(0.066, 0.006, 8, 40), sx > 0 ? M.glow : M.steel, ...end).rotation.x = Math.PI / 2;
      const rotor = group(parent, sx * span, y, sz * depth);
      disc(rotor, M.steel, 0.022, 0.036, 0, 0, 0, 'y');
      for (const blade of [-1, 1]) {
        const vane = ball(rotor, M.black, 0.13, blade * 0.13, 0.006, 0);
        vane.scale.set(1, 0.035, 0.19);
        vane.rotation.x = blade * 0.14;
      }
      swapModel('robots/drone.glb', { rotor }, M);
      rotors.push(rotor);
    }
  return rotors;
}

// Inspection submersible with four ducted thrusters at (x, y, z).
export function makeSubmarine(parent, { x: span, z: depth, y }) {
  const { M, add, group, box, ball, disc, cable } = kit();
  parent.userData = { ...parent.userData, label: 'Underwater inspection robot', robot: true };
  const body = group(parent, 0, 0, 0);
  body.userData.keep = true;
  box(body, M.orange, 0.78, 0.17, 0.46, 0, 0.14, 0, 0.08);
  box(body, M.black, 0.56, 0.2, 0.34, -0.03, -0.03, 0, 0.07);
  disc(body, M.steel, 0.1, 0.2, 0.24, -0.03, 0, 'x');
  ball(body, M.visor, 0.092, 0.36, -0.03, 0);
  add(body, new T.TorusGeometry(0.098, 0.012, 10, 40), M.black, 0.35, -0.03, 0).rotation.y = Math.PI / 2;
  for (const side of [-1, 1]) {
    cable(body, [[-0.46, 0.2, side * 0.25], [-0.5, -0.1, side * 0.25], [-0.34, -0.23, side * 0.25], [0.34, -0.23, side * 0.25], [0.5, -0.1, side * 0.25], [0.46, 0.2, side * 0.25]], 0.028);
    disc(body, M.black, 0.055, 0.09, 0.42, 0.13, side * 0.17, 'x');
    disc(body, M.glow, 0.04, 0.012, 0.47, 0.13, side * 0.17, 'x');
    box(body, M.steel, 0.2, 0.028, 0.028, 0.48, -0.17, side * 0.075, 0.01).rotation.z = -0.3;
    box(body, M.black, 0.09, 0.022, 0.022, 0.6, -0.215, side * 0.055, 0.008).rotation.y = side * 0.35;
  }
  cable(body, [[-0.38, 0.2, 0], [-0.62, 0.36, 0.04], [-0.82, 0.62, -0.03], [-0.9, 1.0, 0]], 0.016);
  swapModel('robots/sub.glb', { body }, M);
  const rotors = [];
  for (const sx of [-1, 1])
    for (const sz of [-1, 1]) {
      const hub = group(parent, sx * span, y, sz * depth);
      hub.rotation.x = Math.PI / 2;
      const duct = group(hub);
      duct.userData.keep = true;
      add(duct, new T.TorusGeometry(0.115, 0.028, 16, 48), M.black).rotation.x = Math.PI / 2;
      add(duct, new T.TorusGeometry(0.115, 0.007, 8, 48), M.glow, 0, 0.03, 0).rotation.x = Math.PI / 2;
      swapModel('robots/sub.glb', { duct }, M);
      const rotor = group(hub);
      rotor.userData.keep = true;
      disc(rotor, M.steel, 0.03, 0.06, 0, 0, 0, 'y');
      for (let i = 0; i < 4; i++) {
        const arm = group(rotor);
        arm.rotation.y = (i * Math.PI) / 2;
        box(arm, M.steel, 0.075, 0.008, 0.038, 0.055, 0, 0, 0.003).rotation.x = 0.45;
      }
      box(parent, M.black, Math.abs(sx * span) * 0.5, 0.035, 0.035, sx * span * 0.75, y, sz * depth * 0.8, 0.012);
      swapModel('robots/sub.glb', { rotor }, M);
      rotors.push(rotor);
    }
  return rotors;
}

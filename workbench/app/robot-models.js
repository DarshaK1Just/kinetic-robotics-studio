// Kinetic's own robot designs, built in code. Builders keep their motion paths;
// these helpers make the named joints follow them after every animation step.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function kit() {
  const paint = (color, extra) => new T.MeshPhysicalMaterial({ color, roughness: 0.28, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.18, ...extra });
  const M = {
    orange: paint(0xff6418),
    white: paint(0xe9ebee, { metalness: 0.1 }),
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
function mount(scene, parent, { position, hide = [], build, posed }) {
  const holder = new T.Group();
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
    build: (root, { M, group, box, ball, disc, actuator, limb }, joint) => {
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
      }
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
    build: (root, { M, add, group, box, ball, lathe, disc, actuator, cable, limb }, joint) => {
      for (const s of [-1, 1]) {
        const x = s * 0.16;
        box(root, M.white, 0.17, 0.09, 0.32, x, 0.075, 0.04, 0.042);
        box(root, M.rubber, 0.18, 0.035, 0.33, x, 0.018, 0.04, 0.015);
        actuator(root, 0.062, 0.12, M.white, x, 0.16, 0, 'x');
        const shin = group(root, x, 0.17, 0);
        limb(shin, M.white, 0.43, 0.062, 0.092);
        box(shin, M.black, 0.04, 0.26, 0.04, 0, 0.22, -0.09, 0.015);
        actuator(root, 0.082, 0.15, M.white, x, 0.62, 0, 'x');
        const thigh = group(root, x, 0.65, 0);
        limb(thigh, M.white, 0.42, 0.082, 0.112);
        add(thigh, new T.TorusGeometry(0.097, 0.006, 8, 48), M.glow, 0, 0.3, 0).rotation.x = Math.PI / 2;
        actuator(root, 0.1, 0.16, M.white, x, 1.08, 0, 'x');
      }
      box(root, M.black, 0.34, 0.15, 0.22, 0, 1.11, 0, 0.065);
      lathe(root, M.black, [[0, 1.16], [0.11, 1.16], [0.09, 1.21], [0.115, 1.24], [0.095, 1.27], [0.13, 1.31], [0, 1.31]]);
      const chest = lathe(root, M.white, [[0, 1.27], [0.14, 1.28], [0.19, 1.37], [0.25, 1.52], [0.26, 1.61], [0.21, 1.68], [0.09, 1.71], [0, 1.71]]);
      chest.scale.z = 0.66;
      box(root, M.black, 0.2, 0.13, 0.04, 0, 1.5, 0.155, 0.018);
      disc(root, M.glow, 0.032, 0.012, 0, 1.5, 0.182);
      lathe(root, M.black, [[0, 1.69], [0.072, 1.69], [0.056, 1.76], [0.066, 1.82], [0, 1.82]]);
      for (const s of [-1, 1]) cable(root, [[s * 0.07, 1.68, 0.05], [s * 0.095, 1.76, 0.02], [s * 0.06, 1.84, -0.01]], 0.012);
      const head = group(root, 0, 1.93, 0);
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
        ball(root, M.black, 0.078, s * 0.29, 1.59, 0);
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
      }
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

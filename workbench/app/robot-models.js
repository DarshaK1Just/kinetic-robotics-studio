// Real robot geometry from MuJoCo Menagerie (see public/robots/*.LICENSE.txt).
// Builders keep their own motion paths; these helpers make the real joints follow them.
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const cache = new Map();
function load(name) {
  if (typeof window === 'undefined') return new Promise(() => {});
  if (!cache.has(name)) cache.set(name, new GLTFLoader().loadAsync('/robots/' + name + '.glb').then(g => g.scene));
  return cache.get(name);
}
export const robotsReady = () => Promise.allSettled([...cache.values()]);

// Adds a z-up robot to parent. `posed` runs after every animation step once it has loaded.
function mount(scene, parent, name, { position = [0, 0, 0], scale = 1, yaw = 0, hide = [], posed }) {
  const holder = new T.Group();
  holder.position.set(...position);
  holder.rotation.y = yaw;
  holder.scale.setScalar(scale);
  parent.add(holder);
  let joints;
  const sync = () => { if (joints) posed((id, angle) => {
    const joint = joints.get(id);
    if (!joint) return;
    const [low, high] = joint.info.range;
    joint.node.quaternion.copy(joint.rest).multiply(joint.turn.setFromAxisAngle(joint.axis, T.MathUtils.clamp(angle, low, high)));
  }); };
  (scene.userData.syncs ??= []).push(sync);
  load(name).then(source => {
    if (holder.userData.disposed) return;
    const model = source.clone(true);
    model.rotation.x = -Math.PI / 2;
    joints = new Map();
    model.traverse(node => {
      if (node.isMesh) node.castShadow = node.receiveShadow = true;
      const info = node.userData.joint;
      if (info) joints.set(info.name, { node, info, rest: node.quaternion.clone(), turn: new T.Quaternion(), axis: new T.Vector3(...info.axis) });
    });
    holder.add(model);
    hide.forEach(object => { object.visible = false; });
    sync();
  }).catch(() => {});
}

// KUKA iiwa with joints 3, 5 and 7 held: the flange reaches the target from above.
const SCALE = 2.9, SHOULDER = 0.36, UPPER = 0.42 * SCALE, FORE = 0.4 * SCALE, FLANGE = 0.126 * SCALE;
export function mountArm(scene, parent, base, hide) {
  const target = new T.Vector3();
  let aimed = false;
  mount(scene, parent, 'iiwa', {
    position: [base[0], base[1], base[2]], scale: SCALE, hide,
    posed: set => {
      if (!aimed) return;
      const x = target.x - base[0], z = target.z - base[2], r = Math.hypot(x, z),
        dy = target.y + FLANGE - base[1] - SHOULDER * SCALE;
      const bend = Math.acos(T.MathUtils.clamp((r * r + dy * dy - UPPER ** 2 - FORE ** 2) / (2 * UPPER * FORE), -1, 1));
      const lean = Math.atan2(r, dy) - Math.atan2(FORE * Math.sin(bend), UPPER + FORE * Math.cos(bend));
      set('joint1', Math.atan2(-z, x));
      set('joint2', lean);
      set('joint4', -bend);
      set('joint6', Math.PI - lean - bend);
    },
  });
  return (x, y, z) => { target.set(x, y, z); aimed = true; };
}

// Unitree Go2 follows the hip and knee angles of the stand-in legs.
export function mountQuadruped(scene, rig, legs, hipHeight, hide) {
  mount(scene, rig, 'go2', {
    position: [0, hipHeight - 0.445 * 1.65, 0], scale: 1.65, hide, // the Go2 base sits 0.445 up in its own file
    posed: set => {
      for (const { hip, knee } of legs) {
        const id = (hip.position.x > 0 ? 'F' : 'R') + (hip.position.z < 0 ? 'L' : 'R');
        const bend = T.MathUtils.clamp(Math.abs(knee.rotation.z) / 2, 0.5, 1.2);
        const swing = hip.rotation.z + knee.rotation.z / 2;
        set(id + '_thigh_joint', bend - swing);
        set(id + '_calf_joint', -2 * bend);
      }
    },
  });
}

// Unitree G1 follows the stand-in shoulders and elbows.
export function mountHumanoid(scene, rig, hands, floor, hide) {
  const scale = 1.5;
  mount(scene, rig, 'g1', {
    position: [0, floor, 0], scale, yaw: -Math.PI / 2, hide,
    posed: set => {
      for (const { shoulder, elbow, s } of hands) {
        const side = s > 0 ? 'left' : 'right';
        set(side + '_shoulder_roll_joint', s * Math.abs(shoulder.rotation.z));
        set(side + '_shoulder_pitch_joint', shoulder.rotation.x);
        set(side + '_elbow_joint', 1.45 - Math.abs(elbow.rotation.z));
      }
    },
  });
}

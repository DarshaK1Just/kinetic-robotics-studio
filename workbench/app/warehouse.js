import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// Dimensions are metres. The load follows the driven rollers only when
// the vehicle and the receiving conveyor are aligned and stationary.
export function warehouse(scene) {
  const paint = (color, metalness = 0.22, roughness = 0.54) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const steel = paint(0x8f9ba4, 0.59, 0.32);
  const frame = paint(0x343c46, 0.45);
  const ink = paint(0x15191d, 0.22);
  const tire = paint(0x111315, 0.02, 0.8);
  const orange = paint(0xf06119, 0.25, 0.32);
  const gold = paint(0xffad32);
  const paper = paint(0xe8e4d7, 0);
  const kraft = paint(0xbf8856, 0, 0.88);
  const tape = paint(0x99663c, 0.1, 0.37);
  const floor = paint(0x45494d, 0.1, 0.68);
  const rack = paint(0x34475d, 0.43);
  const signal = new T.MeshBasicMaterial({ color: 0xb1edff });
  const alarm = new T.MeshBasicMaterial({ color: 0xff3b17 });
  const world = new T.Group();
  const robot = new T.Group();
  scene.add(robot, world);
  const place = (parent, geometry, material, x, y, z) => {
    const obj = new T.Mesh(geometry, material);
    obj.position.set(x, y, z);
    obj.castShadow = obj.receiveShadow = true;
    parent.add(obj);
    return obj;
  };
  const box = (parent, color, x, y, z, w, h, d, r = 0) =>
    place(parent, r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d), color, x, y, z);
  function roller(parent, color, x, y, z, r, width) {
    const item = place(parent, new T.CylinderGeometry(r, r, width, 24), color, x, y, z);
    item.rotation.x = Math.PI / 2;
    return item;
  }
  // Batch the static rack, cartons and lane markings to keep draw calls low.
  function batch(group) {
    const buckets = new Map();
    for (const part of group.children) {
      part.updateMatrix();
      const geo = part.geometry.index ? part.geometry.toNonIndexed() : part.geometry.clone();
      geo.applyMatrix4(part.matrix);
      if (!buckets.has(part.material)) buckets.set(part.material, []);
      buckets.get(part.material).push(geo);
      part.geometry.dispose();
    }
    group.clear();
    for (const [material, geos] of buckets) {
      place(group, mergeGeometries(geos), material, 0, 0, 0);
      geos.forEach((geo) => geo.dispose());
    }
  }
  function carton(parent, x, y, z, w, h, d, color, detail = false) {
    box(parent, color, x, y + h / 2, z, w, h, d, detail ? 0.009 : 0);
    box(parent, tape, x, y + h + 0.001, z, w, 0.003, d * 0.13);
    box(parent, tape, x + w / 2 + 0.001, y + h * 0.85, z, 0.003, h * 0.3, d * 0.13);
    box(parent, paper, x - w * 0.19, y + h * 0.57, z + d / 2 + 0.002, w * 0.29, h * 0.29, 0.004);
    if (detail) {
      for (let i = 0; i < 18; i++) {
        box(
          parent,
          ink,
          x - w * 0.3 + i * w * 0.0125,
          y + h * 0.53,
          z + d / 2 + 0.005,
          ((i % 3) + 1) * 0.002,
          h * 0.094,
          0.002,
        );
      }
      box(parent, ink, x - w * 0.206, y + h * 0.65, z + d / 2 + 0.005, w * 0.17, 0.012, 0.002);
      box(parent, ink, x - w * 0.24, y + h * 0.61, z + d / 2 + 0.005, w * 0.1, 0.008, 0.002);
      for (const offset of [0.22, 0.3]) {
        box(parent, ink, x + w * offset, y + h * 0.36, z + d / 2 + 0.002, 0.012, 0.063, 0.003);
        box(parent, ink, x + w * offset, y + h * 0.43, z + d / 2 + 0.003, 0.031, 0.03, 0.002).rotation.z =
          Math.PI / 4;
      }
      box(parent, ink, x + w * 0.26, y + h * 0.27, z + d / 2 + 0.002, 0.102, 0.012, 0.003);
    }
  }
  box(scene, floor, 0, -0.065, 0, 50, 0.13, 50).castShadow = false;
  for (let i = -6; i <= 6; i++) {
    box(world, frame, i * 2.3, 0.001, 0, 0.008, 0.002, 30);
    box(world, frame, 0, 0.001, i * 2.3, 30, 0.002, 0.008);
  }
  for (const side of [-1, 1]) {
    box(world, gold, 0, 0.003, side * 1.02, 19, 0.003, 0.046);
    box(world, paper, 0, 0.003, side * 1.104, 19, 0.003, 0.011);
  }
  for (let i = -8; i <= 8; i++) box(world, paper, i * 0.57, 0.004, 0.81, 0.24, 0.003, 0.022);
  for (let i = 0; i < 9; i++)
    box(world, gold, 1.57 + i * 0.19, 0.006, 0.71, 0.086, 0.004, 0.22).rotation.y = -0.44;
  const skins = [kraft, paint(0xd3ab7d, 0, 0.83), paint(0x976944, 0, 0.91)];
  for (let i = -4; i <= 4; i++) {
    const x = i * 2.05;
    for (const z of [-2.86, -1.69]) {
      box(world, rack, x, 2.1, z, 0.1, 4.2, 0.115);
      box(world, gold, x, 0.2, z, 0.154, 0.4, 0.148);
    }
    if (i === 4) continue;
    for (let level = 0; level < 4; level++) {
      const y = 0.23 + level * 1.05;
      box(world, frame, x + 1.025, y, -2.275, 1.99, 0.09, 1.17);
      box(world, orange, x + 1.025, y, -1.675, 1.98, 0.105, 0.055);
      box(world, paper, x + 0.3, y, -1.642, 0.27, 0.062, 0.01);
      if ((level + i + 4) % 7 === 0) continue;
      for (let j = 0; j < 3; j++) {
        const cx = x + 0.39 + j * 0.632;
        const h = 0.38 + 0.035 * ((j + level + 4 + i) % 3);
        const color = skins[(j + level + i + 4) % 3];
        carton(world, cx, y + 0.05, -2.15, 0.6, h, 0.8, color);
        if ((i + j + level) % 3) carton(world, cx, y + 0.05 + h, -2.15, 0.6, h, 0.8, color);
      }
    }
  }
  // Roller deck and receiving station share the same top plane.
  const deck = 0.61;
  function conveyor(parent, x, n) {
    for (const side of [-1, 1]) {
      box(parent, frame, x, deck - 0.06, side * 0.433, n * 0.1, 0.116, 0.043);
      box(parent, steel, x, deck - 0.009, side * 0.433, n * 0.1, 0.014, 0.045);
    }
    for (let j = 0; j < n; j++)
      roller(parent, steel, x + (j - (n - 1) / 2) * 0.1, deck - 0.044, 0, 0.044, 0.825);
  }
  conveyor(world, 2.5, 20);
  for (const x of [1.62, 3.37])
    for (const z of [-0.407, 0.407]) {
      box(world, frame, x, 0.26, z, 0.08, 0.52, 0.08);
      box(world, steel, x, 0.025, z, 0.15, 0.05, 0.15);
    }
  box(world, orange, 2.5, 0.4, 0.396, 1.84, 0.045, 0.038);
  box(world, frame, 2.72, 1.01, -0.525, 0.065, 2.02, 0.07);
  box(world, frame, 2.72, 2, 0, 0.07, 0.065, 1.1);
  box(world, ink, 2.72, 1.88, 0, 0.27, 0.18, 0.24);
  box(world, signal, 2.72, 1.785, 0, 0.19, 0.012, 0.055);
  batch(world);
  box(robot, tire, 0, 0.19, 0, 1.37, 0.226, 0.956, 0.076);
  box(robot, orange, 0, 0.344, 0, 1.42, 0.253, 0.993, 0.084);
  box(robot, frame, 0, 0.472, 0, 1.38, 0.073, 0.94, 0.025);
  box(robot, ink, 0.708, 0.31, 0, 0.024, 0.112, 0.64, 0.012);
  box(robot, ink, 0.721, 0.31, 0, 0.026, 0.07, 0.14, 0.009);
  for (const side of [-1, 1]) {
    box(robot, signal, 0.725, 0.31, side * 0.208, 0.013, 0.028, 0.143, 0.006);
    box(robot, ink, 0, 0.333, side * 0.496, 0.36, 0.115, 0.015, 0.007);
    for (let j = 0; j < 7; j++) box(robot, frame, (j - 3) * 0.037, 0.332, side * 0.506, 0.013, 0.069, 0.005);
    box(robot, paper, -0.41, 0.346, side * 0.496, 0.195, 0.067, 0.007);
    box(robot, ink, -0.4, 0.346, side * 0.5, 0.118, 0.017, 0.004);
  }
  conveyor(robot, 0, 14);
  batch(robot);
  const wheelRadius = 0.138;
  const wheels = [];
  for (const x of [-0.427, 0.427])
    for (const side of [-1, 1]) {
      const wheel = new T.Group();
      wheel.position.set(x, wheelRadius, side * 0.44);
      robot.add(wheel);
      roller(wheel, tire, 0, 0, 0, wheelRadius, 0.135);
      roller(wheel, steel, 0, 0, side * 0.072, 0.081, 0.014);
      roller(wheel, ink, 0, 0, side * 0.081, 0.048, 0.012);
      for (let j = 0; j < 5; j++) {
        const a = j * Math.PI * 0.4;
        roller(wheel, frame, 0.063 * Math.cos(a), 0.063 * Math.sin(a), side * 0.081, 0.008, 0.01);
      }
      wheels.push(wheel);
    }
  const load = new T.Group();
  scene.add(load);
  carton(load, 0, deck, 0, 0.925, 0.645, 0.697, kraft, true);
  batch(load);
  const obstruction = new T.Group();
  scene.add(obstruction);
  box(obstruction, alarm, 1.59, 0.76, 0, 0.074, 0.23, 0.98);
  for (const z of [-0.33, 0, 0.33]) box(obstruction, paper, 1.59, 0.76, z, 0.08, 0.15, 0.14);
  const start = -1.86,
    dock = 0.76;
  const smooth = (t, a, b) => T.MathUtils.smootherstep(t, a, b);
  return (t, fault, {reach=1,offset=0}={}) => {
    const x = T.MathUtils.lerp(dock + (start-dock)*reach, dock, smooth(t, 0.035, 0.68));
    robot.position.z=load.position.z=offset*(1-smooth(t,.1,.66));
    robot.position.x = x;
    wheels.forEach((wheel) => {
      wheel.rotation.z = -(x - start) / wheelRadius;
    });
    obstruction.visible = fault;
    load.position.x = fault ? x : x + (2.72 - dock) * smooth(t, 0.77, 0.97);
    signal.color.setHex(fault ? 0xff3e16 : t > 0.95 ? 0x9affba : 0xc3ecff);
  };
}

// Converts MuJoCo Menagerie robot folders into small GLB files.
// Usage: node scripts/convert-robots.mjs <path to mujoco_menagerie checkout>
import fs from 'node:fs';
import path from 'node:path';
import * as T from 'three';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { mergeGeometries, toCreasedNormals, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

globalThis.FileReader = class {
  readAsArrayBuffer(blob) { blob.arrayBuffer().then(result => { this.result = result; this.onloadend(); }); }
};
const robots = { g1: ['unitree_g1', 'g1.xml'], go2: ['unitree_go2', 'go2.xml'], ur5e: ['universal_robots_ur5e', 'ur5e.xml'], iiwa: ['kuka_iiwa_14', 'iiwa14.xml'] };
const source = process.argv[2];
const out = new URL('../public/robots/', import.meta.url).pathname;

function parseXml(text) {
  const root = { tag: 'root', attrs: {}, children: [] }, stack = [root];
  for (const [, close, tag, body, self] of text.replace(/<!--[\s\S]*?-->/g, '').matchAll(/<(\/?)([\w:-]+)((?:\s+[\w:-]+="[^"]*")*)\s*(\/?)>/g)) {
    if (close) { stack.pop(); continue; }
    const node = { tag, attrs: Object.fromEntries([...body.matchAll(/([\w:-]+)="([^"]*)"/g)].map(m => [m[1], m[2]])), children: [] };
    stack.at(-1).children.push(node);
    if (!self) stack.push(node);
  }
  return root.children[0];
}
const numbers = value => value?.trim().split(/\s+/).map(Number);

// Vertex clustering: snap to a grid and drop the triangles that collapse.
function simplify(geometry, cell) {
  const p = geometry.index ? geometry.toNonIndexed().attributes.position : geometry.attributes.position;
  const keys = new Map(), sums = [], index = [];
  // Each cluster sits at the mean of its vertices, which keeps curved shells smooth.
  const id = i => {
    const v = [p.getX(i), p.getY(i), p.getZ(i)];
    const key = v.map(n => Math.round(n / cell)).join();
    if (!keys.has(key)) { keys.set(key, sums.length); sums.push([0, 0, 0, 0]); }
    const sum = sums[keys.get(key)];
    v.forEach((n, k) => { sum[k] += n; });
    sum[3]++;
    return keys.get(key);
  };
  for (let i = 0; i < p.count; i += 3) {
    const [a, b, c] = [id(i), id(i + 1), id(i + 2)];
    if (a !== b && b !== c && a !== c) index.push(a, b, c);
  }
  const result = new T.BufferGeometry();
  result.setAttribute('position', new T.Float32BufferAttribute(sums.flatMap(([x, y, z, n]) => [x / n, y / n, z / n]), 3));
  result.setIndex(index);
  return mergeVertices(toCreasedNormals(result, Math.PI / 3), cell / 4);
}

for (const [name, [folder, file]] of Object.entries(robots)) {
  const dir = path.join(source, folder), model = parseXml(fs.readFileSync(path.join(dir, file), 'utf8'));
  const section = tag => model.children.filter(c => c.tag === tag).flatMap(c => c.children);
  const classes = { main: {} };
  const readDefaults = (node, parent) => {
    const id = node.attrs.class ?? 'main', own = structuredClone(classes[parent] ?? {});
    for (const c of node.children) if (c.tag !== 'default') own[c.tag] = { ...own[c.tag], ...c.attrs };
    classes[id] = own;
    for (const c of node.children) if (c.tag === 'default') readDefaults(c, id);
  };
  model.children.filter(c => c.tag === 'default').forEach(c => readDefaults(c, 'main'));
  const compilerDir = model.children.find(c => c.tag === 'compiler')?.attrs.meshdir ?? '';
  const meshes = {}, materials = {};
  for (const a of section('asset')) {
    if (a.tag === 'mesh') meshes[a.attrs.name ?? a.attrs.file.replace(/\.\w+$/, '').split('/').pop()] = a.attrs;
    if (a.tag === 'material') {
      const [r, g, b] = numbers(a.attrs.rgba) ?? [0.6, 0.6, 0.62];
      materials[a.attrs.name] = new T.MeshStandardMaterial({ name: a.attrs.name, color: new T.Color(r, g, b), metalness: 0.45, roughness: 0.42 });
    }
  }
  const fallback = new T.MeshStandardMaterial({ name: 'shell', color: 0x8b8f96, metalness: 0.45, roughness: 0.42 });
  const geometryOf = meshName => {
    const info = meshes[meshName], location = path.join(dir, compilerDir, info.file);
    let geometry;
    if (/\.stl$/i.test(info.file)) {
      const b = fs.readFileSync(location);
      geometry = new STLLoader().parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
    } else {
      const parts = [];
      new OBJLoader().parse(fs.readFileSync(location, 'utf8')).traverse(o => {
        if (!o.isMesh) return;
        const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry;
        for (const key of Object.keys(g.attributes)) if (key !== 'position') g.deleteAttribute(key);
        parts.push(g);
      });
      geometry = mergeGeometries(parts);
    }
    if (info.scale) geometry.scale(...numbers(info.scale));
    return simplify(geometry, 0.0028);
  };
  const place = (object, attrs) => {
    if (attrs.pos) object.position.set(...numbers(attrs.pos));
    if (attrs.quat) { const [w, x, y, z] = numbers(attrs.quat); object.quaternion.set(x, y, z, w).normalize(); }
  };
  let triangles = 0;
  const build = (body, inherited) => {
    const group = new T.Group(), childClass = body.attrs.childclass ?? inherited;
    group.name = body.attrs.name ?? 'body';
    place(group, body.attrs);
    for (const c of body.children) {
      const attrs = { ...classes.main[c.tag], ...classes[c.attrs.class ?? childClass]?.[c.tag], ...c.attrs };
      if (c.tag === 'joint') group.userData.joint = { name: attrs.name, axis: numbers(attrs.axis) ?? [0, 0, 1], range: numbers(attrs.range) ?? [-3.14, 3.14] };
      if (c.tag === 'geom' && attrs.mesh && !/collision/.test(c.attrs.class ?? '')) {
        const mesh = new T.Mesh(geometryOf(attrs.mesh), materials[attrs.material] ?? fallback);
        place(mesh, attrs);
        triangles += mesh.geometry.index.count / 3;
        group.add(mesh);
      }
      if (c.tag === 'body') group.add(build(c, childClass));
    }
    return group;
  };
  const robot = new T.Group();
  robot.name = name;
  for (const body of model.children.find(c => c.tag === 'worldbody').children) if (body.tag === 'body') robot.add(build(body, 'main'));
  const glb = await new GLTFExporter().parseAsync(robot, { binary: true });
  fs.writeFileSync(out + name + '.glb', Buffer.from(glb));
  fs.copyFileSync(path.join(dir, 'LICENSE'), out + name + '.LICENSE.txt');
  console.log(name, Math.round(triangles), 'triangles', (glb.byteLength / 1048576).toFixed(1), 'MB');
}

// Joins parts that never move into one mesh per material, so a scene costs far
// fewer draw calls. Motion is found by posing the scene, not by guessing names.
import * as T from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const describeMaterial = m => {
  const out = [m.type];
  for (const [key, v] of Object.entries(m)) {
    if (key === 'uuid' || key === 'name' || key === 'userData' || key === 'version' || key.startsWith('_')) continue;
    if (v?.isColor) out.push(key, v.getHex());
    else if (v?.isTexture) out.push(key, v.uuid);
    else if (v?.isVector2) out.push(key, v.x, v.y);
    else if (v === null || typeof v !== 'object') out.push(key, v);
  }
  return out.join();
};

const shown = o => {
  for (; o; o = o.parent) if (!o.visible) return false;
  return true;
};

const state = (mesh, materials) => {
  const g = mesh.geometry, m = mesh.material;
  if (!materials.has(m)) materials.set(m, `${m.id},${describeMaterial(m)},${m.version}`);
  return [
    ...mesh.matrixWorld.elements.map(v => v.toFixed(5)),
    shown(mesh), g.id, g.attributes.position.version, g.drawRange.start, g.drawRange.count,
    materials.get(m),
  ].join();
};

// `pose(t, fault, settings)` is the scene's own animation function.
export function mergeStatic(scene, pose) {
  const first = new Map();
  scene.traverse(o => {
    if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || o.isBatchedMesh || o.children.length) return;
    if (Array.isArray(o.material) || o.material.transparent || Object.keys(o.geometry.morphAttributes).length) return;
    first.set(o, null);
  });
  const settings = [{ reach: 1, offset: 0 }, { reach: 0.7, offset: 0.4 }, { reach: 1.2, offset: -0.4 }];
  for (const setting of settings)
    for (const fault of [false, true])
      for (let i = 0; i <= 24; i++) {
        // An uneven step avoids sampling a repeating motion at the same phase.
        pose(i === 24 ? 1 : (i * 0.0473) % 1, fault, setting);
        scene.updateMatrixWorld(true);
        const materials = new Map();
        for (const [mesh, before] of first) {
          const now = state(mesh, materials);
          if (before === null) first.set(mesh, now);
          else if (before !== now) first.delete(mesh);
        }
      }
  pose(0.47, false, settings[0]);
  scene.updateMatrixWorld(true);

  const groups = new Map();
  for (const mesh of first.keys()) {
    const g = mesh.geometry;
    if (!shown(mesh) || mesh.matrixWorld.determinant() <= 0) continue;
    if (g.drawRange.start !== 0 || g.drawRange.count !== Infinity) continue;
    // Stay under the labelled part, so hover and tap still name it.
    let anchor = mesh.parent;
    while (anchor !== scene && !anchor.userData.label && !anchor.userData.keep) anchor = anchor.parent;
    const key = [
      anchor.uuid, describeMaterial(mesh.material), mesh.castShadow, mesh.receiveShadow,
      mesh.renderOrder, mesh.layers.mask, Boolean(g.index), Object.keys(g.attributes).sort(),
    ].join();
    if (!groups.has(key)) groups.set(key, { anchor, meshes: [] });
    groups.get(key).meshes.push(mesh);
  }

  let removed = 0;
  const inverse = new T.Matrix4(), place = new T.Matrix4();
  for (const { anchor, meshes } of groups.values()) {
    if (meshes.length < 2) continue;
    inverse.copy(anchor.matrixWorld).invert();
    const parts = meshes.map(mesh =>
      mesh.geometry.clone().applyMatrix4(place.multiplyMatrices(inverse, mesh.matrixWorld)));
    const joined = mergeGeometries(parts);
    parts.forEach(p => p.dispose());
    if (!joined) continue;
    const merged = new T.Mesh(joined, meshes[0].material);
    merged.castShadow = meshes[0].castShadow;
    merged.receiveShadow = meshes[0].receiveShadow;
    merged.renderOrder = meshes[0].renderOrder;
    merged.layers.mask = meshes[0].layers.mask;
    meshes.forEach(mesh => mesh.removeFromParent());
    anchor.add(merged);
    removed += meshes.length - 1;
  }
  return removed;
}

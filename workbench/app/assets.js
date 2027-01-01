// Scanned lighting, surfaces and props from Poly Haven (CC0), layered over the
// code-built scene. Browser only: the scene still works if a file fails to load.
import * as T from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const base = 'polyhaven/';
// [asset, x, y, z, turn, scale]
const looks = {
  // The theatre keeps its plain seamless floor; a worn texture would be wrong there.
  theatre: { env: 'surgery', strength: 1.15, props: [] },
  welding: {
    env: 'empty_warehouse_01', strength: 0.55, floor: 'concrete_floor_worn_001', tile: 3,
    props: [
      ['metal_tool_chest', -2.15, 0, -1.25, 0.6, 1],
      ['Barrel_01', 2.55, 0, -1.35, 0, 1],
      ['Barrel_01', 3.15, 0, -0.95, 1.9, 1],
      ['cardboard_box_01', -2.7, 0, 0.35, 0.5, 1],
      // This model is authored ten times life size; the pipes are centred on zero.
      ['steel_frame_shelves_01', 3.3, 0, -2.5, -0.25, 0.1],
      ['modular_industrial_pipes_01', 0.6, 1, -3.3, 0, 1],
      ['Drill_01', -2.15, 0.65, -1.2, 0.9, 1],
    ],
  },
};
// Props without a fixed position take the first free spot around the work area.
const spots = [
  [-3.2, -2.4], [3.2, -2.4], [-1.6, -3.2], [1.6, -3.2], [4.1, -1.2], [-4.1, -1.2],
  [0, -3.6], [-4.4, -2.9], [4.4, -2.9], [3.8, 0.3], [-3.9, 1.6], [5.2, -2], [-5.2, -2], [2.8, -4], [-2.8, -4], [5, 0.6],
];
const loose = (...ids) => ids.map(id => [id, null, 0, null, 0, id === 'steel_frame_shelves_01' ? 0.1 : 1]);
const factory = {
  env: 'empty_warehouse_01', strength: 0.8, floor: 'concrete_floor_worn_001', tile: 3,
  props: loose('steel_frame_shelves_01', 'modular_industrial_pipes_01', 'metal_tool_chest', 'Barrel_01', 'cardboard_box_01'),
};
const warehouse = {
  ...factory,
  props: loose('steel_frame_shelves_01', 'steel_frame_shelves_01', 'cardboard_box_01', 'cardboard_box_01', 'Barrel_01'),
};
const clean = { env: 'empty_warehouse_01', strength: 0.9, props: loose('steel_frame_shelves_01', 'cardboard_box_01') };
const care = { env: 'hospital_room', strength: 0.95, props: loose('wheelchair_01') };
// Every other dry scene still gets soft reflections, so metal and paint read as real.
const daylight = { env: 'empty_warehouse_01', strength: 0.65, props: [] };
const site = { ...daylight, floor: 'concrete_floor_worn_001', tile: 3 };
const sectors = {
  Manufacturing: factory, Automotive: factory, Metalworking: factory, Plastics: factory,
  Electronics: clean, Logistics: warehouse, Healthcare: care,
};
const lookFor = task => {
  if (task.key === '0-0') return looks.welding;
  // Underwater and outdoor work must not get indoor light or floors.
  if (task.robot === 'Underwater robot' || ['Yard operations', 'Local delivery'].includes(task.group)) return null;
  if (task.sector === 'Healthcare' && task.robot === 'Assisted device' && /surg|examin|scope|patient|light/i.test(task.title))
    return looks.theatre;
  if (task.sector === 'Construction') return site;
  return sectors[task.sector] ?? daylight;
};

export function applyAssets(scene, task, onReady) {
  const look = lookFor(task);
  if (!look) return () => {};
  let gone = false;
  const owned = [];
  const keep = thing => (owned.push(thing), thing);

  new HDRLoader().load(base + look.env + '/env.hdr', map => {
    if (gone) return map.dispose();
    map.mapping = T.EquirectangularReflectionMapping;
    scene.environment = keep(map);
    scene.environmentIntensity = look.strength;
    onReady?.();
  });

  // Find the large flat ground meshes before any prop is added.
  const floors = [], size = new T.Vector3(), bounds = new T.Box3();
  scene.updateMatrixWorld(true);
  scene.traverse(mesh => {
    if (!mesh.isMesh || mesh.isInstancedMesh) return;
    bounds.setFromObject(mesh).getSize(size);
    if (size.x >= 8 && size.z >= 8 && size.y <= 0.4 && bounds.max.y <= 0.12) floors.push([mesh, size.x, size.z]);
  });
  const loader = new T.TextureLoader();
  const load = name => loader.loadAsync(base + look.floor + '/' + name + '.jpg');
  if (look.floor) Promise.all(['color', 'normal', 'rough'].map(load)).then(maps => {
    if (gone) return maps.forEach(map => map.dispose());
    maps[0].colorSpace = T.SRGBColorSpace;
    for (const [mesh, x, z] of floors) {
      const [map, normalMap, roughnessMap] = maps.map(source => {
        const texture = keep(source.clone());
        texture.wrapS = texture.wrapT = T.RepeatWrapping;
        texture.repeat.set(x / look.tile, z / look.tile);
        texture.anisotropy = 8;
        return texture;
      });
      mesh.material = keep(new T.MeshStandardMaterial({ map, normalMap, roughnessMap, roughness: 1, metalness: 0 }));
    }
  }).catch(() => {});

  const taken = [];
  scene.traverse(mesh => {
    if (!mesh.isMesh) return;
    const box = new T.Box3().setFromObject(mesh);
    if (box.max.y > 0.12) taken.push(box);
  });
  const gltf = new GLTFLoader(), models = new Map(), free = [...spots];
  const fetchModel = id => {
    if (!models.has(id)) models.set(id, gltf.loadAsync(base + id + '/model.gltf'));
    return models.get(id);
  };
  // Load together, then place in list order so the layout is the same each visit.
  Promise.allSettled(look.props.map(([id]) => fetchModel(id))).then(results => {
    if (gone) return;
    look.props.forEach(([id, x, y, z, turn, scale], i) => {
      if (results[i].status !== 'fulfilled') return;
      const model = results[i].value.scene.clone(true);
      model.scale.setScalar(scale);
      model.rotation.y = turn;
      model.userData.label = id.replace(/_0\d$/, '').replace(/_/g, ' ').toLowerCase();
      model.traverse(part => { if (part.isMesh) part.castShadow = part.receiveShadow = true; });
      if (x === null) {
        // Some models are centred on their middle, so rest each on the floor.
        model.updateMatrixWorld(true);
        const local = new T.Box3().setFromObject(model);
        const at = free.findIndex(([px, pz]) => {
          const box = local.clone().translate(new T.Vector3(px, -local.min.y, pz));
          return !taken.some(other => other.intersectsBox(box));
        });
        if (at < 0) return;
        const [px, pz] = free.splice(at, 1)[0];
        model.position.set(px, -local.min.y, pz);
        taken.push(local.clone().translate(model.position));
      } else model.position.set(x, y, z);
      scene.add(model);
    });
  });
  return () => {
    gone = true;
    owned.forEach(thing => thing.dispose());
  };
}

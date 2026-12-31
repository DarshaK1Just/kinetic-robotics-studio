import { mountQuadruped } from './robot-models';
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Site, mission equipment, and the two stages that distinguish the operation.
const sites = {
  'Warehouse replenishment': ['rack', 'Roller deck', 'Collect tote', 'Deliver to dock'],
  'Trailer and dock handling': ['rack', 'Vacuum shoe', 'Grip carton', 'Unload to dock'],
  'Inventory verification': ['rack', 'Rack reader', 'Climb to shelf', 'Read bay labels'],
  'Yard operations': ['yard', 'Fifth-wheel tractor', 'Engage trailer', 'Move to bay'],
  'Local delivery': ['street', 'Lockable payload pod', 'Secure order', 'Travel delivery lane'],
  'Progress capture': ['site', 'Panoramic survey mast', 'Localise on slab', 'Capture progress'],
  'Layout and marking': ['site', 'Layout nozzle', 'Register floor', 'Mark layout line'],
  Earthworks: ['dirt', 'Levelling blade', 'Lower blade', 'Grade cut'],
  'Surface finishing': ['wall', 'Finishing disc', 'Approach panel', 'Finish surface'],
  'Structural surveys': ['wall', 'Stabilised zoom lens', 'Approach elevation', 'Map facade'],
  'Crop scouting': ['crop', 'Multispectral camera', 'Climb over rows', 'Scan canopy'],
  'Selective harvesting': ['crop', 'Compliant fingers', 'Locate produce', 'Transfer harvest'],
  'Precision field work': ['crop', 'Row cultivator', 'Acquire row', 'Work soil'],
  'Dairy and livestock support': ['barn', 'Feed skirt', 'Align with trough', 'Service feed lane'],
  'Nursery automation': ['trays', 'Plug handler', 'Address seed tray', 'Service plug cells'],
  'Solar farm operations': ['solar', 'Thermal imager', 'Enter array lane', 'Inspect string'],
  'Wind turbine inspection': ['wind', 'Telephoto gimbal', 'Acquire tower', 'Survey blade'],
  'Power plant rounds': ['pipes', 'Gauge inspection mast', 'Locate manifold', 'Read instruments'],
  'Subsea energy assets': ['cable', 'Inspection sonar', 'Follow cable', 'Image asset'],
  'Battery manufacturing': ['cells', 'Insulated gripper', 'Align module', 'Transfer component'],
  'Mine haulage': ['mine', 'Tipping bed', 'Collect material', 'Haul to stockpile'],
  'Underground mapping': ['rock', 'Mapping LiDAR', 'Enter survey zone', 'Map rock face'],
  'Conveyor and mill checks': ['mill', 'Thermal camera', 'Locate idler', 'Survey belt'],
  'Core and sample handling': ['core', 'Specimen gripper', 'Locate sample', 'Transfer specimen'],
  'Land rehabilitation': ['reclaim', 'Soil spreader', 'Align on contour', 'Restore ground'],
  'Hull inspection': ['hull', 'Hull sonar', 'Approach hull', 'Image plating'],
  'Port container movement': ['port', 'Container chassis', 'Check spreader locks', 'Transfer container'],
  'Hydrographic surveying': ['water', 'Multibeam array', 'Enter transect', 'Sound sea bed'],
  'Aquaculture support': ['net', 'Submersible camera', 'Approach pen', 'Inspect enclosure'],
  'Shipyard maintenance': ['wall', 'Surface preparation head', 'Align to hull', 'Treat plating'],
  'Track geometry': ['track', 'Gauge profiler', 'Reference rail head', 'Measure alignment'],
  'Rolling stock inspection': ['railcar', 'Underbody camera', 'Enter underframe', 'Inspect running gear'],
  'Station services': ['station', 'Service platform', 'Enter concourse', 'Service station'],
  'Right-of-way surveys': ['track', 'Terrain scanner', 'Climb to corridor', 'Survey rail boundary'],
  'Depot overhaul': ['axle', 'Service wrist', 'Register bogie', 'Work axle surface'],
  'Aircraft exterior checks': ['aircraft', 'Surface imaging gimbal', 'Acquire fuselage', 'Scan skin'],
  'Baggage movement': ['bags', 'Tow hitch and cart', 'Couple cart', 'Move baggage'],
  'Airfield upkeep': ['runway', 'Surface inspection head', 'Enter service strip', 'Inspect pavement'],
  'Aerostructure fabrication': ['wing', 'Servo spindle', 'Locate fixture', 'Machine panel'],
  'Cabin turnaround': ['cabin', 'Service wand', 'Locate seat row', 'Service cabin'],
  'Forest monitoring': ['forest', 'Canopy imager', 'Reach survey altitude', 'Map vegetation'],
  'Water quality mapping': ['lake', 'Submerged sonde', 'Lower probe', 'Record transect'],
  'Waste recovery': ['sort', 'Material gripper', 'Classify item', 'Sort to chute'],
  'Shoreline restoration': ['beach', 'Collection rake', 'Align on shore', 'Traverse foreshore'],
  'Marine habitat surveys': ['reef', 'Stereo imaging pod', 'Set depth', 'Image reef'],
  'Water main inspection': ['main', 'Pipe inspection crawler', 'Centre in pipe', 'Scan lining'],
  'Electricity network patrols': ['grid', 'Radiometric camera', 'Acquire asset', 'Survey line'],
  'Sewer and drainage surveys': ['drain', 'Panoramic inspection turret', 'Centre in drain', 'Image interior'],
  'Substation rounds': ['switch', 'Dial camera mast', 'Enter switchyard', 'Observe indicator'],
  'District heating maintenance': ['pipes', 'Thermal inspection pod', 'Localise pipe run', 'Map insulation'],
};
const tools = [
  [/vacuum|suction|slip sheet|film|carton|sheet|foil/i, 'Vacuum shoe'],
  [/drill|bore|countersink|ream|rivet/i, 'Servo spindle'],
  [/sand |grind|polish|buff|smooth|abras|deburr|remove paint|strip paint/i, 'Finishing disc'],
  [/coat|paint|seal|spray|dispense|apply|lubricate|mark |print |plot /i, 'Metering nozzle'],
  [/cut |clip |trim|prune|slice/i, 'Cutting head'],
  [/torque|fasten|bolt|screw/i, 'Torque spindle'],
  [/barcode|label|tag|serial|code reader|count /i, 'Optical reader'],
  [/leak|sound|noise|ultrasonic|acoustic/i, 'Acoustic array'],
  [/hot|heat|overheat|temperature|thermal|infrared/i, 'Thermal imager'],
  [
    /clearance|terrain|survey|elevation|depth|geometry|volume|reconstruct|height|profile|3d /i,
    'Laser profiler',
  ],
  [/pH |oxygen|turbidity|salinity|conductivity|water quality/i, 'Submerged sonde'],
  [
    /read |inspect|check |map |scan |detect|flag |image |monitor|photograph|verify|record|measure|spot |identify|assess|estimate|locate|survey/i,
    'Inspection camera',
  ],
  [/weed|hoe |rake|furrow|aerate|till /i, 'Row cultivator'],
  [/sweep|scrub|brush|wash|clean /i, 'Rotary brush'],
  [/soil|grade |level |spread |excavate|scrape|backfill/i, 'Levelling blade'],
  [
    /pick |transfer|place |sort |separate|arrange|stack |grasp|lift |extract|load |pack |insert|move /i,
    'Parallel jaws',
  ],
];
function recipe(task) {
  const [site, base, approach, action] = sites[task.group];
  const bench = ['Arm', 'Gantry', 'Assisted device'].includes(task.robot);
  const title = task.title || task.tasks?.[0] || task.group;
  let tool = tools.find(([re]) => re.test(title))?.[1] || base;
  const observation = /camera|scanner|imager|profiler|reader|array|sonar|lens|LiDAR|gimbal|inspection|sonde/i;
  if (observation.test(base) && !observation.test(tool)) tool = base;
  const inspection = observation.test(tool);
  if (
    !bench &&
    !inspection &&
    ![
      'Rotary brush',
      'Row cultivator',
      'Levelling blade',
      'Metering nozzle',
      'Collection rake',
      'Feed skirt',
      'Soil spreader',
      'Layout nozzle',
    ].includes(tool)
  )
    tool = base;
  const transport = ['mine', 'yard', 'bags', 'port', 'street'].includes(site);
  if (transport && !inspection) tool = base;
  return { site, tool, approach, action, inspection, bench, transport, title };
}
export function fieldSpec(task) {
  const { tool, approach, action, inspection, title } = recipe(task);
  const subassemblies = {
    Arm: ['Articulated pedestal and servo drives', 'Tool changer and wrist loom'],
    Gantry: ['Twin linear guides with homing sensors', 'Encoded Z carriage'],
    'Assisted device': ['Hand-guided positioning support', 'Operator enable switch'],
    Drone: ['Four-motor airframe and guarded propellers', 'Flight controller and stabiliser'],
    Quadruped: ['Twelve-axis legged chassis', 'Foot contact and joint feedback'],
    'Underwater robot': ['Buoyancy frame and vectored thrusters', 'Depth control and tether interface'],
    'Field robot': ['Terrain drive and steering controller', 'Localisation and mission computer'],
    'Mobile robot': ['Powered wheel modules and battery', 'Navigation and station interface'],
  };
  const chassis = ['water', 'lake'].includes(recipe(task).site)
    ? ['Twin hull survey vessel', 'Thruster drives and mast']
    : subassemblies[task.robot];
  return {
    operation: title,
    parts: [...chassis, tool, task.sensor],
    stages: [
      'Check readiness',
      approach,
      inspection ? 'Capture readings' : action,
      inspection ? 'Verify coverage' : 'Verify result',
      'Return to standby',
    ],
  };
}
const PI = Math.PI;
const ramp = (t, a, b) => T.MathUtils.smootherstep(t, a, b);
const sea = new Set(['reef', 'cable', 'net', 'hull', 'lake', 'water']);
const soil = new Set(['forest', 'crop', 'dirt', 'reclaim', 'mine', 'rock', 'beach', 'wind', 'solar', 'grid']);
export function field(scene, task) {
  const { site, tool, bench, inspection, transport, title } = recipe(task);
  const robot = task.robot;
  const material = (color, metalness = 0.32, roughness = 0.44) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const orange = material(0xf75b19, 0.21, 0.3),
    dark = material(0x202831),
    trim = material(0x525964),
    steel = material(0xabb7c1, 0.65, 0.34),
    black = material(0x10151c, 0.05, 0.8),
    white = material(0xe3e4df),
    blue = material(0x2b5573),
    leaf = material(0x709543, 0.01, 0.85),
    brown = material(0x82603b, 0, 0.9),
    sand = material(0xafa18c, 0, 0.86),
    red = material(0xc22e1e);
  const light = new T.MeshBasicMaterial({ color: 0xc4ebff }),
    status = new T.MeshBasicMaterial({ color: 0x85ffe3 });
  function put(parent, o, x = 0, y = 0, z = 0) {
    parent.add(o);
    o.position.set(x, y, z);
    return o;
  }
  const group = (p, ...pos) => put(p, new T.Group(), ...pos);
  const geometry = new Map();
  function geom(key, make) {
    if (!geometry.has(key)) geometry.set(key, make());
    return geometry.get(key);
  }
  function mesh(p, m, shape, x, y, z) {
    const o = put(p, new T.Mesh(shape, m), x, y, z);
    o.castShadow = o.receiveShadow = true;
    return o;
  }
  function box(p, m, x, y, z, w, h, d, r = 0) {
    const shape = geom([w, h, d, r].join(), () =>
      r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d),
    );
    return mesh(p, m, shape, x, y, z);
  }
  function cyl(p, m, x, y, z, r, h, axis = 'y', segments = 20) {
    const o = mesh(
      p,
      m,
      geom('c' + [r, h, segments].join(), () => new T.CylinderGeometry(r, r, h, segments)),
      x,
      y,
      z,
    );
    if (axis === 'z') o.rotation.x = PI / 2;
    if (axis === 'x') o.rotation.z = PI / 2;
    return o;
  }
  function rock(p, m, x, y, z, size) {
    const o = mesh(
      p,
      m,
      geom('rock', () => new T.IcosahedronGeometry(1, 0)),
      x,
      y,
      z,
    );
    o.scale.set(size, size * 0.79, size * 0.94);
    o.rotation.y = x * 9;
    return o;
  }
  function crate(p, x, y, z, w = 0.5, h = 0.4, d = 0.45) {
    box(p, brown, x, y, z, w, h, d, 0.012);
    box(p, sand, x, y, z, w * 0.13, h + 0.01, d + 0.01);
    box(p, white, x - w * 0.22, y, z + d * 0.505, w * 0.25, h * 0.32, 0.01);
  }
  const scenery = group(scene),
    body = group(scene);
  // Fixed material finishes and fixtures distinguish the surveyed surface from the work tool.
  const water = sea.has(site),
    land = soil.has(site);
  const floor = box(
    scenery,
    material(water ? 0x18435a : land ? 0x695745 : 0x353a42, 0.05, water ? 0.24 : 0.79),
    0,
    -0.07,
    0,
    32,
    0.14,
    32,
  );
  floor.castShadow = false;
  if (!land && !water) {
    for (const z of [-0.94, 0.98])
      box(scenery, site === 'runway' ? white : orange, 0, 0.004, z, 5.5, 0.008, 0.026);
    for (let i = -3; i <= 3; i++) box(scenery, black, i, 0.002, 0, 0.005, 0.003, 8);
  }
  if (water || land) {
    for (let i = 0; i < 24; i++) {
      const x = i * 0.41 - 4.7,
        z = -1.45 - 0.41 * Math.sin(i * 2);
      rock(scenery, i % 3 ? trim : sand, x, 0.02, z, 0.12 + 0.15 * Math.sin(i) ** 2);
    }
  }
  if (['crop', 'forest', 'reclaim', 'beach', 'barn'].includes(site)) {
    for (let i = 0; i < 14; i++) {
      const x = i * 0.41 - 2.65,
        h = site === 'forest' ? 0.69 + 0.5 * Math.cos(i) ** 2 : 0.23;
      if (site === 'beach') {
        box(scenery, i % 2 ? white : blue, x, 0.056, -0.76, 0.12, 0.09, 0.14).rotation.y = i;
        continue;
      }
      cyl(scenery, brown, x, h * 0.52, -1.15, 0.035, h);
      for (let j = -1; j <= 1; j++)
        rock(scenery, j ? leaf : orange, x + j * h * 0.4, h, -1.15, j ? h * 0.57 : h * 0.29);
    }
    if (site === 'barn') box(scenery, trim, 0, 0.2, -0.96, 5, 0.35, 0.16);
  } else if (site === 'wind') {
    cyl(scenery, white, -0.6, 1.05, -1.75, 0.105, 2.1);
    cyl(scenery, steel, -0.6, 2.1, -1.64, 0.185, 0.55, 'z');
    for (let i = 0; i < 3; i++) {
      const root = group(scenery, -0.6, 2.1, -1.35);
      root.rotation.z = (i * PI * 2) / 3 + 0.4;
      box(root, white, 0, 0.77, 0, 0.118, 1.45, 0.07, 0.027);
      box(root, orange, 0, 1.425, 0, 0.124, 0.145, 0.076);
    }
  } else if (site === 'solar') {
    for (let i = -2; i <= 2; i++) {
      cyl(scenery, steel, i * 1.15, 0.52, -1.43, 0.046, 1.04);
      const panel = group(scenery, i * 1.15, 1.03, -1.43);
      panel.rotation.x = 0.64;
      box(panel, steel, 0, 0, 0, 1.13, 0.055, 1.54);
      box(panel, blue, 0, 0.035, 0, 1.1, 0.025, 1.51);
      for (let j = -2; j <= 2; j++) box(panel, steel, 0.18 * j, 0.052, 0, 0.006, 0.007, 1.5);
      for (let j = -3; j <= 3; j++) box(panel, steel, 0, 0.052, 0.2 * j, 1.1, 0.007, 0.006);
    }
  } else if (['yard', 'port', 'rack', 'bags'].includes(site)) {
    for (let i = -2; i <= 2; i++) {
      const x = i * 1.15;
      if (site === 'port' || site === 'yard') {
        box(scenery, i % 2 ? blue : red, x, 0.68, -1.98, 1.1, 1.36, 1.18);
        for (let j = -3; j <= 3; j++)
          box(scenery, i % 2 ? blue : red, x + 0.143 * j, 0.68, -1.365, 0.036, 1.28, 0.066);
      } else {
        box(scenery, trim, x - 0.55, 1.17, -1.6, 0.055, 2.34, 0.69);
        for (let j = 0; j < 3; j++) {
          box(scenery, orange, x, 0.22 + 0.7 * j, -1.6, 1.15, 0.064, 0.64);
          for (const s of [-1, 1]) crate(scenery, x + s * 0.26, 0.49 + 0.7 * j, -1.6, 0.46, 0.46);
        }
      }
    }
  } else if (['wall', 'site', 'hull', 'net'].includes(site)) {
    for (let i = -3; i <= 3; i++) {
      if (site !== 'net') box(scenery, site === 'hull' ? blue : trim, i * 0.95, 1.51, -1.63, 0.932, 3, 0.09);
      box(scenery, steel, i * 0.95 - 0.47, 1.51, -1.54, 0.045, 3, 0.06);
      for (let j = 0; j < 7; j++)
        box(scenery, site === 'net' ? white : dark, i * 0.95, 0.46 * j + 0.12, -1.54, 0.94, 0.017, 0.021);
    }
  } else if (['mine', 'rock'].includes(site)) {
    for (let j = -5; j <= 5; j++)
      rock(scenery, j % 2 ? trim : brown, j * 0.69, 0.18, -2.22, 0.78 + 0.78 * Math.sin(j) ** 2);
  } else if (['grid', 'switch', 'pipes', 'cable', 'main', 'drain'].includes(site)) {
    for (let j = -1; j <= 1; j++) {
      const y =
        site === 'cable' ? 0.12 : site === 'switch' || site === 'grid' ? 2 + j * 0.27 : 0.52 + 0.45 * j;
      const z = -1.43 - (site === 'cable' ? j * 0.3 : 0);
      cyl(scenery, site === 'cable' ? orange : steel, 0, y, z, site === 'grid' ? 0.018 : 0.117, 5.85, 'x');
      for (const x of [-2.1, -0.32, 1.52]) {
        if (site === 'grid' || site === 'switch') {
          box(scenery, trim, x, 1.05, z, 0.077, 2.14, 0.077);
          cyl(scenery, orange, x, y, z, 0.05, 0.16);
        } else cyl(scenery, blue, x, y, z, 0.15, 0.085, 'x');
      }
    }
  } else if (['track', 'railcar', 'mill', 'station'].includes(site)) {
    for (let j = -8; j <= 8; j++)
      box(scenery, site === 'mill' ? dark : brown, j * 0.36, 0.021, -1.45, 0.14, 0.052, 1.07);
    for (const z of [-1.82, -1.09]) box(scenery, steel, 0, 0.086, z, 6, 0.106, 0.066);
    if (site === 'railcar' || site === 'station') {
      box(scenery, white, 0, 1.31, -1.65, 5.3, 1.4, 1, 0.08);
      for (let i = -3; i <= 3; i++) box(scenery, blue, i * 0.73, 1.58, -1.13, 0.54, 0.46, 0.035, 0.025);
      for (const x of [-1.9, -1.2, 1.2, 1.9]) cyl(scenery, dark, x, 0.377, -1.19, 0.248, 0.19, 'z');
    }
    if (site === 'mill') {
      box(scenery, black, 0, 0.8, -1.45, 5.4, 0.13, 0.61);
      for (let i = -5; i <= 5; i++) cyl(scenery, orange, i * 0.5, 0.73, -1.45, 0.12, 0.74, 'z');
    }
  } else if (['aircraft', 'cabin', 'runway'].includes(site)) {
    if (site === 'aircraft') {
      cyl(scenery, white, 0, 1.41, -2, 0.84, 5.6, 'x', 48);
      for (let i = -5; i <= 5; i++) box(scenery, blue, i * 0.41, 1.56, -1.18, 0.21, 0.23, 0.05, 0.024);
    } else
      for (let j = -3; j <= 3; j++) {
        if (site === 'cabin') {
          box(scenery, blue, j * 0.68, 0.78, -1.15, 0.58, 1.25, 0.17, 0.06);
          box(scenery, blue, j * 0.68, 0.51, -0.89, 0.58, 0.15, 0.54, 0.052);
        } else box(scenery, white, j * 0.85, 0.008, -0.46, 0.52, 0.009, 0.054);
      }
  } else if (site === 'reef') {
    for (let i = 0; i < 20; i++)
      rock(scenery, i % 3 ? orange : leaf, i * 0.28 - 2.7, 0.03, -0.8, 0.18 + 0.18 * Math.cos(i) ** 2);
  }
  const phase = ramp;
  const flying = robot === 'Drone',
    submerged = robot === 'Underwater robot',
    walking = robot === 'Quadruped';
  const skiff = site === 'lake' || site === 'water';
  const rotors = [],
    wheels = [],
    legs = [];
  const mount = group(body);
  const lens = group(mount);
  const width = /pallet|trailer|panel|roll|ore|bulk|enclosure/i.test(title)
    ? 0.58
    : /plug|seed|fastener|label|connector|wire/i.test(title)
      ? 0.19
      : 0.34;
  let positionArm, table, carriage, tip, turnBed, runBench;
  if (bench) {
    table = group(scene);
    for (const x of [-1.64, 1.64])
      for (const z of [-0.48, 0.48]) box(table, trim, x, 0.36, z, 0.12, 0.72, 0.11);
    box(table, dark, 0, 0.679, 0, 3.79, 0.14, 1.28, 0.033);
    for (let j = -10; j <= 10; j++) box(table, steel, j * 0.173, 0.764, 0, 0.161, 0.034, 1.22);
    const panel = ['wall', 'wing', 'axle'].includes(site);
    const item = group(table);
    if (panel) {
      box(item, site === 'wall' ? white : steel, 0, 0.817, 0, 2.88, 0.068, 0.84, 0.015);
      if (site === 'axle') {
        cyl(item, steel, 0, 0.931, 0, 0.097, 2.42, 'x');
        for (const x of [-1.01, 1.01]) cyl(item, steel, x, 0.963, 0, 0.185, 0.12, 'x');
      }
    } else if (site === 'crop') {
      rock(item, orange, 0, 0, 0, width * 0.47);
      rock(item, leaf, 0, width * 0.39, 0, 0.064);
    } else if (site === 'core') cyl(item, brown, 0, 0, 0, 0.09, 0.49, 'x');
    else if (site === 'sort') cyl(item, blue, 0, 0, 0, 0.11, 0.36, 'x');
    else if (site === 'rack') crate(item, 0, 0, 0, width, 0.22, 0.27);
    else box(item, site === 'cells' ? blue : leaf, 0, 0, 0, width, 0.22, 0.28, 0.017);
    const gantry = robot === 'Gantry';
    if (gantry) {
      for (const x of [-1.78, 1.78]) box(body, trim, x, 1.58, 0, 0.135, 1.78, 1.05);
      for (const z of [-0.38, 0.38]) box(body, steel, 0, 2.42, z, 3.64, 0.115, 0.12);
      carriage = group(body, 0, 2.29, 0);
      box(carriage, orange, 0, 0, 0, 0.42, 0.19, 1.05, 0.04);
      box(mount, steel, 0, 0.44, 0, 0.094, 0.92, 0.109);
      positionArm = (x, y, z) => {
        carriage.position.x = x;
        mount.position.set(x, y, z);
      };
    } else {
      const base = group(body, 0, 0.05, 0.98);
      cyl(base, dark, 0, 0.3, 0, 0.29, 0.6);
      cyl(base, orange, 0, 0.61, 0, 0.244, 0.12);
      const a = group(base, 0, 0.77, 0),
        b = group(a, 1.03, 0, 0);
      const armColor = robot === 'Assisted device' ? white : orange;
      for (const seg of [a, b]) {
        box(seg, armColor, 0.51, 0, 0, 1.02, 0.205, 0.187, 0.051);
        box(seg, dark, 0.53, 0.064, 0.097, 0.54, 0.044, 0.01);
        cyl(seg, trim, 0, 0, 0, 0.155, 0.28, 'z');
        cyl(seg, steel, 0, 0, 0.147, 0.089, 0.017, 'z');
      }
      positionArm = (x, y, z) => {
        const radial = Math.hypot(x, z - 0.98),
          dy = y - 0.82;
        const e = -Math.acos(
          T.MathUtils.clamp((radial ** 2 + dy ** 2 - 2 * 1.03 ** 2) / (2 * 1.03 ** 2), -1, 1),
        );
        base.rotation.y = -Math.atan2(z - 0.98, x);
        a.rotation.z = Math.atan2(dy, radial) - e / 2;
        b.rotation.z = e;
        mount.position.set(x, y, z);
      };
    }

    cyl(mount, dark, 0, -0.064, 0, 0.098, 0.134);
    cyl(mount, steel, 0, -0.147, 0, 0.081, 0.049);
    const grip = /jaws|finger|gripper|handler/i.test(tool);
    const fingers = [];
    if (grip) {
      box(mount, orange, 0, -0.193, 0, width + 0.18, 0.059, 0.15);
      for (const s of [-1, 1]) fingers.push(box(mount, dark, 0, -0.272, 0, 0.043, 0.156, 0.117));
    } else if (/vacuum/i.test(tool)) {
      for (const s of [-1, 1]) {
        cyl(mount, steel, s * 0.091, -0.203, 0, 0.022, 0.096);
        cyl(mount, black, s * 0.091, -0.255, 0, 0.052, 0.025);
      }
    } else {
      tip = group(mount, 0, -0.204, 0);
      cyl(tip, steel, 0, 0, 0, 0.044, 0.075);
      cyl(
        tip,
        /disc|brush|head/i.test(tool) ? orange : dark,
        0,
        -0.047,
        0,
        /disc|brush|head/i.test(tool) ? 0.156 : 0.021,
        0.047,
      );
      box(tip, steel, 0, -0.047, 0, 0.026, 0.012, 0.075);
    }
    const surface = site === 'axle' ? 1.04 : 0.85;
    const sampleY = site === 'crop' ? 0.78 + width * 0.37 : site === 'core' ? 0.87 : 0.89;
    const contact = panel ? surface + 0.275 : sampleY + (grip ? 0.332 : 0.383);
    const slide = ramp;
    runBench = (t, reach, offset) => {
      const p = slide(t, 0.263, 0.747);
      const x = (p * 2 - 1) * 1.01 * reach,
        z = offset * 0.62;
      const raised = panel
        ? 1 - slide(t, 0.04, 0.24) + slide(t, 0.77, 0.96)
        : 1 - slide(t, 0.05, 0.19) + slide(t, 0.26, 0.4) - slide(t, 0.62, 0.74) + slide(t, 0.81, 0.96);
      const y = contact + 0.285 * raised;
      positionArm(x, y, z);
      if (tip) tip.rotation.y = t * PI * 42;
      fingers.forEach((f, i) => {
        f.position.x =
          (i ? 1 : -1) * (width * 0.5 + 0.023 + 0.065 * (1 - slide(t, 0.18, 0.25) + slide(t, 0.75, 0.81)));
      });
      if (!panel) item.position.set(x, sampleY + (t >= 0.25 && t < 0.8 ? 0.285 * raised : 0), z);
    };
  } else if (flying || submerged || skiff) {
    if (skiff) {
      for (const z of [-0.28, 0.28]) {
        box(body, orange, 0, 0, z, 1.34, 0.24, 0.22, 0.098);
        box(body, black, 0, -0.067, z, 1.26, 0.074, 0.23, 0.029);
      }
      box(body, white, 0, 0.164, 0, 0.79, 0.133, 0.76, 0.026);
      cyl(body, steel, 0, 0.44, 0, 0.03, 0.49);
      cyl(body, white, 0, 0.706, 0, 0.093, 0.07);
      mount.position.y = 0.046;
    } else {
      box(body, black, 0, 0, 0, 0.66, 0.204, 0.382, 0.071);
      box(body, orange, 0, 0.104, 0, 0.56, 0.102, 0.366, 0.047);
      if (submerged) {
        for (const z of [-0.35, 0.35]) {
          box(body, orange, 0, 0.22, z, 1.11, 0.16, 0.14, 0.031);
          box(body, dark, 0, -0.262, z, 1.11, 0.077, 0.09, 0.022);
          for (const x of [-0.47, 0.47]) box(body, steel, x, 0, z, 0.065, 0.51, 0.077);
        }
      }
      for (const x of [-0.47, 0.47])
        for (const z of [-0.396, 0.396]) {
          const boom = box(body, trim, x * 0.5, 0, z * 0.5, 0.63, 0.069, 0.085);
          boom.rotation.y = -Math.atan2(z, x);
          const hub = group(body, x, 0.02, z);
          if (submerged) hub.rotation.z = PI / 2;
          cyl(hub, orange, 0, 0.036, 0, 0.087, 0.102);
          cyl(hub, black, 0, 0.111, 0, 0.042, 0.057);
          const prop = group(hub, 0, 0.127, 0);
          rotors.push(prop);
          for (const angle of [0, PI / 2])
            box(prop, dark, 0, 0, 0, submerged ? 0.216 : 0.539, 0.018, 0.041, 0.006).rotation.y = angle;
          if (submerged)
            mesh(hub, black, new T.TorusGeometry(0.142, 0.025, 8, 28), 0, 0.113, 0).rotation.x = PI / 2;
        }
      mount.position.y = -0.147;
    }
  } else if (walking) {
    const standInStart = body.children.length;
    box(body, orange, 0, 0, 0, 0.854, 0.286, 0.347, 0.084);
    box(body, dark, 0, 0.135, 0, 0.507, 0.09, 0.313, 0.029);
    for (const x of [-0.31, 0.31])
      for (const z of [-0.215, 0.215]) {
        const hip = group(body, x, 0, z),
          knee = group(hip, 0, -0.317, 0);
        legs.push({ hip, knee, phase: x * z > 0 ? 0 : PI });
        for (const obj of [hip, knee]) {
          cyl(obj, dark, 0, 0, 0, 0.085, 0.122, 'z');
          box(obj, obj === hip ? orange : trim, 0, -0.154, 0, 0.097, 0.317, 0.088, 0.029);
        }
        cyl(knee, black, 0, -0.317, 0, 0.052, 0.097, 'z');
      }
    mountQuadruped(scene, body, legs, 0, body.children.slice(standInStart));
    mount.position.set(0.22, 0.29, 0);
    box(body, black, 0.22, 0.213, 0, 0.13, 0.15, 0.136);
  } else {
    const wide = transport ? 0.493 : 0.34;
    const radius = transport ? 0.208 : 0.148;
    const length = transport ? 1.34 : 1.026;
    box(body, dark, 0, radius + 0.085, 0, length, 0.245, wide * 1.82, 0.054);
    box(body, orange, 0, radius + 0.221, 0, length + 0.03, 0.146, wide * 1.95, 0.046);
    for (const x of [-length * 0.33, length * 0.33])
      for (const z of [-wide, wide]) {
        const wheel = group(body, x, radius, z);
        wheels.push({ wheel, radius });
        cyl(wheel, black, 0, 0, 0, radius, 0.122, 'z', 32);
        cyl(wheel, steel, 0, 0, 0, radius * 0.67, 0.139, 'z');
        cyl(wheel, trim, 0, 0, 0, radius * 0.428, 0.151, 'z');
        for (let j = 0; j < 5; j++)
          cyl(
            wheel,
            steel,
            radius * 0.32 * Math.cos(j * 1.257),
            radius * 0.32 * Math.sin(j * 1.257),
            0,
            0.01,
            0.156,
            'z',
            6,
          );
      }
    if (transport) {
      if (site === 'mine') {
        turnBed = group(body, -0.666, 0.56, 0);
        box(turnBed, orange, 0.49, 0, 0, 1.03, 0.09, 0.911);
        for (const z of [-0.42, 0.42]) box(turnBed, orange, 0.48, 0.14, z, 0.98, 0.316, 0.085);
        for (let i = 0; i < 10; i++)
          rock(turnBed, trim, 0.1 + (i % 5) * 0.18, 0.14, i < 5 ? -0.16 : 0.16, 0.14);
      } else if (site === 'port' || site === 'yard') {
        box(body, blue, -0.1, 0.902, 0, 1.12, 0.68, 0.76);
        for (let j = -4; j <= 4; j++) box(body, blue, -0.1 + j * 0.12, 0.903, 0.394, 0.051, 0.66, 0.038);
      } else if (site === 'bags')
        for (const x of [-0.39, -0.03, 0.33])
          box(body, x > 0 ? blue : trim, x, 0.75, 0, 0.32, 0.34, 0.52, 0.047);
      else box(body, white, 0, 0.744, 0, 1.09, 0.49, 0.64, 0.079);
    } else box(body, white, 0, 0.493, 0, 0.65, 0.148, 0.56, 0.039);
    box(body, light, length * 0.51, radius + 0.24, 0, 0.016, 0.036, 0.4);
    mount.position.set(0.303, transport ? 1.34 : 0.686, 0);
    cyl(body, trim, 0.303, 0.519, 0, 0.048, 0.357);
    if (/brush|rake|blade|skirt|cultivator|spreader/i.test(tool)) {
      box(body, steel, 0.562, 0.204, 0, 0.426, 0.056, 0.101);
      if (tool === 'Rotary brush') tip = cyl(body, black, 0.603, 0.079, 0, 0.236, 0.137);
      else {
        box(body, orange, 0.73, 0.169, 0, 0.083, 0.178, 0.872);
        for (let i = -3; i <= 3; i++) box(body, steel, 0.736, 0.06, i * 0.126, 0.053, 0.123, 0.042);
      }
    }
  }
  if (!bench) {
    const pod = /sonar|profiler|array|sonde/i.test(tool);
    box(lens, dark, 0, 0, 0, 0.229, 0.168, 0.194, 0.042);
    cyl(lens, steel, 0.121, 0, 0, 0.066, 0.064, 'x');
    cyl(lens, blue, 0.157, 0, 0, 0.054, 0.017, 'x');
    box(lens, status, 0, 0.014, 0.103, 0.11, 0.027, 0.012);
    if (pod) cyl(lens, orange, 0, -0.092, 0, 0.092, 0.059);
  }
  const alert = box(scene, red, 0.39, 0.42, 0.09, 0.07, 0.66, 1.06);
  const beam = mesh(
    scene,
    new T.MeshBasicMaterial({
      color: 0xffad60,
      transparent: true,
      opacity: 0.22,
      depthWrite: false,
      side: T.DoubleSide,
    }),
    new T.ConeGeometry(0.212, 1, 24, 1, true),
    0,
    0,
    0,
  );
  beam.castShadow = false;
  const track = box(scene, white, 0, 0.009, 0, 0.03, 0.007, 0.025);
  const start = -1.74;
  // A survey follows a pass over a surface. A discrete reading slows over the asset.
  const dwell = /read |inspect|verify|count |label|sample|gauge|check |detect|identify|scan /i.test(title);
  const across = /across|cross|perpendicular|turnout|between|span|boundary/i.test(title);
  const broad = /map |chart|terrain|volume|canopy|coverage|entire|corridor/i.test(title);
  const targetHeight = /upper|roof|top |ceiling|tower|overhead|high[- ]/i.test(title)
    ? 1.98
    : /floor|below|under|bottom|ground|low[- ]|bed|root|lining/i.test(title)
      ? 0.09
      : flyHeight(site);
  const scanWidth = broad ? 1.65 : dwell ? 0.56 : 1;
  beam.scale.x = beam.scale.z = scanWidth;
  if (!bench && inspection) {
    if (tool === 'Thermal imager') {
      cyl(lens, orange, 0.145, 0, 0, 0.079, 0.028, 'x');
      cyl(lens, black, 0.163, 0, 0, 0.041, 0.01, 'x');
    } else if (tool === 'Optical reader') {
      box(lens, black, 0.165, 0, 0, 0.014, 0.076, 0.143);
      box(lens, red, 0.175, 0, 0, 0.012, 0.011, 0.124);
    } else if (tool === 'Laser profiler') {
      cyl(lens, steel, 0, 0.089, 0, 0.072, 0.042);
      cyl(lens, blue, 0, 0.126, 0, 0.067, 0.037);
    }
  }
  if (site === 'main' || site === 'drain') {
    for (const x of [-2.43, -1.09, 0.25, 1.59, 2.93]) {
      const arch = mesh(
        scenery,
        trim,
        geom('arch', () => new T.TorusGeometry(0.81, 0.041, 8, 40, Math.PI)),
        x,
        0.05,
        0,
      );
      arch.rotation.y = Math.PI / 2;
    }
  }
  return (t, fault, settings = {}) => {
    const { reach = 1, offset = 0 } = settings;
    const p = dwell ? 0.54 * phase(t, 0.06, 0.43) + 0.46 * phase(t, 0.59, 0.91) : phase(t, 0.066, 0.899),
      travel = 2 * reach * p;
    const x = start + travel * 1.68;
    alert.visible = fault;
    status.color.setHex(fault ? 0xff370f : 0x85ffe3);
    track.visible = site === 'site' && robot === 'Mobile robot';
    track.scale.x = Math.max(0.001, (x - start) / 0.03);
    track.position.set((x + start) / 2, 0.008, offset);
    if (bench) runBench(t, reach, offset);
    else {
      const airborne = phase(t, 0.025, 0.18) - phase(t, 0.799, 0.974);
      const y = flying
        ? 0.412 + airborne * (1.22 + 0.26 * (reach - 1))
        : submerged
          ? 1.42 - 0.78 * airborne
          : skiff
            ? 0.09 + 0.021 * Math.cos(t * PI * 9)
            : walking
              ? 0.61
              : 0;
      body.position.set(
        x,
        y,
        offset +
          (transport || track.visible ? 0 : across ? 0.39 * Math.sin(PI * 2 * p) : 0.17 * Math.sin(PI * p)),
      );
      if (flying) body.rotation.z = -0.075 * Math.sin(p * 2 * PI);
      for (const [i, rotor] of rotors.entries())
        rotor.rotation.y = (i % 2 ? 1 : -1) * t * PI * (submerged ? 22 : 104);
      for (const { wheel, radius } of wheels) wheel.rotation.z = -(x - start) / radius;
      for (const { hip, knee, phase: shift } of legs) {
        const angle = p * PI * 12 + shift;
        const stride = Math.sin(angle) * 0.142 * Math.sin(PI * p),
          drop = 0.558 - Math.max(0, Math.cos(angle)) * 0.092 * Math.sin(PI * p);
        const bend = Math.acos(T.MathUtils.clamp(Math.hypot(stride, drop) / 0.634, 0, 1));
        hip.rotation.z = Math.atan2(stride, drop) + bend;
        knee.rotation.z = -2 * bend;
      }
      if (turnBed) turnBed.rotation.z = 0.46 * phase(t, 0.81, 0.96);
      if (tip) tip.rotation.y = t * PI * 24;
      lens.rotation.y = 0.65 + Math.sin(t * PI * 4) * 0.48;
      lens.rotation.z = flying ? -0.72 : -0.18;
    }
    beam.visible = inspection && !bench && t > 0.16 && t < 0.86 && !(fault && t >= 0.58);
    if (beam.visible) {
      const source = mount.getWorldPosition(new T.Vector3());
      const target = new T.Vector3(
        source.x + (broad ? 0.47 * Math.sin(PI * t * 5) : 0.34),
        targetHeight,
        source.z - (flying && targetHeight < 0.5 ? 0.54 : 1.08),
      );
      const delta = source.clone().sub(target);
      beam.position.lerpVectors(source, target, 0.5);
      beam.scale.y = delta.length();
      beam.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), delta.normalize());
    }
  };
}
function flyHeight(site) {
  if (['wall', 'wind', 'switch', 'aircraft', 'rack', 'grid', 'hull', 'net'].includes(site)) return 1.49;
  return 0.12;
}

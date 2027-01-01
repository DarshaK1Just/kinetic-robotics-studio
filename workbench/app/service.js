import { swapModel, mountHumanoid, mountQuadruped, makeDrone, makeRover, makeSubmarine } from './robot-models';
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Each family defines the principal motion, tool and receiving environment.
// Device motions are illustrative, with inert targets for supervised tasks.
const families = {
  'Clinician-controlled positioning': [
    'position',
    'Operator-controlled positioning head',
    'Calibration phantom',
  ],
  'Hospital deliveries': ['carry', 'Enclosed transport pod', 'Ward transfer point'],
  'Equipment readiness': ['scan', 'Tag reader and tracking mast', 'Equipment bay'],
  'Rehabilitation activities': ['position', 'Supported exercise handle', 'Adjustable training bench'],
  'Patient and visitor services': ['guide', 'Visitor display and speaker', 'Reception lobby'],
  'Shelf intelligence': ['scan', 'Multi-height inventory cameras', 'Planogram shelving'],
  'Order assembly': ['pick', 'Compliant finger gripper', 'Collection tray'],
  'Stockroom movement': ['carry', 'Low-profile load deck', 'Stockroom shelving'],
  'Returns and resale': ['inspect', 'Diffuse inspection light', 'Grading tray'],
  'Shopper assistance': ['guide', 'Interactive wayfinding display', 'Product aisle'],
  'Hotel room delivery': ['carry', 'Lockable guest compartment', 'Room entrance'],
  'Dining room service': ['serve', 'Trays with spill guards', 'Service station'],
  'Room turnaround': ['clean', 'Suction head and brush deck', 'Carpeted aisle'],
  'Beverage preparation': ['dose', 'Metered dispenser', 'Beverage counter'],
  'Conference operations': ['guide', 'Registration and guide display', 'Conference lobby'],
  'Classroom motion experiments': ['trace', 'Differential drive with encoders', 'Calibration mat'],
  'Teaching manipulators': ['pick', 'Teaching gripper', 'Datum grid'],
  'Library operations': ['scan', 'Spine camera and tag reader', 'Book stacks'],
  'Remote participation': ['guide', 'Telepresence display and microphone', 'Classroom station'],
  'School resource logistics': ['carry', 'Removable supply tray', 'Classroom storage'],
  'Floor care': ['clean', 'Counter-rotating brush pack', 'Room threshold'],
  'Laundry handling': ['pick', 'Soft textile fingers', 'Folding table'],
  'Kitchen organization': ['pick', 'Food-contact handling tool', 'Kitchen counter'],
  'Garden care': ['garden', 'Outdoor tool deck', 'Planting strip'],
  'Home upkeep': ['scan', 'Inspection camera and sensor boom', 'Utility cabinet'],
  'Powered mobility': ['chair', 'Power chair with user joystick', 'Clearance course'],
  'Reach and grasp assistance': ['pick', 'Adaptive grasping aid', 'Accessible worktop'],
  'Nonvisual navigation': ['guide', 'Haptic guidance handle', 'Tactile route markers'],
  'Communication aids': ['display', 'Adjustable communication panel', 'Supported display stand'],
  'Accessible workstations': ['desk', 'Synchronized lifting columns', 'Accessible work surface'],
  'Transit assistance': ['guide', 'Accessible route terminal', 'Station platform'],
  'Civic cleaning': ['clean', 'Debris hopper and sweep brushes', 'Paved walkway'],
  'Park stewardship': ['garden', 'Vegetation survey mast', 'Landscape transect'],
  'Public building inspection': ['walk', 'Thermal and visible survey head', 'Building inspection route'],
  'Waterfront maintenance': ['dive', 'Tethered underwater camera', 'Pier foundations'],
  'Incident overview': ['fly', 'Stabilized mapping camera', 'Practice survey area'],
  'Remote reconnaissance': ['walk', 'Depth camera and microphone', 'Training rubble course'],
  'Relief distribution': ['carry', 'All-terrain cargo bed', 'Supply depot'],
  'Water rescue support': ['dive', 'Sonar and camera pod', 'Underwater training target'],
  'Shelter operations': ['guide', 'Intake assistance screen', 'Shelter entrance'],
  'Packaging separation': ['pick', 'Vacuum sorting cup', 'Packaging conveyor'],
  'Electronics recovery': ['sort', 'Small parts picker', 'Electronics sorting bed'],
  'Textile recovery': ['sort', 'Fabric clamp', 'Textile sorting belt'],
  'Construction recovery': ['pick', 'Wide material clamp', 'Salvage transfer bed'],
  'Reuse center logistics': ['carry', 'Long-fork load platform', 'Recovery depot'],
  'Camera motion': ['film', 'Lens and stabilized camera head', 'Studio turntable'],
  'Stage automation': ['stage', 'Synchronized overhead drive', 'Stage truss'],
  'Interactive exhibits': ['gesture', 'Articulated demonstration hands', 'Exhibit podium'],
  'Arena production': ['carry', 'Arena utility carrier', 'Courtside station'],
  'Aerial production': ['fly', 'Three-axis cinema gimbal', 'Outdoor set'],
};

const actions = {
  approach: ['Locate start', 'Approach target', 'Follow route', 'Verify arrival', 'Settle'],
  precision: ['Reference axes', 'Align tool', 'Perform pass', 'Check result', 'Retract'],
  transfer: ['Locate load', 'Engage tool', 'Transfer', 'Release', 'Withdraw'],
  survey: ['Check sensor', 'Enter zone', 'Capture pass', 'Verify coverage', 'Return'],
  display: ['Initialise', 'Orient', 'Present', 'Confirm', 'Reset'],
};
const vehicles = {
  Arm: 'Articulated servo arm',
  Gantry: 'Belt-driven Cartesian bridge',
  'Mobile robot': 'Battery-powered mobile base',
  'Field robot': 'Terrain-capable drive chassis',
  'Underwater robot': 'Tethered observation vehicle',
  Quadruped: 'Four-legged inspection chassis',
  Humanoid: 'Articulated exhibit robot',
  Drone: 'Quadrotor platform',
  'Assisted device': 'User-controlled actuator',
};
function describe(task) {
  const [mode, tool, fixture] = families[task.group];
  const title = task.title.toLowerCase();
  const payload =
    [
      [/bottle|beverage|drink|water|flask|milk|coffee|cup|syrup|tea|juice|bean/, 'bottle'],
      [/ball|fruit|orange|apple|toy/, 'ball'],
      [/linen|garment|towel|sock|jean|shirt|fabric|fold|cotton|cloth|denim|laundry|textile/, 'fabric'],
      [/laptop|book|screen|tablet|phone|keyboard|badge|sheet|label|paper|board|card|panel/, 'panel'],
      [/plate|bowl|dish|saucer|meal|tray|pan /, 'plate'],
      [/pipe|tube|rod|cable|roll/, 'tube'],
      [/brick|stone|concrete|debris|rubble/, 'stone'],
    ].find(([re]) => re.test(title))?.[1] || 'pack';
  const scan =
    /inspect|verify|measure|locate|read |track|identify|find |detect|survey|photograph|document|map |check |count |compare|monitor|record|spot |scan /.test(
      title,
    );
  const high = /ceiling|top |upper|overhead|roof|raised|tall|high /.test(title);
  const low = /floor|ground|bottom|lower|under |dropped|low |paving/.test(title);
  const side = /left|corner|edge|along|wall|perimeter|aisle/.test(title);
  const load = /carry|bring|deliver|move |distribut|transport|replenish|collect|retrieve|return |haul/.test(
    title,
  );
  const taskMode =
    mode === 'guide' && load
      ? 'carry'
      : mode === 'scan' && load
        ? 'carry'
        : mode === 'garden' && scan
          ? 'scan'
          : mode === 'sort' && scan
            ? 'inspect'
            : mode;
  return { mode: taskMode, tool, fixture, payload, scan, high, low, side, title };
}
export function serviceSpec(task) {
  const { mode, tool, fixture, payload } = describe(task);
  let phase = 'approach';
  if (['inspect', 'scan', 'walk', 'fly', 'dive'].includes(mode)) phase = 'survey';
  if (['pick', 'sort'].includes(mode)) phase = 'transfer';
  if (['position', 'dose', 'desk', 'stage', 'film', 'clean', 'garden'].includes(mode)) phase = 'precision';
  if (['display', 'gesture'].includes(mode)) phase = 'display';
  const cargo = ['carry', 'pick', 'sort', 'serve', 'dose'].includes(mode);
  const item = {
    fabric: 'Soft goods',
    pack: 'Carton',
    bottle: 'Container',
    panel: 'Flat item',
    plate: 'Dish',
    tube: 'Cylindrical item',
    stone: 'Salvage material',
    ball: 'Round item',
  }[payload];
  return {
    parts: [
      vehicles[task.robot],
      tool,
      fixture,
      task.sensor,
      ...(cargo ? [item + ' handling interface'] : []),
    ],
    stages: actions[phase],
    operation: task.title,
  };
}

export function service(scene, task) {
  const { mode, fixture, payload, high, low, side, title } = describe(task);
  const PI = Math.PI;
  const material = (color, metalness = 0.24, roughness = 0.43) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const black = material(0x171c23),
    rubber = material(0x0c0f12, 0.06, 0.78),
    panel = material(0x30373e),
    silver = material(0x9da9b5, 0.64, 0.32),
    white = material(0xe6e5dc),
    accent = material(0xff641b, 0.23, 0.31),
    tan = material(0xb88851, 0.05, 0.78),
    teal = material(0x23778c),
    green = material(0x49744c, 0.04, 0.73);
  const signal = new T.MeshBasicMaterial({ color: 0xa6edff });
  function add(parent, obj, x = 0, y = 0, z = 0) {
    parent.add(obj);
    obj.position.set(x, y, z);
    return obj;
  }
  const root = (p, ...pos) => add(p, new T.Group(), ...pos);
  function mesh(p, g, m, ...pos) {
    const o = add(p, new T.Mesh(g, m), ...pos);
    o.castShadow = o.receiveShadow = true;
    return o;
  }
  const box = (p, m, x, y, z, w, h, d, r = 0) =>
    mesh(p, r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d), m, x, y, z);
  const cyl = (p, m, x, y, z, r, h) => mesh(p, new T.CylinderGeometry(r, r, h, 24), m, x, y, z);
  function axle(p, m, x, y, z, r, d) {
    const o = cyl(p, m, x, y, z, r, d);
    o.rotation.x = PI / 2;
    return o;
  }
  function camera(p, x, y, z, size = 1) {
    const g = root(p, x, y, z);
    g.scale.setScalar(size);
    box(g, black, 0, 0, 0, 0.31, 0.18, 0.19, 0.032);
    axle(g, silver, 0, 0, 0.11, 0.073, 0.06);
    axle(g, rubber, 0, 0, 0.144, 0.057, 0.02);
    axle(g, teal, 0, 0, 0.157, 0.039, 0.009);
    axle(g, signal, -0.11, 0.041, 0.096, 0.012, 0.01);
    return g;
  }
  function monitor(p, x, y, z) {
    const g = root(p, x, y, z);
    box(g, black, 0, 0, 0, 0.58, 0.385, 0.088, 0.033);
    box(g, teal, 0, 0, 0.047, 0.522, 0.319, 0.008);
    for (let j = 0; j < 3; j++)
      box(g, j === 0 ? signal : white, -0.07, -j * 0.06 + 0.078, 0.055, 0.28 - j * 0.04, 0.02, 0.006);
    box(g, accent, 0.18, 0.02, 0.056, 0.078, 0.16, 0.008);
    return g;
  }
  function cargo(p, kind, x = 0, y = 0, z = 0) {
    const g = root(p, x, y, z);
    if (kind === 'bottle') {
      cyl(g, teal, 0, 0.125, 0, 0.096, 0.25);
      cyl(g, silver, 0, 0.264, 0, 0.05, 0.049);
      cyl(g, accent, 0, 0.302, 0, 0.056, 0.027);
      cyl(g, white, 0, 0.12, 0, 0.097, 0.078);
    } else if (kind === 'tube') {
      cyl(g, silver, 0, 0.1, 0, 0.1, 0.39).rotation.z = PI / 2;
      cyl(g, accent, 0.1, 0.1, 0, 0.105, 0.045).rotation.z = PI / 2;
    } else if (kind === 'plate') {
      for (let i = 0; i < 3; i++) cyl(g, white, 0, 0.02 + i * 0.042, 0, 0.18, 0.034);
    } else if (kind === 'ball') mesh(g, new T.SphereGeometry(0.14, 20, 16), accent, 0, 0.14, 0);
    else if (kind === 'fabric')
      for (let i = 0; i < 3; i++)
        box(g, i === 1 ? white : teal, 0, 0.036 + i * 0.07, 0, 0.36, 0.07, 0.27, 0.027);
    else if (kind === 'panel') {
      box(g, black, 0, 0.033, 0, 0.38, 0.066, 0.285, 0.015);
      box(g, teal, 0, 0.068, 0, 0.33, 0.003, 0.24);
    } else if (kind === 'stone') box(g, material(0x99634c, 0.05, 0.95), 0, 0.09, 0, 0.38, 0.18, 0.22, 0.01);
    else {
      box(g, tan, 0, 0.13, 0, 0.38, 0.26, 0.29, 0.009);
      box(g, panel, 0, 0.132, 0, 0.046, 0.267, 0.293);
      box(g, white, 0.092, 0.164, 0.147, 0.101, 0.065, 0.003);
    }
    return g;
  }
  const world = root(scene),
    rig = root(scene);
  const water = mode === 'dive',
    outdoors =
      ['garden', 'fly'].includes(mode) ||
      task.sector === 'Public spaces' ||
      task.sector === 'Emergency response';
  const pad = box(
    world,
    material(water ? 0x164052 : outdoors ? 0x353d39 : 0x353b42, 0.1, 0.78),
    0,
    -0.063,
    0,
    32,
    0.12,
    32,
  );
  pad.castShadow = false;
  for (const n of [-1, 1]) {
    box(world, silver, 0, 0.002, n * 1.35, 5.5, 0.005, 0.026);
    for (let i = 0; i < 7; i++) box(world, accent, i * 0.73 - 2.19, 0.003, n * 1.29, 0.31, 0.007, 0.017);
  }
  function rack() {
    for (let i = 0; i < 4; i++) box(world, panel, -2.44 + i * 1.6, 1.09, -1.88, 0.085, 2.18, 0.43);
    for (let i = 0; i < 3; i++) {
      const y = i * 0.62 + 0.28;
      box(world, silver, -0.04, y, -1.88, 4.92, 0.055, 0.51);
      for (let j = 0; j < 9; j++) {
        if (j === 5 && i === 1) continue;
        const tall = task.group === 'Library operations';
        const h = tall ? 0.455 : 0.23 + (j % 3) * 0.055;
        box(
          world,
          [white, tan, teal, panel][(i + j) % 4],
          j * 0.532 - 2.14,
          y + 0.03 + h / 2,
          -1.88,
          0.36,
          h,
          0.32,
        );
        box(world, tall ? tan : white, j * 0.532 - 2.14, y + 0.095, -1.718, 0.145, 0.054, 0.007);
      }
    }
  }
  function backdrop() {
    box(world, material(0x202831), 0, 1.82, -3.15, 14, 3.64, 0.12);
    for (let i = -1; i <= 1; i++) {
      const x = i * 2.5;
      box(world, panel, x, 1.21, -3.03, 1.99, 2.42, 0.105);
      for (const s of [-1, 1]) {
        box(world, silver, x + 0.443 * s, 1.163, -2.95, 0.861, 2.32, 0.038);
        box(world, black, x + 0.443 * s, 1.67, -2.92, 0.53, 0.44, 0.022);
      }
      box(world, signal, x, 2.57, -2.94, 1.36, 0.035, 0.08);
    }
  }
  const mobile = ['guide', 'serve', 'scan', 'carry', 'clean', 'garden', 'trace', 'chair'].includes(mode);
  if (/stock|shelv|book|aisle|depot|resource|bay/i.test(fixture) || task.sector === 'Retail') rack();
  else if (!outdoors && !water && task.sector !== 'Entertainment') backdrop();
  if (outdoors && !water) {
    for (let i = -3; i <= 3; i++) {
      const x = i * 0.72;
      if (['Park stewardship', 'Garden care'].includes(task.group)) {
        cyl(world, tan, x, 0.16, -1.64, 0.18, 0.32);
        for (let j = 0; j < 3; j++) {
          const leaf = mesh(
            world,
            new T.SphereGeometry(0.115, 9, 8),
            green,
            x + (j - 1) * 0.087,
            0.44 + (i % 2) * 0.04,
            -1.64,
          );
          leaf.scale.y = 2;
          leaf.rotation.z = (1 - j) * 0.68;
        }
      } else {
        box(world, panel, x, 0.16, -1.79, 0.4, 0.32, 0.6);
        box(world, silver, x, 0.334, -1.79, 0.45, 0.036, 0.65);
      }
    }
  }
  const alarm = box(world, accent, 1.02, 0.306, 0.03, 0.085, 0.61, 1.13, 0.008);
  const curve = (t, a, b) => T.MathUtils.smootherstep(t, a, b);
  let update;
  if (mobile) {
    const chair = mode === 'chair',
      clean = mode === 'clean',
      rough = task.robot === 'Field robot',
      wheels = [],
      brushes = [];
    const radius = clean ? 0.088 : rough ? 0.208 : 0.147;
    const deck = radius * 2 + 0.1,
      width = chair ? 0.79 : 0.735;
    wheels.push(...makeRover(rig, { length: 1.08, width, top: deck + 0.015, radius, wx: 0.312, wz: width / 2 - 0.019 }));
    const top = root(rig, 0, deck + 0.018, 0);
    let sensor;
    if (mode === 'carry' || mode === 'serve') {
      const food = mode === 'serve',
        closed = /Hospital|Hotel/.test(task.group);
      for (const x of [-0.363, 0.363])
        for (const z of [-0.254, 0.254]) cyl(top, silver, x, 0.39, z, 0.02, 0.78);
      for (let i = 0; i < (food ? 3 : 2); i++) {
        const y = food ? i * 0.368 + 0.02 : i * 0.74 + 0.02;
        box(top, panel, 0, y, 0, 0.84, 0.047, 0.616, 0.017);
        if (i === 0 || food) cargo(top, food && payload === 'pack' ? 'plate' : payload, 0, y + 0.024, 0);
      }
      if (closed) {
        box(top, white, 0, 0.394, 0, 0.85, 0.68, 0.624, 0.035);
        box(top, panel, 0, 0.394, 0.317, 0.72, 0.583, 0.019, 0.008);
        box(top, white, 0, 0.394, 0.33, 0.69, 0.554, 0.014);
        box(top, black, 0.204, 0.417, 0.339, 0.115, 0.046, 0.012);
      }
      camera(top, 0, 0.83, 0, 0.68);
    } else if (mode === 'guide' || mode === 'scan') {
      box(top, silver, -0.15, 0.53, 0, 0.112, 1.04, 0.119, 0.018);
      box(top, panel, -0.15, 0.23, 0, 0.25, 0.47, 0.25, 0.044);
      sensor = root(top, -0.15, 1, 0);
      if (mode === 'guide') monitor(sensor, 0, 0, 0);
      else for (const y of [-0.66, -0.32, 0]) camera(sensor, 0, y, 0, 0.89).rotation.y = PI;
      camera(sensor, 0, 0.238, 0, 0.61);
    } else if (chair) {
      box(top, panel, 0, 0.11, 0, 0.58, 0.169, 0.609, 0.052);
      box(top, black, -0.28, 0.44, 0, 0.11, 0.79, 0.6, 0.038).rotation.z = 0.11;
      for (const z of [-0.343, 0.343]) {
        box(top, silver, -0.11, 0.243, z, 0.033, 0.33, 0.037);
        box(top, rubber, 0.014, 0.402, z, 0.48, 0.068, 0.081, 0.029);
      }
      cyl(top, black, 0.218, 0.49, 0.343, 0.021, 0.14);
      box(top, silver, 0.521, -0.133, 0, 0.295, 0.039, 0.51);
    } else if (clean || mode === 'garden') {
      cyl(top, black, 0, 0.064, 0, 0.168, 0.103);
      cyl(top, accent, 0, 0.123, 0, 0.16, 0.028);
      for (const s of [-1, 1]) {
        const brush = root(rig, 0.451, 0.049, 0.348 * s);
        brushes.push(brush);
        cyl(brush, panel, 0, 0, 0, 0.151, 0.055);
        for (let i = 0; i < 7; i++)
          box(brush, black, 0, -0.015, 0, 0.42, 0.032, 0.025).rotation.y = (i * PI) / 7;
      }
    } else camera(top, 0, 0.126, 0);
    if (mode === 'trace') scene.add(new T.GridHelper(5, 20, 0x6f8499, 0x506270));
    update = (t, reach, offset) => {
      const u = curve(t, 0.055, 0.93);
      const x = (u - 0.5) * 3.64 * reach;
      const amp = mode === 'trace' ? 0.81 : side ? 0.05 : 0.21;
      rig.position.set(x, 0, offset + amp * Math.sin(2 * PI * u));
      rig.rotation.y = -Math.atan2(amp * 2 * PI * Math.cos(2 * PI * u), 3.64 * reach);
      wheels.forEach((w) => (w.rotation.z = -x / radius));
      brushes.forEach((b, i) => (b.rotation.y = t * (i ? 1 : -1) * 92));
      if (sensor) {
        sensor.rotation.y = Math.sin(4 * PI * t) * 0.5;
        sensor.position.y = high ? 1.25 : low ? 0.74 : 1;
      }
    };
  } else if (mode === 'fly' || mode === 'dive') {
    const rotors = [];
    const payloadHead = camera(rig, 0, -0.154, 0.141, 1.03);
    const make = water ? makeSubmarine : makeDrone;
    rotors.push(...make(rig, water ? { x: 0.53, z: 0.42, y: 0 } : { x: 0.53, z: 0.47, y: 0.127 }));
    if (water) {
      for (const x of [-2.04, 0, 2.04]) {
        cyl(world, silver, x, 1.26, -1.48, 0.23, 2.52);
        for (const y of [0.37, 2.22]) cyl(world, black, x, y, -1.48, 0.253, 0.11);
      }
      box(world, panel, 0, 2.52, -1.48, 5.1, 0.179, 0.79);
    } else {
      for (const s of [-1, 1]) {
        box(rig, black, 0, -0.161, 0.221 * s, 0.035, 0.328, 0.034);
        box(rig, black, 0, -0.305, 0.221 * s, 0.505, 0.046, 0.047, 0.017);
      }
      for (const x of [-1.75, 1.75]) cyl(world, black, x, 0.015, 0, 0.635, 0.028);
    }
    update = (t, reach, offset) => {
      const u = curve(t, 0.19, 0.82),
        h = curve(t, 0.01, 0.21) - curve(t, 0.79, 1);
      rig.position.set(
        (u - 0.5) * 3.5 * reach,
        water ? 1.62 - 0.71 * h : 0.36 + (high ? 1.84 : 1.42) * h,
        offset + 0.36 * Math.sin(2 * PI * u),
      );
      rig.rotation.z = -0.084 * Math.sin(PI * 2 * u);
      rig.rotation.y = 0.31 * Math.sin(PI * 2 * u);
      payloadHead.rotation.x = water ? -0.23 : 1.05 * h;
      rotors.forEach((r, i) => (r.rotation.y = (i % 2 ? 1 : -1) * t * 287));
    };
  } else if (mode === 'walk' || mode === 'gesture') {
    const human = mode === 'gesture';
    const legs = [],
      hands = [];
    if (human) {
      cyl(world, panel, 0, 0.074, 0, 0.914, 0.148);
      cyl(world, accent, 0, 0.151, 0, 0.91, 0.021);
      var standInStart = rig.children.length;
      box(rig, panel, 0, 1.012, 0, 0.417, 0.293, 0.29, 0.092);
      box(rig, white, 0, 1.354, 0, 0.524, 0.5, 0.317, 0.102);
      cyl(rig, black, 0, 1.636, 0, 0.097, 0.204);
      box(rig, white, 0, 1.837, 0, 0.35, 0.389, 0.327, 0.115);
      box(rig, black, 0, 1.867, 0.136, 0.325, 0.157, 0.091, 0.041);
      for (const s of [-1, 1]) {
        box(rig, signal, 0.083 * s, 1.879, 0.185, 0.072, 0.016, 0.009);
        box(rig, panel, s * 0.139, 0.639, 0, 0.185, 0.837, 0.189, 0.062);
        box(rig, white, s * 0.139, 0.498, 0.013, 0.195, 0.362, 0.234, 0.041);
        box(rig, black, s * 0.139, 0.221, 0.054, 0.223, 0.112, 0.323, 0.044);
        const shoulder = root(rig, s * 0.33, 1.51, 0),
          elbow = root(shoulder, 0, -0.348, 0);
        hands.push({ shoulder, elbow, s });
        for (const joint of [shoulder, elbow]) {
          axle(joint, accent, 0, 0, 0, 0.104, 0.136);
          box(joint, white, 0, -0.175, 0, 0.154, 0.297, 0.144, 0.047);
        }
        box(elbow, panel, 0, -0.409, 0, 0.117, 0.158, 0.077, 0.016);
        for (let i = 0; i < 4; i++)
          box(elbow, white, (i - 1.5) * 0.028, -0.517, 0, 0.022, 0.108, 0.031, 0.009);
      }
      mountHumanoid(scene, rig, hands, 0.151, rig.children.slice(standInStart));
    } else {
      const chassis = [
        box(rig, accent, 0, 0.684, 0, 0.984, 0.268, 0.435, 0.096),
        box(rig, panel, 0, 0.819, 0, 0.693, 0.095, 0.412, 0.035),
      ];
      camera(rig, 0.461, 0.72, 0, 0.965).rotation.y = PI / 2;
      cyl(rig, silver, 0, 0.921, 0, 0.118, 0.137);
      cyl(rig, black, 0, 0.98, 0, 0.127, 0.078);
      for (const s of [-1, 1])
        for (const z of [-1, 1]) {
          const hip = root(rig, s * 0.372, 0.672, z * 0.264),
            knee = root(hip, 0, -0.388, 0);
          legs.push({ hip, knee, phase: s * z });
          for (const joint of [hip, knee]) {
            axle(joint, panel, 0, 0, 0, 0.089, 0.121);
            axle(joint, silver, 0, 0, z * 0.063, 0.057, 0.018);
            box(joint, black, 0, -0.194, 0, 0.088, 0.366, 0.082, 0.025);
          }
          box(knee, rubber, 0, -0.388, 0, 0.101, 0.078, 0.086, 0.03);
        }
      mountQuadruped(scene, rig, legs, 0.672, [...chassis, ...legs.map(({ hip }) => hip)]);
    }
    update = (t, reach, offset) => {
      const v = curve(t, 0.04, 0.96);
      rig.position.set(human ? 0 : (v - 0.5) * 3.38 * reach, 0, offset);
      hands.forEach(({ shoulder, elbow, s }) => {
        shoulder.rotation.z = s * (0.25 + reach * curve(t, 0.1, 0.31) * 1.4 * (1 - curve(t, 0.76, 0.97)));
        shoulder.rotation.x = -0.56 * Math.sin(2 * PI * v);
        elbow.rotation.z = s * reach * (1.09 + 0.55 * Math.sin(6 * PI * v)) * Math.sin(PI * v);
      });
      for (const { hip, knee, phase } of legs) {
        // Stance travels backward exactly as far as the body moves.
        const phaseTime = (v * 6 + (phase > 0 ? 0 : 0.5)) % 1;
        const swing = Math.max(0, 2 * phaseTime - 1);
        const stride = (3.38 * reach) / 6;
        const dx = stride * (0.25 - phaseTime + curve(swing, 0, 1));
        const dy = 0.635 - Math.sin(PI * swing) ** 2 * 0.105;
        const bend = Math.acos(Math.hypot(dx, dy) / 0.776);
        hip.rotation.z = Math.atan2(dx, dy) + bend;
        knee.rotation.z = -2 * bend;
      }
    };
  } else {
    const bed = 0.68;
    for (const x of [-1.8, 1.8])
      for (const z of [-0.642, 0.642]) {
        box(world, silver, x, 0.33, z, 0.095, 0.66, 0.098);
        cyl(world, black, x, 0.039, z, 0.099, 0.076);
      }
    box(world, panel, 0, 0.592, 0, 4.063, 0.176, 1.521, 0.026);
    // Only material handling gets a slatted conveyor; other work has a flat top.
    if (['pick', 'sort', 'dose'].includes(mode))
      for (let i = -9; i <= 9; i++) box(world, silver, i * 0.211, 0.681, 0, 0.195, 0.012, 1.36);
    else box(world, task.sector === 'Healthcare' ? panel : tan, 0, 0.681, 0, 3.96, 0.012, 1.44);
    const bridge = ['inspect', 'stage', 'sort', 'desk', 'display'].includes(mode);
    const tool = root(rig);
    let move;
    if (bridge) {
      const stand = root(rig);
      for (const x of [-1.972, 1.972]) {
        box(stand, silver, x, 1.47, -0.42, 0.122, 1.68, 0.161);
        box(stand, black, x, 2.299, -0.19, 0.328, 0.243, 0.996, 0.033);
      }
      for (const z of [-0.42, 0.236]) box(stand, silver, 0, 2.31, z, 3.986, 0.129, 0.134);
      const slide = root(rig);
      const saddle = root(slide);
      box(saddle, accent, 0, 2.267, -0.105, 0.441, 0.209, 0.936, 0.034);
      stand.userData.keep = saddle.userData.keep = true;
      swapModel('robots/gantry.glb', { sframe: stand });
      swapModel('robots/gantry.glb', { slide: saddle });
      const lift = box(slide, panel, 0, 1.73, 0, 0.124, 1, 0.137);
      move = (x, y, z) => {
        slide.position.x = x;
        lift.position.set(0, (2.19 + y) / 2, z);
        lift.scale.y = 2.19 - y;
        tool.position.set(x, y, z);
      };
    } else {
      const base = root(rig, 0, bed, -0.504);
      const foot = root(base);
      cyl(foot, black, 0, 0.102, 0, 0.304, 0.202);
      cyl(foot, white, 0, 0.252, 0, 0.271, 0.13);
      const joint = root(base, 0, 0.429, 0),
        fore = root(joint, 0.986, 0, 0),
        end = root(fore, 0.96, 0, 0);
      const skins = [joint, fore, end].map((part) => root(part));
      for (const [index, parent] of skins.entries()) {
        axle(parent, accent, 0, 0, 0, 0.172 - index * 0.031, 0.269 - index * 0.036);
        axle(parent, black, 0, 0, 0.138 - index * 0.016, 0.123 - index * 0.029, 0.029);
        axle(parent, silver, 0, 0, 0.156 - index * 0.016, 0.086 - index * 0.02, 0.019);
        if (index < 2) {
          box(parent, white, 0.486, 0, 0, 0.965, 0.205, 0.192, 0.069);
          box(parent, panel, 0.475, 0.028, 0.096, 0.344, 0.045, 0.014);
        }
      }
      if (task.robot === 'Assisted device') {
        [foot, ...skins].forEach((o) => { o.userData.keep = true; });
        swapModel('robots/assist.glb', { base: foot });
        ['upper', 'fore', 'wrist'].forEach((name, i) => swapModel('robots/assist.glb', { [name]: skins[i] }));
      }
      move = (x, y, z) => {
        const dz = z + 0.504,
          r = Math.hypot(x, dz),
          dy = y - bed - 0.429;
        const a = -Math.acos(
          T.MathUtils.clamp((r * r + dy * dy - 0.986 ** 2 - 0.96 ** 2) / (2 * 0.986 * 0.96), -1, 1),
        );
        const b = Math.atan2(dy, r) - Math.atan2(0.96 * Math.sin(a), 0.986 + 0.96 * Math.cos(a));
        base.rotation.y = -Math.atan2(dz, x);
        joint.rotation.z = b;
        fore.rotation.z = a;
        end.rotation.z = -(a + b);
        tool.position.set(x, y, z);
      };
    }
    const load = cargo(world, mode === 'dose' ? 'bottle' : payload);
    if (['Healthcare', 'Accessibility', 'Education'].includes(task.sector) && !['pick', 'sort', 'dose'].includes(mode)) {
      // Show the thing this task actually works on, never a shipping carton.
      load.clear();
      if (/phone|speech|communication|switch|display|word/.test(title)) {
        box(load, black, 0, 0.025, 0, 0.19, 0.04, 0.36, 0.02);
        box(load, material(0x2a7bd0, 0.3, 0.2), 0, 0.048, 0, 0.16, 0.008, 0.3);
      } else if (/book|page|draft|board|keyboard|read/.test(title)) {
        for (const x of [-0.13, 0.13]) box(load, white, x, 0.03, 0, 0.25, 0.035, 0.34, 0.006).rotation.z = x * 0.5;
        box(load, accent, 0, 0.012, 0, 0.53, 0.02, 0.37);
      } else if (/cup|drink|feed|spoon|meal/.test(title)) {
        cyl(load, white, 0, 0.11, 0, 0.09, 0.22);
        cyl(load, accent, 0, 0.11, 0, 0.093, 0.05);
      } else if (/handle|grip|drawer|wrist|reach|path|practice/.test(title)) {
        for (const x of [-0.14, 0.14]) box(load, silver, x, 0.06, 0, 0.035, 0.12, 0.035);
        box(load, accent, 0, 0.13, 0, 0.36, 0.05, 0.05, 0.02);
      } else {
        box(load, silver, 0, 0.035, 0, 0.42, 0.035, 0.05, 0.015);
        box(load, black, -0.13, 0.04, 0, 0.16, 0.055, 0.07, 0.02);
      }
    }
    const height = {
      fabric: 0.21,
      bottle: 0.315,
      pack: 0.26,
      plate: 0.12,
      panel: 0.07,
      ball: 0.28,
      tube: 0.204,
      stone: 0.18,
    }[payload];
    let fluid, lens;
    const grip = ['sort', 'pick'].includes(mode),
      fingers = [];
    if (grip) {
      box(tool, panel, 0, -0.06, 0, 0.49, 0.116, 0.238, 0.021);
      for (const s of [-1, 1]) fingers.push(box(tool, silver, s * 0.21, -0.172, 0, 0.025, 0.18, 0.15));
    } else if (mode === 'display' || mode === 'stage' || mode === 'desk') {
      load.visible = false;
      if (mode === 'desk') box(tool, white, 0, -0.04, 0, 2.06, 0.116, 0.866, 0.041);
      monitor(tool, 0, -0.18, 0.123).scale.setScalar(mode === 'stage' ? 3 : 1);
    } else if (mode === 'dose') {
      cyl(tool, black, 0, -0.181, 0, 0.072, 0.362);
      cyl(tool, silver, 0, -0.372, 0, 0.023, 0.037);
      fluid = cyl(world, material(/syrup|tea|coffee/.test(title) ? 0x92411e : 0x84cde2), 0, 0, 0, 0.008, 1);
    } else {
      lens = camera(tool, 0, -0.123, 0);
      lens.rotation.x = PI / 2;
    }
    update = (t, reach, offset) => {
      const transit = curve(t, 0.27, 0.705),
        lower = curve(t, 0.031, 0.21) - curve(t, 0.251, 0.37) + curve(t, 0.635, 0.736) - curve(t, 0.79, 0.96);
      const x =
        mode === 'film'
          ? Math.sin(2 * PI * t) * reach
          : mode === 'desk' || mode === 'dose'
            ? 0
            : (2 * transit - 1) * 1.08 * reach;
      const z = 0.18 + offset + (mode === 'film' ? 0.33 * Math.cos(PI * 2 * t) : 0);
      const target = grip ? 0.692 + height + 0.113 : mode === 'dose' ? 1.426 : low ? 1.135 : 1.343;
      const y =
        mode === 'stage' || mode === 'display'
          ? 1.69 + 0.225 * reach * Math.cos(PI * 2 * t)
          : mode === 'desk'
            ? 1.12 + 0.25 * transit * reach
            : mode === 'dose'
              ? 1.69 - 0.22 * reach * (curve(t, 0.1, 0.3) - curve(t, 0.72, 0.93))
              : 1.67 - (1.67 - target) * lower;
      move(x, y, z);
      const close = curve(t, 0.201, 0.246) - curve(t, 0.737, 0.782);
      fingers.forEach(
        (f, i) =>
          (f.position.x =
            (i ? 1 : -1) *
            (0.263 - close * (0.25 - (payload === 'bottle' ? 0.096 : payload === 'ball' ? 0.14 : 0.19)))),
      );
      load.position.set(
        grip ? x : 0,
        grip && t > 0.251 && t < 0.79 ? y - height - 0.113 : 0.692,
        mode === 'film' ? 0.18 + offset : z,
      );
      if (lens) lens.lookAt(load.position.x, load.position.y + height * 0.5, load.position.z);
      if (fluid) {
        const opening = load.position.y + 0.315;
        const nozzle = y - 0.39;
        fluid.visible = t > 0.31 && t < 0.7;
        fluid.scale.y = Math.max(0.01, nozzle - opening);
        fluid.position.set(0, (nozzle + opening) / 2, z);
      }
    };
  }
  return (t, fault, settings = {}) => {
    alarm.visible = !!fault;
    signal.color.setHex(fault ? 0xff491f : 0xa6edff);
    update(T.MathUtils.clamp(t, 0, 1), settings.reach ?? 1, settings.offset ?? 0);
  };
}

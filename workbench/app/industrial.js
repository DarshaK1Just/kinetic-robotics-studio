// Industrial demonstrators use metres and a normalized, reversible process clock.
// Each row selects a tool, trajectory, workpiece and fixture for its process.
import * as T from 'three';
import { mountArm, mountQuadruped } from './robot-models';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const processes = {
  'Welded assemblies': ['seam', 'plate', 'Shielded welding torch', 'Tab and slot fixture', 'Trace joint'],
  'Press-fit assembly': ['press', 'hub', 'Force-monitored arbor', 'Bearing support nest', 'Seat insert'],
  'Line replenishment': ['deliver', 'tote', 'Lift deck', 'Line-side bin rack', 'Replenish station'],
  'Adhesive application': ['bead', 'plate', 'Metering valve and nozzle', 'Vacuum locator bed', 'Lay bead'],
  'Factory inspection rounds': [
    'survey',
    'plant',
    'Thermal inspection mast',
    'Machine inspection points',
    'Collect readings',
  ],
  'Board population': ['place', 'board', 'Micro vacuum nozzle', 'PCB carrier and feeder', 'Place package'],
  'Selective soldering': [
    'point',
    'board',
    'Temperature-controlled tip',
    'PCB support pallet',
    'Join terminal',
  ],
  'Device integration': [
    'place',
    'board',
    'Compliant microgripper',
    'Connector alignment nest',
    'Fit device',
  ],
  'Electrical test handling': [
    'press',
    'board',
    'Spring probe head',
    'Test socket and index stops',
    'Engage probes',
  ],
  'Electronics recovery': [
    'drive',
    'board',
    'Torque screwdriver',
    'Service tray and bit holder',
    'Remove fastener',
  ],
  'Body framing': ['move', 'plate', 'Vacuum lifting beam', 'Body panel locator pins', 'Locate body panel'],
  'Paint and coatings': [
    'spray',
    'plate',
    'Atomising bell',
    'Paint booth and part hanger',
    'Follow coating path',
  ],
  'Chassis assembly': ['drive', 'hub', 'Torque and angle spindle', 'Hub indexing jig', 'Fasten joint'],
  'Electric drive production': [
    'place',
    'hub',
    'Parallel-jaw gripper',
    'Rotor alignment arbor',
    'Locate motor part',
  ],
  'Final vehicle checks': [
    'survey',
    'car',
    'Optical metrology tower',
    'Vehicle body datum',
    'Compare surface gaps',
  ],
  'Spinning and winding': ['deliver', 'yarn', 'Spindle deck', 'Creel and cone pegs', 'Transfer yarn lot'],
  'Fabric cutting': ['cut', 'cloth', 'Powered drag blade', 'Vacuum cutting mat', 'Cut pattern'],
  'Sewing assistance': [
    'stitch',
    'cloth',
    'Presser foot and needle',
    'Fabric guide and feed bed',
    'Stitch edge',
  ],
  'Fabric grading': ['scan', 'cloth', 'Line-scan camera', 'Backlit inspection bed', 'Scan weave'],
  'Garment finishing': [
    'move',
    'cloth',
    'Soft pinch gripper',
    'Folding plate and stack tray',
    'Move garment',
  ],
  'Produce grading': [
    'scan',
    'produce',
    'Colour and size camera',
    'Food-grade sorting lanes',
    'Grade produce',
  ],
  'Bakery handling': ['move', 'bread', 'Soft contact gripper', 'Cooling tray and belt', 'Transfer portion'],
  'Measured dispensing': ['fill', 'tray', 'Portioning valve', 'Indexed portion cavities', 'Dispense portion'],
  'End-of-line packing': ['move', 'carton', 'Vacuum case packer', 'Case and collation tray', 'Pack product'],
  'Hygiene support': ['wash', 'plant', 'Rotating scrub deck', 'Washdown-rated dock', 'Clean floor'],
  'Composite layup': [
    'tape',
    'weave',
    'Compaction roller and tape feed',
    'Composite layup mould',
    'Consolidate strip',
  ],
  'Hole preparation': [
    'drill',
    'plate',
    'Drilling spindle and collet',
    'Backplate and drill template',
    'Machine hole',
  ],
  'Airframe inspection': [
    'survey',
    'airframe',
    'Stabilised inspection camera',
    'Airframe reference targets',
    'Survey fuselage',
  ],
  'Non-destructive testing': ['scan', 'weave', 'Ultrasonic array', 'Coupled inspection bed', 'Map laminate'],
  'Cabin production': ['place', 'plate', 'Compliant locator', 'Interior panel fixture', 'Fit trim'],
  'Hull fabrication': [
    'seam',
    'plate',
    'Seam following head',
    'Panel dogs and backing bar',
    'Follow hull joint',
  ],
  'Hull maintenance': [
    'survey',
    'hull',
    'Imaging sonar and lights',
    'Tethered surface station',
    'Survey hull',
  ],
  'Coating preparation': [
    'grind',
    'plate',
    'Abrasive spindle',
    'Surface preparation booth',
    'Prepare surface',
  ],
  'Shipyard logistics': ['deliver', 'pipe', 'Load saddle', 'Pipe and spool rack', 'Move material'],
  'Enclosed-space surveys': [
    'survey',
    'hull',
    'Low-light camera and lidar',
    'Compartment reference points',
    'Survey compartment',
  ],
  'Machine tending': ['move', 'billet', 'Self-centering jaws', 'Stock tray and chuck', 'Load blank'],
  'Sheet forming': ['press', 'plate', 'Forming shoe', 'Die and sheet stops', 'Form sheet'],
  'Surface finishing': [
    'grind',
    'billet',
    'Compliant abrasive disc',
    'Clamp and extraction table',
    'Finish surface',
  ],
  'Foundry handling': [
    'move',
    'billet',
    'Heat-rated load gripper',
    'Mould indexing fixture',
    'Locate casting',
  ],
  'Dimensional metrology': [
    'scan',
    'billet',
    'Touch probe and stylus',
    'Granite datum plate',
    'Sample profile',
  ],
  'Injection mould unloading': [
    'move',
    'plastic',
    'Part removal gripper',
    'Mould face and takeaway belt',
    'Extract moulding',
  ],
  'Insert moulding': ['place', 'hub', 'Insert pickup head', 'Cavity locator pins', 'Place insert'],
  'Plastic trimming': [
    'cut',
    'plastic',
    'Profile trimming blade',
    'Contoured support nest',
    'Follow trim line',
  ],
  'Polymer sorting': ['scan', 'bottle', 'Spectral sensor', 'Material separation belt', 'Classify polymer'],
  'Plastic joining': ['press', 'plastic', 'Ultrasonic horn', 'Shell support anvil', 'Join shells'],
  'Press feeding': ['move', 'print', 'Sheet vacuum bar', 'Feed table and side guide', 'Feed sheet'],
  'Large-format finishing': [
    'cut',
    'print',
    'Tangential cutting tool',
    'Registered vacuum mat',
    'Contour finish',
  ],
  'Print quality inspection': [
    'scan',
    'print',
    'Spectral inspection head',
    'Colour reference strip',
    'Check registration',
  ],
  'Binding and folding': [
    'move',
    'print',
    'Book block clamp',
    'Collation tray and stops',
    'Transfer book block',
  ],
  'Custom print fulfilment': [
    'move',
    'print',
    'Soft sheet gripper',
    'Finishing and packing jig',
    'Position custom print',
  ],
};
const variants = [
  [/screw|bolt|fastener|nut |rivet|bracket/i, 'hardware'],
  [/pipe|sleeve|tube|spool|shaft|roller|cylinder/i, 'pipe'],
  [/bearing|wheel|gear|hub|motor|rotor|bushing|flange|valve|ring\b/i, 'hub'],
  [/bottle|vial|shampoo|flask/i, 'bottle'],
  [/apple|orange|tomato|peach|pear|melon|lemon|fruit|berry|berries/i, 'produce'],
  [/carton|box|package|tray|crate|parcel/i, 'carton'],
  [/book|page|poster|label|sign|sticker|print|photo|canvas|paper/i, 'print'],
  [/sheet|lid|door|panel|skin|strip|cover|blank|frame/i, 'plate'],
];
function recipe(task) {
  const [kind, original, tool, fixture, operation] = processes[task.group] || [
    'scan',
    'plate',
    'Optical probe',
    'Datum bed',
    'Verify surface',
  ];
  const title = task.title || task.group;
  const variant = variants.find(([pattern]) => pattern.test(title))?.[1];
  const material = ['deliver', 'move'].includes(kind) && variant ? variant : original;
  return { kind, material, tool, fixture, operation };
}
export function industrialSpec(task) {
  const { kind, tool, fixture, operation } = recipe(task);
  const moving = ['deliver', 'survey', 'wash'].includes(kind);
  const transport = kind === 'move' || kind === 'place';
  return {
    parts: [task.robot + ' and motion controller', tool, fixture, task.sensor],
    operation,
    stages: moving
      ? ['Localise', 'Enter route', operation, 'Verify endpoint', 'Return to dock']
      : transport
        ? ['Approach part', 'Confirm grip', operation, 'Confirm seating', 'Withdraw tool']
        : ['Reference part', 'Position head', operation, 'Check result', 'Clear fixture'],
  };
}

const pi = Math.PI;
const smooth = (t, a, b) => T.MathUtils.smootherstep(t, a, b);
const lerp = T.MathUtils.lerp;
function toolkit() {
  const material = (color, metalness = 0.38, roughness = 0.39) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const C = {
    orange: material(0xfc580b, 0.24, 0.29),
    white: material(0xe1e5e9),
    steel: material(0xacb9c6, 0.74, 0.29),
    alloy: material(0x66717e, 0.55),
    dark: material(0x252a31),
    rubber: material(0x101316, 0.05, 0.74),
    blue: material(0x1f5b77),
    amber: material(0xffbc41),
    paper: material(0xd09660, 0.04, 0.67),
    board: material(0x147261, 0.18),
    bread: material(0xe4a953, 0.03, 0.64),
    signal: new T.MeshBasicMaterial({ color: 0x8af3cd }),
  };
  const add = (p, o, x = 0, y = 0, z = 0) => {
    p.add(o);
    o.position.set(x, y, z);
    return o;
  };
  const group = (p, ...xyz) => add(p, new T.Group(), ...xyz);
  const mesh = (p, m, g, ...xyz) => {
    const o = add(p, new T.Mesh(g, m), ...xyz);
    o.castShadow = o.receiveShadow = true;
    return o;
  };
  const box = (p, m, x, y, z, w, h, d, r) =>
    mesh(p, m, r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d), x, y, z);
  const cyl = (p, m, x, y, z, r, h, rt = r, n = 28) =>
    mesh(p, m, new T.CylinderGeometry(rt, r, h, n), x, y, z);
  const ring = (p, m, x, y, z, r, t) => {
    const o = mesh(p, m, new T.TorusGeometry(r, t, 10, 40), x, y, z);
    o.rotation.x = pi / 2;
    return o;
  };
  const line = (p, m, v, r) =>
    mesh(
      p,
      m,
      new T.TubeGeometry(new T.CatmullRomCurve3(v.map((a) => new T.Vector3(...a))), 24, r, 8, false),
    );
  return { C, group, mesh, box, cyl, ring, line };
}
function environment(scene, tools) {
  const { box, C } = tools;
  box(scene, C.dark, 0, -0.06, 0, 32, 0.115, 32).castShadow = false;
  for (let i = -5; i <= 5; i++) {
    box(scene, C.rubber, i * 1.6, 0, 0, 0.008, 0.002, 16);
    box(scene, C.rubber, 0, 0, i * 1.6, 16, 0.002, 0.008);
  }
  for (const side of [-1, 1]) {
    box(scene, C.amber, 0, 0.002, 1.54 * side, 5.8, 0.004, 0.035);
    box(scene, C.amber, side * 2.89, 0.002, 0, 0.035, 0.004, 3.08);
  }
  for (let i = -4; i <= 4; i++) {
    const x = i * 1.49;
    box(scene, C.dark, x, 2.1, -3.93, 1.48, 4.2, 0.1);
    box(scene, C.alloy, x - 0.69, 2.1, -3.81, 0.042, 4.2, 0.058);
    box(scene, C.rubber, x, 2.54, -3.78, 1.28, 0.13, 0.1);
    box(scene, C.white, x, 2.54, -3.719, 1.16, 0.04, 0.01);
  }
  for (let i = 0; i < 3; i++) box(scene, C.alloy, 0, 1.62 + i * 0.12, -3.72, 13, 0.047, 0.033);
}
function object(parent, type, title, tools) {
  const { C, group, cyl, box, ring, mesh } = tools;
  const p = group(parent);
  let h = 0.11;
  if (type === 'hardware') {
    box(p, C.blue, 0, 0.028, 0, 0.97, 0.056, 0.61, 0.02);
    for (let i = 0; i < 5; i++)
      for (let j = 0; j < 3; j++) {
        const x = (i - 2) * 0.174,
          z = (j - 1) * 0.18;
        cyl(p, C.steel, x, 0.096, z, 0.041, 0.093);
        cyl(p, C.alloy, x, 0.16, z, 0.069, 0.052, 0.069, 6);
        cyl(p, C.dark, x, 0.188, z, 0.031, 0.008, 0.031, 6);
      }
    h = 0.192;
  } else if (type === 'board') {
    box(p, C.board, 0, 0.03, 0, 1, 0.06, 0.67, 0.025);
    for (let i = 0; i < 5; i++) {
      box(p, C.amber, i * 0.075 - 0.39, 0.064, 0.13, 0.015, 0.006, 0.32);
      box(p, C.amber, 0.25, 0.066, i * 0.058 - 0.23, 0.4, 0.01, 0.012);
    }
    for (const x of [-0.32, 0.32]) {
      box(p, C.rubber, x, 0.104, -0.16, 0.19, 0.08, 0.185, 0.011);
      for (let j = -3; j <= 3; j++) box(p, C.steel, x + j * 0.023, 0.079, -0.16, 0.012, 0.022, 0.245);
      cyl(p, C.alloy, x, 0.121, 0.17, 0.063, 0.127);
    }
    h = 0.06;
  } else if (type === 'hub') {
    cyl(p, C.alloy, 0, 0.05, 0, 0.31, 0.1);
    cyl(p, C.steel, 0, 0.115, 0, 0.235, 0.05);
    cyl(p, C.rubber, 0, 0.157, 0, 0.12, 0.04);
    ring(p, C.steel, 0, 0.156, 0, 0.137, 0.03);
    for (let i = 0; i < 8; i++)
      cyl(
        p,
        C.dark,
        0.19 * Math.sin((i * pi) / 4),
        0.151,
        0.19 * Math.cos((i * pi) / 4),
        0.029,
        0.041,
        0.029,
        6,
      );
    h = 0.185;
  } else if (type === 'pipe' || type === 'billet') {
    const horizontal = /shaft|tube|pipe|spool|roller|rod|bar stock/i.test(title);
    if (horizontal) {
      for (const z of [-0.12, 0.12]) {
        cyl(p, C.steel, 0, 0.11, z, 0.11, 0.85).rotation.z = pi / 2;
        cyl(p, C.rubber, 0.43, 0.11, z, 0.082, 0.012).rotation.z = pi / 2;
      }
      h = 0.22;
    } else {
      cyl(p, C.steel, 0, 0.11, 0, 0.29, 0.22);
      for (const x of [-0.13, 0.13]) for (const z of [-0.13, 0.13]) cyl(p, C.dark, x, 0.222, z, 0.032, 0.01);
      h = 0.225;
    }
  } else if (
    type === 'produce' ||
    type === 'bread' ||
    type === 'bottle' ||
    type === 'yarn' ||
    type === 'tray'
  ) {
    box(p, C.steel, 0, 0.024, 0, 1.13, 0.046, 0.68, 0.015);
    for (const x of [-0.38, 0, 0.38])
      for (const z of [-0.16, 0.16]) {
        if (type === 'produce' || type === 'bread') {
          const o = mesh(
            p,
            type === 'bread' ? C.bread : /apple|tomato|pepper|cherr/i.test(title) ? C.orange : C.amber,
            new T.SphereGeometry(0.125, 20, 12),
            x,
            0.148,
            z,
          );
          if (type === 'bread' || /carrot|cucumber|banana/.test(title)) o.scale.set(1.36, 0.61, 0.84);
          if (type === 'produce') cyl(p, C.board, x, 0.27, z, 0.012, 0.055);
          h = 0.29;
        } else if (type === 'tray') {
          cyl(p, C.alloy, x, 0.083, z, 0.102, 0.087, 0.134);
          cyl(p, C.dark, x, 0.13, z, 0.123, 0.006);
          h = 0.134;
        } else {
          cyl(p, type === 'yarn' ? C.white : C.blue, x, 0.2, z, 0.102, 0.31, type === 'yarn' ? 0.065 : 0.102);
          cyl(p, C.orange, x, 0.375, z, 0.045, 0.064);
          h = 0.407;
        }
      }
  } else if (type === 'carton' || type === 'tote') {
    box(p, type === 'carton' ? C.paper : C.blue, 0, 0.185, 0, 0.74, 0.37, 0.51, 0.014);
    box(p, type === 'carton' ? C.bread : C.alloy, 0, 0.38, 0, type === 'carton' ? 0.12 : 0.77, 0.018, 0.53);
    box(p, C.white, 0.115, 0.177, 0.259, 0.28, 0.129, 0.013);
    for (let i = 0; i < 11; i++)
      box(p, C.dark, i * 0.021 + 0.006, 0.18, 0.269, i % 3 ? 0.008 : 0.017, 0.093, 0.006);
    h = 0.389;
  } else {
    h = type === 'plastic' ? 0.158 : /book|stack|block/.test(title) ? 0.14 : 0.058;
    const color = { cloth: C.blue, plastic: C.white, weave: C.dark, print: C.white }[type] || C.steel;
    box(p, color, 0, h / 2, 0, 1.18, h, 0.735, type === 'plastic' ? 0.072 : 0.016);
    if (type === 'weave' || type === 'cloth')
      for (let j = 0; j < 17; j++)
        box(p, type === 'cloth' ? C.alloy : C.rubber, 0.066 * j - 0.53, h, 0, 0.007, 0.006, 0.716);
    if (type === 'print') {
      box(p, C.blue, -0.21, h + 0.004, 0, 0.63, 0.007, 0.625);
      for (let i = 0; i < 6; i++)
        box(p, i % 3 === 0 ? C.orange : C.dark, 0.31, h + 0.005, i * 0.08 - 0.24, 0.32, 0.009, 0.041);
      for (let i = 0; i < 4; i++)
        box(
          p,
          [C.orange, C.board, C.blue, C.amber][i],
          0.21 + i * 0.07,
          h + 0.005,
          0.247,
          0.057,
          0.01,
          0.072,
        );
    }
  }
  return { p, h };
}
function carrier(scene, task, recipe, tools) {
  const { box, cyl, group, C, mesh } = tools;
  const mobile = group(scene),
    wheels = [],
    legs = [],
    rotors = [];
  const type = task.robot;
  const flying = type === 'Drone' || type === 'Underwater robot',
    walking = type === 'Quadruped';
  const hull = task.sector === 'Shipbuilding',
    aircraft = task.sector === 'Aerospace';
  if (aircraft || hull) {
    const shell = cyl(scene, C.steel, 0, 1.07, -2.16, 1.08, 6);
    shell.rotation.z = pi / 2;
    for (let i = -6; i <= 6; i++) {
      box(scene, aircraft ? C.blue : C.alloy, i * 0.43, 1.39, -1.115, 0.24, 0.155, 0.042, 0.02);
      box(scene, C.dark, i * 0.43, 0.89, -1.08, 0.017, 0.61, 0.018);
    }
  } else if (recipe.material === 'car') {
    box(scene, C.steel, 0, 0.68, -1.66, 3.93, 0.76, 1.46, 0.2);
    box(scene, C.blue, -0.25, 1.18, -1.66, 2.18, 0.67, 1.33, 0.19);
    box(scene, C.white, -0.25, 1.5, -1.66, 1.97, 0.08, 1.23, 0.033);
    for (const x of [-1.25, 1.25]) cyl(scene, C.rubber, x, 0.376, -0.96, 0.375, 0.29).rotation.x = pi / 2;
  } else {
    for (const x of [-1.8, 0, 1.8]) {
      box(scene, C.alloy, x, 0.77, -1.94, 1.46, 1.52, 0.67, 0.04);
      box(scene, C.dark, x, 1.1, -1.585, 0.88, 0.47, 0.045);
      for (let i = 0; i < 5; i++) box(scene, C.rubber, x, 0.31 + i * 0.065, -1.57, 0.97, 0.028, 0.028);
      cyl(scene, C.amber, x + 0.55, 1.575, -1.79, 0.07, 0.12);
    }
  }
  let headHeight;
  if (flying) {
    box(mobile, C.orange, 0, 0, 0, 0.64, 0.24, 0.4, 0.065);
    for (const x of [-1, 1])
      for (const z of [-1, 1]) {
        if (type === 'Drone') {
          box(mobile, C.alloy, 0.24 * x, 0.012, 0.24 * z, 0.67, 0.052, 0.07).rotation.y = (-x * z * pi) / 4;
          cyl(mobile, C.steel, 0.47 * x, 0.08, 0.47 * z, 0.072, 0.146);
          rotors.push(box(mobile, C.rubber, 0.47 * x, 0.17, 0.47 * z, 0.49, 0.014, 0.052));
        } else {
          const thruster = cyl(mobile, C.dark, 0.36 * x, 0, 0.26 * z, 0.112, 0.15);
          thruster.rotation.z = pi / 2;
          box(mobile, C.steel, 0.33 * x, 0, 0.28 * z, 0.032, 0.43, 0.036);
          box(mobile, C.orange, 0, 0.2, 0.28 * z, 0.82, 0.057, 0.064);
        }
      }
    headHeight = -0.084;
  } else if (walking) {
    const standInStart = mobile.children.length;
    box(mobile, C.orange, 0, 0.64, 0, 0.87, 0.293, 0.44, 0.093);
    box(mobile, C.rubber, 0.39, 0.65, 0.006, 0.15, 0.21, 0.31, 0.032);
    for (const x of [-1, 1])
      for (const z of [-1, 1]) {
        const leg = group(mobile, 0.303 * x, 0.665, 0.23 * z);
        box(leg, C.alloy, 0, -0.17, 0, 0.115, 0.356, 0.118, 0.04);
        const knee = group(leg, 0, -0.345, 0);
        cyl(knee, C.dark, 0, 0, 0, 0.086, 0.132).rotation.x = pi / 2;
        box(knee, C.steel, 0, -0.165, 0, 0.067, 0.347, 0.085, 0.023);
        box(knee, C.rubber, 0, -0.345, 0, 0.123, 0.074, 0.093, 0.022);
        legs.push({ leg, knee, x, z });
      }
    mountQuadruped(scene, mobile, legs.map(({ leg, knee }) => ({ hip: leg, knee })), 0.665, mobile.children.slice(standInStart));
    headHeight = 0.96;
  } else {
    box(mobile, C.rubber, 0, 0.185, 0, 1.13, 0.246, 0.74, 0.058);
    box(mobile, C.orange, 0, 0.33, 0, 1.16, 0.18, 0.786, 0.052);
    box(mobile, C.alloy, 0, 0.443, 0, 1.08, 0.07, 0.75, 0.025);
    for (const x of [-0.34, 0.34])
      for (const z of [-0.383, 0.383]) {
        const axle = group(mobile, x, 0.151, z);
        cyl(axle, C.rubber, 0, 0, 0, 0.151, 0.097).rotation.x = pi / 2;
        cyl(axle, C.steel, 0, 0, 0, 0.09, 0.103).rotation.x = pi / 2;
        box(axle, C.dark, 0, 0, 0, 0.04, 0.134, 0.111);
        wheels.push(axle);
      }
    if (recipe.kind === 'wash') {
      for (const z of [-0.205, 0.205]) {
        const brush = group(mobile, 0.51, 0.042, z);
        cyl(brush, C.blue, 0, 0, 0, 0.224, 0.073);
        box(brush, C.white, 0, 0.04, 0, 0.42, 0.02, 0.024);
        rotors.push(brush);
      }
      box(mobile, C.white, -0.1, 0.65, 0, 0.85, 0.49, 0.6, 0.09);
    }
    if (recipe.kind === 'deliver') {
      const load = object(mobile, recipe.material, task.title, tools);
      load.p.position.y = 0.478;
      load.p.scale.setScalar(0.87);
    }
    headHeight = recipe.kind === 'survey' ? 1.15 : 0.4;
  }
  if (headHeight > 0.7) cyl(mobile, C.steel, 0, headHeight - 0.18, 0, 0.055, 0.39);
  const sensor = group(mobile, 0, headHeight, -0.25);
  box(sensor, C.dark, 0, 0, 0, 0.26, 0.15, 0.24, 0.03);
  cyl(sensor, C.signal, 0, 0, -0.125, 0.044, 0.035).rotation.x = pi / 2;
  const gate = box(scene, C.orange, 1.61, 0.44, 0, 0.1, 0.84, 1.2);
  const ray = mesh(
    scene,
    new T.MeshBasicMaterial({ color: 0x63c7f6, transparent: true, opacity: 0.27 }),
    new T.CylinderGeometry(0.016, 0.183, 1, 14),
    0,
    0,
    0,
  );
  ray.rotation.x = pi / 2;
  return (t, fault, { reach = 1, offset = 0 } = {}) => {
    const drive = smooth(t, 0.045, 0.82),
      x = lerp(-1.67, 1.67, drive) * reach;
    mobile.position.set(x, flying ? 0.33 + 1.14 * (smooth(t, 0, 0.18) - smooth(t, 0.79, 1)) : 0, offset);
    gate.visible = fault;
    for (const wheel of wheels) wheel.rotation.z = -x / 0.151;
    for (const rotor of rotors) rotor.rotation.y = 210 * t;
    for (const { leg, knee, x: side, z } of legs) {
      const phase = x * 9 + (side * z < 0 ? pi : 0);
      const bend = Math.acos((0.63 - 0.106 * Math.max(0, Math.cos(phase))) / 0.69);
      leg.rotation.z = 0.226 * Math.sin(phase) + bend;
      knee.rotation.z = -2 * bend;
    }
    ray.visible = recipe.kind === 'survey' && t > 0.11 && t < 0.86 && !(fault && t >= 0.58);
    const distance = offset + (aircraft || hull || recipe.material === 'car' ? 0.69 : 1.18);
    ray.scale.y = distance;
    ray.position.set(x, mobile.position.y + headHeight, offset - 0.37 - distance / 2);
  };
}

function manipulator(scene, tools) {
  const { box, cyl, group, C, line } = tools;
  const base = group(scene, 0, 0, -1.13);
  box(base, C.dark, 0, 0.11, 0, 1, 0.22, 0.93, 0.037);
  cyl(base, C.steel, 0, 0.282, 0, 0.45, 0.156);
  cyl(base, C.orange, 0, 0.556, 0, 0.396, 0.397, 0.31);
  cyl(base, C.rubber, 0, 0.75, 0, 0.347, 0.096);
  const swivel = group(base, 0, 0.803, 0),
    upper = group(swivel, 0, 0.18, 0),
    lower = group(upper, 1.36, 0, 0),
    wrist = group(lower, 1.25, 0, 0);
  for (const [segment, length, r] of [
    [upper, 1.36, 0.265],
    [lower, 1.25, 0.22],
    [wrist, 0, 0.155],
  ]) {
    cyl(segment, C.orange, 0, 0, 0, r, r * 1.94).rotation.x = pi / 2;
    for (const side of [-1, 1]) {
      cyl(segment, C.dark, 0, 0, r * side, r * 0.8, 0.052).rotation.x = pi / 2;
      cyl(segment, C.alloy, 0, 0, (r + 0.028) * side, r * 0.6, 0.024).rotation.x = pi / 2;
      for (let j = 0; j < 6; j++)
        cyl(
          segment,
          C.steel,
          0.68 * r * Math.cos((j * pi) / 3),
          0.68 * r * Math.sin((j * pi) / 3),
          (r + 0.037) * side,
          0.016,
          0.022,
          0.016,
          6,
        ).rotation.x = pi / 2;
    }
    if (length) {
      box(segment, C.orange, length / 2, 0, 0, length, 1.52 * r, 1.41 * r, 0.066);
      box(segment, C.dark, length / 2, 0, 0.71 * r, length * 0.35, 0.08, 0.011);
      line(
        segment,
        C.rubber,
        [
          [0, 0.14, 0],
          [0.09, 0.318, 0],
          [length * 0.49, 0.283, 0],
          [length - 0.08, 0.276, 0],
          [length, 0.13, 0],
        ],
        0.032,
      );
      box(segment, C.alloy, length * 0.43, 0.205, 0, 0.066, 0.211, 0.124);
    }
  }
  const aim = mountArm(scene, scene, [0, -0.06, -1.13], [swivel, ...base.children.filter((o) => o !== swivel && o.position.y > 0.3)]);
  return (x, y, z) => {
    aim(x, y, z);
    const r = Math.hypot(x, z + 1.13),
      dy = y - 0.983;
    const elbow = -Math.acos(
      T.MathUtils.clamp((r * r + dy * dy - 1.36 ** 2 - 1.25 ** 2) / (2 * 1.36 * 1.25), -1, 1),
    );
    swivel.rotation.y = -Math.atan2(z + 1.13, x);
    upper.rotation.z = Math.atan2(dy, r) - Math.atan2(1.25 * Math.sin(elbow), 1.36 + 1.25 * Math.cos(elbow));
    lower.rotation.z = elbow;
    wrist.rotation.z = -elbow - upper.rotation.z;
  };
}
function portal(scene, tools) {
  const { box, cyl, group, C } = tools;
  for (const x of [-2.03, 2.03]) {
    for (const z of [-0.64, 1.02]) {
      box(scene, C.alloy, x, 1.295, z, 0.168, 2.59, 0.157, 0.016);
      box(scene, C.dark, x, 0.064, z, 0.33, 0.125, 0.31, 0.021);
      box(scene, C.steel, x + 0.088, 1.37, z, 0.014, 2.09, 0.046);
    }
    box(scene, C.blue, x, 2.52, 0.184, 0.29, 0.205, 2.13, 0.028);
  }
  const cross = group(scene);
  box(cross, C.steel, 0, 2.626, 0, 4.36, 0.211, 0.204, 0.017);
  box(cross, C.dark, 0, 2.629, 0.104, 4.22, 0.062, 0.019);
  for (const side of [-1, 1]) box(cross, C.orange, side * 2.071, 2.681, 0, 0.246, 0.31, 0.43, 0.034);
  const head = group(cross);
  box(head, C.orange, 0, 2.566, 0.096, 0.473, 0.467, 0.42, 0.028);
  box(head, C.alloy, 0, 2.55, 0.315, 0.23, 0.331, 0.02);
  const shaft = cyl(head, C.steel, 0, 1.98, 0, 0.085, 1),
    sleeve = cyl(head, C.dark, 0, 2.263, 0, 0.13, 0.314);
  return (x, y, z) => {
    head.position.x = x;
    cross.position.z = z;
    shaft.scale.y = Math.max(0.01, 2.4 - y);
    shaft.position.y = (y + 2.4) / 2;
    sleeve.position.y = Math.max(y + 0.12, 2.263);
  };
}
export function industrial(scene, task) {
  const tools = toolkit(),
    { box, cyl, group, C, mesh } = tools,
    spec = recipe(task);
  const { kind, material } = spec;
  environment(scene, tools);
  if (['deliver', 'survey', 'wash'].includes(kind)) return carrier(scene, task, spec, tools);
  const arm = task.robot === 'Arm';
  const pose = arm ? manipulator(scene, tools) : portal(scene, tools);
  const top = 0.788;
  for (const x of [-1.57, 1.57])
    for (const z of [-0.38, 0.82]) {
      box(scene, C.alloy, x, 0.369, z, 0.109, 0.72, 0.111);
      cyl(scene, C.rubber, x, 0.034, z, 0.126, 0.068);
    }
  box(scene, C.dark, 0, 0.674, 0.22, 3.68, 0.16, 1.43, 0.026);
  for (let j = -11; j <= 11; j++) box(scene, C.alloy, 0.155 * j, 0.77, 0.22, 0.149, 0.036, 1.37);
  for (const side of [-1, 1]) {
    box(scene, C.orange, side * 1.73, 0.828, 0.22, 0.067, 0.104, 1.26);
    for (let j = 0; j < 3; j++)
      cyl(scene, C.steel, side * 1.73, 0.889, 0.22 + 0.38 * (j - 1), 0.025, 0.022, 0.025, 6);
  }
  const transfer = kind === 'move' || kind === 'place',
    place = kind === 'place';
  const work = object(scene, material, task.title, tools);
  const part = place ? group(scene) : work.p;
  if (place) {
    box(part, C.rubber, 0, 0.05, 0, 0.144, 0.1, 0.111, 0.008);
    for (let j = -2; j <= 2; j++) box(part, C.steel, 0.027 * j, 0.025, 0, 0.013, 0.012, 0.15);
    box(scene, C.dark, -1, 0.813, 0.22, 0.241, 0.05, 0.218);
  }
  const tool = group(scene);
  cyl(tool, C.dark, 0, -0.056, 0, 0.112, 0.112);
  cyl(tool, C.steel, 0, -0.107, 0, 0.097, 0.043);
  const spin = group(tool),
    jaws = [];
  if (transfer) {
    box(tool, C.orange, 0, -0.147, 0, 0.394, 0.101, 0.16, 0.017);
    for (const side of [-1, 1]) {
      const jaw = group(tool);
      cyl(jaw, C.steel, 0, -0.234, 0, 0.026, 0.103);
      cyl(jaw, C.rubber, 0, -0.295, 0, 0.053, 0.04, 0.027);
      jaws.push({ jaw, side });
    }
  } else if (kind === 'press') {
    cyl(tool, C.steel, 0, -0.21, 0, 0.094, 0.18);
    box(tool, C.dark, 0, -0.287, 0, 0.27, 0.066, 0.233);
  } else if (kind === 'scan') {
    box(tool, C.blue, 0, -0.17, 0, 0.344, 0.141, 0.226, 0.025);
    cyl(tool, C.rubber, 0, -0.259, 0, 0.083, 0.059);
    cyl(tool, C.signal, 0, -0.296, 0, 0.061, 0.022);
  } else if (kind === 'grind' || kind === 'tape') {
    cyl(spin, C.alloy, 0, -0.21, 0, 0.074, 0.157);
    cyl(spin, kind === 'grind' ? C.dark : C.paper, 0, -0.289, 0, 0.138, 0.062);
    box(spin, C.orange, 0, -0.261, 0, 0.211, 0.012, 0.042);
  } else {
    cyl(spin, C.orange, 0, -0.175, 0, 0.093, 0.102, 0.113);
    cyl(spin, C.steel, 0, -0.244, 0, 0.046, 0.059, 0.073);
    cyl(spin, kind === 'seam' ? C.amber : C.dark, 0, -0.297, 0, 0.014, 0.046, 0.029, 6);
  }
  const light = mesh(
    scene,
    new T.MeshBasicMaterial({
      color: kind === 'spray' ? 0xeb9b52 : 0x65c9ff,
      transparent: true,
      opacity: 0.37,
    }),
    new T.CylinderGeometry(0.012, 0.134, 1, 18),
  );
  const track = group(scene),
    segments = [];
  const point = ['press', 'point', 'drill', 'drive', 'fill'].includes(kind);
  const raster = ['grind', 'scan', 'spray', 'tape', 'seam'].includes(kind);
  const title = task.title.toLowerCase();
  const pattern = /round|ring|hub|pipe|disc|wheel|porthole|circle|bore/.test(title);
  const width = /wide|large|roof|wing|hull|banner|door|body/.test(title)
    ? 1.06
    : /small|micro|tiny|pin|chip|sensor|label/.test(title)
      ? 0.71
      : 0.9;
  const runs = /inspect|check|map|measure|scan|test/.test(title)
    ? 4
    : /strip|tape|long|edge|seam/.test(title)
      ? 1
      : 3;
  const radius = material === 'hub' || material === 'billet' ? 0.19 : 0.29;
  function path(u) {
    if (pattern) return [radius * Math.cos(2 * pi * u), radius * Math.sin(2 * pi * u)];
    if (raster) {
      const step = u * runs,
        row = Math.min(runs - 1, Math.floor(step)),
        v = step - row;
      const x = lerp(-0.46, 0.46, smooth(v, 0, 0.85)) * (row % 2 ? -1 : 1);
      return [
        x,
        runs === 1 ? 0 : lerp(-0.23, 0.23, (row + (row < runs - 1 ? smooth(v, 0.85, 1) : 0)) / (runs - 1)),
      ];
    }
    const v = 4 * u;
    return [
      lerp(-0.47, 0.47, Math.min(1, v) - T.MathUtils.clamp(v - 2, 0, 1)),
      lerp(-0.24, 0.24, T.MathUtils.clamp(v - 1, 0, 1) - T.MathUtils.clamp(v - 3, 0, 1)),
    ];
  }
  if (!transfer && !point) {
    for (let j = 0; j < 64; j++) {
      const [x, z] = path(j / 64),
        [x1, z1] = path((j + 1) / 64);
      const color =
        {
          cut: C.rubber,
          stitch: C.white,
          tape: C.blue,
          scan: C.signal,
          bead: C.amber,
          grind: C.steel,
          spray: C.orange,
          seam: C.steel,
        }[kind] || C.steel;
      const stripe = box(
        track,
        color,
        (x + x1) / 2,
        0.004,
        (z + z1) / 2,
        Math.hypot(x - x1, z - z1) + 0.004,
        0.009,
        ['grind', 'spray', 'tape'].includes(kind) ? 0.115 : 0.014,
      );
      stripe.rotation.y = -Math.atan2(z1 - z, x1 - x);
      segments.push(stripe);
    }
  }
  const points =
    kind === 'fill'
      ? [
          [-0.38, -0.16],
          [0, -0.16],
          [0.38, -0.16],
          [0.38, 0.16],
          [0, 0.16],
          [-0.38, 0.16],
        ]
      : pattern || material === 'hub'
        ? Array.from({ length: 6 }, (_, i) => [
            0.185 * Math.sin((i * pi) / 3),
            0.185 * Math.cos((i * pi) / 3),
          ])
        : kind === 'press'
          ? [[0, 0]]
          : [
              [-0.18, -0.044],
              [0, -0.044],
              [0.18, -0.044],
            ];
  if (point)
    for (const [x, z] of points)
      segments.push(
        cyl(
          track,
          kind === 'fill' ? C.bread : kind === 'drill' ? C.rubber : C.steel,
          x,
          0.006,
          z,
          kind === 'fill' ? 0.103 : 0.03,
          0.015,
          undefined,
          kind === 'drive' ? 6 : 24,
        ),
      );
  cyl(scene, C.dark, -1.63, 0.857, -0.391, 0.063, 0.14);
  const status = cyl(scene, C.signal, -1.63, 0.999, -0.391, 0.055, 0.142);
  const danger = new T.MeshBasicMaterial({ color: 0xff4331 });
  status.geometry.addEventListener('dispose', () => {
    danger.dispose();
    C.signal.dispose();
  });
  return (t, fault, { reach = 1, offset = 0 } = {}) => {
    const u = smooth(t, 0.21, 0.79);
    const z0 = 0.22 + offset * 0.56;
    let x, z, y;
    if (transfer) {
      const glide = smooth(t, 0.35, 0.67),
        source = -reach,
        dest = place ? 0.49 * reach : reach;
      const height = place ? 0.1 : work.h;
      const targetHeight = top + height + (place ? work.h : 0);

      const lift = smooth(t, 0.24, 0.35) - smooth(t, 0.67, 0.78);
      const dish = place ? 0.05 : 0;
      x = lerp(source, dest, glide);
      z = z0;
      y =
        lerp(top + height + dish, targetHeight, glide) +
        0.38 * (1 - smooth(t, 0.1, 0.225) + lift + smooth(t, 0.81, 0.95));
      if (place) work.p.position.set(dest, top, z0);
      part.position.set(x, lerp(top + dish, targetHeight - height, glide) + 0.38 * lift, z0);
      for (const { jaw, side } of jaws) jaw.position.x = side * (place ? 0.034 : 0.123);
    } else {
      const scale = width * reach;
      work.p.position.set(0, top, z0);
      work.p.scale.x = scale;
      track.position.set(0, top + work.h, z0);
      track.scale.x = scale;
      const n = points.length,
        progress = u * n,
        index = Math.min(n - 1, Math.floor(progress)),
        local = progress - index;
      const prev = points[Math.max(0, index - 1)],
        next = points[index];
      const [px, pz] = point ? next.map((v, i) => lerp(prev[i], v, smooth(local, 0, 0.32))) : path(u);
      const profileScale = !point && ['hub', 'billet'].includes(material) && !pattern ? 0.47 : 1;
      x = px * scale * profileScale;
      z = z0 + pz * profileScale;
      track.scale.set(scale * profileScale, 1, profileScale);
      const gap = kind === 'scan' || kind === 'spray' ? 0.25 : kind === 'fill' ? 0.125 : 0.009;
      const clearance = point ? 0.12 * (1 - smooth(local, 0.32, 0.45) + smooth(local, 0.72, 1)) : 0;
      const stroke = kind === 'stitch' ? 0.043 * (1 + Math.sin(t * 422)) : 0;
      y =
        top +
        work.h +
        gap +
        0.319 * (1 - smooth(t, 0.045, 0.21) + smooth(t, 0.79, 0.966)) +
        clearance +
        stroke;
      segments.forEach((obj, i) => {
        obj.visible = point ? progress > i + 0.52 : i / segments.length < u;
      });
      light.visible =
        ['scan', 'spray', 'fill', 'seam'].includes(kind) && u > 0 && u < 1 && !(fault && t >= 0.58);
      light.scale.y = gap;
      light.position.set(x, y - gap / 2, z);
    }
    if (transfer) light.visible = false;
    status.material = fault ? danger : C.signal;
    tool.position.set(x, y + 0.32, z);
    pose(x, y + 0.32, z);
    spin.rotation.y = ['grind', 'drill', 'drive'].includes(kind) ? t * 65 : 0;
  };
}

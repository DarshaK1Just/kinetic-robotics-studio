'use client';
import { useEffect, useRef } from 'react';
import * as T from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { welding } from './welding';
import { warehouse } from './warehouse';
import { press } from './press';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const colors = { white: 0xc8d5d5, mint: 0xff6725, dark: 0x2c383d, blue: 0x555d68, amber: 0xe09a60 };
const lerp = T.MathUtils.lerp;
const ease = (x) => T.MathUtils.smoothstep(x, 0, 1);
const segment = (t, a, b) => ease((t - a) / (b - a));

function machine(scene, robot, sector, group) {
  const mat = {};
  for (const [key, color] of Object.entries(colors))
    mat[key] = new T.MeshStandardMaterial({ color, metalness: 0.47, roughness: 0.37 });
  function mesh(parent, shape, m, x, y, z) {
    const mesh = new T.Mesh(shape, mat[m]);
    mesh.position.set(x, y, z);
    parent.add(mesh);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }
  const box = (p, m, x, y, z, w, h, d) => mesh(p, new T.BoxGeometry(w, h, d), m, x, y, z);
  const cyl = (p, m, x, y, z, r, h) => mesh(p, new T.CylinderGeometry(r, r, h, 28), m, x, y, z);
  function node(p, x = 0, y = 0, z = 0) {
    const obj = new T.Group();
    p.add(obj);
    obj.position.set(x, y, z);
    return obj;
  }
  const rig = node(scene);
  const floor = box(scene, 'dark', 0, -0.025, 0, 40, 0.05, 40);
  floor.castShadow = false;
  const grid = new T.GridHelper(28, 56, 0x45636a, 0x394d51);
  grid.position.y = 0.002;
  scene.add(grid);
  const from = -2.36,
    to = 2.36;
  const process = /weld|mill|coating|print|cut|assembly|layup|grading|inspection/i.test(group);
  const seam = robot === 'Arm' && /weld/i.test(group);
  for (const x of seam ? [1.54] : [from, to]) {
    const stand = node(scene, x, 0, 0);
    box(stand, 'mint', 0, 0.012, 0, 1.18, 0.022, 1.22);
    box(stand, 'dark', 0, 0.027, 0, 1.06, 0.024, 1.1);
    if (['Arm', 'Gantry', 'Assisted device', 'Humanoid'].includes(robot)) {
      for (const x of [-0.45, 0.45])
        for (const z of [-0.32, 0.32]) box(stand, 'blue', x, 0.32, z, 0.1, 0.62, 0.1);
      box(stand, 'white', 0, 0.63, 0, 1.15, 0.1, 0.86);
      if (seam) {
        box(stand, 'blue', 0, 0.78, 0.05, 1.04, 0.16, 0.43);
        box(stand, 'white', 0, 0.88, -0.1, 1.04, 0.046, 0.32);
        box(stand, 'dark', 0, 0.87, 0.071, 1.02, 0.02, 0.023);
        for (const x of [-0.47, 0.47]) box(stand, 'amber', x, 0.86, -0.23, 0.12, 0.19, 0.19);
      }
      for (let j = -3; j <= 3; j++) box(stand, 'dark', j * 0.145, 0.687, 0, 0.023, 0.015, 0.79);
    }
  }
  const staticCell = ['Arm', 'Gantry', 'Assisted device'].includes(robot);
  const marker = box(scene, 'amber', to, 0.045, 0, 1.22, 0.04, 1.26);
  const payload = box(scene, 'mint', from, 0.81, 0, process ? 0.74 : 0.58, 0.26, 0.46);
  payload.visible = !seam;
  for (const x of [-1, 1])
    for (const z of [-1, 1]) box(scene, 'blue', x * 3.31, 0.017, z * 1.32, 0.22, 0.022, 0.22);
  const field = [
    'Agriculture',
    'Mining',
    'Construction',
    'Energy',
    'Environment',
    'Utilities',
    'Rail',
    'Maritime',
    'Aviation',
    'Emergency response',
  ].includes(sector);
  for (let i = 0; i < 7; i++) {
    const x = i * 1.33 - 4;
    if (field) {
      box(scene, i % 2 ? 'blue' : 'dark', x, 0.12, -2.1, 0.8, 0.23, 0.52);
      box(scene, 'blue', x, 0.66, -2.26, 0.055, 1.3, 0.055);
    } else {
      box(scene, 'blue', x, 0.49, -1.85, 0.045, 0.97, 0.055);
      box(scene, 'white', x, 0.96, -1.85, 0.042, 0.11, 0.05);
    }
  }
  box(scene, 'blue', 0, 0.56, -1.85, 8, 0.05, 0.055);
  const beam = new T.Mesh(
    new T.CylinderGeometry(0.028, 0.075, 1, 12),
    new T.MeshBasicMaterial({ color: 0xff8a48, transparent: true, opacity: 0.7 }),
  );
  scene.add(beam);
  function makeLink(parent, length, width, y) {
    box(parent, 'dark', 0, y, 0, width * 1.8, length, width * 1.45);
    box(parent, 'white', 0.03, y + 0.02, 0, width * 1.94, length * 0.74, width * 1.52);
    box(parent, 'mint', 0.04, y, 0, width * 2, length * 0.3, width * 0.33);
  }
  let update;
  if (robot === 'Arm' || robot === 'Assisted device') {
    const base = node(rig, 0, 0, 0.72);
    cyl(base, 'dark', 0, 0.11, 0, 0.47, 0.22);
    cyl(base, 'blue', 0, 0.29, 0, 0.33, 0.22);
    const shoulder = node(base, 0, 0.61),
      elbow = node(shoulder, 0, 1.56),
      tip = node(elbow, 0, 1.43);
    makeLink(shoulder, 1.42, 0.14, 0.78);
    makeLink(elbow, 1.31, 0.115, 0.71);
    for (const [obj, r] of [
      [shoulder, 0.24],
      [elbow, 0.19],
      [tip, 0.13],
    ]) {
      const j = cyl(obj, 'mint', 0, 0, 0, r, 0.3);
      j.rotation.x = Math.PI / 2;
    }
    box(tip, 'dark', 0, -0.13, 0, 0.24, 0.27, 0.26);
    box(tip, 'white', 0, -0.25, 0, 0.37, 0.1, 0.22);
    update = (t) => {
      const x = seam ? lerp(1.06, 2.02, segment(t, 0.31, 0.71)) : lerp(from, to, segment(t, 0.3, 0.63)),
        z = -0.72;
      const drop = staticCell ? 0.83 : 0.5;
      const pick = segment(t, 0.1, 0.23) - segment(t, 0.25, 0.35);
      const place = segment(t, 0.61, 0.73) - segment(t, 0.82, 0.94);
      const y = seam
        ? 1.73 - 0.81 * (segment(t, 0.1, 0.3) - segment(t, 0.72, 0.92))
        : 1.73 - (1.73 - drop) * Math.max(pick, place);
      const r = Math.hypot(x, z),
        dy = y + 0.27 - 0.61;
      const c = T.MathUtils.clamp((r * r + dy * dy - 1.56 ** 2 - 1.43 ** 2) / (2 * 1.56 * 1.43), -1, 1);
      const a = -Math.acos(c),
        b = Math.atan2(dy, r) - Math.atan2(1.43 * Math.sin(a), 1.56 + 1.43 * c);
      base.rotation.y = -Math.atan2(z, x);
      shoulder.rotation.z = b - Math.PI / 2;
      elbow.rotation.z = a;
      tip.rotation.z = -(shoulder.rotation.z + a);
      payload.position.set(t < 0.25 ? from : t > 0.78 ? to : x, t < 0.25 || t > 0.78 ? 0.815 : y, 0);
      return [x, y + 0.12, 0];
    };
  } else if (robot === 'Gantry') {
    for (const x of [-3.11, 3.11]) {
      box(rig, 'blue', x, 1.3, 0, 0.16, 2.6, 1.5);
      box(rig, 'white', x, 0.15, 0, 0.44, 0.27, 1.6);
    }
    for (const z of [-0.59, 0.59]) box(rig, 'white', 0, 2.53, z, 6.44, 0.19, 0.17);
    const head = node(rig, 0, 2.4, 0);
    box(head, 'blue', 0, 0, 0, 0.59, 0.2, 1.4);
    const slide = node(head);
    box(slide, 'white', 0, -0.43, 0, 0.13, 0.84, 0.13);
    box(slide, 'mint', 0, -0.88, 0, 0.33, 0.13, 0.34);
    update = (t) => {
      head.position.x = lerp(from, to, segment(t, 0.28, 0.7));
      slide.position.y = -0.62 * (segment(t, 0.13, 0.27) - segment(t, 0.77, 0.93));
      payload.position.x = process ? to : head.position.x;
      return [head.position.x, 1.47 + slide.position.y, 0];
    };
  } else {
    const body = node(rig);
    const airborne = robot === 'Drone',
      aqua = robot === 'Underwater robot',
      humanoid = robot === 'Humanoid',
      legged = robot === 'Quadruped';
    const rotors = [],
      limbs = [];
    if (airborne || aqua) {
      box(body, 'blue', 0, 0, 0, 0.61, 0.28, 0.67);
      box(body, 'white', 0, 0.15, 0, 0.39, 0.11, 0.48);
      for (const x of [-0.52, 0.52])
        for (const z of [-0.5, 0.5]) {
          const prop = node(body, x, 0, z);
          const arm = box(body, 'white', x / 1.8, 0, z / 1.8, 0.64, 0.07, 0.08);
          arm.rotation.y = -Math.atan2(z, x);
          cyl(prop, 'dark', 0, 0.07, 0, 0.16, 0.08);
          rotors.push(box(prop, 'mint', 0, 0.14, 0, 0.54, 0.02, 0.047));
        }
      box(body, 'mint', 0, -0.09, 0.38, 0.28, 0.12, 0.1);
    } else if (humanoid || legged) {
      box(body, 'white', 0, humanoid ? 1.0 : 0.49, 0, humanoid ? 0.46 : 0.9, humanoid ? 0.65 : 0.29, 0.44);
      if (humanoid) {
        box(body, 'white', 0, 1.51, 0.04, 0.29, 0.28, 0.28);
        box(body, 'mint', 0, 1.53, 0.19, 0.25, 0.09, 0.02);
        for (const x of [-0.28, 0.28]) box(body, 'blue', x, 0.98, 0.01, 0.11, 0.55, 0.14);
      }
      for (const x of [-1, 1])
        for (const z of humanoid ? [0] : [-1, 1]) {
          const leg = node(body, x * (humanoid ? 0.13 : 0.41), humanoid ? 0.71 : 0.48, z * 0.17);
          box(leg, 'blue', 0, -0.16, 0, 0.085, 0.34, 0.1);
          box(leg, 'white', 0, -0.32, 0.018, 0.11, 0.1, 0.18);
          limbs.push(leg);
        }
      box(body, 'mint', 0, humanoid ? 1.17 : 0.53, 0.28, 0.23, 0.08, 0.18);
    } else {
      box(body, 'white', 0, 0.23, 0, 1.05, 0.29, 0.72);
      box(body, 'blue', 0, 0.46, 0, 0.86, 0.19, 0.56);
      box(body, 'mint', 0.07, 0.29, 0.367, 0.65, 0.045, 0.025);
      for (const x of [-0.34, 0.34])
        for (const z of [-0.36, 0.36]) {
          const wheel = cyl(body, 'dark', x, 0.147, z, 0.163, 0.12);
          wheel.rotation.x = Math.PI / 2;
          cyl(body, 'blue', x, 0.147, z * 1.15, 0.085, 0.025).rotation.x = Math.PI / 2;
        }
      box(body, 'white', -0.19, 0.64, 0, 0.06, 0.34, 0.06);
      cyl(body, 'mint', -0.19, 0.82, 0, 0.12, 0.085);
    }
    update = (t) => {
      const travel = segment(t, 0.12, 0.82);
      body.position.set(
        lerp(from, to, travel),
        airborne
          ? 0.28 + 1.8 * (segment(t, 0, 0.22) - segment(t, 0.83, 1))
          : aqua
            ? 0.8 + 0.48 * Math.sin(t * Math.PI)
            : 0,
        Math.sin(travel * Math.PI) * 0.48,
      );
      payload.visible = !airborne && !legged && !aqua;
      payload.position.set(body.position.x - 0.06, humanoid ? 0.81 : 0.69, body.position.z);
      limbs.forEach((l, i) => {
        l.rotation.z = Math.sin(t * 75 + i * Math.PI) * 0.29 * Math.sin(t * Math.PI);
      });
      rotors.forEach((r) => {
        r.rotation.y = t * 280;
      });
      return [body.position.x, body.position.y + 0.54, body.position.z + 0.29];
    };
  }
  return (t, fault) => {
    marker.visible = fault;
    const [x, y, z] = update(t);
    beam.visible = t > 0.29 && t < 0.78 && (field || process);
    beam.scale.y = Math.max(0.1, y * 0.89);
    beam.position.set(x, y * 0.48, z);
  };
}

export default function Twin({ robot, sector, group, t, fault, view, capture }) {
  const host = useRef(null),
    model = useRef(null),
    current = useRef({ t, fault });
  current.current = { t, fault };
  useEffect(() => {
    const element = host.current,
      canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true });
    if (!context) {
      element.dataset.fallback = 'true';
      return;
    }
    element.dataset.fallback = 'false';
    element.append(canvas);
    const renderer = new T.WebGLRenderer({ canvas, context, antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setClearColor(0x14161a);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    const scene = new T.Scene();
    scene.fog = new T.Fog(0x14161a, 14, 31);
    const camera = new T.PerspectiveCamera(35, 1, 0.1, 40);
    const weld = robot === 'Arm' && /weld/i.test(group);
    const mobile = group === 'Warehouse replenishment';
    const printer = group === 'Flatbed UV printing';
    const home = weld
      ? [2.44, 2.42, 4.64]
      : mobile
        ? [4, 3.5, 6.8]
        : printer
          ? [3.5, 3.7, 6.2]
          : [5.35, 4.15, 7.1];
    camera.position.set(...home);
    const env = new RoomEnvironment();
    const pmrem = new T.PMREMGenerator(renderer);
    const reflections = pmrem.fromScene(env, 0.04);
    scene.environment = reflections.texture;
    scene.environmentIntensity = 0.33;
    env.dispose();
    pmrem.dispose();
    const controls = new OrbitControls(camera, canvas);
    controls.target.set(weld ? 0.22 : 0, weld ? 1.17 : 0.9, 0);
    controls.enableZoom = false;
    canvas.style.touchAction = 'pan-y';
    controls.minDistance = 4;
    controls.maxDistance = 19;
    controls.maxPolarAngle = Math.PI / 2.04;
    controls.update();
    const light = new T.DirectionalLight(0xfff0d6, 2.25);
    light.position.set(-2, 7, 5);
    light.castShadow = true;
    Object.assign(light.shadow.camera, { left: -6, right: 6, top: 5, bottom: -5, near: 0.1, far: 20 });
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.normalBias = 0.007;
    const rim = new T.DirectionalLight(0xb1d4ff, 1.65);
    rim.position.set(1, 4, -5);
    scene.add(light, rim, new T.HemisphereLight(0xf3ffff, 0x73757d, 0.71));
    const animate = weld
      ? welding(scene)
      : mobile
        ? warehouse(scene)
        : printer
          ? press(scene)
          : machine(scene, robot, sector, group);
    const draw = () => {
      animate(current.current.t, current.current.fault);
      renderer.render(scene, camera);
    };
    const resize = new ResizeObserver(() => {
      if (!element.clientWidth || !element.clientHeight) return;
      camera.aspect = element.clientWidth / element.clientHeight;
      camera.fov =
        (2 *
          Math.atan(Math.tan((35 * Math.PI) / 360) * Math.max(1, (weld ? 1.49 : 1.5) / camera.aspect)) *
          180) /
        Math.PI;
      camera.updateProjectionMatrix();
      renderer.setSize(element.clientWidth, element.clientHeight);
      draw();
    });
    resize.observe(element);
    controls.addEventListener('change', draw);
    let cameraFrame;
    model.current = {
      draw,
      view: (mode) => {
        cancelAnimationFrame(cameraFrame);
        const target = new T.Vector3(...(mode === 'top' ? [0, weld ? 8 : 10, 0.015] : home));
        const start = camera.position.clone(),
          began = performance.now();
        if (start.distanceTo(target) < 0.001) return;
        function move(now) {
          const u = matchMedia('(prefers-reduced-motion: reduce)').matches
            ? 1
            : Math.min(1, (now - began) / 530);
          camera.position.lerpVectors(start, target, T.MathUtils.smootherstep(u, 0, 1));
          controls.update();
          if (u < 1) cameraFrame = requestAnimationFrame(move);
        }
        cameraFrame = requestAnimationFrame(move);
      },
      capture: () => {
        const pixels = renderer.getPixelRatio(),
          size = renderer.getSize(new T.Vector2()),
          aspect = camera.aspect;
        renderer.setPixelRatio(1);
        camera.aspect = 3840 / 2160;
        camera.updateProjectionMatrix();
        renderer.setSize(3840, 2160, false);
        draw();
        canvas.toBlob((blob) => {
          if (!blob) return;
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = 'kinetic-workcell-4k.png';
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        }, 'image/png');
        renderer.setPixelRatio(pixels);
        renderer.setSize(size.x, size.y, false);
        camera.aspect = aspect;
        camera.updateProjectionMatrix();
        draw();
      },
    };
    draw();
    return () => {
      resize.disconnect();
      cancelAnimationFrame(cameraFrame);
      controls.dispose();
      reflections.dispose();
      const geo = new Set(),
        mat = new Set();
      scene.traverse((x) => {
        if (x.geometry) geo.add(x.geometry);
        if (x.material) mat.add(x.material);
      });
      for (const m of mat) m.map?.dispose();
      for (const x of [...geo, ...mat]) x.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      model.current = null;
      canvas.remove();
    };
  }, [robot, sector, group]);
  useEffect(() => {
    model.current?.draw();
  }, [t, fault]);
  useEffect(() => {
    model.current?.view(view);
  }, [view]);
  const lastCapture = useRef(capture);
  useEffect(() => {
    if (capture !== lastCapture.current && capture > 0) model.current?.capture();
    lastCapture.current = capture;
  }, [capture]);
  return (
    <div ref={host} className="twin" role="img" aria-label={robot + ' process preview for ' + sector}>
      <span>
        WebGL 2 is required for the interactive 3D view. The timeline and process controls are still
        available.
      </span>
    </div>
  );
}

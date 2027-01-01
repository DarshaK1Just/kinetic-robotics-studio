// The arc, sparks, cooling bead and fume of a MIG weld. Everything is a pure
// function of the cycle time, so pausing and dragging show the same frame.
import * as T from 'three';

const SEAM_START = 0.32, SURFACE = 0.921, LIVES = 30, SPARKS = 260, DIMES = 240;
// Repeatable noise in 0..1.
const hash = n => {
  const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return v - Math.floor(v);
};

function softDot(stops) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext('2d'), fade = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  stops.forEach(([at, color]) => fade.addColorStop(at, color));
  ctx.fillStyle = fade;
  ctx.fillRect(0, 0, 128, 128);
  return new T.CanvasTexture(canvas);
}

export function weldEffects(scene) {
  const additive = { transparent: true, depthWrite: false, blending: T.AdditiveBlending };
  const sprite = (map, opacity = 1, extra = additive) => {
    const s = new T.Sprite(new T.SpriteMaterial({ map, opacity, ...extra }));
    scene.add(s);
    return s;
  };
  const arc = new T.Group();
  scene.add(arc);
  // A tiny, very bright core. The glow around it comes from the bloom pass.
  const core = new T.Mesh(new T.SphereGeometry(0.007, 16, 12), new T.MeshBasicMaterial());
  core.material.color.setRGB(5, 6.5, 9);
  arc.add(core);
  const key = new T.PointLight(0x9fd0ff, 1, 2.4, 1.6);
  key.position.y = 0.06;
  const warm = new T.PointLight(0xff7a22, 0.8, 0.9, 1.8);
  warm.position.set(-0.07, 0.05, 0.03);
  arc.add(key, warm);
  const halo = sprite(softDot([[0, '#fff'], [0.06, '#dff2ff'], [0.18, '#6fb4ff55'], [1, '#2060ff00']]));
  const flare = sprite(softDot([[0, '#fff'], [0.2, '#9fcfff70'], [1, '#3080ff00']]), 0.55);

  // Sparks: stretched along their velocity, one instanced draw call.
  const needle = new T.CylinderGeometry(0.5, 0.15, 1, 5, 1, true);
  const sparks = new T.InstancedMesh(needle, new T.MeshBasicMaterial({ ...additive, toneMapped: false }), SPARKS);
  sparks.frustumCulled = false;
  scene.add(sparks);

  // The bead: overlapping ripples, the "stack of dimes" a good weld leaves.
  const dime = new T.SphereGeometry(1, 16, 10);
  const metal = new T.InstancedMesh(dime, new T.MeshStandardMaterial({ color: 0x6d6a66, metalness: 0.9, roughness: 0.38 }), DIMES);
  const heat = new T.InstancedMesh(dime, new T.MeshBasicMaterial({ ...additive, toneMapped: false }), DIMES);
  metal.castShadow = metal.receiveShadow = true;
  metal.frustumCulled = heat.frustumCulled = false;
  scene.add(metal, heat);

  const puff = softDot([[0, '#c9cdd4'], [0.45, '#aab0b955'], [1, '#90969f00']]);
  const fumes = Array.from({ length: 14 }, () => sprite(puff, 0, { transparent: true, depthWrite: false }));

  const place = new T.Object3D(), velocity = new T.Vector3(), up = new T.Vector3(0, 1, 0), tint = new T.Color();

  // Flight from the pool under gravity, with one damped bounce off the work.
  const fly = (i, life, age, out) => {
    const seed = i * 7.31 + life * 131.7;
    const angle = hash(seed) * Math.PI * 2, speed = 0.45 + 1.9 * hash(seed + 1) ** 2, climb = 0.08 + 1.1 * hash(seed + 2);
    const vx = Math.cos(angle) * Math.cos(climb) * speed, vz = Math.sin(angle) * Math.cos(climb) * speed * 0.8;
    let vy = Math.sin(climb) * speed, y = vy * age - 2.6 * age * age, slow = 1;
    const landing = vy / 2.6;
    if (age > landing) {
      const after = age - landing, bounce = vy * 0.36;
      y = Math.max(0, bounce * after - 2.6 * after * after);
      vy = y > 0 ? bounce - 5.2 * after : 0;
      slow = (landing + after * 0.5) / age;
    } else vy -= 5.2 * age;
    out.position.set(vx * age * slow, y, vz * age * slow);
    velocity.set(vx * slow, vy, vz * slow);
  };

  return (t, x, end, lit) => {
    const clock = t * LIVES * 1.0;
    const flicker = 0.75 + 0.25 * hash(Math.floor(t * 900)) + 0.15 * Math.sin(t * 1700);
    arc.position.set(x, SURFACE + 0.006, 0);
    arc.visible = sparks.visible = lit;
    halo.visible = flare.visible = lit;
    halo.position.copy(arc.position);
    flare.position.copy(arc.position);
    halo.scale.setScalar(0.085 * flicker);
    flare.scale.set(0.4 * flicker, 0.008, 1);
    core.scale.setScalar(0.8 + 0.5 * flicker);
    key.intensity = 0.9 * flicker;
    warm.intensity = 0.6 * flicker;

    if (lit)
      for (let i = 0; i < SPARKS; i++) {
        const phase = clock + hash(i), life = Math.floor(phase), lifetime = 0.15 + 0.75 * hash(i + life * 13.7) ** 2;
        const age = (phase - life) * 0.8;
        fly(i, life, age, place);
        place.position.add(arc.position);
        const pace = velocity.length(), alive = age < lifetime && pace > 0.02;
        place.quaternion.setFromUnitVectors(up, velocity.normalize());
        const thick = alive ? 0.0045 + 0.005 * hash(i * 3.3) ** 3 : 0;
        place.scale.set(thick, alive ? 0.012 + pace * 0.06 : 0, thick);
        place.updateMatrix();
        sparks.setMatrixAt(i, place.matrix);
        // White-yellow at birth, through orange, to dull red.
        const cool = Math.min(1, age / lifetime);
        sparks.setColorAt(i, tint.setRGB(7 * (1 - cool * 0.7), 4 * (1 - cool) ** 1.5 + 0.25, 1.4 * (1 - cool) ** 4));
      }

    place.quaternion.identity();
    const length = end - SEAM_START, count = Math.min(DIMES, Math.ceil(length / 0.007));
    for (let i = 0; i < count; i++) {
      const at = SEAM_START + i * 0.007, behind = Math.max(0, (lit ? x : end + 0.12) - at);
      place.position.set(at, SURFACE - 0.001, (hash(i) - 0.5) * 0.002);
      place.scale.set(0.009, 0.0062 + 0.0012 * hash(i + 5), 0.0155 + 0.002 * hash(i + 9));
      place.updateMatrix();
      metal.setMatrixAt(i, place.matrix);
      place.scale.multiplyScalar(1.04);
      place.updateMatrix();
      heat.setMatrixAt(i, place.matrix);
      const glow = lit ? Math.max(0, 1 - behind / 0.3) : Math.max(0, 0.35 - behind);
      heat.setColorAt(i, tint.setRGB(4.5 * glow ** 2, 1.5 * glow ** 3.5, 0.5 * glow ** 7));
    }
    metal.count = heat.count = count;
    for (const mesh of [sparks, metal, heat]) {
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }

    fumes.forEach((fume, i) => {
      const age = (t * 7 + i / fumes.length) % 1;
      fume.visible = lit;
      fume.position.set(x - 0.16 * age + 0.07 * Math.sin(age * 7 + i), SURFACE + 0.03 + 0.85 * age, 0.06 * Math.sin(i * 2.1 + age * 4));
      fume.scale.setScalar(0.07 + 0.34 * age);
      fume.material.rotation = i + age * 1.6;
      fume.material.opacity = 0.16 * Math.sin(Math.PI * age) * (1 - age * 0.4);
    });
  };
}

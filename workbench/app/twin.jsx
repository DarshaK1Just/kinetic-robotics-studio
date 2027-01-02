'use client';
import {paletteFor} from './palette';
import { useEffect, useRef } from 'react';
import * as T from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import {buildScene,disposeScene} from './models';
import {applyAssets} from './assets';
import {mergeStatic} from './merge';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export default function Twin({clock,task,tool,onJog,onRelease,onBlock,settings,onOffset,t,fault,view,capture}){
 const {group}=task,host=useRef(null),model=useRef(null),current=useRef();
 current.current={t,fault,settings,tool,onJog,onOffset,onRelease,onBlock};
  useEffect(() => {
    const element = host.current,
      canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2', { antialias: false, powerPreference: 'high-performance' });
    if (!context) {
      element.dataset.fallback = 'true';
      return;
    }
    element.dataset.fallback = 'false';
    element.append(canvas);
    // If the graphics driver resets, say so instead of leaving an empty stage.
    canvas.addEventListener('webglcontextlost', () => { element.dataset.fallback = 'true'; });
    canvas.addEventListener('webglcontextrestored', () => { element.dataset.fallback = 'false'; });
    const renderer = new T.WebGLRenderer({ canvas, context });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.setClearColor(0x14161a);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    renderer.toneMapping = T.ACESFilmicToneMapping;
    // A welding camera exposes for the arc, so that cell is darker than the rest.
    renderer.toneMappingExposure = task.key === '0-0' ? 0.66 : 0.98;
    const scene = new T.Scene();
    scene.fog = new T.Fog(0x14161a, 14, 31);
    const camera = new T.PerspectiveCamera(35, 1, 0.1, 40);
    const weld = task.key==='0-0';
    const mobile = task.key==='50-0';
    const printer = group === 'Flatbed UV printing';
    const home = weld
      ? [2.44, 2.42, 4.64]
      : mobile
        ? [4, 3.5, 6.8]
        : printer
          ? [3.5, 3.7, 6.2]
          : [4,3.5,6.8];
    // Stand a little further back on the full-screen stage so the whole cell stays in frame.
    for (const [i, origin] of [weld ? 0.22 : 0, weld ? 1.17 : 0.9, 0].entries()) home[i] = origin + (home[i] - origin) * (i === 1 ? 0.92 : 1.04);
    camera.position.set(...home);
    const env = new RoomEnvironment();
    const pmrem = new T.PMREMGenerator(renderer);
    const reflections = pmrem.fromScene(env, 0.04);
    scene.environment = reflections.texture;
    scene.environmentIntensity = 0.44;
    env.dispose();
    pmrem.dispose();
    const controls = new OrbitControls(camera, canvas);
    controls.target.set(weld ? 0.22 : 0, weld ? 1.17 : 0.9, 0);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = false;
    canvas.style.touchAction = 'none';
    controls.minDistance = 3;
    controls.maxDistance = 19;
    controls.maxPolarAngle = Math.PI / 2.04;
    controls.update();
    const light = new T.DirectionalLight(0xfff0d6, 2.45);
    light.position.set(-2, 7, 5);
    light.castShadow = true;
    Object.assign(light.shadow.camera, { left: -6, right: 6, top: 5, bottom: -5, near: 0.1, far: 20 });
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.radius = 4;
    light.shadow.normalBias = 0.007;
    const [, glow, backdrop] = paletteFor(task.sector);
    scene.fog.color.setHex(backdrop);
    const rim = new T.DirectionalLight(glow, 1.9);
    rim.position.set(1, 4, -5);
    scene.add(light, rim, new T.HemisphereLight(0xf3ffff, 0x3a3c44, 0.38));
    const animate=buildScene(scene,task);
    const releaseAssets=applyAssets(scene,task);
    mergeStatic(scene,animate);
    // The builders set their own sky; tint it for the industry.
    if (scene.background?.isColor) scene.background.setHex(backdrop);
    else scene.background = new T.Color(backdrop);
    if (scene.fog) scene.fog.color.setHex(backdrop);
    // A soft horizon instead of a flat void: lighter where the ground meets the sky.
    const sky = document.createElement('canvas');
    sky.width = 4; sky.height = 256;
    const brush = sky.getContext('2d'), fade = brush.createLinearGradient(0, 0, 0, 256);
    const tone = lift => '#' + new T.Color(backdrop).offsetHSL(0, 0, lift).getHexString();
    fade.addColorStop(0, tone(-0.03)); fade.addColorStop(0.42, tone(0.1)); fade.addColorStop(1, tone(0));
    brush.fillStyle = fade; brush.fillRect(0, 0, 4, 256);
    const horizon = new T.CanvasTexture(sky);
    horizon.colorSpace = T.SRGBColorSpace;
    scene.background = horizon;
    if (scene.fog) scene.fog.color.set(tone(0.06));
    // Multisampled HDR target so contact shading and glow keep clean edges.
    const composer = new EffectComposer(renderer, new T.WebGLRenderTarget(1, 1, { type: T.HalfFloatType, samples: 2 }));
    composer.addPass(new RenderPass(scene, camera));
    const occlusion = new GTAOPass(scene, camera, 1, 1);
    occlusion.updateGtaoMaterial({ radius: 0.35, distanceExponent: 1.5, thickness: 0.6, scale: 1.1 });
    occlusion.blendIntensity = 0.85;
    composer.addPass(occlusion);
    composer.addPass(new UnrealBloomPass(new T.Vector2(1, 1), 0.32, 0.45, 0.92));
    composer.addPass(new OutputPass());
    // Ambient occlusion draws the whole scene again, so it is off unless a frame
    // has time to spare; bloom and resolution are dropped if frames run slowly.
    occlusion.enabled = false;
    const bloom = composer.passes[2];
    let tier = 0, count = 0, since = 0, opening = 0, slow = 0;
    const tune = now => {
      // Loading stutters for a moment; judge speed only once the scene has settled.
      opening ||= now;
      if (now - opening < 4000) return;
      if (!since) since = now;
      if (++count < 45) return;
      const average = (now - since) / count;
      count = 0;
      since = now;
      slow = average < 24 || document.hidden ? 0 : slow + 1;
      if (slow < 2 || tier > 1) return;
      slow = 0;
      if (++tier === 1) {
        renderer.setPixelRatio(1);
        composer.setPixelRatio(1);
        composer.renderTarget1.samples = composer.renderTarget2.samples = 0;
        composer.renderTarget1.dispose();
        composer.renderTarget2.dispose();
      } else {
        bloom.enabled = false;
      }
    };
    const pointer = new T.Vector2();
    canvas.addEventListener('pointermove', e => {
      const box = canvas.getBoundingClientRect();
      pointer.set((e.clientX - box.left) / box.width - 0.5, (e.clientY - box.top) / box.height - 0.5);
    });
    canvas.addEventListener('pointerleave', () => pointer.set(0, 0));
    // Touch and hover: parts name themselves, robots and props can be inspected
    // up close, and a tap on the floor drops a barrier that stops the robot.
    const ray = new T.Raycaster(), cursor = new T.Vector2();
    const tip = document.createElement('div');
    tip.className = 'partTip';
    element.append(tip);
    const outline = new T.Box3Helper(new T.Box3(), 0xff7a2a);
    outline.visible = false;
    scene.add(outline);
    const cone = new T.Group();
    const skin = new T.MeshStandardMaterial({ color: 0xff5a14, emissive: 0x552000, roughness: 0.5 });
    const body = new T.Mesh(new T.CylinderGeometry(0.03, 0.17, 0.52, 28), skin);
    body.position.y = 0.28;
    const foot = new T.Mesh(new T.BoxGeometry(0.4, 0.05, 0.4), skin);
    foot.position.y = 0.025;
    body.castShadow = true;
    cone.add(body, foot);
    cone.visible = false;
    scene.add(cone);
    const home0 = controls.target.clone();
    const up = new T.Vector3(0, 1, 0);
    let hovered = null, focus = null, drop = 0;
    const pick = e => {
      const box = canvas.getBoundingClientRect();
      cursor.set(((e.clientX - box.left) / box.width) * 2 - 1, 1 - ((e.clientY - box.top) / box.height) * 2);
      ray.setFromCamera(cursor, camera);
      const hit = ray.intersectObjects(scene.children, true).find(h => h.object.isMesh && h.object.visible);
      let node = hit?.object;
      while (node && !node.userData.label) node = node.parent;
      return { hit, node, box };
    };
    const hover = e => {
      const { node, box } = pick(e);
      hovered = node ?? null;
      tip.classList.toggle('on', Boolean(node));
      if (!node) return;
      tip.textContent = node.userData.label + (focus === node ? ' · tap to zoom out' : ' · tap to look closer');
      tip.style.left = Math.min(box.width - 260, e.clientX - box.left + 16) + 'px';
      tip.style.top = e.clientY - box.top + 16 + 'px';
    };
    const tap = e => {
      const { hit, node } = pick(e);
      if (node) { focus = focus === node ? null : node; return; }
      if (focus) { focus = null; return; }
      if (!hit || hit.point.y > 0.15) return;
      const blocked = !current.current.fault;
      cone.position.set(hit.point.x, 0, hit.point.z);
      cone.visible = blocked;
      drop = performance.now();
      current.current.onBlock(blocked);
    };
    let start;
    canvas.addEventListener('pointerdown', e => {
      if (!e.isPrimary) return;
      start = { x: e.clientX, y: e.clientY, t: clock.current, offset: current.current.settings.offset, dragged: false };
    });
    canvas.addEventListener('pointermove', e => {
      if (!e.isPrimary) return;
      if (!start) return hover(e);
      if (!start.dragged && Math.hypot(e.clientX - start.x, e.clientY - start.y) < 7) return;
      if (!start.dragged) { start.dragged = true; canvas.setPointerCapture(e.pointerId); tip.classList.remove('on'); }
      if (current.current.tool !== 'Jog') return;
      current.current.onJog(start.t + (e.clientX - start.x) / canvas.clientWidth);
      const limit = (start.y - e.clientY) / canvas.clientHeight;
      current.current.onOffset(Math.max(-0.4, Math.min(0.4, start.offset + limit)));
    });
    const release = e => {
      if (!start) return;
      if (!start.dragged && e.type === 'pointerup') tap(e);
      else if (start.dragged && current.current.tool === 'Jog') current.current.onRelease();
      start = null;
    };
    canvas.addEventListener('pointerup', release);
    canvas.addEventListener('pointercancel', release);
    canvas.addEventListener('pointerleave', () => { hovered = null; tip.classList.remove('on'); });
    let shown = current.current.t, frame, last = 0, opened = 0;
    let previous = shown, moved = 0;
    const lean = new T.Vector2();
    const still = matchMedia('(prefers-reduced-motion: reduce)');
    const paint = () => {
      animate(shown, current.current.fault, current.current.settings);
      composer.render();
    };
    // One render loop: eases toward the requested time and follows the cursor.
    const loop = now => {
      frame = requestAnimationFrame(loop);
      const step = 1 - Math.pow(0.001, Math.min(100, now - last) / 400);
      last = now;
      const target = clock.current;
      tune(now);
      shown = still.matches || Math.abs(target - shown) > 0.5 ? target : shown + (target - shown) * step;
      // Ease the view toward whatever was tapped, and back again.
      const goal = focus ? new T.Box3().setFromObject(focus).getCenter(new T.Vector3()) : home0;
      controls.target.lerp(goal, step * 0.35);
      const reach = camera.position.distanceTo(controls.target);
      if (focus && reach > 4.2) camera.position.lerp(controls.target, step * 0.05);
      else if (!focus && reach < 7.2 && controls.target.distanceTo(home0) > 0.03)
        camera.position.sub(controls.target).multiplyScalar(1 + step * 0.05).add(controls.target);
      // A slow drift shows depth; it stops while the person is interacting.
      if (!start && !hovered && !focus) {
        camera.position.sub(controls.target).applyAxisAngle(up, Math.cos(now / 5200) * step * 0.018).add(controls.target);
      }
      controls.update();
      const target3 = hovered ?? focus;
      outline.visible = Boolean(target3);
      if (target3) outline.box.setFromObject(target3);
      cone.visible = cone.visible && current.current.fault;
      cone.position.y = Math.max(0, 1 - (now - drop) / 350) * 1.2;
      // A short dip in opacity hides the point where the loop starts again.
      // Only while playing or dragging, so pausing near the loop point is not left dim.
      if (target !== previous) { previous = target; moved = now; }
      canvas.style.opacity = now - moved > 200 ? '1' : String(Math.max(0.12, Math.min(1, shown / 0.03, (1 - shown) / 0.03)));
      opened ||= now;
      // The camera glides in from a wider, higher viewpoint when a cell opens.
      const arrive = still.matches ? 0 : Math.pow(1 - Math.min(1, (now - opened) / 1800), 3);
      // Parallax is applied for this frame only, so orbit state is never disturbed.
      if (!still.matches) lean.lerp(pointer, step * 0.5);
      const home = camera.position.clone();
      camera.position.sub(controls.target)
        .applyAxisAngle(camera.up, -lean.x * 0.14)
        .add(controls.target);
      camera.position.y += lean.y * 0.45;
      camera.position.sub(controls.target)
        .applyAxisAngle(camera.up, arrive * 0.9)
        .multiplyScalar(1 + arrive * 0.55)
        .add(controls.target);
      camera.position.y += arrive * 1.6;
      camera.lookAt(controls.target);
      paint();
      camera.position.copy(home);
    };
    const frameView = (width, height) => {
      // Keep the machine clear of the floating control panel on wide screens.
      if (width > 960) camera.setViewOffset(width, height, Math.min(170, width * 0.11), 0, width, height);
      else camera.clearViewOffset();
    };
    const resize = new ResizeObserver(() => {
      if (!element.clientWidth || !element.clientHeight) return;
      camera.aspect = element.clientWidth / element.clientHeight;
      camera.fov =
        (2 *
          Math.atan(Math.tan((35 * Math.PI) / 360) * Math.max(1, (weld ? 1.49 : 1.5) / camera.aspect)) *
          180) /
        Math.PI;
      frameView(element.clientWidth, element.clientHeight);
      camera.updateProjectionMatrix();
      renderer.setSize(element.clientWidth, element.clientHeight);
      composer.setPixelRatio(renderer.getPixelRatio());
      composer.setSize(element.clientWidth, element.clientHeight);
      paint();
    });
    resize.observe(element);
    frame = requestAnimationFrame(loop);
    let cameraFrame;
    model.current = {
      mode(next){controls.enableRotate=next==='Orbit';canvas.style.cursor=controls.enableRotate?'grab':'ew-resize';},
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
        const resizeTo = (width, height, ratio) => {
          renderer.setPixelRatio(ratio);
          renderer.setSize(width, height, false);
          composer.setPixelRatio(ratio);
          composer.setSize(width, height);
        };
        camera.clearViewOffset();
        camera.aspect = 3840 / 2160;
        camera.updateProjectionMatrix();
        resizeTo(3840, 2160, 1);
        paint();
        canvas.toBlob((blob) => {
          if (!blob) return;
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = 'kinetic-workcell-4k.png';
          a.click();
          setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        }, 'image/png');
        camera.aspect = aspect;
        frameView(size.x, size.y);
        camera.updateProjectionMatrix();
        resizeTo(size.x, size.y, pixels);
        paint();
      },
    };
    return () => {
      cancelAnimationFrame(frame);
      composer.passes.forEach(pass => pass.dispose?.());
      tip.remove();
      composer.dispose();
      resize.disconnect();
      cancelAnimationFrame(cameraFrame);
      controls.dispose();
      reflections.dispose();
      releaseAssets();
      disposeScene(scene);
      renderer.dispose();
      renderer.forceContextLoss();
      model.current = null;
      canvas.remove();
    };
  }, [task]);
  useEffect(()=>model.current?.mode(tool),[task,tool]);
  useEffect(() => {
    model.current?.view(view);
  }, [view]);
  const lastCapture = useRef(capture);
  useEffect(() => {
    if (capture !== lastCapture.current && capture > 0) model.current?.capture();
    lastCapture.current = capture;
  }, [capture]);
  return (
    <div ref={host} className="twin" role="img" aria-label={task.title+' interactive 3D workcell'}>
      <span>
        3D graphics are not available in this browser right now. Restart the browser and reload this
        page. The process steps and controls still work, and Film shows the rendered scene.
      </span>
    </div>
  );
}

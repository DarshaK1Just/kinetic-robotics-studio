'use client';
import { useEffect, useRef } from 'react';
import * as T from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import {buildScene,disposeScene} from './models';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export default function Twin({task,tool,onJog,settings,onOffset,t,fault,view,capture}){
 const {group}=task,host=useRef(null),model=useRef(null),current=useRef();
 current.current={t,fault,settings,tool,onJog,onOffset};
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
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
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
    for (const [i, origin] of [weld ? 0.22 : 0, weld ? 1.17 : 0.9, 0].entries()) home[i] = origin + (home[i] - origin) * 1.22;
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
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.enablePan = false;
    canvas.style.touchAction = 'none';
    controls.minDistance = 3;
    controls.maxDistance = 19;
    controls.maxPolarAngle = Math.PI / 2.04;
    controls.update();
    const light = new T.DirectionalLight(0xfff0d6, 2.25);
    light.position.set(-2, 7, 5);
    light.castShadow = true;
    Object.assign(light.shadow.camera, { left: -6, right: 6, top: 5, bottom: -5, near: 0.1, far: 20 });
    light.shadow.mapSize.set(4096, 4096);
    light.shadow.radius = 4;
    light.shadow.normalBias = 0.007;
    const rim = new T.DirectionalLight(0xb1d4ff, 1.65);
    rim.position.set(1, 4, -5);
    scene.add(light, rim, new T.HemisphereLight(0xf3ffff, 0x73757d, 0.71));
    const animate=buildScene(scene,task);
    // Multisampled HDR target so contact shading and glow keep clean edges.
    const composer = new EffectComposer(renderer, new T.WebGLRenderTarget(1, 1, { type: T.HalfFloatType, samples: 4 }));
    composer.addPass(new RenderPass(scene, camera));
    const occlusion = new GTAOPass(scene, camera, 1, 1);
    occlusion.updateGtaoMaterial({ radius: 0.35, distanceExponent: 1.5, thickness: 0.6, scale: 1.1 });
    occlusion.blendIntensity = 0.85;
    composer.addPass(occlusion);
    composer.addPass(new UnrealBloomPass(new T.Vector2(1, 1), 0.32, 0.45, 0.92));
    composer.addPass(new OutputPass());
    const pointer = new T.Vector2();
    canvas.addEventListener('pointermove', e => {
      const box = canvas.getBoundingClientRect();
      pointer.set((e.clientX - box.left) / box.width - 0.5, (e.clientY - box.top) / box.height - 0.5);
    });
    canvas.addEventListener('pointerleave', () => pointer.set(0, 0));
    let start;
    canvas.addEventListener('pointerdown',e=>{
      if(current.current.tool!=='Jog'||!e.isPrimary)return;
      start={x:e.clientX,y:e.clientY,t:current.current.t,offset:current.current.settings.offset};
      canvas.setPointerCapture(e.pointerId);
      current.current.onJog(start.t);
    });
    canvas.addEventListener('pointermove',e=>{
      if(!start||!e.isPrimary)return;
      current.current.onJog(start.t+(e.clientX-start.x)/canvas.clientWidth);
      const limit=(start.y-e.clientY)/canvas.clientHeight;
      current.current.onOffset(Math.max(-.4,Math.min(.4,start.offset+limit)));
    });
    canvas.addEventListener('lostpointercapture',()=>{start=null;});
    let shown = current.current.t, frame, last = 0, opened = 0;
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
      const target = current.current.t;
      shown = still.matches || Math.abs(target - shown) > 0.5 ? target : shown + (target - shown) * step;
      controls.update();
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
      composer.dispose();
      resize.disconnect();
      cancelAnimationFrame(cameraFrame);
      controls.dispose();
      reflections.dispose();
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
        WebGL 2 is required for the interactive 3D view. The timeline and process controls are still
        available.
      </span>
    </div>
  );
}

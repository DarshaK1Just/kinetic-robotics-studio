'use client';
import { useEffect, useRef } from 'react';
import * as T from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import {buildScene,disposeScene} from './models';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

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
    const animate=buildScene(scene,task);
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
    const draw = () => {
      animate(current.current.t, current.current.fault,current.current.settings);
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
      mode(next){controls.enabled=next==='Orbit';canvas.style.cursor=controls.enabled?'grab':'ew-resize';},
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
      disposeScene(scene);
      renderer.dispose();
      renderer.forceContextLoss();
      model.current = null;
      canvas.remove();
    };
  }, [task]);
  useEffect(() => {
    model.current?.draw();
  }, [t, fault,settings]);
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

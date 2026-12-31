'use client';
import {useEffect,useRef} from 'react';
import * as T from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {mountHumanoid} from './robot-models';
import {disposeScene} from './models';

// Live humanoid on the home page: it idles, waves, and turns toward the cursor.
export default function Hero(){
 const host=useRef(null);
 useEffect(()=>{
  const element=host.current;
  let renderer;
  try{renderer=new T.WebGLRenderer({antialias:true,alpha:true});}catch{return;}
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  element.append(renderer.domElement);
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(30,1,.1,30);
  const pmrem=new T.PMREMGenerator(renderer),room=new RoomEnvironment(),env=pmrem.fromScene(room,.04);
  scene.environment=env.texture;scene.environmentIntensity=.55;room.dispose();pmrem.dispose();
  const key=new T.DirectionalLight(0xfff1e0,2.6);key.position.set(2,5,4);key.castShadow=true;key.shadow.mapSize.set(2048,2048);
  const rim=new T.DirectionalLight(0xff6b2c,5);rim.position.set(-3,3,-4);
  scene.add(key,rim);
  const floor=new T.Mesh(new T.CircleGeometry(2.4,72),new T.MeshStandardMaterial({color:0x17191d,roughness:.5,metalness:.3}));
  floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;
  const ring=new T.Mesh(new T.RingGeometry(1.18,1.2,96),new T.MeshBasicMaterial({color:0xff6b2c}));
  ring.rotation.x=-Math.PI/2;ring.position.y=.004;
  const rig=new T.Group();
  scene.add(floor,ring,rig);
  const hands=[1,-1].map(s=>({shoulder:new T.Object3D(),elbow:new T.Object3D(),s}));
  mountHumanoid(scene,rig,hands,0,[]);
  let pointer=0,turn=0,frame;
  const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const move=e=>{pointer=e.clientX/innerWidth-.5;};
  window.addEventListener('pointermove',move);
  const resize=new ResizeObserver(()=>{
   const {clientWidth:w,clientHeight:h}=element;
   if(!w||!h)return;
   renderer.setSize(w,h);camera.aspect=w/h;
   // On wide layouts the robot stands to the right of the headline.
   if(w>760)camera.setViewOffset(w,h,-w*.22,0,w,h);else camera.clearViewOffset();
   camera.updateProjectionMatrix();
  });
  resize.observe(element);
  camera.position.set(0,1.55,4.9);camera.lookAt(0,1.02,0);
  const loop=now=>{
   frame=requestAnimationFrame(loop);
   const time=still?0:now/1000,wave=Math.max(0,Math.sin(time*.55))**6;
   turn+=(pointer*1.1-turn)*.05;rig.rotation.y=turn;
   for(const {shoulder,elbow,s} of hands){
    shoulder.rotation.z=.18+Math.sin(time*1.3)*.025+(s>0?wave*1.55:0);
    shoulder.rotation.x=Math.sin(time*.9+s)*.07;
    elbow.rotation.z=.35+(s>0?wave*(.75+.35*Math.sin(time*7)):0);
   }
   scene.userData.syncs.forEach(sync=>sync());
   renderer.render(scene,camera);
  };
  frame=requestAnimationFrame(loop);
  return ()=>{cancelAnimationFrame(frame);resize.disconnect();window.removeEventListener('pointermove',move);env.dispose();disposeScene(scene);renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();};
 },[]);
 return <div ref={host} className="heroStage" role="img" aria-label="Unitree G1 humanoid robot, live 3D"/>;
}

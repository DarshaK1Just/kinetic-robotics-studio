import * as T from 'three';
import {buildScene,disposeScene} from './models';
import {robotsReady} from './robot-models';
const cache=new Map();
export function renderCards(parent,items){
 const queue=[...parent.querySelectorAll('canvas')].map((canvas,i)=>({canvas,task:items[i]}));
 let renderer,frame;
 const observer=new IntersectionObserver(entries=>{
  entries.forEach(entry=>{const item=queue.find(x=>x.canvas===entry.target);if(item)item.visible=entry.isIntersecting;});
  if(!frame)frame=requestAnimationFrame(next);
 },{rootMargin:'250px'});
 queue.forEach(item=>observer.observe(item.canvas));
 async function next(){
  frame=null;
  const item=queue.find(x=>x.visible&&!x.done);
  if(!item)return;
  const {canvas,task}=item;
  item.done=true;
  if(!cache.has(task.key)){
   const scene=new T.Scene();
   try{
    if(!renderer){
      const surface=document.createElement('canvas'),context=surface.getContext('webgl2',{antialias:true});
      if(!context)return;
      renderer=new T.WebGLRenderer({canvas:surface,context,antialias:true});
      renderer.setSize(640,360);renderer.shadowMap.enabled=true;
    }
    scene.background=new T.Color(0x22262c);
    const camera=new T.PerspectiveCamera(32,16/9,.05,80);
    const angle=(task.order%5-2)*.25+.45;
    const d=task.key==='0-0'?5.3:6.55;
    camera.position.set(d*Math.sin(angle),3.2+(task.order%3)*.52,d*Math.cos(angle));camera.lookAt(0,.85,0);
    const light=new T.DirectionalLight(0xfff0dd,2.7);light.position.set(-2,6,4);light.castShadow=true;
    const rim=new T.DirectionalLight(0xafd9ff,2.45);rim.position.set(2,4,-5);
    scene.add(light,rim,new T.HemisphereLight(0xffffff,0x656677,1.4));
    const animate=buildScene(scene,task);await robotsReady();await new Promise(r=>setTimeout(r));animate(.34+(task.order%7)*.055,false,{reach:1,offset:0});
    renderer.render(scene,camera);
    const stored=document.createElement('canvas');stored.width=640;stored.height=360;
    stored.getContext('2d').drawImage(renderer.domElement,0,0);
    if(cache.size>=48)cache.delete(cache.keys().next().value);
    cache.set(task.key,stored);
   }finally{disposeScene(scene);}
  }
  canvas.getContext('2d').drawImage(cache.get(task.key),0,0);canvas.classList.add('ready');
  frame=requestAnimationFrame(next);
 }
 return ()=>{observer.disconnect();cancelAnimationFrame(frame);renderer?.dispose();renderer?.forceContextLoss();};
}

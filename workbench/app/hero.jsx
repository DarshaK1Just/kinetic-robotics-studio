'use client';
import {useEffect,useState} from 'react';
import {ArrowRight,Box,ChevronLeft,ChevronRight} from 'lucide-react';
import {photoStyle} from './photos';

const slides=[
 {key:'147-0',title:'Humanoids at work',text:'How humanoid robots move and gesture, shown on a live 3D model you can control.',style:{backgroundImage:'url(/atlas/hero.webp)',backgroundSize:'cover',backgroundPosition:'70% 30%'}},
 {key:'0-0',title:'Welding, seam by seam',text:'Run a six-axis welding cell, move the torch and inspect it from any angle.',style:photoStyle('cards',0,0)},
 {key:'50-0',title:'Cartons that move themselves',text:'Follow an autonomous carrier from dock to packing station.',style:photoStyle('cards',1,0)},
 {key:'55-0',title:'Site survey on four legs',text:'Walk a quadruped along a construction slab and check coverage.',style:photoStyle('cards',1,1)},
];

export default function Hero({cases,open}){
 const [index,set]=useState(0),[held,hold]=useState(false);
 useEffect(()=>{
  if(held||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  const timer=setTimeout(()=>set((index+1)%slides.length),6500);
  return ()=>clearTimeout(timer);
 },[index,held]);
 const go=step=>set((index+step+slides.length)%slides.length);
 const slide=slides[index],task=cases.find(c=>c.key===slide.key)||cases[0];
 return <section className="hero" onPointerEnter={()=>hold(true)} onPointerLeave={()=>hold(false)}>
  {slides.map((s,i)=><div key={s.key} className={'heroPhoto'+(i===index?' on':'')} style={s.style}/>)}
  <div className="heroCopy" key={slide.key}>
   <span><Box size={15}/> Live 3D simulation</span><h1>{slide.title}</h1><p>{slide.text}</p>
   <div><button className="primary" onClick={()=>open(task)}>Open simulation <ArrowRight size={16}/></button>
   <button className="outline" onClick={()=>open(task,'Parts & integration')}><Box size={16}/> View parts</button></div>
  </div>
  <div className="heroDots">{slides.map((s,i)=><button key={s.key} aria-label={'Show '+s.title} aria-current={i===index||undefined} onClick={()=>set(i)}/>)}</div>
  <div className="heroArrows"><button aria-label="Previous slide" onClick={()=>go(-1)}><ChevronLeft size={18}/></button><button aria-label="Next slide" onClick={()=>go(1)}><ChevronRight size={18}/></button></div>
 </section>;
}

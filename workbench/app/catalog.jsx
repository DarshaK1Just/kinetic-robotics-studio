'use client';
import {useEffect,useMemo,useRef,useState} from 'react';
import {Box,ArrowRight,ArrowUpRight,SlidersHorizontal,Search,ChevronLeft,ChevronRight,LayoutGrid,List,Factory,Truck,HardHat,Wheat,HeartPulse,Printer,Layers,ChevronDown,X} from 'lucide-react';
import {renderCards} from './previews';
import Hero from './hero';

const sectors=[['All sectors',Layers],['Manufacturing',Factory],['Logistics',Truck],['Printing',Printer],['Construction',HardHat],['Agriculture',Wheat],['Healthcare',HeartPulse]];
const defaults={q:'',sector:'',robot:'',group:'',sort:'Featured',size:12,page:1,layout:'grid'};
const choices=values=>[...new Set(values)].sort();
const rank=['Logistics','Printing','Construction','Agriculture','Healthcare','Manufacturing','Energy','Maritime','Automotive','Electronics','Retail','Mining'];
function distribute(items){
 const bySector=new Map();
 for(const c of items){
  if(!bySector.has(c.sector))bySector.set(c.sector,[]);
  bySector.get(c.sector).push(c);
 }
 const arranged=[];
 for(const [s,rows] of bySector){
  rows.sort((a,b)=>a.order-b.order);
  const priority=rank.includes(s)?rank.indexOf(s):rank.length+[...bySector.keys()].indexOf(s);
  rows.forEach((task,i)=>arranged.push({task,priority:i*40+priority}));
 }
 return arranged.sort((a,b)=>a.priority-b.priority).map(x=>x.task);
}
export default function Catalog({cases,open,home}){
 const [f,set]=useState(defaults),[more,toggle]=useState(false);
 const library=useRef(null),cards=useRef(null);
 useEffect(()=>{
   const read=()=>{
    const params=Object.fromEntries(new URLSearchParams(location.hash.split('?')[1]||''));
    const next={...defaults,...params};
    next.page=Math.max(1,Math.floor(+next.page)||1);
    next.size=[8,12,24,48].includes(+next.size)?+next.size:12;
    set(next);toggle(Boolean(next.group||next.robot||next.sort!=='Featured'));
   };
   read();window.addEventListener('popstate',read);return ()=>window.removeEventListener('popstate',read);
 },[]);
 function update(changes){
   const next={...f,page:1,...changes};
   const p=new URLSearchParams(Object.entries(next).filter(([k,v])=>v!==defaults[k]));
   history.replaceState(null,'','#/'+(home?'home':'applications')+(p.size?'?'+p:''));
   set(next);
 }
 const items=useMemo(()=>{
   const terms=f.q.toLowerCase().trim().split(/\s+/);
   const result=cases.filter(c=>(!f.sector||c.sector===f.sector)&&(!f.robot||c.robot===f.robot)&&(!f.group||c.group===f.group)&&terms.every(w=>c.index.includes(w)));
   return f.sort==='Featured'?distribute(result):result.sort((a,b)=>a.title.localeCompare(b.title)*(f.sort==='A–Z'?1:-1));
 },[cases,f.q,f.sector,f.robot,f.group,f.sort]);
 const total=Math.max(1,Math.ceil(items.length/f.size)),page=Math.min(total,f.page),first=(page-1)*f.size;
 const visible=useMemo(()=>items.slice(first,first+f.size),[items,first,f.size]);
 useEffect(()=>{if(f.layout==='grid'&&cards.current)return renderCards(cards.current,visible);},[visible,f.layout]);
 const go=n=>{update({page:n});library.current.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});};
 const pick=(label,key,options,empty)=> <label>{label}<select value={f[key]} onChange={e=>update({[key]:e.target.value,...(['sector','robot'].includes(key)?{group:''}:{})})}>{empty&&<option value="">{empty}</option>}{options.map(o=><option key={o}>{o}</option>)}</select></label>;
 const simple=sectors.some(([s])=>s===f.sector)||!f.sector;
 const busy=f.robot||f.group||f.q||f.sector||f.sort!=='Featured';
 return <>
 {home&&<section className="cover live">
 <Hero/>
 <div className="coverCopy"><span><Box size={17}/> Live 3D · Unitree G1</span><h1>Robots at work, before you buy them</h1>
 <p>Open a full-screen workcell, move the machine yourself and plan the deployment.</p>
 <div><button className="primary" onClick={()=>open(cases[0])}><Box size={18}/>Open welding cell</button>
 <button className="outline" onClick={()=>open(cases[0],'Parts & integration')}>View parts <ArrowRight size={16}/></button></div></div>
 </section>}
 <section ref={library} className="library">
 <div className="libTop"><h2>Simulation library <span aria-live="polite">{items.length.toLocaleString('en-US')}</span></h2>
 <div className="searchTools"><label><Search size={17}/><input type="search" placeholder="Search simulations..." aria-label="Search applications" value={f.q} onChange={e=>update({q:e.target.value})}/></label>
 <button aria-expanded={more} onClick={()=>toggle(!more)}><SlidersHorizontal size={16}/> Filters{(f.robot||f.group)&&' •'}</button>
 <div>{[['grid',LayoutGrid],['list',List]].map(([key,Icon])=><button key={key} aria-label={key+' view'} aria-pressed={key===f.layout} onClick={()=>update({layout:key,page})}><Icon size={17}/></button>)}</div></div></div>
 <div className="sectorBar">{sectors.map(([s,Icon],i)=><button key={s} aria-pressed={i?f.sector===s:!f.sector} onClick={()=>update({sector:i?s:'',group:''})}><Icon size={16}/>{s}</button>)}
 <label className={!simple?'on':''}>{simple?'More':f.sector}<ChevronDown size={14}/><select aria-label="Sector" value={f.sector} onChange={e=>update({sector:e.target.value,group:''})}><option value="">All sectors</option>{choices(cases.map(c=>c.sector)).map(s=><option key={s}>{s}</option>)}</select></label></div>
 {more&&<div className="libFilters">{pick('Robot type','robot',choices(cases.map(c=>c.robot)),'All robot types')}{pick('Process','group',choices(cases.filter(c=>(!f.sector||c.sector===f.sector)&&(!f.robot||c.robot===f.robot)).map(c=>c.group)),'All processes')}{pick('Sort','sort',['Featured','A–Z','Z–A'])}</div>}
 {busy&&<button className="clearAll" onClick={()=>update(defaults)}><X size={14}/>Clear filters</button>}
 <div ref={cards} className={'collection '+f.layout}>{visible.map(c=><a key={c.key} href={'#/studio/'+c.key} onClick={e=>{if(!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();open(c);}}}>
 {f.layout==='grid'&&<div className="thumb"><canvas width="640" height="360" aria-hidden="true"/><Box size={18}/></div>}
 <div><small>{c.sector} · {c.robot}</small><strong>{c.title}</strong><span>{c.group}</span></div><ArrowUpRight size={17}/></a>)}</div>
 {!items.length&&<p className="empty">No matching simulations. Choose another process or clear your filters.</p>}
 <div className="pages"><span>{items.length?first+1:0}–{first+visible.length} of {items.length.toLocaleString('en-US')}</span>
 <div><button aria-label="Previous page" disabled={page===1} onClick={()=>go(page-1)}><ChevronLeft size={16}/></button>
 {Array.from({length:total},(_,i)=>i+1).filter(n=>n===1||n===total||Math.abs(n-page)<=1).map((n,i,arr)=><span key={n}>{n-arr[i-1]>1?' … ':''}<button aria-current={page===n?'page':undefined} onClick={()=>go(n)}>{n}</button></span>)}
 <button aria-label="Next page" disabled={page===total} onClick={()=>go(page+1)}><ChevronRight size={16}/></button></div>
 <label>Per page <select value={f.size} onChange={e=>update({size:+e.target.value})}>{[8,12,24,48].map(n=><option key={n}>{n}</option>)}</select></label></div>
 </section></>
}

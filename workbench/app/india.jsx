'use client';
import {useState} from 'react';
import {ArrowUpRight,Box} from 'lucide-react';

// Every figure below carries the page it was read from on 31 December 2026.
const CHECKED='31 Dec 2026';
const S={
 ifr:['IFR, World Robotics 2026','https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally'],
 ifrIN:['Automate, citing IFR','https://www.automate.org/robotics/industry-insights/indias-robot-boom-why-low-labor-costs-are-no-longer-enough-to-keep-factories-manual/aph'],
 guide:['Industrial Automation India, 11 May 2026','https://www.industrialautomationindia.in/research-reports/cost-of-robotic-welding-line-india'],
 mart:['IndiaMART welding-robot listings','https://m.indiamart.com/impcat/welding-robots.html'],
 g1:['Unitree G1 page','https://www.unitree.com/g1/'],
 go2:['Unitree Go2 page','https://www.unitree.com/go2/'],
 msme:['DeshGujarat, 9 Oct 2026','https://deshgujarat.com/2026/10/09/gujarat-announces-comprehensive-msme-assistance-scheme-under-industrial-policy-2026/'],
};
const market=[
 ['603,000','industrial robots installed worldwide in 2025','ifr'],
 ['354,000','installed in China, 59% of the world','ifr'],
 ['38,400','installed in the United States, up 12%','ifr'],
 ['≈10,500','installed in India, up 15%; sixth-largest market','ifrIN'],
];
const prices=[
 ['Entry welding cell, manual loading','₹25–45 lakh','Integrator estimate','India','guide'],
 ['Semi-automated line, 1–3 robots','₹45 lakh – ₹1.5 crore','Integrator estimate','India','guide'],
 ['Fully automated welding line','₹1.5–5+ crore','Integrator estimate','India','guide'],
 ['AI or vision add-on','₹10–50 lakh','Integrator estimate','India','guide'],
 ['6-axis arc welding robot, 500 A, 20 kg','₹15,00,000','Listed price · Aarvee Engineers','Ahmedabad','mart'],
 ['6-axis spot welding robot, 300 A, 50 kg','₹25,00,000','Listed price · Lavanya Enterprise','Ahmedabad','mart'],
 ['6-axis laser welding robot, 25 kg','₹25,00,000','Listed price · Monoline Laser and Robotics','Ahmedabad','mart'],
 ['Collaborative laser welding robot, 5 kg','₹20,00,000','Listed price · Laser Technologies','Ahmedabad','mart'],
 ['Yaskawa laser welding robot, 6 kg','₹7,50,000','Listed price · Solar CNC Automation','Vadodara','mart'],
 ['Welding robot, custom 2–15 axis','₹10,00,000','Listed price · Krishna Fab Tech','Surat','mart'],
 ['Unitree G1 humanoid, base model','From US$13,500','Maker list price, before tax and shipping','China','g1'],
 ['Unitree Go2 quadruped','From US$1,600','Maker list price, before tax and freight','China','go2'],
];
// Cluster fits are proposals to test on site, linked to the closest simulation.
const clusters=[
 ['Ahmedabad','Textiles, pharma, engineering',[['142-0','Sort cotton from polyester offcuts'],['16-1','Nest denim trouser panels'],['73-19','Load vials for mass checks'],['1-4','Seat inserts in furniture panels']]],
 ['Sanand & Vatva','Automotive, electronics, machine shops',[['0-0','Weld car body seams'],['35-1','Unload milled brackets'],['5-0','Place surface-mount resistors'],['2-3','Move castings to machining']]],
 ['Rajkot & Jamnagar','Castings, pumps, brass parts',[['37-2','Grind casting gates flush'],['37-1','Polish faucet bodies'],['35-0','Feed billets to lathes']]],
 ['Morbi & Surat','Ceramics, synthetic fabric',[['38-3','Lift castings or moulded ware'],['16-0','Cut matched fabric panels'],['15-9','Sort yarn packages by lot']]],
 ['Anand & Mehsana','Dairy and food',[['63-0','Push feed to dairy cows'],['24-0','Scrub processing floors'],['63-7','Move milk cans to cold storage']]],
 ['Kutch & Saurashtra coast','Solar parks, ports, shipyards',[['65-1','Clean dry solar panels'],['65-0','Find overheated modules'],['30-3','Seal tank seams']]],
];
const lakh=n=>'₹'+(n>=100?(n/100).toFixed(2)+' crore':n.toFixed(1)+' lakh');
const Source=({id})=><a href={S[id][1]} target="_blank" rel="noreferrer">{S[id][0]}<ArrowUpRight size={12}/></a>;

export default function India({cases,open}){
 const [place,setPlace]=useState('All'),[spend,setSpend]=useState(45),[cat,setCat]=useState('A');
 const rows=prices.filter(p=>place==='All'||p[3]===place);
 const rate=cat==='A'?35:25;
 return <div className="india">
  <header><h1>India, Gujarat and Ahmedabad</h1><p>Market figures, published prices and state support, each with its source. Checked {CHECKED}.</p></header>
  <div className="figures">{market.map(([n,label,id])=><article key={n}><strong>{n}</strong><span>{label}</span><Source id={id}/></article>)}</div>

  <section><div className="bar"><h2>Published prices</h2><div>{['All','Ahmedabad','Surat','Vadodara','India','China'].map(x=><button key={x} aria-pressed={place===x} onClick={()=>setPlace(x)}>{x}</button>)}</div></div>
  <div className="scroll"><table><thead><tr><th>Item</th><th>Price</th><th>What this number is</th><th>Where</th><th>Source</th></tr></thead>
  <tbody>{rows.map(([item,price,kind,where,id])=><tr key={item}><td>{item}</td><td><b>{price}</b></td><td>{kind}</td><td>{where}</td><td><Source id={id}/></td></tr>)}</tbody></table></div>
  <p className="note">These are not quotations. Listings can omit tooling, fixtures, guarding, GST, delivery and commissioning. Get a written quote against your own part drawing before budgeting.</p></section>

  <section><h2>Gujarat MSME capital assistance</h2>
  <div className="calc"><label>Eligible fixed capital investment<output>{lakh(spend)}</output><input type="range" min="5" max="500" step="5" value={spend} onChange={e=>setSpend(+e.target.value)}/></label>
  <label>Taluka category<select value={cat} onChange={e=>setCat(e.target.value)}><option value="A">Category A</option><option value="B">Category B</option></select></label>
  <div><small>Capital assistance, at most</small><strong>{lakh(spend*rate/100)}</strong><span>{rate}% ceiling</span></div></div>
  <p className="note">Scheme period 1 June 2026 to 31 May 2031. The same report lists 7% interest assistance on term loans for five years, technology acquisition support up to 65% (₹50 lakh general, ₹1 crore thrust sectors) and robots and drones among thrust sectors. It names no robot-cell subsidy. Confirm eligibility with the District Industries Centre and the government resolution. <Source id="msme"/></p></section>

  <section><h2>Where to look first, by cluster</h2><p className="note">Proposed fits to test on site, not documented deployments. Each opens the closest simulation in the library.</p>
  <div className="clusters">{clusters.map(([name,industry,jobs])=><article key={name}><h3>{name}</h3><p>{industry}</p>{jobs.map(([key,label])=>{const c=cases.find(x=>x.key===key);return c&&<button key={key} onClick={()=>open(c)}><Box size={14}/><span>{label}</span><ArrowUpRight size={14}/></button>;})}</article>)}</div></section>
 </div>;
}

'use client';
import { useEffect, useRef, useState } from 'react';
import { films } from './films/list';

// Which rendered film stands for a use case. A film shows a robot type in a related job, not the exact task.
const byGroup = {
  'Welded assemblies': 'weld', 'Press-fit assembly': 'tending', 'Selective soldering': 'tending', 'Device integration': 'scara', 'Electronics recovery': 'scara',
  'Paint and coatings': 'paint', 'Chassis assembly': 'cobot', 'Electric drive production': 'tending', 'Garment finishing': 'cobot', 'Bakery handling': 'delta',
  'End-of-line packing': 'palletise', 'Hole preparation': 'grind', 'Cabin production': 'cobot', 'Coating preparation': 'paint', 'Machine tending': 'tending',
  'Sheet forming': 'tending', 'Surface finishing': 'grind', 'Insert moulding': 'tending', 'Plastic trimming': 'grind', 'Plastic joining': 'tending',
  'Binding and folding': 'scara', 'Custom print fulfilment': 'palletise', 'Trailer and dock handling': 'palletise', 'Selective harvesting': 'harvest',
  'Core and sample handling': 'pipettor', 'Shipyard maintenance': 'grind', 'Depot overhaul': 'tending', 'Waste recovery': 'delta', 'Order assembly': 'palletise',
  'Beverage preparation': 'cobot', 'Teaching manipulators': 'scara', 'Laundry handling': 'cobot', 'Kitchen organization': 'cobot', 'Packaging separation': 'delta',
  'Construction recovery': 'rubble', 'Camera motion': 'cobot',
  'Line replenishment': 'amr', 'Final vehicle checks': 'amr', 'Spinning and winding': 'amr', 'Hygiene support': 'cleaning', 'Shipyard logistics': 'amr',
  'Warehouse replenishment': 'amr', 'Local delivery': 'amr', 'Layout and marking': 'cleaning', 'Dairy and livestock support': 'cleaning',
  'Rolling stock inspection': 'amr', 'Station services': 'cleaning', 'Baggage movement': 'amr', 'Sewer and drainage surveys': 'amr',
  'District heating maintenance': 'amr', 'Hospital deliveries': 'hospital', 'Equipment readiness': 'hospital', 'Patient and visitor services': 'hospital',
  'Shelf intelligence': 'amr', 'Stockroom movement': 'amr', 'Shopper assistance': 'amr', 'Hotel room delivery': 'hospital', 'Dining room service': 'hospital',
  'Room turnaround': 'cleaning', 'Conference operations': 'amr', 'Library operations': 'amr', 'Remote participation': 'hospital',
  'School resource logistics': 'amr', 'Floor care': 'cleaning', 'Home upkeep': 'cleaning', 'Transit assistance': 'amr', 'Shelter operations': 'amr',
  'Reuse center logistics': 'amr', 'Arena production': 'amr',
  'Body framing': 'weld', 'Fabric cutting': 'waterjet', 'Produce grading': 'delta', 'Measured dispensing': 'pipettor', 'Composite layup': 'printing',
  'Hull fabrication': 'waterjet', 'Injection mould unloading': 'delta', 'Polymer sorting': 'delta', 'Large-format finishing': 'waterjet',
  'Nursery automation': 'weeder', 'Returns and resale': 'delta', 'Textile recovery': 'delta',
  'Power plant rounds': 'substation', 'Substation rounds': 'substation', 'Public building inspection': 'serverroom',
  'Sewing assistance': 'cobot', 'Cabin turnaround': 'cleaning', 'Clinician-controlled positioning': 'surgical', 'Rehabilitation activities': 'rehab',
  'Structural surveys': 'bridge', 'Right-of-way surveys': 'powerline', 'Electricity network patrols': 'powerline', 'Incident overview': 'roof',
  'Hull maintenance': 'hull', 'Hull inspection': 'hull', 'Aquaculture support': 'fishfarm', 'Marine habitat surveys': 'reef',
  'Yard operations': 'haulage', Earthworks: 'excavator', 'Precision field work': 'weeder', 'Solar farm operations': 'solar', 'Mine haulage': 'haulage',
  'Land rehabilitation': 'excavator', 'Port container movement': 'haulage', 'Hydrographic surveying': 'rov', 'Track geometry': 'haulage',
  'Airfield upkeep': 'haulage', 'Water quality mapping': 'rov', 'Shoreline restoration': 'excavator', 'Water main inspection': 'excavator',
  'Civic cleaning': 'cleaning', 'Relief distribution': 'haulage',
};
const byRobot = { Arm: 'cobot', 'Mobile robot': 'amr', Gantry: 'cnc', Quadruped: 'quadruped', 'Assisted device': 'wheelchair', Drone: 'drone', 'Underwater robot': 'rov', 'Field robot': 'weeder', Humanoid: 'humanoid' };
const byTitle = [[/\b(meal|spoon|feed(ing)? (a )?(user|person))/i, 'meal'], [/palleti[sz]/i, 'palletise'], [/\b(apple|orchard)/i, 'orchard'], [/\b(log|timber)s?\b/i, 'forestry'], [/\bmine\b.*\b(load|muck)/i, 'mine'], [/\brubble\b/i, 'rubble'], [/\bserver\b/i, 'serverroom']];

export function filmFor(task) {
  if (task.group === 'Flatbed UV printing') return null;
  const id = byTitle.find(([pattern]) => pattern.test(task.title))?.[1] || byGroup[task.group] || byRobot[task.robot];
  return films.find((f) => f.id === id) || null;
}

// Asked once: browsers limit how many graphics contexts a page may create.
let canDraw;
export function has3D() {
  if (canDraw === undefined) {
    const gl = document.createElement('canvas').getContext('webgl2');
    canDraw = Boolean(gl);
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  }
  return canDraw;
}

const FADE = 0.9;

// Two copies of the clip; the second fades in over the end of the first, so the loop has no jump.
export default function FilmLoop({ film, playing, speed }) {
  const clips = [useRef(null), useRef(null)];
  const [front, setFront] = useState(0);
  const src = `./films-media/${film.id}.mp4`, poster = `./films-media/${film.id}-${film.stills[0]}.jpg`;
  useEffect(() => {
    for (const clip of clips) {
      const v = clip.current;
      v.playbackRate = Math.min(speed, 2);
      if (!playing) v.pause();
    }
    if (playing) clips[front].current.play().catch(() => {});
  }, [playing, speed, front, film.id]);
  function tick(index) {
    const v = clips[index].current, other = clips[1 - index].current;
    if (index !== front || !playing || !v.duration || v.duration - v.currentTime > FADE) return;
    other.currentTime = 0;
    other.play().catch(() => {});
    setFront(1 - index);
  }
  return (
    <div className="filmStage">
      {[0, 1].map((i) => (
        <video key={i} ref={clips[i]} src={src} poster={poster} muted playsInline preload="auto" className={front === i ? 'on' : ''}
          onTimeUpdate={() => tick(i)} onEnded={() => tick(i)} aria-hidden={front !== i} aria-label={`${film.title}: rendered film`} />
      ))}
      <p>
        <b>Rendered film: {film.title}.</b> A related job for this robot type, not this exact task. Switch to Live 3D to interact.
      </p>
    </div>
  );
}

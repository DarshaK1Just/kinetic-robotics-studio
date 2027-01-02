'use client';
import { useRef, useEffect, useMemo, useState } from 'react';
import {
  ArrowDownToLine,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Box,
  Check,
  ChevronDown,
  CircleHelp,
  Crosshair,
  Factory,
  Pause,
  Play,
  Plus,
  RotateCcw,
  Search,
  Settings2,
  TriangleAlert,
  X,
} from 'lucide-react';
import Twin from './twin';
import FilmLoop, { filmFor, has3D } from './lab';
import {rates,sectorSpec} from './specs';
import {describe} from './models';
import Catalog from './catalog';
import './catalog.css';
import './stage.css';
import India from './india';
import './india.css';
import { modules } from './learning';
import LearningLab from './policy';

const initial = {
  site: '',
  run: 8,
  demand: 360,
  location: '',
  notes: '',
  checks: [],
  capex: 0,
  annual: 0,
  benefit: 0,
  visitDate: '',
  quotes: [],
};
const phases = ['Home','Studio', 'Applications', 'Sourcing', 'Project plan', 'Learning', 'India'];
const stageTabs = ['Simulation', 'Parts & integration', 'Controller', 'Acceptance'];
const fmt = new Intl.NumberFormat('en');
function saveFile(name, body, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([body], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function downloadJson(name, data) {
  saveFile(name, JSON.stringify(data, null, 2), 'application/json');
}
function usecases(groups) {
  return groups.flatMap((g, gi) => g.tasks.map((title, ti) => ({ key: gi + '-' + ti, title, ...g,order:g.group==='Flatbed UV printing'?-1:ti*5+gi%5,index:[title,g.group,g.sector,g.robot,g.sensor].join(' ').toLowerCase() })));
}
function Ext({ href, children }) {
  return (
    <a className="external" href={href} target="_blank" rel="noreferrer">
      {children}
      <ArrowUpRight size={14} />
    </a>
  );
}
function SectionHead({ title, children }) {
  return (
    <header className="sectionHead">
      <h2>{title}</h2>
      {children}
    </header>
  );
}

export default function Studio({ groups, profiles, sourcing }) {
  const cases = useMemo(() => usecases(groups), [groups]);

  const [selected, setSelected] = useState(cases[0].key),
    [page, setPage] = useState('Home'),
    [tab, setTab] = useState('Simulation');
  const [tool,setTool]=useState('Jog');
  const [settings,setSettings]=useState({reach:1,offset:0});
  const [medium,setMedium]=useState('Film');
  const live=()=>{if(has3D())setMedium('Live 3D')};
  const [returnURL,setReturnURL]=useState('#/home');
  const [projects, setProjects] = useState({}),
    [loaded, setLoaded] = useState(false),
    [flash, setFlash] = useState('');
  const [running, setRunning] = useState(false),
    [position, setPosition] = useState(0.47),
    [fault, setFault] = useState(false),
    [speed, setSpeed] = useState(1);
  // Current point in the cycle; updated every frame without re-rendering the page.
  const clock = useRef(position);
  const seek = (value) => {
    clock.current = typeof value === 'function' ? value(clock.current) : value;
    setPosition(clock.current);
  };
  const [view, setView] = useState('orbit'),
    [capture, setCapture] = useState(0),
    [sourcingScope, setSourcingScope] = useState('Current robot');
  const [learning, setLearning] = useState('Commercial playbook');
  const active = cases.find((c) => c.key === selected) || cases[0],
    spec = sectorSpec[active.sector];
  const project = projects[active.key] || initial;
  const duration = project.cycleSeconds || rates[active.robot];
  const {parts,stages,operation}=useMemo(()=>describe(active),[active]);
  const featured = [
    ['Manufacturing', 'Arm', 'Robotic welding', 'weld'],
    ['Logistics', 'Mobile robot', 'Warehouse transfer', 'warehouse'],
    ['Printing', 'Gantry', 'Flatbed printing', 'press'],
  ].map(([sector, robot, label, slug]) => ({
    item: cases.find(
      (c) =>
        c.sector === sector && c.robot === robot && (slug !== 'press' || c.group === 'Flatbed UV printing'),
    ),
    label,
    slug,
  }));

  const phaseStarts = active.key==='0-0'
    ? [0, 0.23, 0.34, 0.65, 0.76]
    : active.group === 'Flatbed UV printing'
      ? [0, 0.08, 0.35, 0.62, 0.88]
      : [0, 0.2, 0.4, 0.6, 0.8];
  const stage = phaseStarts.findLastIndex((start) => position >= start);
  const hold = fault && position >= 0.58 && position < 1;
  useEffect(() => {
    try {
      const data = JSON.parse(localStorage.getItem('kinetic-workbench-v1') || 'null');
      if (data) {
        setSelected(data.selected || cases[0].key);
        setProjects(
          Object.fromEntries(
            Object.entries(data.projects || { [data.selected || cases[0].key]: data.project }).map(
              ([key, value]) => [key, { ...initial, ...value }],
            ),
          ),
        );
      }
    } catch {}
    setLoaded(true);
  }, [cases]);
  useEffect(() => {
    if (loaded)
      try {
        localStorage.setItem('kinetic-workbench-v1', JSON.stringify({ selected, projects }));
      } catch {
        setFlash('Local storage is unavailable. Export the project to keep a copy.');
      }
  }, [loaded, selected, projects]);
  // Each workcell runs as soon as it opens, unless the visitor asks for reduced motion.
  useEffect(() => {
    if (page !== 'Studio' || tab !== 'Simulation') return;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    seek(0);
    setRunning(true);
  }, [page, tab, active.key]);
  useEffect(() => {
    if (!running) return;
    let handle,
      last = 0;
    const step = (value) => phaseStarts.findLastIndex((start) => value >= start) + (fault && value >= 0.58 ? 100 : 0);
    const tick = (now) => {
      const delta = last ? Math.min(120, now - last) : 0;
      const previous = clock.current;
      let next = previous + (delta / 1000 / duration) * speed;
      next = fault ? Math.min(0.58, next) : next % 1;
      clock.current = next;
      if (step(next) !== step(previous)) setPosition(next);
      last = now;
      handle = requestAnimationFrame(tick);
    };
    handle = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(handle);
  }, [running, fault, duration, speed]);
  useEffect(() => {
    if (hold) setRunning(false);
  }, [hold, position]);
  useEffect(() => {
    if (page !== 'Studio' || tab !== 'Simulation') setRunning(false);
  }, [page, tab]);
  const vendors = sourcing.filter((x) => x.robots.includes(active.robot));
  const checklist = [
    'Representative sample lot verified',
    'Site drawing, utilities and access reviewed',
    'Interfaces and observation schema agreed',
    'Exception and manual recovery demonstrated',
    'Factory acceptance evidence signed',
    'Site acceptance and support handover signed',
  ];
  function restore(){
    const [route,id]=location.hash.slice(2).split('?')[0].split('/');
    const next=phases.find(name=>name.toLowerCase().replace(' ','-')===route)||'Home';
    if(id&&cases.some(c=>c.key===id))setSelected(id);
    setPage(next);setFlash('');setRunning(false);setView('orbit');setTool('Jog');
    setSettings({reach:1,offset:0});setFault(false);setMedium('Film');seek(.47);setTab('Simulation');
    requestAnimationFrame(()=>window.scrollTo({top:history.state?.y||0,behavior:'instant'}));
  }
  useEffect(()=>{
    history.scrollRestoration='manual';restore();
    window.addEventListener('popstate',restore);
    return ()=>window.removeEventListener('popstate',restore);
  },[cases]);
  function routeTo(url){
    history.replaceState({y:scrollY},'',location.href);
    history.pushState({},'',url);
    restore();
  }
  function navigate(next){
    if(next==='Studio')return open(active);
    routeTo('#/'+next.toLowerCase().replace(' ','-'));
  }
  function open(c,nextTab='Simulation'){
    if(page==='Home'||page==='Applications')setReturnURL(location.hash||'#/home');
    routeTo('#/studio/'+c.key);
    setTab(nextTab);
  }
  function jog(value){
    setRunning(false);seek(Math.max(0,Math.min(fault?.58:1,value)));
  }
  function change(key, value) {
    setProjects((current) => ({
      ...current,
      [active.key]: { ...initial, ...current[active.key], [key]: value },
    }));
  }
  function toggleCheck(label) {
    change(
      'checks',
      project.checks.includes(label) ? project.checks.filter((x) => x !== label) : [...project.checks, label],
    );
  }
  const payload = {
    application: active.title,
    sector: active.sector,
    robot: active.robot,
    operatingPattern: active.group,
    sensing: active.sensor,
    stopCondition: active.stop,
    metric: active.metric,
    site: project.site,
    location: project.location,
    targetUnits: project.demand,
    workingHours: project.run,
    notes: project.notes,
    proposedSiteVisit: project.visitDate,
    quotes: project.quotes,
    requiredParts: parts,
    simulation: {operation,...settings},
    siteSurvey: spec.survey,
    acceptance: spec.accept,
    signedChecks: project.checks,
    expectedCycleSeconds: duration,
    timeoutSeconds: duration * 2,
    quoteBasis: { capital: project.capex, annualOperating: project.annual, annualBenefit: project.benefit },
  };
  function rfq() {
    saveFile(
      'kinetic-rfq.md',
      [
        '# Request for quotation',
        active.title + ' in ' + active.sector,
        '## Site',
        [
          project.site,
          project.location,
          project.visitDate && 'Proposed visit ' + project.visitDate,
          project.notes,
        ]
          .filter(Boolean)
          .join('\n') || 'Site details to be agreed.',
        '## Scope',
        active.workflow,
        'Target ' +
          project.demand +
          ' accepted units per ' +
          project.run +
          ' hour shift. Confirm achievable throughput with representative parts.',
        '## Equipment',
        parts.map((x) => '- ' + x).join('\n') + '\n- ' + active.sensor,
        '## Survey and acceptance',
        spec.survey + '. ' + spec.accept + '. Record ' + active.metric + '. ' + active.stop,
        '## Quote breakdown',
        'Show equipment, integration, shipping, installation, operator training, spares, recurring costs and exclusions separately. Include lead time, warranty, local service coverage, commissioning schedule and acceptance terms.',
      ].join('\n\n'),
      'text/markdown',
    );
    setFlash('RFQ downloaded.');
  }
  function catalogChoice(value){
    routeTo('#/applications'+(value==='All sectors'?'':'?sector='+encodeURIComponent(value)));
  }
  const available = tab === 'Simulation' && page === 'Studio' ? filmFor(active) : null;
  const film = medium === 'Film' ? available : null;
  const stageState = hold ? 'Held' : position >= 1 ? 'Cycle complete' : running ? 'Running' : 'Paused';
  return (
    <>
      <header className="top">
        <button className="wordmark" onClick={() => navigate('Home')}>
          <svg width="34" height="32" viewBox="0 0 38 36" fill="#ff6935" aria-hidden="true">
            <path d="M6 2H16L10 34H0Z M27 2H38L22 18L33 34H21L11 18Z" />
          </svg>
          Kinetic
        </button>
        <nav aria-label="Workbench">
          {phases.map((p) => (
            <button key={p} aria-current={p === page ? 'page' : undefined} onClick={() => navigate(p)}>
              {p === 'Studio' ? 'Simulation Lab' : p}
            </button>
          ))}
        </nav>
        <button className="outline topRfq" onClick={rfq}>
          <ArrowDownToLine size={16} />
          Export RFQ
        </button>
      </header>
      <div className="shell">
        <main key={page} className={page==='Studio'&&tab==='Simulation'?'immersive':undefined}>
          {flash && (
            <div className="notice" role="status">
              {flash}
              <button aria-label="Dismiss" onClick={() => setFlash('')}>
                <X size={16} />
              </button>
            </div>
          )}
          {(page==='Home'||page==='Applications')&&<Catalog cases={cases} home={page==='Home'} open={open}/>}
          {page === 'Studio' && (
            <>
              <div className="breadcrumb">
                <button onClick={()=>routeTo(returnURL)}>Simulation library</button>
                <span>/</span>
                <button onClick={() => catalogChoice(active.sector)}>{active.sector}</button>
              </div>
              <div className="heading">
                <div>
                  <h1>{active.title}</h1>
                  <p>
                    {active.group} · {active.robot}
                  </p>
                </div>
                <button className="outline" onClick={() => navigate('Project plan')}>
                  Plan deployment <ArrowRight size={16} />
                </button>
              </div>
              <div className="tabs" role="tablist" aria-label="Project views">
                {stageTabs.map((t) => (
                  <button key={t} role="tab" aria-selected={t === tab} onClick={() => setTab(t)}>
                    {t}
                  </button>
                ))}
              </div>
              {tab === 'Simulation' && (
                <div className="workarea" key={selected}>
                  <section className="viewportCard">
                    <div className="sceneHeader">
                      <span>
                        <Box size={16} /> {active.robot} workcell
                      </span>
                      <span className={hold ? 'orange' : 'sceneStatus'}>
                        <i />
                        {stageState}
                      </span>
                      {available && <span className="medium" role="group" aria-label="View">{['Film','Live 3D'].map(v=><button key={v} aria-pressed={(v==='Film')===Boolean(film)} onClick={()=>setMedium(v)}>{v}</button>)}</span>}
                    </div>
                    <div className="scene">
                      {film ? <FilmLoop key={film.id} film={film} playing={running} speed={speed} /> : <>
                      <Twin
                        task={active} clock={clock} tool={tool} onJog={jog} onRelease={()=>setRunning(true)} onBlock={value=>{setFault(value);if(value&&position>0.58)seek(0.3);setRunning(true);}} settings={settings} onOffset={offset=>setSettings(s=>({...s,offset}))}
                        t={position}
                        fault={fault}
                        view={view}
                        capture={capture}
                      />
                      <div className="toolModes">{['Jog','Orbit'].map(m=><button key={m} aria-pressed={tool===m} onClick={()=>setTool(m)}>{m}</button>)}</div><div className="sceneTools">
                        <button
                          title="Switch overhead view"
                          aria-label="Switch overhead view"
                          onClick={() => setView(view === 'orbit' ? 'top' : 'orbit')}
                        >
                          <Crosshair size={17} />
                        </button>
                        <button
                          title="Download 4K render"
                          aria-label="Download 4K render"
                          onClick={() => setCapture((n) => n + 1)}
                        >
                          <ArrowDownToLine size={17} />
                        </button>
                      </div>
                      <div className="sceneHint">
                        <span>{stages[stage]}</span>{tool==='Orbit'?'Drag to orbit · scroll to zoom':'Tap a part to inspect · tap the floor to block · drag to move'}
                      </div>
                      </>}
                    </div>
                    <div className="transport">
                      <button
                        className="play"
                        aria-label={running ? 'Pause simulation' : 'Run simulation'}
                        onClick={() => setRunning(!running)}
                      >
                        {running ? <Pause size={17} /> : <Play size={17} />}
                      </button>
                    </div>
                  </section>
                  <aside className="inspector">
                    <div className="inspectorTitle">
                      <Settings2 size={16} /> Simulation controls
                    </div>
                    <div className="subInspect">
                      <label>
                        Cycle speed
                        <select
                          aria-label="Cycle speed"
                          value={speed}
                          onChange={(e) => setSpeed(Number(e.target.value))}
                        >
                          <option value={0.5}>0.5×</option>
                          <option value={1}>1×</option>
                          <option value={2}>2×</option>
                          <option value={4}>4×</option>
                        </select>
                      </label>
                      <label className="fault">
                        <input
                          type="checkbox"
                          aria-label="Inject blocked station"
                          checked={fault}
                          onChange={(e) => {
                            live();
                            setFault(e.target.checked);
                            setRunning(true);
                            if (e.target.checked && position > 0.58) seek(0.58);
                          }}
                        />{' '}
                        Block station
                      </label>
                    </div>
                    <div className="tuning">
                    <label>{active.key==='0-0'?'Seam length':active.key==='50-0'?'Approach distance':active.group==='Flatbed UV printing'?'Image width':'Travel scale'}<output>{Math.round(settings.reach*100)}%</output>
                    <input type="range" min=".7" max={active.key==='0-0'||active.group==='Flatbed UV printing'?1:1.2} step=".01" value={settings.reach} onChange={e=>{live();setSettings({...settings,reach:+e.target.value});}}/></label>
                    <label>{active.key==='0-0'?'Torch lift':active.key==='50-0'?'Approach offset':active.group==='Flatbed UV printing'?'Feed offset':'Path offset'}<output>{settings.offset.toFixed(2)}</output>
                    <input type="range" min="-.4" max=".4" step=".01" value={settings.offset} onChange={e=>{live();setSettings({...settings,offset:+e.target.value});}}/></label>
                    <button onClick={()=>setSettings({reach:1,offset:0})}>Reset adjustments</button>
                    </div><div className="steps">
                      <h3>Process sequence</h3>
                      {stages.map((s, i) => (
                        <button
                          key={s}
                          aria-current={stage === i ? 'step' : undefined}
                          onClick={() => {
                            live();
                            seek(Math.min(phaseStarts[i] + 0.01, fault ? 0.58 : 1));
                            setRunning(true);
                          }}
                        >
                          <span>{i + 1}</span>
                          {s}
                          {stage === i && <i />}
                        </button>
                      ))}
                    </div>
                    <dl className="brief">
                      <h3>This use case</h3>
                      {[['How it works', active.workflow], ['Senses with', active.sensor], ['Stops when', active.stop], ['Judged by', active.metric]].map(
                        ([name, text]) => text && (<div key={name}><dt>{name}</dt><dd>{text}</dd></div>),
                      )}
                      <div><dt>Equipment</dt><dd><ul>{parts.map((part) => <li key={part}>{part}</li>)}</ul></dd></div>
                    </dl>
                    <div className={hold ? 'hold info' : 'info'}>
                      {hold ? <TriangleAlert size={16} /> : <CircleHelp size={16} />}
                      <p>
                        {hold ? active.stop : 'Illustrative motion. Confirm timing and clearances on site.'}
                      </p>
                    </div>
                  </aside>
                </div>
              )}
              {tab === 'Simulation' && (
                <div className="metrics">
                  <div>
                    <small>Planning cycle</small>
                    <strong>
                      {duration} <em>s</em>
                    </strong>
                  </div>
                  <div>
                    <small>Nominal model rate</small>
                    <strong>
                      {fmt.format(Math.floor(3600 / duration))} <em>cycles/h</em>
                    </strong>
                  </div>
                  <div>
                    <small>Acceptance metric</small>
                    <strong className="metricLabel">{active.metric}</strong>
                  </div>
                  <div>
                    <small>Operating focus</small>
                    <strong className="metricLabel">{spec.focus}</strong>
                  </div>
                </div>
              )}
              {tab === 'Simulation' && (
                <section className="switchCell">
                  <div>
                    <h2>Explore workcells</h2>
                    <button onClick={() => catalogChoice('All sectors')}>
                      All applications <ArrowRight size={15} />
                    </button>
                  </div>
                  <div className="cellChoices">
                    {featured.map(({ item, label, slug }) => (
                      <button key={slug} aria-pressed={active.key === item.key} onClick={() => open(item)}>
                        <img src={'./' + slug + '.webp'} alt="" />
                        <span>
                          <small>{item.sector}</small>
                          <strong>{label}</strong>
                        </span>
                        <ArrowUpRight size={17} />
                      </button>
                    ))}
                  </div>
                </section>
              )}
              {tab === 'Parts & integration' && (
                <section className="panel">
                  <SectionHead title="Equipment and interfaces">
                    <button className="outline" onClick={() => navigate('Sourcing')}>
                      Compare suppliers <ArrowRight size={15} />
                    </button>
                  </SectionHead>
                  <p>{active.workflow}</p>
                  <div className="parts">
                    {parts.map((p, i) => (
                      <article key={p}>
                        <span>0{i + 1}</span>
                        <strong>{p}</strong>
                        <small>Specify quantity, interface and support coverage in the RFQ.</small>
                      </article>
                    ))}
                  </div>
                  <dl>
                    <dt>Sensing</dt>
                    <dd>{active.sensor}</dd>
                    <dt>Site design</dt>
                    <dd>{spec.survey}</dd>
                    <dt>Integration discipline</dt>
                    <dd>{spec.service}</dd>
                  </dl>
                </section>
              )}
              {tab === 'Controller' && (
                <section className="panel">
                  <SectionHead title="Reference controller">
                    <a className="outline" href="./kinetic_controller.py" download>
                      <ArrowDownToLine size={16} /> Python source
                    </a>
                  </SectionHead>
                  <p>
                    The controller uses an observation-driven state machine for one task per project. Export
                    this application as configuration and replay timestamped observations to see how stale
                    evidence and faults affect the job.
                  </p>
                  <pre>
                    {
                      'python3 kinetic_controller.py --config project.json --demo\n\nqueued → authorised → running → awaiting evidence → complete\n                              ↘ held → operator review'
                    }
                  </pre>
                  <button className="primary" onClick={() => downloadJson('project.json', payload)}>
                    Export project configuration <ArrowDownToLine size={16} />
                  </button>
                </section>
              )}
              {tab === 'Acceptance' && (
                <section className="panel">
                  <SectionHead title="Acceptance and recovery" />
                  <dl>
                    <dt>Process baseline</dt>
                    <dd>{active.workflow}</dd>
                    <dt>Fault response</dt>
                    <dd>{active.stop}</dd>
                    <dt>Proof of result</dt>
                    <dd>{spec.accept}</dd>
                    <dt>Record</dt>
                    <dd>{active.metric}</dd>
                  </dl>
                  <button className="outline" onClick={() => navigate('Project plan')}>
                    Open the acceptance checklist <ArrowRight size={16} />
                  </button>
                </section>
              )}
            </>
          )}
          {page === 'India' && <India cases={cases} open={open}/>}
          {page === 'Sourcing' && (
            <>
              <div className="heading">
                <div>
                  <h1>Explore suppliers</h1>
                  <p>Manufacturer and integrator references for {active.title.toLowerCase()}.</p>
                </div>
                <button className="primary" onClick={rfq}>
                  Download RFQ <ArrowDownToLine size={15} />
                </button>
              </div>
              <div className="filters">
                <select
                  aria-label="Supplier scope"
                  value={sourcingScope}
                  onChange={(e) => setSourcingScope(e.target.value)}
                >
                  <option>Current robot</option>
                  <option>All suppliers</option>
                </select>
              </div>
              <div className="vendors">
                {(sourcingScope === 'Current robot' ? vendors : sourcing).map((v) => (
                  <article className="panel" key={v.name}>
                    <small>{v.category}</small>
                    <h2>{v.name}</h2>
                    <p>{v.offer}</p>
                    <p>
                      <strong>Ask for</strong> {v.verify}
                    </p>
                    <Ext href={v.url}>Supplier information</Ext>
                  </article>
                ))}
              </div>
              <p className="quiet">
                Check regional support, configuration and commercial terms directly with the supplier.
              </p>
            </>
          )}
          {page === 'Project plan' && (
            <>
              <div className="heading">
                <div>
                  <h1>Plan deployment</h1>
                  <p>
                    {active.title} · {active.sector}
                  </p>
                </div>
                <button className="primary" onClick={rfq}>
                  Download RFQ <ArrowDownToLine size={16} />
                </button>
              </div>
              <div className="planGrid">
                <section className="panel">
                  <SectionHead title="Site survey">
                    <a className="external" href="./procurement.md" download>
                      Survey guide <ArrowDownToLine size={14} />
                    </a>
                  </SectionHead>
                  <p>
                    Bring {spec.survey.toLowerCase()} to the visit. Confirm utilities, access, mixed traffic,
                    maintenance clearance, duty cycle and responsible staff.
                  </p>
                  <div className="formGrid">
                    {[
                      ['site', 'Site name', 'text'],
                      ['location', 'Location', 'text'],
                      ['run', 'Shift hours', 'number'],
                      ['demand', 'Target units per shift', 'number'],
                      ['cycleSeconds', 'Modeled cycle in seconds', 'number'],
                    ].map(([key, label, type]) => (
                      <label key={key}>
                        {label}
                        <input
                          type={type}
                          min={0}
                          value={key === 'cycleSeconds' ? (project.cycleSeconds ?? '') : project[key]}
                          placeholder={key === 'cycleSeconds' ? String(rates[active.robot]) : undefined}
                          onChange={(e) =>
                            change(
                              key,
                              type === 'number' ? Math.max(0, Number(e.target.value)) : e.target.value,
                            )
                          }
                        />
                      </label>
                    ))}
                  </div>
                  <label>
                    Proposed site visit
                    <input
                      type="date"
                      value={project.visitDate}
                      onChange={(e) => change('visitDate', e.target.value)}
                    />
                  </label>
                  <label>
                    Visit notes
                    <textarea
                      value={project.notes}
                      onChange={(e) => change('notes', e.target.value)}
                      placeholder="Site constraints, date, contacts and documents"
                    />
                  </label>
                </section>
                <section className="panel">
                  <SectionHead title="Quote and payback" />
                  <p>
                    Enter comparable amounts in one currency. Count savings the site can realise and include
                    the full operating cost.
                  </p>
                  {[
                    ['capex', 'Installed capital cost'],
                    ['annual', 'Annual operating cost'],
                    ['benefit', 'Annual realised benefit'],
                  ].map(([key, label]) => (
                    <label key={key}>
                      {label}
                      <input
                        type="number"
                        min="0"
                        value={project[key]}
                        onChange={(e) => change(key, Math.max(0, Number(e.target.value)))}
                      />
                    </label>
                  ))}
                  <div className="result">
                    <small>Simple payback</small>
                    <strong>
                      {project.benefit > project.annual && project.capex > 0
                        ? ((12 * project.capex) / (project.benefit - project.annual)).toFixed(1) + ' months'
                        : 'Awaiting a viable cost basis'}
                    </strong>
                  </div>
                </section>
                <section className="panel wide">
                  <SectionHead title="Compare supplier quotes">
                    <button
                      className="outline"
                      onClick={() =>
                        change('quotes', [...project.quotes, { name: '', price: '', weeks: '', scope: '' }])
                      }
                    >
                      <Plus size={16} /> Add a quote
                    </button>
                  </SectionHead>
                  <p>
                    Enter offers received from suppliers in the same currency. Track quoted scope and
                    commissioning lead time alongside price.
                  </p>
                  {project.quotes.map((quote, index) => (
                    <div className="quoteRow" key={index}>
                      {[
                        ['name', 'Supplier', 'text'],
                        ['price', 'Installed price', 'number'],
                        ['weeks', 'Lead time (weeks)', 'number'],
                        ['scope', 'Inclusions and exclusions', 'text'],
                      ].map(([key, label, type]) => (
                        <label key={key}>
                          {label}
                          <input
                            type={type}
                            min={0}
                            value={quote[key]}
                            onChange={(e) =>
                              change(
                                'quotes',
                                project.quotes.map((q, i) =>
                                  i === index ? { ...q, [key]: e.target.value } : q,
                                ),
                              )
                            }
                          />
                        </label>
                      ))}
                      <button
                        className="outline"
                        aria-label={'Remove quote ' + (index + 1)}
                        onClick={() =>
                          change(
                            'quotes',
                            project.quotes.filter((_, i) => i !== index),
                          )
                        }
                      >
                        <X size={16} />
                      </button>
                    </div>
                  ))}
                </section>
                <section className="panel wide">
                  <SectionHead title="Acceptance checklist">
                    <span>
                      {project.checks.length}/{checklist.length} signed
                    </span>
                  </SectionHead>
                  <p>{spec.accept}.</p>
                  <div className="acceptList">
                    {checklist.map((x) => (
                      <label key={x}>
                        <input
                          type="checkbox"
                          checked={project.checks.includes(x)}
                          onChange={() => toggleCheck(x)}
                        />
                        {x}
                      </label>
                    ))}
                  </div>
                  <button className="outline" onClick={() => downloadJson('project.json', payload)}>
                    Export project JSON <ArrowDownToLine size={16} />
                  </button>
                </section>
              </div>
            </>
          )}
          {page === 'Learning' && (
            <>
              <div className="heading">
                <div>
                  <h1>Engineering library</h1>
                  <p>Commercial delivery, controls and field validation training.</p>
                </div>
              </div>
              <div className="tabs">
                {['Commercial playbook', 'Learning lab', 'Industry evidence'].map((l) => (
                  <button key={l} aria-selected={learning === l} onClick={() => setLearning(l)}>
                    {l}
                  </button>
                ))}
              </div>
              {learning === 'Commercial playbook' && (
                <>
                  <p className="quiet">
                    Use the exercises to build a qualified automation proposal.{' '}
                    <a className="external" href="./field-guide.html#/courses">
                      Open ROS 2 &amp; Gazebo labs <ArrowUpRight size={14} />
                    </a>
                  </p>
                  <div className="modules">
                    {modules.map(([name, detail, url], i) => (
                      <details key={name} open={i === 0 ? true : undefined}>
                        <summary>
                          {name}
                          <ChevronDown size={17} />
                        </summary>
                        <p>{detail}</p>
                        <Ext href={url}>Primary reference</Ext>
                      </details>
                    ))}
                  </div>
                </>
              )}
              {learning === 'Learning lab' && <LearningLab />}
              {learning === 'Industry evidence' && (
                <div className="vendors evidence">
                  {profiles.map((p) => (
                    <article className="panel" key={p.name}>
                      <small>
                        {p.region} · {p.status}
                      </small>
                      <h2>{p.name}</h2>
                      <p>{p.description}</p>
                      <p>{p.lesson}</p>
                      <Ext href={p.url}>{p.source}</Ext>
                    </article>
                  ))}
                </div>
              )}
            </>
          )}
          <footer className="studioFoot">
            <span>Kinetic Robotics Studio</span>
            <a href="./films">
              Robot films <ArrowUpRight size={15} />
            </a>
            <a href="./field-guide.html">
              Original learning studio <ArrowUpRight size={15} />
            </a>
          </footer>
        </main>
      </div>
    </>
  );
}

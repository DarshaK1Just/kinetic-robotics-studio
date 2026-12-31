/* Offline robotics field guide. All externally sourced prose is escaped on display. */
window.KineticAtlas = (() => {
  'use strict';
  const { groups, lessons, profiles, icons } = window.KINETIC_CONTENT.fieldGuide;
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const icon = (key, size = 18) =>
    `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icons[key] || icons.box}</svg>`;
  const fmt = (n) => n.toLocaleString('en-US');
  const pages = {
    explore: 'Explore',
    courses: 'Learn',
    lab: 'Simulation Lab',
    research: 'Research',
    outlook: '2032+',
    saved: 'Saved',
    guide: 'Field guide',
    application: 'Use case',
    report: 'Research report',
  };
  const chips = {
    'All sectors': 'layout-grid',
    Manufacturing: 'factory',
    Logistics: 'truck',
    Healthcare: 'heart-pulse',
    Construction: 'hard-hat',
    Agriculture: 'wheat',
    Energy: 'activity',
  };
  const sheets = {
    cards: ['Manufacturing', 'Logistics', 'Healthcare', 'Construction'],
    field: [
      'Agriculture',
      'Energy',
      'Mining',
      'Maritime',
      'Rail',
      'Aviation',
      'Environment',
      'Utilities',
      'Emergency response',
    ],
    industry: [
      'Electronics',
      'Automotive',
      'Textiles',
      'Food processing',
      'Aerospace',
      'Shipbuilding',
      'Metalworking',
      'Plastics',
      'Printing',
    ],
    service: [
      'Retail',
      'Hospitality',
      'Education',
      'Home',
      'Accessibility',
      'Public spaces',
      'Recycling',
      'Entertainment',
      'Humanoids',
    ],
  };
  const sectors = Object.values(sheets).flat().slice(0, -1);
  const robots = [...new Set(groups.map((g) => g.robot))].sort();
  const apps = groups
    .flatMap((g, i) =>
      g.tasks.map((title, j) => ({
        ...g,
        title,
        id: String(i * 10 + j + 1),
        rank: j * 150 + (i % 5) * 30 + sectors.indexOf(g.sector),
        query: [title, g.sector, g.robot, g.sensor, g.group].join(' ').toLowerCase(),
      })),
    )
    .sort((a, b) => a.rank - b.rank);
  const slides = [
    [
      'Humanoids at work',
      'How humanoid robots perceive, plan, and perform real tasks on the factory floor.',
      'guide/0',
      'hero',
    ],
    [
      'Inside the warehouse',
      'Follow a tote from a mobile robot to a conveyor and see why a handoff can fail.',
      'guide/1',
      'Logistics',
    ],
    [
      'Robotics in China',
      'Explore the suppliers, factories, and field trials shaping the world’s largest industrial robot market.',
      'research/china',
      'Automotive',
    ],
    [
      'A million robots',
      'Test how often a fleet can ask for help before its human operators fall behind.',
      'outlook',
      'Energy',
    ],
  ];
  const defaults = { q: '', sector: 'All sectors', robot: 'All robots', order: 'Featured', limit: 12 };
  let filters = { ...defaults },
    slide = 0,
    layout = 'grid',
    esc,
    toast,
    download,
    page,
    id,
    abort,
    drawLab,
    stored;
  try {
    stored = JSON.parse(localStorage.getItem('kinetic-field-v1'));
  } catch {}
  const saved = new Set(Array.isArray(stored?.saved) ? stored.saved : []);
  const done = new Set(Array.isArray(stored?.done) ? stored.done : []);
  function persist() {
    try {
      localStorage.setItem('kinetic-field-v1', JSON.stringify({ saved: [...saved], done: [...done] }));
    } catch {
      toast('Changes will last only for this session.');
    }
  }
  const btn = (action, label, inside, cls = 'ka-icon') =>
    `<button type="button" class="${cls}" data-ka="${action}" aria-label="${esc(label)}" title="${esc(label)}">${inside}</button>`;
  const link = (path, label, ic = 'arrow-right', cls = 'ka-button') =>
    `<a class="${cls}" href="#/${path}">${label}${ic ? icon(ic, 17) : ''}</a>`;
  const source = (url, label) =>
    `<a class="ka-source" href="${esc(url)}" rel="noopener noreferrer" target="_blank">${esc(label)} ${icon('arrow-up-right', 15)}</a>`;
  const title = (label, headline, summary) =>
    `<div class="ka-title"><span class="ka-over">${label}</span><h1>${headline}</h1><p>${summary}</p></div>`;
  function photo(sector) {
    const [sheet, lst] = Object.entries(sheets).find(([, list]) => list.includes(sector));
    const i = lst.indexOf(sector),
      n = Math.sqrt(lst.length);
    return `<div aria-hidden="true" class="ka-image ka-img-${sheet}" style="background-size:${n * 100.6}% auto;background-position:${((i % n) * 100) / (n - 1)}% ${(Math.floor(i / n) * 100) / (n - 1)}%"></div>`;
  }
  function header(name) {
    const active = ['guide', 'application'].includes(page)
      ? 'explore'
      : page === 'report'
        ? 'research'
        : page;
    return `<div class="ka-navwrap"><a href="#/explore" class="ka-brand" aria-label="Kinetic Robotics Studio"><svg width="35" height="34" viewBox="0 0 38 36" fill="currentColor" aria-hidden="true"><path d="M6 2H16L10 34H0Z M27 2H38L22 18L33 34H21L11 18Z"/></svg>Kinetic</a>
    <nav id="ka-nav" aria-label="Studio">${Object.entries(pages)
      .slice(0, 5)
      .map(([p, l]) => `<a href="#/${p}" ${p === active ? 'aria-current="page"' : ''}>${l}</a>`)
      .join('')}</nav>
    <div class="ka-actions"><a href="#/saved" class="ka-saved" ${page === 'saved' ? 'aria-current="page"' : ''} aria-label="Saved use cases">${icon('bookmark', 19)}<span>Saved</span><b id="ka-count">${saved.size || ''}</b></a><a href="#/settings" class="ka-profile" aria-label="Workspace settings" title="Workspace settings">${esc((name || 'K').slice(0, 1).toUpperCase())}</a>${btn('menu', 'Navigation', icon('menu', 22), 'ka-icon ka-menu')}</div></div>`;
  }
  function hero() {
    const [head, sub, to, image] = slides[slide];
    return `<section class="ka-hero" aria-label="Featured guides">${image === 'hero' ? '<div class="ka-cover ka-img-hero"></div>' : `<div class="ka-alt">${photo(image)}</div>`}
      <div class="ka-feature"><div class="ka-over">${icon('book-open', 17)} Featured guide</div>
      <h1>${head}</h1><p>${sub}</p><div class="ka-row">${link(to, 'Explore guide')}${link('lab', icon('box', 18) + 'Open 3D lab', '', 'ka-button ka-ghost')}</div></div>
      <div class="ka-dots">${slides.map((s, i) => `<button aria-label="Show ${s[0]}" aria-pressed="${slide === i}" data-ka="slide:${i}"></button>`).join('')}</div>
      <div class="ka-arrows">${btn('prev', 'Previous guide', icon('chevron-left', 21))}${btn('next', 'Next guide', icon('chevron-right', 21))}</div></section>`;
  }
  function picker(label, key, items, selected) {
    return `<label class="ka-pick">${label}<select id="ka-${key}">${items.map((s) => `<option ${selected === s ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select></label>`;
  }
  function chipsBar() {
    const more = !(filters.sector in chips);
    return (
      Object.entries(chips)
        .map(
          ([s, ic]) =>
            `<button type="button" data-ka="sector:${s}" aria-pressed="${s === filters.sector}">${icon(ic, 16)} ${s}</button>`,
        )
        .join('') +
      `<button type="button" data-ka="sectors" aria-pressed="${more}">${more ? esc(filters.sector) : 'More'} ${icon('chevron-down', 15)}</button>`
    );
  }
  function catalog() {
    return `${page === 'explore' ? '<div id="ka-feature">' + hero() + '</div>' : ''}
      <section id="ka-catalog"><div class="ka-bar"><div class="ka-label"><h2>${page === 'saved' ? 'Saved use cases' : 'Use case library'}</h2><span id="ka-result-count" aria-live="polite"></span></div>
      <div class="ka-tools"><label class="ka-search">${icon('search', 18)}<input type="search" aria-label="Search use cases" placeholder="Search use cases..." value="${esc(filters.q)}"><kbd>/</kbd></label>
      ${btn('filters', 'Filters', icon('sliders-horizontal', 17) + 'Filters', 'ka-filter')}
      <div class="ka-switch">${btn('grid', 'Grid view', icon('layout-grid'))}${btn('list', 'List view', icon('list', 20))}</div></div></div>
      <div class="ka-chips" id="ka-chips">${chipsBar()}</div>
      <div id="ka-tags"></div><div id="ka-results"></div><div class="ka-end" id="ka-more"></div></section>`;
  }
  function saveButton(c) {
    return `<button type="button" data-ka="save:${c.id}" class="ka-icon ka-bookmark" aria-label="${saved.has(c.id) ? 'Unsave' : 'Save'} ${esc(c.title)}" aria-pressed="${saved.has(c.id)}">${icon('bookmark', 18)}</button>`;
  }
  function card(c) {
    return `<article class="ka-card"><a href="#/application/${c.id}"><div class="ka-thumb">${photo(c.sector)}</div>
      <div class="ka-caption"><span class="ka-category">${icon(chips[c.sector] || 'layers', 14)}${esc(c.sector)}</span><h3>${esc(c.title)}</h3><div class="ka-meta">${esc(c.robot)} <i></i> ${esc(c.group)}</div></div></a>${saveButton(c)}</article>`;
  }
  function results() {
    const keys = filters.q.trim().toLowerCase().split(/\s+/);
    const list = apps.filter(
      (c) =>
        (page !== 'saved' || saved.has(c.id)) &&
        (filters.sector === defaults.sector || c.sector === filters.sector) &&
        (filters.robot === defaults.robot || filters.robot === c.robot) &&
        keys.every((k) => c.query.includes(k)),
    );
    if (filters.order !== 'Featured')
      list.sort((a, b) => a.title.localeCompare(b.title) * (filters.order === 'A–Z' ? 1 : -1));
    $('#ka-result-count').textContent = fmt(list.length);
    const filtered = filters.robot !== defaults.robot || filters.order !== defaults.order;
    $('#ka-tags').innerHTML = filtered
      ? `<div class="ka-row">${btn('clear', 'Reset filters', esc(filters.robot) + ' · ' + filters.order + icon('x', 15), 'ka-filter')}</div>`
      : '';
    for (const k of ['list', 'grid']) $(`[data-ka="${k}"]`).setAttribute('aria-pressed', layout === k);
    $('#ka-results').className =
      'ka-' +
      layout +
      (list.length > 1 && new Set(list.map((c) => c.sector)).size === 1 ? ' ka-single' : '');
    $('#ka-results').innerHTML = list.length
      ? list.slice(0, filters.limit).map(card).join('')
      : `<div class="ka-empty"><h3>${page === 'saved' && !saved.size ? 'Save a use case to revisit it here.' : 'No matching use cases'}</h3>${page === 'saved' && !saved.size ? link('explore', 'Explore the library') : btn('clear', 'Clear filters', 'Clear filters', 'ka-button')}</div>`;
    $('#ka-more').innerHTML =
      (list.length > filters.limit
        ? btn(
            'more',
            'Show more use cases',
            'Load more' + icon('chevron-down', 16),
            'ka-button ka-ghost',
          )
        : '') + `<p>${fmt(Math.min(filters.limit, list.length))} of ${fmt(list.length)} use cases</p>`;
  }
  function application() {
    const c = apps.find((c) => c.id === id);
    if (!c) return link('explore', 'Return to the library');
    const related = apps
      .filter((x) => x.sector === c.sector && x.id !== c.id && x.group !== c.group)
      .slice(0, 4);
    return `<a class="ka-back" href="#/${returnTo}">${icon('arrow-left')} ${returnTo === 'saved' ? 'Saved use cases' : 'Use case library'}</a>
      <div class="ka-detail"><div class="ka-detail-photo">${photo(c.sector)}${saveButton(c)}</div>
      <div>${title(esc(c.sector) + ' · Application concept', esc(c.title), esc(c.workflow))}
      <div class="ka-spec">${[
        ['Robot', c.robot],
        ['Sensing', c.sensor],
        ['Measure', c.metric],
      ]
        .map(([k, v]) => `<div><span>${k}</span>${esc(v)}</div>`)
        .join('')}</div></div></div>
      <div class="ka-columns"><div class="ka-panel"><h2>${icon('shield-check')} When to stop</h2><p>${esc(c.stop)}</p><p>Before restarting, have the responsible operator verify the physical state and reconcile any unfinished work with the task record.</p></div>
      <div class="ka-panel"><h2>${icon('flask-conical')} Design a pilot</h2><p>Record a manual baseline for “${esc(c.metric)}”. Replay representative inputs, then remove a sensor reading. Count stops, incorrect completions, and human interventions separately.</p>${link('courses', 'Study the simulation workflow', 'arrow-right', 'ka-source')}</div></div>
      <p class="ka-note">This proposed task shares an operating pattern with other ${esc(c.group.toLowerCase())} tasks. The image illustrates the sector. ${link('research', 'See documented deployments', 'arrow-right', 'ka-source')}</p><h2>More in ${esc(c.sector)}</h2><div class="ka-related">${related.map((x) => link('application/' + x.id, esc(x.title), 'arrow-up-right', 'ka-item')).join('')}</div>`;
  }
  function profile(p) {
    return `<article class="ka-panel"><div class="ka-status">${esc(p.region)} · ${esc(p.sector)} · ${esc(p.status)}</div><h3>${esc(p.name)}</h3><p>${esc(p.description)}</p><p><strong>Design lesson</strong> · ${esc(p.lesson)}</p>${source(p.url, p.source)}</article>`;
  }
  function research() {
    const match = (p) =>
      id === 'china' ? p.region === 'China' : id === 'global' ? p.region !== 'China' : true;
    return `${title('Field research · 2026', 'Robotics in the field', 'Compare operator reports, trials, products, and research demonstrations. Each profile links to the evidence behind it.')}
      <div class="ka-row ka-reports">${link('report', 'Read the full report')}${packLink()}</div><div class="ka-insight"><div>${photo('Automotive')}</div><div><h2>China’s factory advantage</h2><p>China installed about 354,000 industrial robots in 2025, or 59% of global installations. Local manufacturers supplied 55% of those units. These figures cover industrial robots broadly.</p><p>Look beyond the humanoid trials. Component suppliers in Shenzhen, training facilities in Beijing, and automated ports show how different parts of the industry develop together.</p>${source('https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally', 'IFR · World Robotics 2026')}</div></div>
      <div class="ka-bar"><div class="ka-chips">${[
        ['all', 'All profiles'],
        ['china', 'China'],
        ['global', 'Rest of world'],
      ]
        .map(([v, s]) => `<a href="#/research/${v}" aria-pressed="${(id || 'all') === v}">${s}</a>`)
        .join(
          '',
        )}</div><label class="ka-search">${icon('search')}<input id="ka-research" type="search" placeholder="Search profiles..." aria-label="Search research"></label></div>
      <div class="ka-profiles">${profiles.filter(match).map(profile).join('')}</div><p id="ka-none" hidden>No matching profiles. Try another name, sector, or technology.</p>`;
  }
  function guide() {
    const warehouse = id === '1';
    const steps = warehouse
      ? [
          [
            'Receive the order',
            'The warehouse system issues a single transfer ID for a tote, a pickup station, and a destination. Repeated messages refer to the same job.',
          ],
          [
            'Reserve the handoff',
            'The fleet controller reserves the dock. The mobile base reports its position and a second sensor confirms the tote is inside the pickup zone.',
          ],
          [
            'Transfer the load',
            'After the base is stationary, the manipulator checks tote alignment. It lifts only after confirming a grip. If the conveyor is blocked, it waits in a validated holding state.',
          ],
          [
            'Reconcile custody',
            'The receiving scanner checks the tote ID. If the scan is missing, keep the job open and inspect the destination before retrying. A lost acknowledgement can otherwise cause a duplicate transfer.',
          ],
        ]
      : [
          [
            'Choose the right body',
            'Start with the workstation. A fixed arm can excel at one repeated reach. A humanoid may earn its extra complexity if several stations use human-height fixtures, narrow passages, and existing tools. Compare uptime and accepted parts per staffed hour.',
          ],
          [
            'Sense the part',
            'Cameras locate the tote rim relative to the hands. Joint encoders report posture. Force measurements help confirm contact. A hidden rim or stale camera frame should postpone the grasp.',
          ],
          [
            'Plan within limits',
            'A learned model can propose a grasp. A separate controller checks reach, joint limits, obstacles, balance and site permissions. Independent protective equipment must still be able to stop motion.',
          ],
          [
            'Move and verify',
            'Shift weight before reaching. Confirm grip before lifting. Move the load close to the torso and check the receiving fixture before releasing. The destination sensor confirms delivery separately from the motion command.',
          ],
          [
            'Handle the exception',
            'If the grip slips, the local controller follows its validated response for the load. A person reviews the cause and confirms custody. Restart from a known state and record the intervention against the task.',
          ],
        ];
    return `<a class="ka-back" href="#/explore">${icon('arrow-left')} Explore</a><div class="ka-detail"><div>${title('Field guide · ' + steps.length + ' steps', slides[Number(warehouse)][0], slides[Number(warehouse)][1])}${link('lab', 'Try the transfer lab')}</div><div class="ka-detail-photo">${photo(warehouse ? 'Logistics' : 'Humanoids')}</div></div>
      <div class="ka-reading"><h2>One job, step by step</h2><p>This example describes a proposed operating sequence. The companies below document related work.</p>${steps.map(([h, p], i) => `<section><span>0${i + 1}</span><div><h3>${h}</h3><p>${p}</p></div></section>`).join('')}<h2>What would you test?</h2><p>Remove the destination confirmation after the robot has released the tote. Should the system repeat the task?</p><details><summary>Check your reasoning</summary><p>Hold the job for reconciliation. The tote may already be at the destination. Require independent confirmation before authorizing another move.</p></details></div>
      <div class="ka-columns">${profiles
        .filter((p) =>
          [warehouse ? 'Geek+ × Vipshop' : 'Figure AI', 'Agility Robotics'].includes(p.name),
        )
        .map(profile)
        .join('')}</div>`;
  }
  function courses() {
    return `${title('Guided learning', 'From ROS 2 to deployment', 'Start with a simulated object, connect sensors and controllers, then test how a robot handles uncertainty. Use the original studio for fundamentals and project work.')}
    <div class="ka-row">${link('home', 'Learning dashboard')}${link('learn', '61 lessons', 'book-open', 'ka-button ka-ghost')}${link('build', '20 projects', 'boxes', 'ka-button ka-ghost')}${link('code', 'Code editor', 'arrow-up-right', 'ka-button ka-ghost')}${link('atlas', 'Hardware', 'cpu', 'ka-button ka-ghost')}${packLink()}</div>
    <div class="ka-bar"><h2>ROS 2 &amp; Gazebo</h2><span id="ka-progress">${done.size} / ${lessons.length} complete</span></div>
    <div class="ka-lessons">${lessons
      .map(
        (
          l,
          i,
        ) => `<details ${i === lessons.findIndex((_, j) => !done.has(j)) ? 'open' : ''}><summary><span>${String(i + 1).padStart(2, '0')}</span>${esc(l.title)}<small>${esc(l.level)}</small>${icon('chevron-down')}</summary>
    <div><p>${esc(l.concept)}</p><h3>Try it</h3><p>${esc(l.exercise)}</p><h3>Check your result</h3><p>${esc(l.check)}</p><div class="ka-row">${btn('lesson:' + i, 'Toggle lesson completion', done.has(i) ? 'Completed ' + icon('check') : 'Mark complete', 'ka-button ka-ghost')}${source(l.url, l.source)}</div></div></details>`,
      )
      .join('')}</div>`;
  }
  const handoff = window.KineticHandoff;
  let job;
  function logView() {
    return `<div class="ka-status">Job 018 · T42 · ${job.moves} physical transfers · ${Number(job.received)} receipts</div>
      <h3 aria-live="polite">${handoff.labels[job.state]}</h3>
      <ol>${job.events.map((note) => `<li>${esc(note)}</li>`).join('')}</ol>
      <div class="ka-row">${handoff.options[job.state].map(([key, label], i) => btn('event:' + key, label, label, i ? 'ka-button ka-ghost' : 'ka-button')).join('')}
        ${btn('event:reset', 'Start over', icon('rotate-ccw'))}</div>`;
  }
  function outlook() {
    job = handoff.initial();
    const layers = [
      [
        'Authority',
        'A software identity tells you which service sent a job. A site still needs to know who approved moving this tote, across which boundary, and until when. Revoke the permission when the job changes.',
        'SPIFFE identities',
        'https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/',
      ],
      [
        'Shared space',
        'Two fleets can plan valid routes through the same lift at the same time. Give the lift a time-limited reservation and a local controller that can reject entry if the doorway is obstructed.',
        'Open-RMF coordination',
        'https://www.openrobotics.org/blog/2022/9/22/open-rmf-capabilities-extended-in-collaboration-with-ncs',
      ],
      [
        'Physical proof',
        'A delivery acknowledgement can arrive after a network retry. Pair the job ID with independent arrival evidence. A scanner mismatch should open one investigation and suppress duplicate moves.',
        'GXO tote transfers',
        profiles.find((p) => p.name === 'Agility Robotics').url,
      ],
      [
        'Recovery capacity',
        'Reserve trained responders, charging slots and spare machines. Several robots can fail together when one lift breaks. Stop admitting work when the recovery queue exceeds a site limit.',
        'Fleet interoperability',
        'https://www.vda.de/en/press/press-releases/2026/260421_PM_VDA_5050_EN',
      ],
    ];
    return `${title('2032+ · Scenario, not a forecast', 'Who authorizes the next move?', 'Suppose AI becomes 100× better at planning. A million robots still compete for doors, power, and human attention. The missing link is a way to carry permission and proof across software, machines, and site owners.')}
      <div class="ka-columns">${layers.map(([k, v, l, u]) => `<div class="ka-panel"><h2>${k}</h2><p>${v}</p>${source(u, l)}</div>`).join('')}</div>
      <div class="ka-panel ka-exercise"><div><span class="ka-over">Interactive exercise</span><h2>Did the print reach dispatch?</h2>
      <p>A mobile robot delivers a framed print to bay B. The order system needs independent proof of delivery. Try losing the scan, then replay the job to see whether the robot moves twice.</p>
      <p>This example runs locally with simulated events.</p>${link('report', 'Read the pilot economics', 'arrow-right', 'ka-source')}</div><div id="ka-log">${logView()}</div></div>
      <div class="ka-model"><div><h2>Stress-test a fleet</h2><p>Change the assumptions to see how quickly requests for help can outgrow staffing.</p>
      ${[
        ['Fleet size', 10000, 3000000, 10000, 1000000],
        ['Jobs per robot per day', 1, 200, 1, 100],
        ['Jobs needing help (%)', 0, 2, 0.01, 0.1],
        ['Minutes per intervention', 1, 60, 1, 4],
        ['Available 8-hour shifts per day', 0, 3000, 10, 400],
      ]
        .map(
          ([l, min, max, step, v], i) =>
            `<label>${l}<output>${fmt(v)}</output><input type="range" id="ka-range${i}" min="${min}" max="${max}" step="${step}" value="${v}"></label>`,
        )
        .join('')}</div>
      <div id="ka-estimate" aria-live="polite"></div></div><p class="ka-note">Requests = robots × daily jobs × intervention rate. Required shifts = requests × minutes ÷ 480, rounded up. This optimistic lower bound ignores breaks, simultaneous failures, travel, and peak-time queues.</p>
      <div class="ka-reading"><h2>A first product for mixed fleets</h2><p>Start with warehouse operators who already use two fleets and a conveyor. Read task IDs, reservations, and destination scans in shadow mode. Flag disagreements without issuing motion commands. Compare missing totes, duplicate attempts, and recovery minutes per 1,000 transfers with a manual shift.</p><p>A paid pilot makes sense if verified savings from fewer investigations and less downtime cover integration and operating costs. Reject the idea if the existing warehouse system already reconciles exceptions or the site cannot provide independent evidence.</p>${link('guide/1', 'Walk through a handoff')}</div>`;
  }
  function estimate() {
    const [fleet, jobs, rate, min, shifts] = $$('.ka-model input').map((el) => {
      el.previousElementSibling.value = fmt(+el.value);
      return +el.value;
    });
    const requests = Math.round((fleet * jobs * rate) / 100),
      need = Math.ceil((requests * min) / 480),
      backlog = Math.max(0, requests - Math.floor((shifts * 480) / min));
    $('#ka-estimate').innerHTML =
      `<strong>${fmt(requests)}</strong>requests per day<strong>${fmt(need)}</strong>minimum shifts per day<strong>${fmt(backlog)}</strong>unresolved requests added daily`;
  }
  function lab() {
    return `${title('Simulation lab · 3D', 'Pick and place', 'Inspect the joint motion during a transfer. Pause the cycle, rotate the view, or block the destination to test the handoff.')}
      <div class="ka-station"><div id="ka-viewport"></div><aside><div class="ka-over">Workcell 01</div><h2 id="ka-phase"></h2><p id="ka-explain"></p>
        <label>Cycle position<input aria-label="Cycle position" id="ka-seek" type="range" min="0" max="1000" value="0"></label>
        <div class="ka-row"><button class="ka-button" id="ka-play"></button><button class="ka-icon" aria-label="Restart transfer" id="ka-reset">${icon('rotate-ccw')}</button></div>
        <label><input type="checkbox" id="ka-block"> Block destination</label>
        <p id="ka-fault" role="status"></p><p class="ka-note">Kinematic teaching model. Contact, motor loads, and safety systems are simplified.</p></aside></div>
      <h2>More experiments</h2><div class="ka-row">${[
        ['circuit', 'Circuits'],
        ['pid', 'Motor control'],
        ['rover', 'Rover'],
        ['arm', 'Inverse kinematics'],
        ['path', 'Path planning'],
        ['rl', 'Reinforcement learning'],
      ]
        .map(([r, t]) => link('sandbox/' + r, t, 'arrow-up-right', 'ka-button ka-ghost'))
        .join('')}</div>`;
  }
  function showFilters(all) {
    const d = $('#ka-dialog');
    d.innerHTML =
      `<div class="ka-bar"><h2>${all ? 'Choose a sector' : 'Filters'}</h2>${btn('close', 'Close', icon('x'))}</div>` +
      (all
        ? `<div class="ka-sectors">${['All sectors', ...sectors.slice().sort()].map((s) => `<button data-ka="sector:${s}" aria-pressed="${filters.sector === s}">${s}</button>`).join('')}</div>`
        : picker('Sector', 'sector', ['All sectors', ...sectors.slice().sort()], filters.sector) +
          picker('Robot type', 'robot', ['All robots', ...robots], filters.robot) +
          picker('Sort by', 'order', ['Featured', 'A–Z', 'Z–A'], filters.order) +
          `<div class="ka-row">${btn('apply', 'Apply filters', 'Apply filters', 'ka-button')}${btn('clear', 'Reset filters', 'Reset', 'ka-button ka-ghost')}</div>`);
    d.showModal();
  }
  function filterChange() {
    $('#ka-dialog').close();
    filters.limit = defaults.limit;
    $('#ka-chips').innerHTML = chipsBar();
    $('.ka-search input').value = filters.q;
    results();
  }
  function handle(e) {
    const b = e.target.closest('[data-ka]');
    if (e.target.closest('.ka-card a') && $('#ka-results')) listY = scrollY;
    if (!b) return;
    const [k, v] = b.dataset.ka.split(':');
    switch (k) {
      case 'event':
        job = v === 'reset' ? handoff.initial() : handoff.apply(job, v);
        $('#ka-log').innerHTML = logView();
        break;
      case 'pack': {
        const bytes = Uint8Array.from(atob(window.KINETIC_CONTENT.fieldGuide.bundle), (c) =>
          c.charCodeAt(0),
        );
        download('kinetic-labs.zip', bytes, 'application/zip');
        break;
      }
      case 'menu':
        $('#ka-nav').classList.toggle('open');
        b.setAttribute('aria-expanded', $('#ka-nav').classList.contains('open'));
        break;
      case 'slide':
      case 'prev':
      case 'next':
        slide =
          k === 'slide' ? Number(v) : (slide + (k === 'prev' ? -1 : 1) + slides.length) % slides.length;
        $('#ka-feature').innerHTML = hero();
        $(`[data-ka="${b.dataset.ka}"]`).focus({ preventScroll: true });
        break;
      case 'save': {
        if (saved.has(v)) saved.delete(v);
        else saved.add(v);
        persist();
        $('#ka-count').textContent = saved.size || '';
        if (page === 'saved') results();
        else b.outerHTML = saveButton(apps.find((c) => c.id === v));
        break;
      }
      case 'more':
        filters.limit += 24;
        results();
        break;
      case 'grid':
      case 'list':
        layout = k;
        results();
        break;
      case 'sectors':
      case 'filters':
        showFilters(k === 'sectors');
        break;
      case 'close':
        $('#ka-dialog').close();
        break;
      case 'sector':
        filters.sector = v;
        filterChange();
        break;
      case 'clear':
        filters = { ...defaults };
        filterChange();
        break;
      case 'apply':
        for (const name of ['sector', 'robot', 'order']) filters[name] = $('#ka-' + name).value;
        filterChange();
        break;
      case 'lesson':
        if (done.has(+v)) done.delete(+v);
        else done.add(+v);
        persist();
        b.innerHTML = done.has(+v) ? 'Completed ' + icon('check') : 'Mark complete';
        $('#ka-progress').textContent = done.size + ' / ' + lessons.length + ' complete';
        break;
    }
  }
  function report() {
    return `<div class="ka-bar"><a class="ka-source" href="#/research">${icon('arrow-left')} Research</a>${packLink()}</div>
    <article class="ka-report">${window.KINETIC_CONTENT.fieldGuide.report}</article>`;
  }
  function packLink() {
    return btn(
      'pack',
      'Download native labs and report',
      icon('download', 17) + 'Native labs &amp; report · ZIP',
      'ka-button ka-ghost',
    );
  }
  let lastPage,
    listY = 0,
    returnTo = 'explore';
  function mount(opts) {
    ({ esc, toast, download } = opts);
    [page, id] = opts.route;
    abort = new AbortController();
    const { signal } = abort;
    if (
      (page === 'saved' && lastPage !== 'application') ||
      (lastPage === 'saved' && page !== 'application')
    )
      filters = { ...defaults };
    if (page === 'application' && ['explore', 'saved'].includes(lastPage)) returnTo = lastPage;
    const restore = lastPage === 'application' && page === returnTo;
    lastPage = page;
    document.title = pages[page] + ' | Kinetic Robotics Studio';
    $('#header').innerHTML = header(opts.name);
    $('#app').innerHTML =
      `<div class="ka-main">${{ explore: catalog, saved: catalog, application, guide, courses, research, lab, outlook, report }[page]()}
      <footer class="ka-footer"><span>Kinetic Robotics Studio · Illustrative imagery and educational models</span>${link('home', 'Learning dashboard', 'arrow-up-right', 'ka-source')}</footer></div><dialog id="ka-dialog" aria-label="Library options"></dialog>`;
    if ($('#ka-results')) {
      results();
      if (restore)
        requestAnimationFrame(() => {
          if (!signal.aborted) window.scrollTo({ top: listY, behavior: 'instant' });
        });
    }
    if (page === 'outlook') estimate();
    if (page === 'lab') drawLab = window.kineticWorkcell(opts.reduced(), icon);
    document.addEventListener('click', handle, { signal });
    document.addEventListener(
      'input',
      (e) => {
        if (e.target.matches('#ka-research')) {
          const term = e.target.value.trim().toLowerCase();
          const list = $$('.ka-profiles article');
          list.forEach((el) => (el.hidden = !el.textContent.toLowerCase().includes(term)));
          $('#ka-none').hidden = list.some((el) => !el.hidden);
        } else if (e.target.matches('.ka-search input')) {
          filters.q = e.target.value;
          filters.limit = 12;
          results();
        } else if (e.target.matches('.ka-model input')) estimate();
      },
      { signal },
    );
    document.addEventListener(
      'keydown',
      (e) => {
        if (e.key === 'Escape') $('#ka-nav').classList.remove('open');
        if (
          e.key === '/' &&
          !e.target.matches('input,select,textarea') &&
          !$('#ka-dialog').open &&
          $('.ka-search input')
        ) {
          e.preventDefault();
          $('.ka-search input').focus();
        }
      },
      { signal },
    );
    return () => {
      abort.abort();
      drawLab?.();
      drawLab = null;
    };
  }
  return { handles: (view) => Object.hasOwn(pages, view), mount };
})();

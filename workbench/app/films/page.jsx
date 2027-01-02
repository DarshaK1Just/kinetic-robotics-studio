import './films.css';

export const metadata = { title: 'Kinetic | Robot films', description: 'Blender-rendered robot scenes, each with its checks and limits.' };

const films = [
  { id: 'forestry', title: 'Log loading', task: 'A driverless forwarder sets a log on its load.', stills: ['clearing', 'grab', 'bunk'],
    passed: 'Stake clearance, crane reach', open: 'No detection, hydraulics or terrain model.' },
  { id: 'orchard', title: 'Orchard picking', task: 'Takes apples from a trellised row into a bin.', stills: ['row', 'pick', 'bin'],
    passed: 'Grasp point, clears unripe fruit', open: 'No fruit detection; one frame blocked.' },
  { id: 'waterjet', title: 'Waterjet cutting', task: 'Cuts sprockets from steel plate over a water tank.', stills: ['machine', 'jet', 'parts'],
    passed: 'Path on plate, clears clamps', open: 'No cutting physics; shown 6.7 times faster.' },
  { id: 'printing', title: 'Large-format printing', task: 'Lays polymer beads on a fluted planter.', stills: ['machine', 'nozzle', 'part'],
    passed: 'Head clears the print, real time', open: 'No extrusion, cooling or warping model.' },
  { id: 'meal', title: 'Meal assistance', task: 'Scoops from a bowl and holds the spoon at mouth height.', stills: ['room', 'scoop', 'offer'],
    passed: 'Speed on assumed limit, clearance', open: 'No person, mouth detection or force limit.' },
  { id: 'haulage', title: 'Quarry haulage', task: 'Backs a driverless dumper to an edge and tips.', stills: ['road', 'tip', 'quarry'],
    passed: 'Tyres stay behind the edge', open: 'No vehicle, granular or ground model.' },
  { id: 'rubble', title: 'Rubble clearing', task: 'Moves broken concrete beside a damaged building.', stills: ['site', 'clear', 'dump'],
    passed: 'Tipping estimate, clearance', open: 'No survivor detection or debris physics.' },
  { id: 'mine', title: 'Underground loading', task: 'Loads broken rock into a driverless dumper.', stills: ['heading', 'dig', 'load'],
    passed: 'Bucket clears the dumper', open: 'No rock mechanics; the drift is invented.' },
  { id: 'cleaning', title: 'Station floor scrubbing', task: 'Scrubs a concourse and stops for a suitcase.', stills: ['arrive', 'stopped', 'detail'],
    passed: 'Stops short, clear of floor', open: 'Cleaning and detection are not simulated.' },
  { id: 'hospital', title: 'Hospital delivery', task: 'Carries a locked cabinet down a ward corridor.', stills: ['arrive', 'stopped', 'detail'],
    passed: 'Stops short on assumed braking', open: 'No sensor model; 91 mm margin is narrow.' },
  { id: 'substation', title: 'Substation rounds', task: 'Walks to a breaker gas gauge and looks up at it.', stills: ['site', 'reading', 'robot_camera'],
    passed: 'Foot contact, gauge in view', open: 'Nothing reads the dial; layout is invented.' },
  { id: 'serverroom', title: 'Server room rounds', task: 'Walks a cold aisle and checks the pressure gauge.', stills: ['site', 'reading', 'robot_camera'],
    passed: 'Foot contact, gauge in view', open: 'Nothing reads the dial; no controller.' },
  { id: 'paint', title: 'Spray painting', task: 'Sprays a crowned cabinet panel in four passes.', stills: ['booth', 'gun', 'panel'],
    passed: 'Standoff, joint limits, clearance', open: 'No film build, overspray or booth airflow.' },
  { id: 'grind', title: 'Weld grinding', task: 'Takes the raised bead off a butt weld with a flap disc.', stills: ['cell', 'grinding', 'finish'],
    passed: 'Contact geometry, clearance', open: 'No contact force or measured finish.' },
  { id: 'tending', title: 'Machine tending', task: 'Unloads a finished part from a vise and loads a blank.', stills: ['cell', 'vise', 'tray'],
    passed: 'Joint limits, clearance', open: 'Vise, fingers and door do not move.' },
  { id: 'palletise', title: 'Palletising', task: 'Stacks cartons from a conveyor onto a pallet.', stills: ['cell', 'pick', 'place'],
    passed: 'Joint limits and speed, clearance', open: 'Carton mass and vacuum grip are not modelled.' },
  { id: 'hull', title: 'Ship hull inspection', task: 'Lights fouling, weld seams and anodes under a moored ship.', stills: ['hull', 'fouling', 'vehicle'],
    passed: 'Clearance on assumed rule, camera view', open: 'No hull measurement, current or tether drag.' },
  { id: 'reef', title: 'Reef transect', task: 'Follows a laid tape over a patch reef.', stills: ['transect', 'coral', 'vehicle'],
    passed: 'Clearance on assumed rule', open: 'Coral is invented, not scanned; a fish crosses two frames.' },
  { id: 'fishfarm', title: 'Fish farm net check', task: 'Moves along a salmon pen net to a torn patch.', stills: ['pen', 'tear', 'vehicle'],
    passed: 'Clearance on assumed rule, camera view', open: 'Tear is faint in the film; nothing detects it.' },
  { id: 'roof', title: 'Roof solar survey', task: 'Flies over a panel array with one soiled and one cracked panel.', stills: ['site', 'fault', 'crack'],
    passed: 'Clearance on assumed rule, camera view', open: 'Nothing detects the faults; no thermal camera.' },
  { id: 'powerline', title: 'Power line inspection', task: 'Photographs an insulator string on a transmission tower.', stills: ['site', 'drone', 'string'],
    passed: 'Clearance on assumed rule, camera view', open: 'No electrical or wind model; not a utility distance rule.' },
  { id: 'bridge', title: 'Bridge bearing inspection', task: 'Photographs a bearing under the deck edge of a river bridge.', stills: ['site', 'drone', 'bearing'],
    passed: 'Clearance on assumed rule, camera view', open: 'No wind or satellite loss under the deck.' },
  { id: 'harvest', title: 'Greenhouse picker', task: 'Picks ripe tomatoes into a crate and leaves the green ones.', stills: ['aisle', 'pick', 'crate'],
    passed: 'Grasp, clearance to unripe fruit, view', open: 'Fruit positions are given; no vision or stem cutting.' },
  { id: 'rehab', title: 'Rehabilitation trainer', task: 'Guides a forearm cradle out to targets and back.', stills: ['session', 'cradle', 'mat'],
    passed: 'Path, speed on assumed limit, reach', open: 'No patient or force sensing; not a medical claim.' },
  { id: 'wheelchair', title: 'Wheelchair arm', task: 'Picks up a cup and holds it level at drinking height.', stills: ['grasp', 'offer', 'room'],
    passed: 'Level cup, speed on assumed limit, chair clearance', open: 'No person modelled; not a safety claim.' },
  { id: 'cobot', title: 'Collaborative arm', task: 'Drives four screws into a gearbox cover.', stills: ['drive', 'pick', 'cell'],
    passed: 'Screw position, joint and tool speed on assumed limits', open: 'No force limiting or person detection.' },
  { id: 'pipettor', title: 'Lab pipetting robot', task: 'Fills a 96-well plate eight wells at a time.', stills: ['dispense', 'aspirate', 'plate'],
    passed: 'Tip clearance in wells and over labware', open: 'No liquid physics or volume accuracy.' },
  { id: 'scara', title: 'SCARA placement', task: 'Places five chips from a tray onto a circuit board.', stills: ['place', 'board', 'cell'],
    passed: 'Placement, joint speed on assumed limits, clearance', open: 'No vision, vacuum or solder paste model.' },
  { id: 'excavator', title: 'Tracked excavator', task: 'Digs a trench, swings and dumps the soil.', stills: ['dig', 'dump', 'machine'],
    passed: 'Ram strokes, static tipping, clearances', open: 'Soil is scripted; no operator, dust or hydraulics.' },
  { id: 'humanoid', title: 'Humanoid handler', task: 'Lifts a tote, turns and sets it on a conveyor.', stills: ['squat', 'place', 'hall'],
    passed: 'Static balance, hands on handles, clearances', open: 'No dynamics or grip force; masses are assumed.' },
  { id: 'cnc', title: 'Gantry mill', task: 'Clears a pocket in an aluminium plate.', stills: ['cutting', 'gantry', 'machine'],
    passed: 'Toolpath inside pocket, clamp and spindle clearance', open: 'Runs faster than real; identical chips, no cutting physics.' },
  { id: 'quadruped', title: 'Four-legged inspector', task: 'Steps over a hose and reads a pressure gauge.', stills: ['walk', 'step', 'robot_camera'],
    passed: 'Foot clearance, knee range, gauge view', open: 'Balance is not simulated; body shells are smooth.' },
  { id: 'delta', title: 'Delta picker', task: 'Lifts red and blue packets off a moving belt.', stills: ['pick', 'cell', 'above'],
    passed: 'Pick accuracy, linkage, joint speed on assumed limits', open: 'Identical packets; no vision or vacuum model.' },
  { id: 'surgical', title: 'Surgical system', task: 'Passes a ring between instruments on a training phantom.', stills: ['theatre', 'handover', 'ports'],
    passed: 'Arm and shaft clearance, ring placement, camera view', open: 'Plain arm covers and an empty theatre; no patient or tissue.' },
  { id: 'pharma', title: 'Vial filling', task: 'Fills vials from the bottom up and seats stoppers.', stills: ['needles', 'line', 'isolator'],
    passed: 'Needle clearance, arm joint speed, camera view', open: 'Spotless and evenly lit; no fluid or airflow simulation.' },
  { id: 'amr', title: 'Warehouse robot', task: 'Carries a shelving unit and stops for a fallen carton.', stills: ['aisle', 'robot', 'stopped'],
    passed: 'Stopping distance, rack clearance, camera view', open: 'Cartons look identical; no safety scanner is simulated.' },
  { id: 'drone', title: 'Inspection drone', task: 'Photographs the worn edge of a wind turbine blade.', stills: ['wide', 'close', 'drone_camera'],
    passed: 'Rotor clearance, drone visibility', open: 'Flat ground, spotless airframe; flight is scripted.' },
  { id: 'rov', title: 'Underwater robot', task: 'Takes a corrosion-protection reading on a subsea pipeline.', stills: ['side', 'contact', 'wide'],
    passed: 'Arm limits, probe accuracy, clearance', open: 'Rocks look flat; thrust and buoyancy are not simulated.' },
  { id: 'weeder', title: 'Weeding robot', task: 'Cuts weeds with sliding knives around lettuce.', stills: ['wide', 'macro', 'under'],
    passed: 'Knife-to-stem distance, wheel contact', open: 'Plants repeat; tool arms pass inside the outer leaves.' },
  { id: 'solar', title: 'Solar panel cleaner', task: 'Dry-brushes a dusty panel row in the desert.', stills: ['wide', 'medium', 'macro'],
    passed: 'Wheel contact, brush contact, camera view', open: 'Smooth ground, boxy housings, thin dust.' },
  { id: 'weld', title: 'Welding robot', task: 'Welds a seam on a box girder.', stills: ['wide', 'medium', 'macro'],
    passed: 'Torch path, collisions, static supports', open: 'Sparks and surfaces still read as computer graphics.' },
];

export default function Films() {
  return (
    <main className="films">
      <a href="./">← Kinetic Robotics Studio</a>
      <h1>Robot films</h1>
      <p className="lead">
        Forty-one scenes rendered in Blender. They are visualisations with scripted motion, not footage of real machines, and none yet passes our
        photorealism check.
      </p>
      {films.map((f) => (
        <section key={f.id}>
          <h2>{f.title}</h2>
          <p>{f.task}</p>
          <video src={`./films-media/${f.id}.mp4`} poster={`./films-media/${f.id}-${f.stills[0]}.jpg`} autoPlay muted loop playsInline controls preload="metadata" />
          <div className="stills">
            {f.stills.map((s) => (
              <a key={s} href={`./films-media/${f.id}-${s}.jpg`}>
                <img src={`./films-media/${f.id}-${s}.jpg`} alt={`${f.title}, ${s.replace('_', ' ')} view`} loading="lazy" />
              </a>
            ))}
          </div>
          <dl>
            <dt>Checked</dt>
            <dd>{f.passed}</dd>
            <dt>Not there yet</dt>
            <dd>{f.open}</dd>
          </dl>
        </section>
      ))}
    </main>
  );
}

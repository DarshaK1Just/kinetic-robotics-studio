# Studio: application-aware production for one benchmark at a time

| File | Job | Reused by the next application |
|---|---|---|
| `geo.py` | Parts in metres with UVs, bevels, lofted castings, bolts, hoses | As is |
| `materials.py` | Scanned CC0 surfaces, layered paint and metal, web stand-ins | As is |
| `kinematics.py` | Arm dimensions, limits, IK, timed task cycle | New spec and cycle per machine |
| `robot.py` | Arm model on its joints, moving conduit | Arm applications only |
| `cell.py` | Hall, fencing, fixture, dressing | `hall`, `fence`, `curtain` reusable |
| `fx.py` | Arc, bead, stain, spatter, sparks, fume (pure functions of time) | Welding only |
| `weld.py` | Lighting presets, shots, camera move, rendering | Pattern to split out when a second benchmark starts |
| `qa.py` | Joint, singularity, collision, support and camera checks | Needs the welding names generalised |
| `solar.py` | Second benchmark: PV row, cleaning robot, desert, its own checks | Pattern for field machines |
| `weeder.py` | Third benchmark: lettuce beds, hoeing machine, its own checks | Transplanting and scouting scenes |
| `rov.py` | Fourth benchmark: underwater vehicle, pipeline, water volume, its own checks | Other underwater scenes |
| `drone.py` | Fifth benchmark: six-rotor, wind turbine, farm landscape, its own checks | Other drone scenes |
| `amr.py` | Sixth benchmark: warehouse robot, racking, braking and clearance checks | Other warehouse scenes |
| `pharma.py` | Seventh benchmark: vial filling isolator, SCARA stoppering | Pharma and lab scenes |
| `surgical.py` | Eighth benchmark: three-arm system, ports, training phantom | Other theatre scenes |
| `delta.py` | Ninth benchmark: delta picker on a moving belt | Packing scenes |
| `quadruped.py` | Tenth benchmark: four-legged gait in a pipe plant | Other legged scenes |
| `stage.py` | Shared base for the later benchmarks | Every new scene |
| `cnc.py` | Eleventh benchmark: gantry milling with material removal | Machining scenes |
| `humanoid.py` | Twelfth benchmark: humanoid lifting and placing a tote | Humanoid scenes |
| `excavator.py` | Thirteenth benchmark: tracked excavator digging and dumping | Earthmoving scenes |
| `scara.py` | Fourteenth benchmark: SCARA placing chips on a board | Electronics scenes |
| `pipettor.py` | Fifteenth benchmark: Cartesian pipetting into a well plate | Lab scenes |
| `cobot.py` | Sixteenth benchmark: collaborative arm screwdriving | Assembly scenes |
| `wheelchair.py` | Seventeenth benchmark: wheelchair-mounted arm fetching a cup | Care scenes |
| `rehab.py` | Eighteenth benchmark: tabletop arm rehabilitation device | Rehabilitation scenes |
| `harvest.py` | Nineteenth benchmark: greenhouse tomato picker | Harvest and crop scenes |
| `flight.py` | Bridge bearing, power line and roof solar inspection flights with the drone | Inspection scenes |
| `dive.py` | Fish farm net, reef transect and ship hull dives with the underwater vehicle | Underwater scenes |
| `handling.py` | Palletising, machine tending, weld grinding and spray painting with the six-axis arm | Arm application scenes |
| `patrol.py` | Server room and substation rounds with the quadruped; hospital delivery and floor scrubbing on the mobile base | Patrol and service scenes |
| `heavy.py` | Underground loading and rubble clearing with the excavator; quarry haulage with a driverless dumper | Heavy machine scenes |
| `meal.py` | Meal assistance with the wheelchair arm | Assistive scene |
| `gantry.py` | Large-format printing and waterjet cutting | Gantry machine scenes |
| `grove.py` | Orchard picking and log loading | Crop and timber scenes |
| `export.py`, `viewer.html` | Web GLB and parity and frame-rate page | Mostly as is |

Honest state: this is modular, not yet generic. `weld.py`, `qa.py` and `export.py` still assume the welding scene.

    python3 workbench/tools/studio/fetch_assets.py          # CC0 textures, 240 MB
    blender -b -P workbench/tools/studio/weld.py -- stills <dir>
    blender -b -P workbench/tools/studio/weld.py -- motion <dir>
    blender -b -P workbench/tools/studio/qa.py -- report.json
    blender -b -P workbench/tools/studio/export.py -- research_notes/bench/web
    python3 -m http.server 8791   # then open /workbench/tools/studio/viewer.html
    blender -b -P workbench/tools/studio/solar.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/weeder.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/rov.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/drone.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/amr.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/pharma.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/surgical.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/delta.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/quadruped.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/cnc.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/humanoid.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/excavator.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/scara.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/pipettor.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/cobot.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/wheelchair.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/rehab.py -- stills <dir>   # also motion, qa
    blender -b -P workbench/tools/studio/harvest.py -- stills <dir>   # also motion, qa
    SCENE=bridge blender -b -P workbench/tools/studio/flight.py -- stills <dir>   # or powerline, roof; also motion, qa
    SCENE=fishfarm blender -b -P workbench/tools/studio/dive.py -- stills <dir>   # or reef, hull; also motion, qa
    SCENE=palletise blender -b -P workbench/tools/studio/handling.py -- stills <dir>   # or tending, grind, paint; also motion, qa
    SCENE=serverroom blender -b -P workbench/tools/studio/patrol.py -- stills <dir>   # or substation, hospital, cleaning; also motion, qa
    SCENE=mine blender -b -P workbench/tools/studio/heavy.py -- stills <dir>   # or rubble, haulage; also motion, qa
    blender -b -P workbench/tools/studio/meal.py -- stills <dir>
    SCENE=printing blender -b -P workbench/tools/studio/gantry.py -- stills <dir>   # or waterjet
    SCENE=orchard blender -b -P workbench/tools/studio/grove.py -- stills <dir>     # or forestry

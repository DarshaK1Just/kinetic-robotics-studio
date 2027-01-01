# Film bible

One scene design for each of 151 workflows, covering 3,001 use cases.

## Film grammar (8 seconds)

| Beat | Seconds | Purpose |
|---|---|---|
| Establish | 0-2 | Where are we: drop or reveal |
| Approach | 2-3.5 | Which machine, which part |
| Proof | 3.5-6 | The work itself, in macro, with its physical effect |
| Result | 6-8 | The finished part and the scale of the site |

Rules: one subject per shot; light motivated by the process; camera moves a real rig could make;
effects only where physics would produce them; no gore, no real brands or faces.

## Camera by robot type

| Robot | Move sequence |
|---|---|
| Arm | Dolly in, macro on the tool, side track, crane out |
| Gantry | Top-down reveal, macro on the head, travel with the axis, low hero |
| Mobile robot | Drone drop, floor-level follow, front three-quarter, high pull-back |
| Field robot | Aerial establish, wheel-level pass, implement close-up, aerial exit |
| Drone | Ground lift-off, chase, inspection close-up, wide orbit |
| Quadruped | Low walk-in, paw and terrain macro, sensor close-up, wide hold |
| Underwater robot | Surface-to-depth descent, follow in light beam, macro, fade to blue |
| Humanoid | Feet to face tilt, hands close-up, over-shoulder, wide |
| Assisted device | Eye-level approach, hands close-up, calm side view, wide with person-scale |

## Effects library

| Effect | Method | Render cost |
|---|---|---|
| Sparks and spatter | Ballistic particles with bounce and cooling colour (built, see film.py) | Low |
| Fume, smoke, steam | Noise volume for wisps; Mantaflow gas where it must curl round objects | High |
| Shielding gas | Invisible in reality: show fume and arc behaviour, or a labelled diagram overlay | None |
| Dust and snow-like particles | Geometry nodes point clouds with wind | Low to medium |
| Liquids and molten metal | Mantaflow liquid, baked once | High |
| Underwater | Volume absorption, caustic light textures, drifting particles | High |
| Cloth | Cloth simulation, baked | Medium |
| Soft shadows and contact | Path tracing gives these without extra work | Included |

## How each use case differs

A workflow shares one set, lighting and camera plan. Each of its use cases changes the part being
worked on, the proof-shot action and the on-screen title. That needs a part model per use case,
which is modelling work that does not exist yet.

## Render budget (measured: about 22 s a frame at 1080p on this laptop)

| Scope | Frames | Non-stop rendering |
|---|---|---|
| One 8 s film | 192 | about 70 minutes |
| 9 robot-type showcases | 1,728 | about 11 hours |
| 30 industry films | 5,760 | about 1.5 days |
| 151 workflow films | 28,992 | about 7 days |
| 3,001 use-case films | 576,192 | about 147 days |

Heavy volumes and liquids would take longer than this. Modelling time is not included.

## Workflows


### Manufacturing

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Welded assemblies | Arm | 20 | Curtained weld bay, dim, arc as key light | Macro on the molten pool, then track back along the cooling bead | Sparks, spatter, fume, heat glow |
| Press-fit assembly | Arm | 20 | Bright assembly line, overhead softboxes | Side macro as the pin seats flush; force readout | Oil film glint, seating jolt |
| Line replenishment | Mobile robot | 20 | Factory aisle at shift change | Low follow shot beside the tote carrier | Floor reflections, safety light sweep |
| Adhesive application | Gantry | 20 | Clean glazing station, raking light | Nozzle macro laying a continuous bead | Viscous adhesive bead, wet highlight |
| Factory inspection rounds | Quadruped | 20 | Night plant, sodium and blue practicals | Dog's-eye walk to a gauge, rack focus | Steam leak, torch beam in haze |

### Electronics

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Board population | Gantry | 20 | ESD clean room, cool white | Extreme macro of a part landing on paste | Paste squash, vision-flash |
| Selective soldering | Arm | 20 | Solder cell, warm accent on the joint | Macro of the solder wetting the pin | Liquid metal meniscus, flux smoke |
| Device integration | Arm | 20 | Bench cell, soft white | Top-down insertion of a ribbon connector | Connector snap, LED power-on |
| Electrical test handling | Gantry | 20 | Test rack aisle, dark with status LEDs | Probe pins descending in unison | Screen glow, pass and fail light |
| Electronics recovery | Arm | 20 | Recovery bench under a work lamp | Screws lifting, board freed from housing | Dust motes, magnet pickup |

### Automotive

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Body framing | Gantry | 20 | Body shop, high bay | Crane view of roof skin lowering onto frame | Weld sparks at stations, shadow sweep |
| Paint and coatings | Arm | 20 | Paint booth, white with long strip lights | Reflections rolling over wet paint as the gun passes | Atomised paint mist, gloss build-up |
| Chassis assembly | Arm | 20 | Marriage station, underbody light | Rise from floor level as the chassis meets the body | Tool torque pulses |
| Electric drive production | Arm | 20 | E-drive clean line, copper accents | Orbit around a stator as windings seat | Copper glint, press motion |
| Final vehicle checks | Mobile robot | 20 | Inspection tunnel of light bars | Glide through arches, reflections reveal a dent | Structured light stripes |

### Textiles

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Spinning and winding | Mobile robot | 20 | Spinning hall, long perspective | Dolly along hundreds of spindles | Spinning blur, lint in light shafts |
| Fabric cutting | Gantry | 20 | Cutting room, overhead diffused | Top-down blade tracing a pattern | Fabric edge parting, vacuum pull |
| Sewing assistance | Assisted device | 20 | Sewing station, warm lamp | Macro of needle and stitch line | Thread motion, cloth ripple |
| Fabric grading | Gantry | 20 | Backlit grading table | Fabric streaming under a scan line | Defect highlight |
| Garment finishing | Arm | 20 | Finishing room with steam | Press lifting through a steam cloud | Volumetric steam |

### Food processing

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Produce grading | Gantry | 20 | Packhouse, fresh cool light | Fruit rolling, camera picks the bruised one | Water droplets, air-jet reject |
| Bakery handling | Arm | 20 | Bakery, golden oven light | Loaves leaving the oven on a peel | Heat shimmer, flour dust |
| Measured dispensing | Gantry | 20 | Dosing line, stainless | Macro pour stopping exactly at the mark | Granular or liquid flow |
| End-of-line packing | Arm | 20 | Packing end, high contrast | Arm building a pallet in speed ramp | Carton settle, stretch wrap |
| Hygiene support | Mobile robot | 20 | Wet-floor food hall at night | Low tracking behind the scrubber | Foam, water trail reflections |

### Aerospace

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Composite layup | Gantry | 20 | Autoclave hall, carbon black and white | Tow laid in bands, light raking the weave | Carbon fibre anisotropy |
| Hole preparation | Arm | 20 | Wing jig | Drill entry macro, swarf curling away | Metal chips, coolant mist |
| Airframe inspection | Drone | 20 | Open hangar at dawn | Drone circles the fuselage, scan cone visible | Dust in sun shafts |
| Non-destructive testing | Gantry | 20 | Test bay, dim | Probe gliding on couplant with a live trace | Gel film, signal overlay |
| Cabin production | Arm | 20 | Cabin mock-up | Push through the cabin as a panel clicks in | Soft window light |

### Shipbuilding

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Hull fabrication | Gantry | 20 | Steel yard hall | Gantry cutting plate, wide and low | Plasma sparks, molten dross |
| Hull maintenance | Underwater robot | 20 | Green-blue dry dock water | Vehicle brushes fouling, clean steel appears | Silt cloud, bubbles, light shafts |
| Coating preparation | Arm | 20 | Blast shed | Grit jet stripping to bright metal | Abrasive spray, dust cloud |
| Shipyard logistics | Mobile robot | 20 | Shipyard at golden hour | Aerial drop to a transporter carrying a block | Long shadows, gulls far off |
| Enclosed-space surveys | Quadruped | 20 | Tank interior, single headlamp | Follow the robot through a manhole | Drips, beam in humid air |

### Metalworking

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Machine tending | Arm | 20 | Machine shop | Arm loads a chuck as the door closes | Coolant spray, chips |
| Sheet forming | Arm | 20 | Press brake bay | Side view of the sheet folding to angle | Spring-back, dust ring |
| Surface finishing | Arm | 20 | Grinding booth | Macro on belt contact, finish brightening | Orange grinding sparks |
| Foundry handling | Gantry | 20 | Foundry, fire-lit | Ladle pour into moulds | Molten metal, embers, heat haze |
| Dimensional metrology | Gantry | 20 | Metrology lab, neutral | Probe touches points over a part | Point-cloud overlay |

### Plastics

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Injection mould unloading | Gantry | 20 | Moulding hall | Mould opens, part lifted while warm | Faint vapour |
| Insert moulding | Arm | 20 | Insert station | Brass inserts placed into the tool | Micro alignment |
| Plastic trimming | Arm | 20 | Trim cell | Blade following a gate line | Thin curls of polymer |
| Polymer sorting | Gantry | 20 | Sorting belt, industrial | Flakes flying, air jets splitting streams | Particle streams, jet puffs |
| Plastic joining | Arm | 20 | Joining cell | Ultrasonic horn press, seam closing | Micro vibration, melt line |

### Printing

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Press feeding | Gantry | 20 | Press room, CMYK accents | Sheets feeding in perfect rhythm | Paper flutter, blur |
| Large-format finishing | Gantry | 20 | Finishing table | Knife cutting a printed banner | Offcut peel |
| Print quality inspection | Gantry | 20 | Colour-checked inspection booth | Loupe view of registration marks | Dot pattern, defect box |
| Binding and folding | Arm | 20 | Bindery | Signatures folding and stacking | Paper snap, glue line |
| Custom print fulfilment | Arm | 20 | Print-on-demand cell | Arm turns a personalised product to camera | Confetti of offcuts |

### Logistics

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Warehouse replenishment | Mobile robot | 20 | Tall warehouse aisles | Drone-like drop between racks to the robot | Dust in skylight beams |
| Trailer and dock handling | Arm | 20 | Dock doors opening to daylight | Boxes unloaded, view from inside trailer | Exposure bloom at doorway |
| Inventory verification | Drone | 20 | Dark aisle, drone lamp | Vertical climb reading labels | Rotor wash on film wrap |
| Yard operations | Field robot | 20 | Yard under floodlights, wet | Crane up from wheels to the whole yard | Rain, headlight cones |
| Local delivery | Mobile robot | 20 | Neighbourhood street, dusk | Kerb-height follow to a doorstep | Puddle reflections, window lights |

### Construction

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Progress capture | Quadruped | 20 | Concrete floor under construction | Walk through columns, scan builds over reality | Dust, point-cloud sweep |
| Layout and marking | Mobile robot | 20 | Bare slab, low sun | Overhead of lines being printed to plan | Wet ink, plan overlay |
| Earthworks | Field robot | 20 | Open cut site | Bucket bite at ground level, then aerial | Soil clods, dust plume |
| Surface finishing | Arm | 20 | Interior shell | Trowel arm leaving a mirror finish | Plaster texture change |
| Structural surveys | Drone | 20 | Bridge or tower face | Rise up the structure, crack found in macro | Wind sway, crack highlight |

### Agriculture

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Crop scouting | Drone | 20 | Fields at sunrise | Top-down rows turning into a health map | Dew, mist, map overlay |
| Selective harvesting | Arm | 20 | Orchard, dappled light | Gripper twisting one ripe fruit free | Leaf motion, translucency |
| Precision field work | Field robot | 20 | Broad field | Implement weeding between crops, macro to wide | Soil spray, crop sway |
| Dairy and livestock support | Mobile robot | 20 | Open dairy barn | Feed pushed as cows watch | Breath vapour, straw |
| Nursery automation | Gantry | 20 | Glasshouse | Pots rearranged in a wave | Mist irrigation, rainbow edge |

### Energy

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Solar farm operations | Field robot | 20 | Solar park at dusk | Glide along rows with sky reflected | Brush dust, panel mirror |
| Wind turbine inspection | Drone | 20 | Offshore turbines in haze | Spiral up a tower to a blade edge | Cloud layers, sea spray |
| Power plant rounds | Quadruped | 20 | Boiler house | Dog climbs grating, thermal view switches in | Steam, heat map |
| Subsea energy assets | Underwater robot | 20 | Deep blue pipeline | Lights pick out a flange from darkness | Marine snow, bubbles |
| Battery manufacturing | Gantry | 20 | Dry room, white and blue | Electrode stacking in macro | Static sheen, foil |

### Mining

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Mine haulage | Field robot | 20 | Open-pit mine | Aerial over switchbacks, haul truck close pass | Dust wall, scale |
| Underground mapping | Drone | 20 | Unlit tunnel | Drone lamp revealing rock as it maps | Lidar points, dust |
| Conveyor and mill checks | Quadruped | 20 | Crusher house | Walk beside the moving belt | Rock fragments, dust |
| Core and sample handling | Arm | 20 | Core shed | Core tray laid out and scanned | Wet rock sheen |
| Land rehabilitation | Field robot | 20 | Rehabilitated slope | Seeder crossing bare ground, green time-lapse | Seed scatter |

### Maritime

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Hull inspection | Underwater robot | 20 | Hull underwater | Torchlight along the weld seam | Particles, fouling detail |
| Port container movement | Field robot | 20 | Container port at night | Top-down stack grid, box lifted | Sodium light, sea fog |
| Hydrographic surveying | Field robot | 20 | Open water, survey craft | Split view above and below the waterline | Wake, sonar fan |
| Aquaculture support | Underwater robot | 20 | Fish pen | Orbit inside a school of fish | Caustics, schooling motion |
| Shipyard maintenance | Arm | 20 | Dry dock | Arm preparing a huge propeller | Polish sparks |

### Rail

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Track geometry | Field robot | 20 | Track at dawn | Rail-height run with lasers on the rail head | Frost, laser lines |
| Rolling stock inspection | Mobile robot | 20 | Depot pit | Travel under a train | Oil sheen, lamp flare |
| Station services | Mobile robot | 20 | Station concourse | Glide through soft-blurred crowd shapes | Skylight beams |
| Right-of-way surveys | Drone | 20 | Line through hills | Follow the corridor from above | Terrain, vegetation |
| Depot overhaul | Arm | 20 | Overhaul hall | Bogie turned and serviced | Degreaser mist |

### Aviation

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Aircraft exterior checks | Drone | 20 | Apron at blue hour | Drone passes along wing and engine | Runway lights bokeh |
| Baggage movement | Mobile robot | 20 | Baggage hall | Ride with the cart through the sorter | Belt rhythm |
| Airfield upkeep | Field robot | 20 | Airfield | Sweeper line with an aircraft beyond | Heat haze |
| Aerostructure fabrication | Gantry | 20 | Fastening gantry | Row of rivets set one after another | Rivet flash |
| Cabin turnaround | Assisted device | 20 | Cabin at turnaround | Aisle push as seats are reset | Window light shift |

### Environment

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Forest monitoring | Drone | 20 | Forest canopy | Break through mist above trees | Volumetric rays, birds |
| Water quality mapping | Field robot | 20 | Lake at morning | Boat trace drawing a quality map | Ripples, reflection |
| Waste recovery | Arm | 20 | Sorting hall | Gripper picks one bottle from a moving pile | Debris physics |
| Shoreline restoration | Field robot | 20 | Beach | Machine sifting sand, clean strip behind | Sand particles, surf |
| Marine habitat surveys | Underwater robot | 20 | Reef | Slow drift over coral | Caustics, fish, colour falloff |

### Utilities

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Water main inspection | Field robot | 20 | Inside a water pipe | Crawler light down the bore to a defect | Wet walls, sediment |
| Electricity network patrols | Drone | 20 | Power lines over countryside | Fly along conductors to an insulator | Corona highlight, haze |
| Sewer and drainage surveys | Mobile robot | 20 | Sewer tunnel | Headlamp and sonar profile | Water flow, drips |
| Substation rounds | Quadruped | 20 | Substation at night | Thermal switch on a hot connector | Fog, thermal palette |
| District heating maintenance | Mobile robot | 20 | Service duct | Crawl beside insulated pipes | Warm vapour |

### Healthcare

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Clinician-controlled positioning | Assisted device | 20 | Draped theatre, calm | Instrument positioned under surgeon control | Surgical lamp falloff, no gore |
| Hospital deliveries | Mobile robot | 20 | Hospital corridor at night | Follow the cart to a ward door | Soft floor reflections |
| Equipment readiness | Mobile robot | 20 | Equipment bay | Devices checked, status turns green | Screen glow |
| Rehabilitation activities | Assisted device | 20 | Rehab room, daylight | Assisted step in time with a patient figure | Gentle motion |
| Patient and visitor services | Mobile robot | 20 | Reception | Robot guides a visitor to a lift | Warm daylight |

### Retail

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Shelf intelligence | Mobile robot | 20 | Closed store, aisle lights | Scan sweep finding an empty facing | Shelf highlight |
| Order assembly | Arm | 20 | Micro-fulfilment grid | Items gathered into one order | Fast speed ramp |
| Stockroom movement | Mobile robot | 20 | Stockroom | Tall tote moved between racks | Depth haze |
| Returns and resale | Gantry | 20 | Returns desk | Garment turned, graded, relabelled | Label print |
| Shopper assistance | Mobile robot | 20 | Shop floor | Robot leads to the product | Bokeh |

### Hospitality

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Hotel room delivery | Mobile robot | 20 | Hotel corridor, warm | Symmetrical follow to a room door | Lamp pools |
| Dining room service | Mobile robot | 20 | Restaurant | Tray glides between candle-lit tables | Steam from plates |
| Room turnaround | Mobile robot | 20 | Guest room | Linen cart and reset, time-lapse | Sunlight travel |
| Beverage preparation | Arm | 20 | Bar | Macro pour and foam settle | Liquid, ice, condensation |
| Conference operations | Mobile robot | 20 | Ballroom | Chairs and kit arranged, top-down | Pattern reveal |

### Education

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Classroom motion experiments | Field robot | 20 | Classroom | Pendulum-like motion with a plotted curve | Graph overlay |
| Teaching manipulators | Arm | 20 | Lab bench | Student-scale arm traces a shape | Path trail |
| Library operations | Mobile robot | 20 | Library at dusk | Shelf-side travel past book spines | Dust in window light |
| Remote participation | Mobile robot | 20 | Seminar room | Screen face joins a discussion | Soft fill |
| School resource logistics | Mobile robot | 20 | School corridor | Supplies delivered to a door | Daylight |

### Home

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Floor care | Mobile robot | 20 | Living room, morning | Floor-level run revealing a clean path | Dust, hair, brush |
| Laundry handling | Arm | 20 | Laundry room | Towel picked and folded, cloth sim | Fabric simulation |
| Kitchen organization | Arm | 20 | Kitchen | Jars sorted to shelves | Glass reflections |
| Garden care | Field robot | 20 | Garden | Mower stripe in low sun | Grass clippings, insects |
| Home upkeep | Mobile robot | 20 | House interior | Night check with a soft lamp | Moonlight |

### Accessibility

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Powered mobility | Assisted device | 20 | Pavement and ramp | Smooth roll alongside at seat height | Motion blur background |
| Reach and grasp assistance | Assisted device | 20 | Dining table | Gripper lifts a cup steadily | Steam, focus pull |
| Nonvisual navigation | Assisted device | 20 | Street crossing | Point of view with guidance cues | Audio-wave overlay |
| Communication aids | Assisted device | 20 | Quiet room | Screen words appear as chosen | Interface glow |
| Accessible workstations | Assisted device | 20 | Desk | Page turned and placed | Paper flex |

### Public spaces

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Transit assistance | Mobile robot | 20 | Transit hub | Robot escorting with luggage | Arrival boards blur |
| Civic cleaning | Field robot | 20 | City square at dawn | Sweeper line reveals clean paving | Leaf litter, water spray |
| Park stewardship | Field robot | 20 | Park | Litter picked beside a pond | Pollen, birds |
| Public building inspection | Quadruped | 20 | Civic hall | Quadruped climbing stone stairs | Echoing scale, shafts |
| Waterfront maintenance | Underwater robot | 20 | Harbour edge | Vehicle collecting debris below | Surface reflection |

### Emergency response

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Incident overview | Drone | 20 | Disaster area from above | High hold then descend to a marked zone | Smoke columns, map overlay |
| Remote reconnaissance | Quadruped | 20 | Damaged interior | Headlamp through rubble | Dust, falling grit |
| Relief distribution | Field robot | 20 | Flooded road | Supply carrier fording water | Splash, wake |
| Water rescue support | Underwater robot | 20 | Rough water at night | Light finds a flotation line | Waves, spray, rain |
| Shelter operations | Mobile robot | 20 | Shelter hall | Supplies delivered between beds | Warm practicals |

### Recycling

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Packaging separation | Arm | 20 | Recovery line | Cans, card and film split to three bins | Particle streams |
| Electronics recovery | Gantry | 20 | E-waste cell | Battery lifted out first | Caution light |
| Textile recovery | Gantry | 20 | Textile bales | Fibre identified by scan colour | Fibre fluff |
| Construction recovery | Arm | 20 | Demolition yard | Brick and timber picked from rubble | Dust, rubble physics |
| Reuse center logistics | Mobile robot | 20 | Reuse warehouse | Furniture moved and tagged | Soft dust |

### Entertainment

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Camera motion | Arm | 20 | Studio stage | Robot camera move seen from second camera | Lens flare |
| Stage automation | Gantry | 20 | Theatre rig | Flown scenery gliding into place | Haze, spotlights |
| Interactive exhibits | Humanoid | 20 | Gallery | Humanoid gesture, visitor reflection in glass | Spot pools |
| Arena production | Mobile robot | 20 | Arena | Crane up from stage to crowd lights | Lasers, haze, confetti |
| Aerial production | Drone | 20 | Night sky show | Formation assembling into a shape | Light trails |

### Printing (continued)

| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |
|---|---|---|---|---|---|
| Flatbed UV printing | Gantry | 1 | Print shop | UV head passing, colour appearing on panel | Ink droplets, UV glow |

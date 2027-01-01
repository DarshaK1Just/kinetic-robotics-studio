# Writes film-bible.md: one scene design per workflow. Edit the rows, then run:
#   python3 research_notes/visual/film_bible.py workflows.json
import json, sys

# index | setting and light | signature shot | effects
ROWS = """
0|Curtained weld bay, dim, arc as key light|Macro on the molten pool, then track back along the cooling bead|Sparks, spatter, fume, heat glow
1|Bright assembly line, overhead softboxes|Side macro as the pin seats flush; force readout|Oil film glint, seating jolt
2|Factory aisle at shift change|Low follow shot beside the tote carrier|Floor reflections, safety light sweep
3|Clean glazing station, raking light|Nozzle macro laying a continuous bead|Viscous adhesive bead, wet highlight
4|Night plant, sodium and blue practicals|Dog's-eye walk to a gauge, rack focus|Steam leak, torch beam in haze
5|ESD clean room, cool white|Extreme macro of a part landing on paste|Paste squash, vision-flash
6|Solder cell, warm accent on the joint|Macro of the solder wetting the pin|Liquid metal meniscus, flux smoke
7|Bench cell, soft white|Top-down insertion of a ribbon connector|Connector snap, LED power-on
8|Test rack aisle, dark with status LEDs|Probe pins descending in unison|Screen glow, pass and fail light
9|Recovery bench under a work lamp|Screws lifting, board freed from housing|Dust motes, magnet pickup
10|Body shop, high bay|Crane view of roof skin lowering onto frame|Weld sparks at stations, shadow sweep
11|Paint booth, white with long strip lights|Reflections rolling over wet paint as the gun passes|Atomised paint mist, gloss build-up
12|Marriage station, underbody light|Rise from floor level as the chassis meets the body|Tool torque pulses
13|E-drive clean line, copper accents|Orbit around a stator as windings seat|Copper glint, press motion
14|Inspection tunnel of light bars|Glide through arches, reflections reveal a dent|Structured light stripes
15|Spinning hall, long perspective|Dolly along hundreds of spindles|Spinning blur, lint in light shafts
16|Cutting room, overhead diffused|Top-down blade tracing a pattern|Fabric edge parting, vacuum pull
17|Sewing station, warm lamp|Macro of needle and stitch line|Thread motion, cloth ripple
18|Backlit grading table|Fabric streaming under a scan line|Defect highlight
19|Finishing room with steam|Press lifting through a steam cloud|Volumetric steam
20|Packhouse, fresh cool light|Fruit rolling, camera picks the bruised one|Water droplets, air-jet reject
21|Bakery, golden oven light|Loaves leaving the oven on a peel|Heat shimmer, flour dust
22|Dosing line, stainless|Macro pour stopping exactly at the mark|Granular or liquid flow
23|Packing end, high contrast|Arm building a pallet in speed ramp|Carton settle, stretch wrap
24|Wet-floor food hall at night|Low tracking behind the scrubber|Foam, water trail reflections
25|Autoclave hall, carbon black and white|Tow laid in bands, light raking the weave|Carbon fibre anisotropy
26|Wing jig|Drill entry macro, swarf curling away|Metal chips, coolant mist
27|Open hangar at dawn|Drone circles the fuselage, scan cone visible|Dust in sun shafts
28|Test bay, dim|Probe gliding on couplant with a live trace|Gel film, signal overlay
29|Cabin mock-up|Push through the cabin as a panel clicks in|Soft window light
30|Steel yard hall|Gantry cutting plate, wide and low|Plasma sparks, molten dross
31|Green-blue dry dock water|Vehicle brushes fouling, clean steel appears|Silt cloud, bubbles, light shafts
32|Blast shed|Grit jet stripping to bright metal|Abrasive spray, dust cloud
33|Shipyard at golden hour|Aerial drop to a transporter carrying a block|Long shadows, gulls far off
34|Tank interior, single headlamp|Follow the robot through a manhole|Drips, beam in humid air
35|Machine shop|Arm loads a chuck as the door closes|Coolant spray, chips
36|Press brake bay|Side view of the sheet folding to angle|Spring-back, dust ring
37|Grinding booth|Macro on belt contact, finish brightening|Orange grinding sparks
38|Foundry, fire-lit|Ladle pour into moulds|Molten metal, embers, heat haze
39|Metrology lab, neutral|Probe touches points over a part|Point-cloud overlay
40|Moulding hall|Mould opens, part lifted while warm|Faint vapour
41|Insert station|Brass inserts placed into the tool|Micro alignment
42|Trim cell|Blade following a gate line|Thin curls of polymer
43|Sorting belt, industrial|Flakes flying, air jets splitting streams|Particle streams, jet puffs
44|Joining cell|Ultrasonic horn press, seam closing|Micro vibration, melt line
45|Press room, CMYK accents|Sheets feeding in perfect rhythm|Paper flutter, blur
46|Finishing table|Knife cutting a printed banner|Offcut peel
47|Colour-checked inspection booth|Loupe view of registration marks|Dot pattern, defect box
48|Bindery|Signatures folding and stacking|Paper snap, glue line
49|Print-on-demand cell|Arm turns a personalised product to camera|Confetti of offcuts
50|Tall warehouse aisles|Drone-like drop between racks to the robot|Dust in skylight beams
51|Dock doors opening to daylight|Boxes unloaded, view from inside trailer|Exposure bloom at doorway
52|Dark aisle, drone lamp|Vertical climb reading labels|Rotor wash on film wrap
53|Yard under floodlights, wet|Crane up from wheels to the whole yard|Rain, headlight cones
54|Neighbourhood street, dusk|Kerb-height follow to a doorstep|Puddle reflections, window lights
55|Concrete floor under construction|Walk through columns, scan builds over reality|Dust, point-cloud sweep
56|Bare slab, low sun|Overhead of lines being printed to plan|Wet ink, plan overlay
57|Open cut site|Bucket bite at ground level, then aerial|Soil clods, dust plume
58|Interior shell|Trowel arm leaving a mirror finish|Plaster texture change
59|Bridge or tower face|Rise up the structure, crack found in macro|Wind sway, crack highlight
60|Fields at sunrise|Top-down rows turning into a health map|Dew, mist, map overlay
61|Orchard, dappled light|Gripper twisting one ripe fruit free|Leaf motion, translucency
62|Broad field|Implement weeding between crops, macro to wide|Soil spray, crop sway
63|Open dairy barn|Feed pushed as cows watch|Breath vapour, straw
64|Glasshouse|Pots rearranged in a wave|Mist irrigation, rainbow edge
65|Solar park at dusk|Glide along rows with sky reflected|Brush dust, panel mirror
66|Offshore turbines in haze|Spiral up a tower to a blade edge|Cloud layers, sea spray
67|Boiler house|Dog climbs grating, thermal view switches in|Steam, heat map
68|Deep blue pipeline|Lights pick out a flange from darkness|Marine snow, bubbles
69|Dry room, white and blue|Electrode stacking in macro|Static sheen, foil
70|Open-pit mine|Aerial over switchbacks, haul truck close pass|Dust wall, scale
71|Unlit tunnel|Drone lamp revealing rock as it maps|Lidar points, dust
72|Crusher house|Walk beside the moving belt|Rock fragments, dust
73|Core shed|Core tray laid out and scanned|Wet rock sheen
74|Rehabilitated slope|Seeder crossing bare ground, green time-lapse|Seed scatter
75|Hull underwater|Torchlight along the weld seam|Particles, fouling detail
76|Container port at night|Top-down stack grid, box lifted|Sodium light, sea fog
77|Open water, survey craft|Split view above and below the waterline|Wake, sonar fan
78|Fish pen|Orbit inside a school of fish|Caustics, schooling motion
79|Dry dock|Arm preparing a huge propeller|Polish sparks
80|Track at dawn|Rail-height run with lasers on the rail head|Frost, laser lines
81|Depot pit|Travel under a train|Oil sheen, lamp flare
82|Station concourse|Glide through soft-blurred crowd shapes|Skylight beams
83|Line through hills|Follow the corridor from above|Terrain, vegetation
84|Overhaul hall|Bogie turned and serviced|Degreaser mist
85|Apron at blue hour|Drone passes along wing and engine|Runway lights bokeh
86|Baggage hall|Ride with the cart through the sorter|Belt rhythm
87|Airfield|Sweeper line with an aircraft beyond|Heat haze
88|Fastening gantry|Row of rivets set one after another|Rivet flash
89|Cabin at turnaround|Aisle push as seats are reset|Window light shift
90|Forest canopy|Break through mist above trees|Volumetric rays, birds
91|Lake at morning|Boat trace drawing a quality map|Ripples, reflection
92|Sorting hall|Gripper picks one bottle from a moving pile|Debris physics
93|Beach|Machine sifting sand, clean strip behind|Sand particles, surf
94|Reef|Slow drift over coral|Caustics, fish, colour falloff
95|Inside a water pipe|Crawler light down the bore to a defect|Wet walls, sediment
96|Power lines over countryside|Fly along conductors to an insulator|Corona highlight, haze
97|Sewer tunnel|Headlamp and sonar profile|Water flow, drips
98|Substation at night|Thermal switch on a hot connector|Fog, thermal palette
99|Service duct|Crawl beside insulated pipes|Warm vapour
100|Draped theatre, calm|Instrument positioned under surgeon control|Surgical lamp falloff, no gore
101|Hospital corridor at night|Follow the cart to a ward door|Soft floor reflections
102|Equipment bay|Devices checked, status turns green|Screen glow
103|Rehab room, daylight|Assisted step in time with a patient figure|Gentle motion
104|Reception|Robot guides a visitor to a lift|Warm daylight
105|Closed store, aisle lights|Scan sweep finding an empty facing|Shelf highlight
106|Micro-fulfilment grid|Items gathered into one order|Fast speed ramp
107|Stockroom|Tall tote moved between racks|Depth haze
108|Returns desk|Garment turned, graded, relabelled|Label print
109|Shop floor|Robot leads to the product|Bokeh
110|Hotel corridor, warm|Symmetrical follow to a room door|Lamp pools
111|Restaurant|Tray glides between candle-lit tables|Steam from plates
112|Guest room|Linen cart and reset, time-lapse|Sunlight travel
113|Bar|Macro pour and foam settle|Liquid, ice, condensation
114|Ballroom|Chairs and kit arranged, top-down|Pattern reveal
115|Classroom|Pendulum-like motion with a plotted curve|Graph overlay
116|Lab bench|Student-scale arm traces a shape|Path trail
117|Library at dusk|Shelf-side travel past book spines|Dust in window light
118|Seminar room|Screen face joins a discussion|Soft fill
119|School corridor|Supplies delivered to a door|Daylight
120|Living room, morning|Floor-level run revealing a clean path|Dust, hair, brush
121|Laundry room|Towel picked and folded, cloth sim|Fabric simulation
122|Kitchen|Jars sorted to shelves|Glass reflections
123|Garden|Mower stripe in low sun|Grass clippings, insects
124|House interior|Night check with a soft lamp|Moonlight
125|Pavement and ramp|Smooth roll alongside at seat height|Motion blur background
126|Dining table|Gripper lifts a cup steadily|Steam, focus pull
127|Street crossing|Point of view with guidance cues|Audio-wave overlay
128|Quiet room|Screen words appear as chosen|Interface glow
129|Desk|Page turned and placed|Paper flex
130|Transit hub|Robot escorting with luggage|Arrival boards blur
131|City square at dawn|Sweeper line reveals clean paving|Leaf litter, water spray
132|Park|Litter picked beside a pond|Pollen, birds
133|Civic hall|Quadruped climbing stone stairs|Echoing scale, shafts
134|Harbour edge|Vehicle collecting debris below|Surface reflection
135|Disaster area from above|High hold then descend to a marked zone|Smoke columns, map overlay
136|Damaged interior|Headlamp through rubble|Dust, falling grit
137|Flooded road|Supply carrier fording water|Splash, wake
138|Rough water at night|Light finds a flotation line|Waves, spray, rain
139|Shelter hall|Supplies delivered between beds|Warm practicals
140|Recovery line|Cans, card and film split to three bins|Particle streams
141|E-waste cell|Battery lifted out first|Caution light
142|Textile bales|Fibre identified by scan colour|Fibre fluff
143|Demolition yard|Brick and timber picked from rubble|Dust, rubble physics
144|Reuse warehouse|Furniture moved and tagged|Soft dust
145|Studio stage|Robot camera move seen from second camera|Lens flare
146|Theatre rig|Flown scenery gliding into place|Haze, spotlights
147|Gallery|Humanoid gesture, visitor reflection in glass|Spot pools
148|Arena|Crane up from stage to crowd lights|Lasers, haze, confetti
149|Night sky show|Formation assembling into a shape|Light trails
150|Print shop|UV head passing, colour appearing on panel|Ink droplets, UV glow
"""

CAMERA = {
    'Arm': 'Dolly in, macro on the tool, side track, crane out',
    'Gantry': 'Top-down reveal, macro on the head, travel with the axis, low hero',
    'Mobile robot': 'Drone drop, floor-level follow, front three-quarter, high pull-back',
    'Field robot': 'Aerial establish, wheel-level pass, implement close-up, aerial exit',
    'Drone': 'Ground lift-off, chase, inspection close-up, wide orbit',
    'Quadruped': 'Low walk-in, paw and terrain macro, sensor close-up, wide hold',
    'Underwater robot': 'Surface-to-depth descent, follow in light beam, macro, fade to blue',
    'Humanoid': 'Feet to face tilt, hands close-up, over-shoulder, wide',
    'Assisted device': 'Eye-level approach, hands close-up, calm side view, wide with person-scale',
}

# effect name | how it is built in Blender | cost to render
EFFECTS = [
    ('Sparks and spatter', 'Ballistic particles with bounce and cooling colour (built, see film.py)', 'Low'),
    ('Fume, smoke, steam', 'Noise volume for wisps; Mantaflow gas where it must curl round objects', 'High'),
    ('Shielding gas', 'Invisible in reality: show fume and arc behaviour, or a labelled diagram overlay', 'None'),
    ('Dust and snow-like particles', 'Geometry nodes point clouds with wind', 'Low to medium'),
    ('Liquids and molten metal', 'Mantaflow liquid, baked once', 'High'),
    ('Underwater', 'Volume absorption, caustic light textures, drifting particles', 'High'),
    ('Cloth', 'Cloth simulation, baked', 'Medium'),
    ('Soft shadows and contact', 'Path tracing gives these without extra work', 'Included'),
]

def main(path):
    workflows = {r[0]: r[1:] for r in json.load(open(path))}
    rows = {}
    for line in ROWS.strip().splitlines():
        i, *rest = line.split('|')
        rows[int(i)] = rest
    assert set(rows) == set(workflows), sorted(set(workflows) ^ set(rows))
    cases = sum(w[3] for w in workflows.values())
    out = ['# Film bible', '',
           f'One scene design for each of {len(rows)} workflows, covering {cases:,} use cases.', '',
           '## Film grammar (8 seconds)', '',
           '| Beat | Seconds | Purpose |', '|---|---|---|',
           '| Establish | 0-2 | Where are we: drop or reveal |', '| Approach | 2-3.5 | Which machine, which part |',
           '| Proof | 3.5-6 | The work itself, in macro, with its physical effect |',
           '| Result | 6-8 | The finished part and the scale of the site |', '',
           'Rules: one subject per shot; light motivated by the process; camera moves a real rig could make;',
           'effects only where physics would produce them; no gore, no real brands or faces.', '',
           '## Camera by robot type', '', '| Robot | Move sequence |', '|---|---|']
    out += [f'| {k} | {v} |' for k, v in CAMERA.items()]
    out += ['', '## Effects library', '', '| Effect | Method | Render cost |', '|---|---|---|']
    out += [f'| {a} | {b} | {c} |' for a, b, c in EFFECTS]
    out += ['', '## How each use case differs', '',
            'A workflow shares one set, lighting and camera plan. Each of its use cases changes the part being',
            'worked on, the proof-shot action and the on-screen title. That needs a part model per use case,',
            'which is modelling work that does not exist yet.', '',
            '## Render budget (measured: about 22 s a frame at 1080p on this laptop)', '',
            '| Scope | Frames | Non-stop rendering |', '|---|---|---|',
            f'| One 8 s film | 192 | about 70 minutes |',
            f'| 9 robot-type showcases | 1,728 | about 11 hours |',
            f'| 30 industry films | 5,760 | about 1.5 days |',
            f'| {len(rows)} workflow films | {len(rows) * 192:,} | about {len(rows) * 192 * 22 / 86400:.0f} days |',
            f'| {cases:,} use-case films | {cases * 192:,} | about {cases * 192 * 22 / 86400:.0f} days |', '',
            'Heavy volumes and liquids would take longer than this. Modelling time is not included.', '',
            '## Workflows', '']
    sector = None
    for i in sorted(rows):
        s, group, robot, n = workflows[i]
        if s != sector:
            sector = s
            out += ['', f'### {s}' if f'### {s}' not in out else f'### {s} (continued)', '',
                    '| Workflow | Robot | Cases | Setting and light | Signature shot | Effects |', '|---|---|---|---|---|---|']
        out.append(f'| {group} | {robot} | {n} | ' + ' | '.join(rows[i]) + ' |')
    open(path and __file__.replace('film_bible.py', 'film-bible.md'), 'w').write('\n'.join(out) + '\n')
    print(len(rows), 'workflows,', cases, 'cases')

main(sys.argv[1])

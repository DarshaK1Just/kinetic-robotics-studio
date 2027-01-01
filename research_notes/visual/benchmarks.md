# Five benchmark films: design and quality gates

Sources are ledger ids in `research_notes/ledger/`. **(A)** marks an assumption with no source found.
Every machine is our own design. No maker's logo, name or livery. Each film is a presentation; the interactive simulation stays separate and is labelled as such.

## Build order
1. **Welding** first, alone. Best sourced, and its motion check already passes.
2. Weeding, solar. 3. Pharma, surgical (hardest: glass and drapes).
Number 2 does not start until welding passes every gate and the owner approves it.

## 1. Arc welding cell
**Machine.** Six axes, 1.44 m reach: base to J2 450 mm, J1-J2 offset 150, lower arm 615, elbow offset 200, forearm 640, J5 to flange 100. Speeds 260/235/260/430/450/700 deg/s (weld-001, 003). Cast housings with draft, parting lines and bolted covers; motors protrude; hollow wrist; black conduit sagging outside the arm to an unbranded feeder behind the elbow (weld-002, 006, 063). Torch: clutch mount, 22 deg neck, 350-400 mm to tip (weld-009 to 012).
**Set.** 2.0-2.2 m black mesh fence, 40 mm grid; red tinted screens; striped yellow posts; gas cylinders; torch cleaner; ducted hood; clamps, chains, worn floor lines; hall with skylights beyond (weld-013 to 016, 065, 067).
**Part.** Mild steel T joint with mill scale, rust patches, chalk marks. Bead uneven silver, faint tan and blue-grey stain, no rainbow (weld-079).
**Process.** 0.40 m/min, 45 deg work angle, 10 deg push, 0.2 s preflow, 3 s postflow, crater filled (weld-027, 028, 032, 037). Small clipped core, blue-white spill, sparse short falling sparks, fume lit only near the arc (weld-024, 038, 064, 076).
**Shots.** (1) Through the fence past an operator, whole cell. (2) Arm swings in, 50 mm. (3) Macro: wire touches, arc starts. (4) Side: pool and bead forming, arm behind. (5) Torch lifts, bead cools.
**Checked.** `weld_reach.py`: 300 mm weld plus moves, every joint at least 51 deg from its limit, peak 21% of rated speed. Real weld takes 45 s, so the film cuts between moments; it must not speed up the process.

## 2. Crop weeding
**Machine.** Straddles the bed: 2.4 x 1.8 x 1.6 m, 900 kg, 1.75 m track, 0.60 m clearance, four driven and steered wheels (agri-005, 007 to 010). Tyre 0.60 x 0.16 m (A). Hoe units on parallelograms with spring, depth wheel, side knives, sweeps, shields (agri-020, 021, 043, 045). Two satellite antennas, cameras, bumper, stops (agri-013, 039).
**Set.** Lettuce, 3 rows, 0.33 m in the row (agri-033, 035), 0.40 m between rows (A), bed 1.3 x 0.12 m (A). Gaps, wobble, surviving weeds, clods 2-40 mm (A), sticky tyre lugs, churned headland, irrigation pipe, tree belt, sheds.
**Motion.** 0.2 m/s; body roll 1.3 deg and pitch 1.6 deg RMS (agri-004, 024). Wheel turn must equal ground travel; soil moves only where a blade cuts.
**Shots.** (1) Low sun across the bed, machine small in the field. (2) Tracking at wheel height. (3) Macro: blade passing a seedling. (4) Under the frame: camera and hoe row. (5) Behind: clean soil against untreated row.
**Fit.** Inner wheel gap 1.59 m over a 1.3 m bed leaves 145 mm each side.

## 3. Solar panel cleaning
**Machine.** Beam about 2.69 x 0.50 x 0.43 m, 38-50 kg, end pods over both module edges, own solar strip, 10-22 m/min, brush 130 rpm (solar-001 to 003, 036, 037). Brush diameter 0.20 m (A, from a portable unit, solar-019).
**Set.** One-module-high single-axis tracker; modules 2384 x 1303 x 35 mm; 124 mm round tube at 1.22 m (solar-021, 031, 032). Hanging leads, bridges between tables, louvred cabinets, chain-link fence, service road, pale ground (solar-015, 034, 046, 047, 050). Fine matte haze, dirt along the lower lip (solar-022, 025). Row pitch (A).
**Light.** Dusk or dawn, when cleaning happens (solar-009, 016, 038).
**Shots.** (1) Rows to the horizon, robot crossing. (2) Edge-on along the glass, sky mirrored. (3) Macro: brush and dust line. (4) Drive wheel on the frame edge. (5) Clean against dusty glass.
**Fit.** 2.69 m beam over a 2.384 m module leaves about 150 mm past each edge.

## 4. Pharma vial filling
**Machine.** Sealed white arm, 670 or 920 mm reach, cables inside (pharm-001, 002). Gripper tubing visible (pharm-042).
**Set.** Welded 316L chamber, coved corners, hinged windows, 200 mm glove ports with drooping sleeves, 1200-2000 mm modules 750 mm deep (pharm-012 to 014, 035, 045). Nested 10R vials, 24 x 45 mm, 48 to a nest (pharm-005, 031). Seamless floor, flush lights (pharm-019, 044). Window thickness, needle pitch, conveyor size (A).
**Motion.** Jerk-limited, under 2.5 m/s2 with open liquid (inference from pharm-017, 018).
**Shots.** (1) Room through the window, gowned operator. (2) Arm lifts a nest. (3) Macro: needles and rising liquid. (4) Stoppers seating. (5) Finished tray.
**Main risk.** Glass and liquid noise. Test one vial before the set.

## 5. Robotic surgery
**Machine.** Four-arm cart on a wide two-leg base with column and overhead boom (surg-037, 043); ours must look different. Cart dimensions (A). 8 mm instruments 60-80 mm apart (surg-003). Each shaft pivots exactly at its port (surg-017, 021).
**Set.** 55 m2 room, 3 m ceiling, coved skirting, 65-75 cm light heads, pendants, monitors, trolleys, floor cables (surg-008, 010, 025, 041, 046). Loose glossy drapes with tape bands (surg-041, 047).
**People.** Surgeon seated at the console away from the table; assistant and nurse at the bedside; anaesthetist at the head (surg-011, 038, 042). No anatomy or gore; neutral graphics on screens.
**Motion.** A few mm/s at the tip (surg-023, a neurosurgery bench robot), no tremor.
**Shots.** (1) Dimmed room, team working. (2) Surgeon's hands at the controls. (3) Draped arms from above. (4) Port and shaft pivot. (5) Assistant watches the monitor.
**Main risk.** Believable people and cloth. Reject if either looks artificial.

## Pipeline
Engineering profile, then bevels and weighted normals, UVs, layered paint, primer and metal, wear and dust from geometry, set from scans and real dimensions, rig with limits, blocked animation, checks, test render, final render, then a light web version from the same source (prod-002 to 007, 016 to 028, 034 to 048).

## Gates. All must pass, with saved evidence
| Gate | Limit |
|---|---|
| Joints | Inside limits; speeds under rating; no jump between frames |
| Collision | Zero machine-to-machine or machine-to-set overlaps, checked at 4 steps a frame |
| Contact | Nothing floating over 1 mm; wheel slip under 1% of travel |
| Camera | At least 150 mm clearance along its whole swept path; subject visible in every frame |
| Framing | No unfinished edge; no frame over 25% empty unless it is planned sky |
| Textures | Every visible material mapped; none missing after export |
| Exposure | No black, frozen or corrupt frame; no unexplained brightness jump |
| Side by side | Best stills beside three real photos of the same job. Owner decides |
| Web version | 60 fps on this laptop, under 8 MB per application (A), same poses as the film within 1 mm |

Any failed gate means fix and re-run. No self-awarded scores.

## Budget on this laptop
Measured: the old welding film averages 23.6 s a frame (1080p, 96 samples, no textures). Textures will cost more.
An 18 s film is 432 frames: 2.8 h at today's speed, 5.4 h if frames reach 45 s (A). Render in shots, encode, then delete frames; 16 GB of disk is free.

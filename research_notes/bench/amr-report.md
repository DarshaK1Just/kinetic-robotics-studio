# Warehouse robot benchmark: gate report, 1 January 2027

**Overall: first version. Stopping, clearance and framing checks pass; the most convincing scene so far, still not footage.**

An under-ride mobile robot carries a shelving unit down a pallet-racking aisle and stops for a fallen carton. Its light
strip turns from green to amber on detection and red when stopped. It has two safety scanners, drive wheels, casters,
lift plate and floor codes to navigate by.

| Gate | Status | Evidence (`amr/qa-amr.json`) |
|---|---|---|
| Stops before the obstacle | PASS, scripted | 1.5 m/s, 0.1 s reaction, 1.0 m/s2: 1.275 m to stop, 0.648 m left |
| Clear of the racking | PASS | 0.575 m at the closest, bounding boxes |
| Wheels on the floor | PASS | Lowest points 0.0 to 0.18 mm |
| Load does not tip under braking | PASS on assumed masses | Tips above 5.9 m/s2 static estimate; braking is 1.0 m/s2 |
| Camera sees the load | PASS | Blocked in 0 of 144 frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Photorealism | FAIL, narrow | Claude's judgement: identical unmarked cartons, spotless robot and floor, no people or other traffic |
| Compared with real warehouse footage | UNVERIFIED | No footage studied |
| Scanner coverage, including shelf legs blocking its view | UNVERIFIED | No scanner model; the 2.0 m field is a number in the script |
| Physics, control software, functional safety | UNVERIFIED | Motion is scripted; nothing here certifies a safety distance |
| Web version | NOT DONE | Blender only |

Measured: stills 19 to 22 s; motion 3.5 s a frame, 144 frames in 8.4 min; 29,565 objects (shared meshes).
Shows one task. Fulfilment, hospital delivery and cleaning scenes still need their own sets.

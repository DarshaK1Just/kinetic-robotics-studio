# Log loading benchmark: gate report, 2 January 2027

**Overall: first version. Clearance, reach and view checks pass; no crane or terrain physics.**

A driverless forwarder lifts a log from a pile and sets it on its load.

| Gate | Status | Evidence (`forestry/qa-forestry.json`) |
|---|---|---|
| Log clears the stakes | PASS | 360 mm |
| Log comes to rest on the load | PASS | 1 mm gap |
| Crane reach | PASS | 83% of full extension at most |
| Static tipping estimate | PASS | Margin 0.96, assumed 3500 kg vehicle |
| Film camera sees the grapple | PASS | No hidden frames |
| Frame integrity | PASS | 288 frames, none black, frozen or jumping |
| Log detection, grip force, hydraulics | UNVERIFIED | Scripted crane |
| Terrain, ground pressure, site safety | UNVERIFIED | Flat ground |
| Photorealism | FAIL | Claude's judgement after a wear and variation pass: closer, but flat sawn ends, repeated trees, patterned bark and a plain far ground remain |

## Realism pass

Mud, dust and paint chips on the machine, seven uneven stems with ring-marked ends, rutted ground with litter and ferns, varied trunks, and light haze. Compare in `forestry/before-after.jpg`. The crane motion and the checks above are unchanged.

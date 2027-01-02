# Palletising benchmark: gate report, 2 January 2027

**Overall: first version. Reach, speed and clearance checks pass; no dynamics.**

The six-axis arm takes three cartons off a roller conveyor with a vacuum head and stacks them on a second pallet layer.

| Gate | Status | Evidence (`palletise/qa-palletise.json`) |
|---|---|---|
| Tool follows the scripted path inside joint limits | PASS | 0.001 mm solver error; nearest joint limit 25.3 deg |
| Joint speeds within rating | PASS | Peak 96% of maximum |
| Arm clears the cell | PASS | No mesh intersections in 116 samples |
| Cartons land on their places | PASS | 0 mm, placed by script |
| Film camera sees the tool | PASS | No hidden frames of 172 sampled |
| Frame integrity | PASS | 345 frames, none black, frozen or jumping |
| Carton mass and vacuum hold | UNVERIFIED | Not modelled; 96% of rated speed leaves no margin for payload derating |
| Payload, gripping force, cutting or spray physics | UNVERIFIED | Scripted kinematics only |
| Photorealism | FAIL | Claude's judgement: identical clean cartons, no conveyor drive, plain cups |

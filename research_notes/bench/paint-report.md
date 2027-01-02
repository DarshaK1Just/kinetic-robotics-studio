# Spray painting benchmark: gate report, 2 January 2027

**Overall: first version. Standoff, reach and clearance checks pass; no film build.**

A pale-finished arm sprays a crowned cabinet panel in four passes inside a booth with a filter wall.

| Gate | Status | Evidence (`paint/qa-paint.json`) |
|---|---|---|
| Tool follows the scripted path inside joint limits | PASS | 0.001 mm solver error; nearest joint limit 71.4 deg |
| Joint speeds within rating | PASS | Peak 78% of maximum |
| Arm clears the booth and panel | PASS | No mesh intersections in 65 samples |
| Nozzle holds its standoff | PASS | 220 mm on the crown; peak gun speed 1.36 m/s |
| Film camera sees the gun | PASS | No hidden frames of 96 sampled |
| Frame integrity | PASS | 192 frames, none black, frozen or jumping |
| Film thickness, overlap, overspray | UNVERIFIED | Colour is switched on behind the gun, not deposited |
| Explosion protection and booth airflow | UNVERIFIED | Not modelled; the arm is not an ATEX design |
| Photorealism | FAIL | Claude's judgement: mist is flat particles, booth is too clean, wrist is not hollow |

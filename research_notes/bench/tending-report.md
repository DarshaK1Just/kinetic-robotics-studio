# Machine tending benchmark: gate report, 2 January 2027

**Overall: first version. Reach, speed and clearance checks pass; the machine does not run.**

The arm unloads a finished part from a machining centre vise, sets it on a tray and loads a sawn blank.

| Gate | Status | Evidence (`tending/qa-tending.json`) |
|---|---|---|
| Tool follows the scripted path inside joint limits | PASS | 0.001 mm solver error; nearest joint limit 41.5 deg |
| Joint speeds within rating | PASS | Peak 89% of maximum |
| Arm clears the machine | PASS | No mesh intersections in 97 samples |
| Part leaves the vise and reaches the tray | PASS | 0 mm, placed by script |
| Film camera sees the tool | PARTIAL | Door post hides it in 1 of 144 sampled frames |
| Frame integrity | PASS | 288 frames, none black, frozen or jumping |
| Vise and door actions, cycle handshake | UNVERIFIED | Jaws, gripper fingers and door do not move |
| Payload, gripping force, cutting or spray physics | UNVERIFIED | Scripted kinematics only |
| Photorealism | FAIL | Claude's judgement: open enclosure is bare, coolant is dry, flat screen |

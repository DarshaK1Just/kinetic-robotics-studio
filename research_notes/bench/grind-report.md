# Weld grinding benchmark: gate report, 2 January 2027

**Overall: first version. Contact geometry and clearance checks pass; no force model.**

A flap disc on a compliant spindle takes the reinforcement off a 600 mm butt weld, throwing sparks.

| Gate | Status | Evidence (`grind/qa-grind.json`) |
|---|---|---|
| Tool follows the scripted path inside joint limits | PASS | 0.001 mm solver error; nearest joint limit 73.2 deg |
| Joint speeds within rating | PASS | Peak 20% of maximum |
| Arm clears the bench | PASS | No mesh intersections in 57 samples |
| Disc edge rides the plate | PASS | 1.0 mm above the plate, constant; disc leans 14 deg |
| Film camera sees the contact | PASS | No hidden frames of 84 sampled |
| Frame integrity | PASS | 168 frames; the one brightness jump (frame 149) is the sparks stopping |
| Contact force, removal rate, surface finish | UNVERIFIED | The bead is hidden as the disc passes; 111 mm/s feed is assumed |
| Payload, gripping force, cutting or spray physics | UNVERIFIED | Scripted kinematics only |
| Photorealism | FAIL | Claude's judgement: sparks are uniform streaks, disc does not blur with spin, no dust |

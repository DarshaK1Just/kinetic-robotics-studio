# Humanoid tote handling benchmark: gate report, 1 January 2027

**Overall: first version. Static balance, grip position and clearance checks pass; no dynamics.**

A humanoid squats, lifts a 6 kg tote from a 0.42 m stand, turns 90 degrees at the waist and sets it on a 0.86 m conveyor.

| Gate | Status | Evidence (`humanoid/qa-humanoid.json`) |
|---|---|---|
| Static balance | PASS on assumed masses | Centre of mass stays at least 63 mm inside the foot rectangle (69 kg robot) |
| Hands stay on the handles | PASS | 0.0 mm while carrying |
| Arm and knee range | PASS | Arm at most 84% extended; knee 76 to 135 deg |
| Tote and knee clearance | PASS | Tote base never below the conveyor; knees 17 mm from the stand |
| Camera sees the tote | PASS | Hidden in 0 of 156 frames |
| Frame integrity | PASS | 156 frames, none black, frozen or jumping |
| Dynamic balance, joint torque, grip force | UNVERIFIED | Not modelled |
| All self-collision pairs | UNVERIFIED | Only elbows against the chest tested |
| Photorealism | FAIL, narrow | Claude's judgement: no cables or wear on the robot, repeated cartons |
| Compared with real humanoid footage | UNVERIFIED | No footage studied |

Measured: stills 12 to 15 s; motion 2.3 s a frame, 156 frames in 6 min; 525 objects.

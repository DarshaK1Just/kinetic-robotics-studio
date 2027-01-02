# Hospital delivery benchmark: gate report, 2 January 2027

**Overall: first version. Stopping and clearance checks pass on assumed values.**

A courier on the under-ride base drives a ward corridor and stops for a wheelchair left in its path.

| Gate | Status | Evidence (`hospital/qa-hospital.json`) |
|---|---|---|
| Robot stops short of the obstacle | PASS | 91 mm left, from 0.8 m/s at an assumed 0.5 m/s2; a narrow margin |
| Wheels and tools stay on the floor | PASS | Nothing below floor level |
| Film camera sees the robot | PASS | No hidden frames of 144 |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Obstacle detection | UNVERIFIED | Braking starts at a scripted time; no sensor model |
| Lifts, doors, people, hygiene | UNVERIFIED | Not modelled |
| Photorealism | FAIL | Claude's judgement: spotless corridor, identical doors, no people |

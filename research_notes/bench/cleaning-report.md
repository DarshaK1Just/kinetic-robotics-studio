# Station floor scrubbing benchmark: gate report, 2 January 2027

**Overall: first version. Stopping and clearance checks pass; cleaning is not simulated.**

A scrubber on the same base sweeps a station concourse, leaves a wet film and stops for a suitcase.

| Gate | Status | Evidence (`cleaning/qa-cleaning.json`) |
|---|---|---|
| Robot stops short of the obstacle | PASS | 149 mm left, from 0.6 m/s at an assumed 0.4 m/s2 |
| Wheels and tools stay on the floor | PASS | Nothing below floor level |
| Film camera sees the robot | PASS | No hidden frames of 144 |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Obstacle detection | UNVERIFIED | Braking starts at a scripted time; no sensor model |
| Soil removal and water recovery | UNVERIFIED | Grit is hidden by script; the wet film is a flat sheet |
| Coverage path around obstacles | UNVERIFIED | One straight pass |
| Photorealism | FAIL | Claude's judgement: empty concourse, plain suitcase, uniform grit |

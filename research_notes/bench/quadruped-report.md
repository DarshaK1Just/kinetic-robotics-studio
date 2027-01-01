# Four-legged inspection robot benchmark: gate report, 1 January 2027

**Overall: first version. Gait, clearance and reading-view checks pass; dynamics are not simulated.**

A four-legged robot trots 2.3 m through a pipe plant room, steps over a hose, stops and tilts up to read a pressure gauge.

| Gate | Status | Evidence (`quadruped/qa-quadruped.json`) |
|---|---|---|
| Planted feet do not slide | PASS by construction | Footholds are fixed points in the script |
| Feet never go through the floor | PASS | Lowest 0.0 mm |
| Steps over the hose | PASS | 57.6 mm clearance; footholds are moved off it |
| Knee range and leg extension | PASS | 51 to 123 deg, at most 88% extended |
| Gauge readable in the robot's view | PASS | Centred; 719 px wide in a 1920 px image with an assumed 50 mm lens |
| Camera sees the robot | PASS | Hidden in 0 of 144 frames |
| Frame integrity | PASS on second try | First version held still for 13 frames and cut off the body |
| Balance on two feet | UNVERIFIED | Trot has two feet down; no dynamics simulated |
| Photorealism | FAIL, narrow | Claude's judgement: smooth body shells, no cables, uniform pipes |
| Compared with real legged-robot footage | UNVERIFIED | No footage studied |

Measured: stills 12 to 15 s; motion 2.4 s a frame, 144 frames in 6 min; 1,023 objects.

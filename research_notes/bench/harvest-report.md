# Harvest platform benchmark (greenhouse tomatoes): gate report, 1 January 2027

**Overall: first version. Grasp, fruit clearance and visibility checks pass; no vision or plant physics.**

A cart on heating-pipe rails picks three ripe tomatoes into a crate and leaves the unripe ones.

| Gate | Status | Evidence (`harvest/qa-harvest.json`) |
|---|---|---|
| Fingers reach each ripe fruit | PASS by construction | 0.0 mm |
| Fingers stay clear of unripe fruit | PASS | 17 mm minimum |
| Arm stays within reach | PASS | 52% extended at most |
| Camera sees the fruit | PASS | No hidden frames |
| Frame integrity | PASS | 259 frames, none black, frozen or jumping |
| Finding ripe fruit | UNVERIFIED | Positions are given to the arm; no vision model |
| Cutting or snapping the stem, leaf contact, real speed | UNVERIFIED | Not modelled; 1.18 m/s peak is not compared with a real picker |
| Photorealism | FAIL | Claude's judgement: uniform leaves and fruit, plain glasshouse backdrop |

Measured: stills 10 s; motion 1.9 s a frame, 259 frames in 8 min.

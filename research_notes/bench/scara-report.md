# SCARA electronics placement benchmark: gate report, 1 January 2027

**Overall: first version. Placement, joint speed and clearance checks pass on assumed limits; no vision or soldering.**

A SCARA places five chips from a tray onto marked sites on a circuit board.

| Gate | Status | Evidence (`scara/qa-scara.json`) |
|---|---|---|
| Chip lands on its pads | PASS by construction | 0.0 mm |
| Reach | PASS | At most 83% of arm length |
| Joint speed | PASS on a slower cycle | 440 and 299 deg/s against assumed 450 and 700; 1.25 s cycle gave 493 |
| Clear of capacitors and connector | PASS | 30 mm |
| Camera sees the tool | PASS | Hidden in 0 of 168 frames |
| Frame integrity | PASS | 168 frames, none black, frozen or jumping |
| Vision alignment, vacuum, solder paste, force | UNVERIFIED | Not modelled |
| Photorealism | FAIL, narrow | Claude's judgement: clean bench, simplified tray pockets, no feeder |

Measured: stills 11 to 13 s; motion 2.2 s a frame, 168 frames in 6 min; 1,082 objects.

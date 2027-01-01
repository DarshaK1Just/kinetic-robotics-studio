# Surgical system benchmark: gate report, 1 January 2027

**Overall: first version. Port, clearance and transfer checks pass; the instruments read well, the arms and theatre are simple.**

A three-arm teleoperated system (two instruments and a camera) passes a ring from one peg to another through ports in
a training phantom. No patient, tissue or clinical procedure is shown.

| Gate | Status | Evidence (`surgical/qa-surgical.json`) |
|---|---|---|
| Instruments pivot about their ports | PASS by construction | 0.0 mm; poses are solved from the port point, so not an independent test |
| Arm links clear of each other | PASS | 374 mm at the closest |
| Instrument shafts clear of each other | PASS | 64 mm, excluding the working tips |
| Ring lands on the peg and misses the others | PASS | 4.7 mm radial margin |
| Camera sees the ring | PASS | Hidden in 0 of 144 frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Arms against phantom, table and drape | UNVERIFIED | Not tested |
| Photorealism | FAIL | Claude's judgement: plain arm covers, no cables, empty theatre, smooth phantom |
| Compared with real surgical system footage | UNVERIFIED | No footage studied |
| Grip forces, cable drive, control, safety | UNVERIFIED | Motion is scripted |

Measured: stills 12 to 14 s; motion 2 s a frame, 144 frames in 5 min; 159 objects.

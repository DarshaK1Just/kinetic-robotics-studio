# Arm rehabilitation device benchmark: gate report, 1 January 2027

**Overall: first version. Path, speed and reach checks pass; no patient or clinical check of any kind.**

A tabletop two-link robot guides a forearm cradle to four targets and back, with a screen showing progress.

| Gate | Status | Evidence (`rehab/qa-rehab.json`) |
|---|---|---|
| Reaches each target | PASS by construction | 0.0 mm |
| Handle speed and acceleration | PASS | 0.29 m/s against assumed 0.3; 1.0 m/s2 peak |
| Arm stays within reach | PASS | 50 to 75% extended |
| Camera sees the cradle | PASS | No hidden frames |
| Frame integrity | PASS | 192 frames, none black, frozen or jumping |
| Patient, assist control, force sensing, clinical use | UNVERIFIED | Not modelled; not a medical device claim |
| Photorealism | FAIL, narrow | Claude's judgement: plain room, no cables, simple cradle padding |

Measured: stills 10 to 12 s; motion 2 s a frame, 192 frames in 6 min.

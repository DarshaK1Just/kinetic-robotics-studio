# Waterjet cutting benchmark: gate report, 2 January 2027

**Overall: first version. Path and view checks pass; no cutting physics.**

An abrasive waterjet cuts a third sprocket from 6 mm plate over a water tank.

| Gate | Status | Evidence (`waterjet/qa-waterjet.json`) |
|---|---|---|
| Path stays on the plate | PASS | 57 mm margin, 60 mm between parts |
| Head stays away from clamps | PASS | 370 mm at the closest |
| Film camera sees the jet | PASS | No hidden frames |
| Frame integrity | PASS | 216 frames, none black, frozen or jumping |
| Feed rate | PARTIAL | Shown 6.7 times faster than an assumed 5 mm/s |
| Jet taper, lag, pressure, part drop-out | UNVERIFIED | Not modelled; the kerf is a drawn line |
| Photorealism | FAIL | Claude's judgement: drawn kerf, stylised spray |

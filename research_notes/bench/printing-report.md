# Large-format printing benchmark: gate report, 2 January 2027

**Overall: first version. Speed, clearance and view checks pass; no material behaviour.**

A gantry pellet printer lays beads on a fluted planter.

| Gate | Status | Evidence (`printing/qa-printing.json`) |
|---|---|---|
| Head clears the print | PASS | Lowest part other than the nozzle is 20.5 mm above the top layer |
| Film camera sees the nozzle | PASS | No hidden frames |
| Shown in real time | PASS | 254 mm/s peak, no time compression |
| Frame integrity | PASS | 216 frames, none black, frozen or jumping |
| Extrusion, cooling, adhesion, warping | UNVERIFIED | Not modelled |
| Printable toolpath | UNVERIFIED | Layers are rings; no slicer, seam or machine code |
| Photorealism | FAIL | Claude's judgement: perfectly regular beads, plain room |

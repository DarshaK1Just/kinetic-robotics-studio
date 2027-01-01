# Gantry milling benchmark: gate report, 1 January 2027

**Overall: first version. Toolpath and clearance checks pass; no cutting physics.**

A gantry router clears a 240 x 130 x 6 mm pocket in an aluminium plate with a 12 mm end mill. The removed surface follows the cutter.

| Gate | Status | Evidence (`cnc/qa-cnc.json`) |
|---|---|---|
| Cutter stays inside the pocket | PASS | Margin 0.0 mm along the whole path |
| Cutter clear of clamps | PASS | 40 mm |
| Spindle and collet clear of the stock | PASS | 16 mm |
| Camera sees the cutter | PASS | Hidden in 0 of 144 frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Real feed rate | FAIL, by choice | Film runs 7.7 times faster than the assumed 45 mm/s |
| Whole machine and structure collisions | UNVERIFIED | Only tool, spindle, clamps and stock tested |
| Photorealism | FAIL, narrow | Claude's judgement: chips are identical flakes, no coolant flow, mottled plate |
| Cutting forces, deflection, chatter, heat | UNVERIFIED | Not modelled |

Measured: stills 10 to 14 s; motion 2.1 s a frame, 144 frames in 5 min.

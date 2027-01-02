# Roof solar survey benchmark: gate report, 2 January 2027

**Overall: first version. Clearance and view checks pass on an assumed rule; no defect detection.**

The drone passes 2.75 m above a pitched roof whose panels sit on rails and L-feet. One panel is soiled, one cracked.

| Gate | Status | Evidence (`roof/qa-roof.json`) |
|---|---|---|
| Rotor tips clear of the roof | PASS | 1.77 m against an assumed 1.5 m |
| Gimbal within its range | PASS | pitch -74 to -71 degrees |
| Inspection camera sees the panels | PASS | No blocked frames |
| Film camera sees the drone | PASS | No hidden frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Finding the faults | UNVERIFIED | Faults are modelled for the pictures; nothing detects them. No thermal camera |
| Faults in the film | UNVERIFIED | The soiled panel is visible; the cracked one is shown only in a still |
| Photorealism | FAIL | Claude's judgement: flat splash shapes, crack drawn on top, uniform trees and roof |

# Quarry haulage benchmark: gate report, 2 January 2027

**Overall: first version. Edge distance and view checks pass; no vehicle dynamics.**

A driverless dumper backs to a tip edge, raises its body and lowers it again.

| Gate | Status | Evidence (`haulage/qa-haulage.json`) |
|---|---|---|
| Tyres stay behind the edge | PASS | 421 mm at the closest |
| Wheels stay on the road | PASS | Lowest point 1.1 mm above it |
| Load goes over the edge | PARTIAL | 411 of 420 lumps; set paths, not a granular model |
| Film camera sees the dumper | PASS | No hidden frames |
| Frame integrity | PASS | 240 frames, none black, frozen or jumping |
| Edge stability, berm design, site rules | UNVERIFIED | Edge distance is chosen, not engineered |
| Navigation and braking | UNVERIFIED | Scripted drive, 2.75 m/s peak |
| Photorealism | FAIL | Claude's judgement: flat road, clean truck, no dust |

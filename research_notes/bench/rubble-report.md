# Rubble clearing benchmark: gate report, 2 January 2027

**Overall: first version. Clearance, stability estimate and view checks pass; no debris mechanics.**

The excavator takes broken concrete from a pile and drops it on a spoil heap in front of a damaged building.

| Gate | Status | Evidence (`rubble/qa-rubble.json`) |
|---|---|---|
| Arm clears its own tracks | PASS | 1321 mm |
| Static tipping margin | PASS | 738 mm, assumed masses |
| Film camera sees the bucket | PASS | No hidden frames |
| Frame integrity | PASS | 273 frames, none black, frozen or jumping |
| Survivor or void detection | UNVERIFIED | Not modelled; not a rescue procedure |
| Soil or rock mechanics, hydraulic force | UNVERIFIED | Not modelled; lumps follow set paths |
| Photorealism | FAIL | Claude's judgement: flat building walls, repeated debris, no dust |

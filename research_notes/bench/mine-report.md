# Underground loading benchmark: gate report, 2 January 2027

**Overall: first version. Clearance, stability estimate and view checks pass; no rock mechanics.**

The excavator digs broken rock in a drift, swings and loads a driverless dumper.

| Gate | Status | Evidence (`mine/qa-mine.json`) |
|---|---|---|
| Bucket clears the dumper | PASS | No intersections; lowest bucket point over the body is 293 mm above the rim |
| Arm clears its own tracks | PASS | 1315 mm |
| Static tipping margin | PASS | 746 mm, assumed masses |
| Film camera sees the bucket | PASS | No hidden frames |
| Frame integrity | PASS | 273 frames checked; frames 219 to 224 were first written corrupt and were rendered again |
| Soil or rock mechanics, hydraulic force | UNVERIFIED | Not modelled; lumps follow set paths |
| Ventilation, ground support, mine rules | UNVERIFIED | The drift is invented |
| Photorealism | FAIL | Claude's judgement: faceted stones, clean paint, no dust |

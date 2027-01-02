# Bridge bearing inspection benchmark: gate report, 2 January 2027

**Overall: first version. Clearance and view checks pass on an assumed rule; no wind or defect detection.**

The six-rotor drone flies outside the deck edge and photographs a laminated bearing on the outer girder.

| Gate | Status | Evidence (`bridge/qa-bridge.json`) |
|---|---|---|
| Rotor tips clear of the structure | PASS | 0.79 m against an assumed 0.7 m |
| Gimbal within its range | PASS | pitch -4 to -1 degrees |
| Inspection camera sees the bearing | PASS | No blocked frames |
| Film camera sees the drone | PASS | No hidden frames; drone at least 49% of frame width |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Image detail | UNVERIFIED | 0.15 mm a pixel by geometry; no blur, focus or lighting limit modelled |
| Flying near a bridge | UNVERIFIED | No wind, loss of satellite position under the deck, or obstacle sensing |
| Photorealism | FAIL | Claude's judgement: clean steel, simple vehicles, flat river banks |

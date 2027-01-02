# Ship hull inspection benchmark: gate report, 2 January 2027

**Overall: first version. Clearance and view checks pass on an assumed rule; no hull measurement.**

The vehicle moves along the turn of the bilge under a moored ship, lighting fouling, weld seams and anodes.

| Gate | Status | Evidence (`hull/qa-hull.json`) |
|---|---|---|
| Vehicle stays clear of the hull | PASS | 1.07 m against an assumed 0.4 m; tether 1.99 m |
| Vehicle camera sees the point inspected | PASS | No blocked frames |
| Film camera sees vehicle and point | PASS | No hidden frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Coating condition, thickness, fouling grade | UNVERIFIED | Nothing is measured |
| Current, thrust, tether drag | UNVERIFIED | Not modelled |
| Photorealism | FAIL | Claude's judgement: smooth hull paint, repeated barnacles, dark vehicle |

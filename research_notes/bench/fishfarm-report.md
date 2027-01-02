# Fish farm net inspection benchmark: gate report, 2 January 2027

**Overall: first version. Clearance and view checks pass on an assumed rule; no current or tear detection.**

The underwater vehicle moves along a salmon pen's side net to a torn patch.

| Gate | Status | Evidence (`fishfarm/qa-fishfarm.json`) |
|---|---|---|
| Vehicle stays clear of the net | PASS | 0.69 m against an assumed 0.4 m; tether 1.58 m |
| Vehicle camera sees the tear | PASS | No blocked frames |
| Film camera sees vehicle and tear | PASS by ray check | No hidden frames |
| Tear readable in the film | PARTIAL | Claude's judgement: faint behind fish; clear in the still |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Current, thrust, tether drag, finding the tear | UNVERIFIED | Not modelled; no sonar or detection |
| Photorealism | FAIL | Claude's judgement: identical smooth fish, frayed ends look like tubes |

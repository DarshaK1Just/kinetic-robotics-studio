# Orchard picking benchmark: gate report, 2 January 2027

**Overall: first version. Grasp and clearance checks pass; one frame is blocked.**

The picking cart of the glasshouse scene takes three apples from a trellised row. Every leaf starts on a branch.

| Gate | Status | Evidence (`orchard/qa-orchard.json`) |
|---|---|---|
| Grasp point | PASS | 0 mm error against the scripted fruit position |
| Fingers clear unripe fruit | PASS | 27.8 mm |
| Film camera sees the target | PARTIAL | 1 frame of 259 blocked by the elbow joint |
| Frame integrity | PASS | 259 frames, none black, frozen or jumping |
| Fruit detection and ripeness | UNVERIFIED | Positions are known in advance |
| Stem detachment, bruising, leaf contact | UNVERIFIED | Not modelled |
| Outdoor driving and stability | UNVERIFIED | The cart does not move |
| Photorealism | FAIL | Claude's judgement: repeated leaves, bare straight posts, glossy fruit |

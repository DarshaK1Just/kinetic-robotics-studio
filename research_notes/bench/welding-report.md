# Welding benchmark: gate report, second round, 1 January 2027

**Overall: not passed. The engineering checks pass; realism still falls short of industrial footage. No full film rendered.**

## What changed since the first round
A 2.16 m fabricated girder on a headstock and tailstock replaces the small table. Finished girders on trestles, offcut bins,
leaning stock, oil and scale on the floor. Harder light. Sparks vary in speed, size, length and life; denser fume; motion blur.
The shot is now two takes (approach and strike, then a cut to the growing bead). The web page rebuilds hose and effects.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| Joint limits, speed, continuity, wrist singularity | PASS | `qa-motion.json` (arm and cycle unchanged) |
| Torch angle, contact and travel speed | PASS | 0.000 mm off seam, 6.67 mm/s |
| Collisions, whole cycle | PASS, with limits | `qa-collisions.json`: 0 pairs, 1,545 objects. Surface overlaps and hulls only |
| Nothing unsupported | PASS | `qa-static.json`: 0 of 1,545 |
| Camera path | PASS | `qa-camera.json`: 13 cm closest approach, torch visible in all 120 frames (run before two background objects were moved) |
| Frame integrity | PASS | 120 frames, none black or frozen; the one large change is the cut. Frame 84 first rendered smeared across the cut and was redone |
| Bead readable, approach readable (last round's faults) | PASS | `motion-sheet.jpg` |
| Large workpiece, positioner, working shop (last round's faults) | PASS | `stills/`, `before-after.jpg` |
| Photorealism against real footage | FAIL | Claude's judgement: close-ups convince; wider views still look clean and even. Paint and floor wear are too regular |
| Welding effects | FAIL | Better. Sparks still read as straight streaks; the arc glare does not bloom or flare like a lens would |
| Playback watched as video | UNVERIFIED | Claude checked frames, not playback |
| Web motion parity | PASS | 0.000 mm at 27 sampled times |
| Web visual parity | FAIL | Hose and effects now present and textures tinted to match; lighting, paint and fume remain visibly simpler |
| Web size and frame rate | PASS, narrow | 4.3 MB GLB plus textures; 60 fps (vsync cap), 1920x993, 413k triangles, 89 draw calls, this laptop only |
| Payload, wrist moment, stiffness, heat, process accuracy | UNVERIFIED | Not modelled; no measured MIG data |
| Study of deployment video | FAIL | No footage watched |

## Measured
Stills 1920x1080: 24 to 56 s. Motion frames 960x540: about 6 s each after the first (first 127 s, cold start); 120 frames in 14 min.
Scene: 3,133 objects, 657k triangles, 452 MB of textures. Graphics memory was not re-measured this round (about 1.1 GB last round).

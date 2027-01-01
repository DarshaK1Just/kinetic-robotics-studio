# Welding benchmark: gate report, 1 January 2027

**Overall: FAIL. No full film, and no second industry, until the failed gates pass and the owner approves.**

## Gates
| Gate | Status | Evidence |
|---|---|---|
| Research, 500 to 750 sources | PASS on count | 541 separate documents. Many read only in part; only samples rechecked |
| Study of deployment video | FAIL | No footage was watched |
| Joint limits, speed, acceleration, continuity | PASS | `qa-motion.json`: every joint 69 deg or more from its limit, peak 26% of rated speed |
| Wrist singularity | PASS | Wrist at least 41.7 deg from lock on straight moves (first run: 0 deg, fixed) |
| Torch angle, contact and travel speed | PASS | 0.000 mm off seam, 6.67 mm/s (first run: spike to 168 mm/s, fixed) |
| Self and cell collision, whole cycle | PASS, with limits | `qa-collisions.json`: 0 pairs at 1,022 moments, 96 Hz in the shot. Surface overlaps and convex hulls only (first run: conduit through forearm, fixed) |
| Nothing unsupported | PASS | `qa-static.json`: 0 of 1,097 (first run 66, including a roof 60 cm above its beams) |
| Camera path | PASS | `qa-camera.json`: 46 cm clearance, torch visible in all 96 frames, no empty pixels |
| Frame integrity | PASS | `motion-frames.json`: no black, frozen or jumping frames, at most 0.47% clipped |
| Playback watched as video | UNVERIFIED | Claude checked the contact sheet and single frames, not playback. Owner to watch `weld-motion.mp4` |
| Textures and UVs in Blender | PASS | Scanned CC0 surfaces; no missing texture seen |
| Photorealism beside real photos | FAIL | Arm and torch hold up. Cell is too clean and sparse, workpiece far simpler than real weldments, no positioner, lighting flat |
| Cinematography of the motion shot | FAIL | The approach barely reads, and torch and conduit hide the new bead |
| Welding effects | FAIL | Arc and spill convincing; sparks are too alike, fume barely visible, no motion blur |
| Web export size | PASS | 4.1 MB GLB |
| Web motion parity | PASS | 0.000 mm at 27 sampled times |
| Web visual parity | FAIL | No moving conduit, arc, sparks, fume or bead; flat paint |
| Web frame rate | PASS, narrow | 60 fps (vsync cap), 1920x993, 303k triangles, 69 draw calls, headless Chrome on this laptop only |
| Payload, wrist moment, stiffness, heat | UNVERIFIED | Not modelled |
| Process accuracy (bead size, spark physics) | UNVERIFIED | No measured MIG data found |

## Measured
| Item | Value |
|---|---|
| Still, 1920x1080, 192 samples | 23 to 59 s |
| Motion frame, 960x540, 64 samples | 4.6 s average, 5.9 s worst (96 frames in 7.3 min) |
| Graphics memory used by a render | about 1.1 GB (peak 4.6 of 8 GB with other programs) |
| Scene | 1,670 objects, 547k triangles, 33 textures, about 485 MB of texture memory |
| 18 s film at 1080p, if frames cost as much as the stills | about 3 to 7 hours (estimate) |

## Three directions compared (`three-directions.jpg`)
A, arc as the only key light: dramatic, hides the machine. B, daylight through the fence: shows scale, machine and safety. C, overhead: clear layout, no sense of place. **B chosen**, by Claude's judgement.

## Reusable, and not yet
See `workbench/tools/studio/README.md`. Geometry, materials, hall parts and export carry over; `weld.py`, `qa.py` and `export.py` still assume welding.

## Next, in order
1. A positioner with a large weldment, crowded surroundings, grime and stronger lighting contrast.
2. Move the shot camera to the leading side so the bead shows; longer approach.
3. Varied spark sizes and paths, visible fume, motion blur.
4. Conduit and effects in the web version.

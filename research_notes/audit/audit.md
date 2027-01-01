# Audit of the existing Blender work, 1 January 2027

Measured with `workbench/tools/checks/audit_scenes.py` (geometry only, no rendering) and a count of every exported model.

## Verdict
Nothing here meets the brief. The fault is the method, not the finish.

## Robot models (10 GLB files)
| Check | Result |
|---|---|
| Meshes with UV mapping | 0 |
| Texture maps | 0 |
| Animations stored in the file | 0 |
| Joint limits, masses or collision shapes | none |
| Triangles | 22,098 to 174,894, spent on lathe rings and bolts rather than form |

## Scenes (54 recipes; earlier notes and commit d2dcd07 wrongly say 66)
| Check | Scenes failing |
|---|---|
| No image texture on any material | 35 of 54 |
| Textured materials overall | 62 of 914 |
| More than 30% of the frame is bare floor | 28 of 54 |
| More than 25% of the frame is empty sky or nothing | 6 of 54 |
| Something within 15 cm of the camera | 4 of 54 |
| Props with nothing under or touching them | 38 of 54 |

Confirmed by size and position in the data: leaves not joined to stems (forestry, orchard, greenhouse and the house plant),
terraces hanging in the air (line marking), solar panels with no mounts (roof survey), pallet boards with no bearers (palletising).
Ceiling lights and spark streaks are also counted as floating, so treat that row as an upper bound.

## Not measured yet
Self-collision through a full motion, joint speed and acceleration, per-frame camera sweeps, flicker, and real-time speed of the new models on the site.

## Decision
- All 10 robot models: replace for film. On the site they stay until a better one passes the gates, because the code shapes they replaced were worse.
- All 54 scene recipes: retire. None goes to final render.
- Welding film: finish it only as the "before" comparison.
- Keep: simulation controls, workflow data, learning content, the model loader, and the render and export tooling.

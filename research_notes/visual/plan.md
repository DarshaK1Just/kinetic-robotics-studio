# Visual quality plan (1 January 2027)

Target image: `weld-target.png`, path traced in Blender Cycles from the same models the site loads
(`blender -b -P workbench/tools/still.py -- out.png`). 1920×1080, 256 samples, 28 s on the RTX 5060 laptop.

## Why the live weld looks generated
- The arc is a large soft white ball. A real arc is a tiny, very bright point that lights everything near it.
- Sparks are thin lines that fade in the air: no bounce, no cooling from white to red, no varied length.
- The weld bead is a flat grey strip that never glows or cools.
- Nothing has wear, and surfaces have no soft contact shadows.

## How to present it
| | Live 3D (today) | Film loop (Cycles video) | Both (recommended) |
|---|---|---|---|
| Looks | Good game | Close to product film | Film first, live on request |
| Touch, jog, block | Yes | No | Yes, after "Interact" |
| Cost per scene | Seconds to load | About 84 min render for a 6 s, 30 fps loop | As film, for chosen scenes only |

Render cost: 180 frames × 28 s = 84 min a loop. All 1,328 distinct scenes would be about 77 days of
non-stop rendering, and all 3,001 use cases about 175 days. About 40 hero loops is about 56 hours.

## What "all 3,001" consists of
9 robot types (Arm 740, Mobile 660, Gantry 501, Field 360, Drone 240, Assisted 180, Quadruped 160,
Underwater 140, Humanoid 20), 30 industries, 149 workflows. Improve the shared parts and every use case
that uses them improves.

## Order of work
1. Welding scene, both ways: film loop, plus live effects rebuilt (small arc core, bouncing cooling
   sparks, glowing bead, fume, flicker, baked soft shadows). Approve this before anything else.
2. The other 8 robot types in Blender, with wear and labels.
3. 30 industry environments with baked lighting.
4. Film loops for about 40 hero scenes; live 3D for the rest.

## Limits
- A test still is not the website. Live 3D in a browser will come close on light and motion, not equal it.
- "98% real life" for 3,001 live scenes is not a promise that can be made.
- Not yet tested: video encoding, file size, baked lightmaps in the browser (glTF has no lightmap slot,
  so they have to be wired up by hand).

## Sources
- https://tympanus.net/codrops/2026/12/22/the-spark (GPU particle welding sparks in Three.js)
- https://discourse.threejs.org/t/how-to-setup-lightmap-bake-from-blender-to-gltf/34924
- https://blog.xiris.com/blog/minimize-excessive-spatter-on-gmaw (spatter behaviour)

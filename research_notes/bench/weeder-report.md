# Weeding benchmark: gate report, 1 January 2027

**Overall: first version. Contact and crop checks pass; realism is close in the stills but not proven against footage.**

A four-wheel machine straddling a lettuce bed: parallelogram hoe units with side knives that open round each plant and
close between them, fixed sweeps between rows, depth wheels, crop cameras, work lamps, solar canopy. Weeds the blades
reach are left lying and the worked soil turns darker. Design follows `research_notes/visual/benchmarks.md`.

| Gate | Status | Evidence (`weeder/qa-weeder.json`) |
|---|---|---|
| Knives miss the crop | PASS | 71 mm from the nearest stem, 30 s at 48 Hz, knife speed 0.53 m/s peak |
| Tool arms against leaves | FAIL, small | Arms pass 81 mm from a stem; outer leaves reach about 129 mm, so they would be brushed |
| Wheels on the ground, off the bed | PASS | Tyre lowest point -1.0 to 0.6 mm from ground; 153 mm clear of the bed edge |
| Frame clears the crop | PASS | 85 mm above a 125 mm canopy |
| Camera path | PASS | No frame aimed into the ground |
| Frame integrity | PASS | 96 frames, none black, frozen or jumping |
| Motion shot framing | PASS on second try | First version ended on the side panel with the tools tiny |
| Depth wheels off the crop | PASS on second try | First version rolled over the lettuce |
| Photorealism | FAIL, narrow | Claude's judgement: soil, crop and close-up convince; paint and panels are too clean, no dust or mud on the machine, plants repeat six shapes |
| Compared side by side with deployment photos | UNVERIFIED | Not done for this scene |
| Soil forces, traction, power, overlap between machine parts | UNVERIFIED | Not checked |
| Web version | NOT DONE | Blender only |

Correction: the first version's soil clods were hidden under the ground by a code mistake; fixed and re-rendered.

Measured: stills 15 to 20 s; motion about 4 s a frame, 96 frames in 6 min. 33,236 objects, 54.6 million triangles,
almost all instanced plants and clods.

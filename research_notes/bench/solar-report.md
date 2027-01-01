# Solar cleaning benchmark: gate report, 1 January 2027

**Overall: first version. Contact checks pass; not yet at footage level.**

A waterless cleaner spanning a tilted row of 72-cell modules: four wheels on the frame edges, side guide rollers,
a helical microfibre brush, clean glass behind it and dusty glass ahead. CC0 sand and desert sky.

| Gate | Status | Evidence |
|---|---|---|
| Wheels stay on the frame | PASS | `solar/qa-solar.json`: -0.00 to 0.21 mm over 60 s, 13.2 m |
| Brush touches glass, rigid parts do not | PASS | 6 mm bristle press (a modelling choice); lowest rigid part 19.9 mm above |
| Subject visible along the camera path | PASS | 0 of 96 frames blocked |
| Frame integrity | PASS | 96 frames, none black, frozen or jumping; 0% clipped |
| Motion shot framing | PASS on second try | First version cut the robot off at the edge and hid the brush |
| Visible, measurable outcome | PASS | Clean against dusty glass |
| Photorealism | FAIL | Claude's judgement: sky and modules convince; ground now has pebbles but no vehicle tracks read, drive housings are plain boxes, dust is thin |
| Compared side by side with deployment photos | UNVERIFIED | Not done for this scene |
| Overlap between the robot's own parts, structure loads, power, traction | UNVERIFIED | Not checked |
| Web version | NOT DONE | Blender only |

Correction: the first version's stones were placed 40 m under the ground by a code mistake; fixed and re-rendered.

Measured: stills 11 to 16 s; motion 2 s a frame, 96 frames in 3 min. 18,286 objects, 1.6 million triangles
(mostly instanced stones and modules).

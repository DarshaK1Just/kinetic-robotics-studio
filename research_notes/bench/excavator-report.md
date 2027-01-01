# Tracked excavator benchmark: gate report, 1 January 2027

**Overall: first version. Stroke, clearance and static tipping checks pass on assumed masses; no soil or hydraulic physics.**

A 3.5 t class tracked excavator digs a trench to 0.5 m, swings 76 degrees and dumps on a spoil heap.

| Gate | Status | Evidence (`excavator/qa-excavator.json`) |
|---|---|---|
| Arm stays within reach | PASS | At most 90% extended |
| Ram stroke ratios plausible | PASS on second design | Boom 1.39, stick 1.18, bucket 1.16; the first boom mounting gave 2.02 |
| Static tipping | PASS on assumed masses | Centre of mass at least 736 mm inside the track footprint |
| Stick and bucket clearance | PASS | Stick end 220 mm above ground; bucket 1.17 m from the tracks when low |
| Bucket tip speed | UNVERIFIED | Peak 3.05 m/s after slowing the film from 5.6 m/s; no machine data compared |
| Camera sees the bucket | PASS | Hidden in 0 of 273 frames |
| Frame integrity | PASS | 273 frames, none black, frozen or jumping |
| Soil behaviour, ground pressure, hydraulics | UNVERIFIED | Ground is a height map; falling soil is scripted |
| Photorealism | FAIL, narrow | Claude's judgement: plain horizon, no operator, no dust, smooth bodywork |

Measured: stills 11 to 13 s; motion 1.9 s a frame, 273 frames in 9 min; 1,050 objects.

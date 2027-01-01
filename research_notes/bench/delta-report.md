# Delta picker benchmark: gate report, 1 January 2027

**Overall: first version. Pick accuracy and linkage checks pass, on limits I assumed and tuned the path to meet.**

A three-arm delta robot lifts red and blue packets off a moving belt into two trays; silver packets stay on the belt.

| Gate | Status | Evidence (`delta/qa-delta.json`) |
|---|---|---|
| Cup meets the packet on the moving belt | PASS | 0.0 mm position, 0.7 mm/s relative speed, 11 picks |
| Forearms keep their length | PASS | 0.0001 mm, so the linkage closes |
| Upper arm range and speed | PASS on second path | -36.5 to 93.3 deg, 810 deg/s against assumed limits of -45 to 95 and 900 |
| Camera sees the cup | PASS | Hidden in 0 of 144 frames |
| Frame integrity | PASS | 144 frames, none black, frozen or jumping |
| Arms against frame, trays and packets | UNVERIFIED | Not tested |
| Photorealism | FAIL | Claude's judgement: identical packets, clean belt, no cables, flat walls |
| Vision, vacuum grip, payload, hygiene | UNVERIFIED | Motion is scripted; 120 picks a minute is the script's rate, not a measured one |

Measured: stills 12 to 14 s; motion 2 s a frame, 144 frames in 5 min; 291 objects.
This sorts packets. The recycling `sorting` scene, which research says should show misses and detection, is not built.

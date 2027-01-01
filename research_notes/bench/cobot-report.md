# Collaborative arm screwdriving benchmark: gate report, 1 January 2027

**Overall: first version. Position, speed and clearance checks pass on assumed limits; no force or safety model.**

A collaborative arm picks four screws from a feeder and drives them into a gearbox cover in a cross pattern.

| Gate | Status | Evidence (`cobot/qa-cobot.json`) |
|---|---|---|
| Screws land in the holes | PASS | Within 0.08 mm, by construction |
| Joint and tool speed | PASS on a slower cycle | 158 deg/s against assumed 180; 0.95 m/s against assumed 1.0 |
| Reach | PASS | At most 76% of arm length |
| Clear of the part between holes | PASS | 31.5 mm |
| Camera sees the tool | PASS | Hidden in 0 of 278 frames |
| Frame integrity | PASS | 278 frames, none black, frozen or jumping |
| Whole arm in frame | PARTIAL | Top of the elbow touches the frame edge in the last third |
| Force limiting, person detection, safety rating | UNVERIFIED | Not modelled; no claim that it is safe beside people |
| Photorealism | FAIL, narrow | Claude's judgement: uniform wall, simple controller, no cables on the bench |

Measured: stills 11 to 15 s; motion 2.2 s a frame, 278 frames in 10 min; 669 objects.

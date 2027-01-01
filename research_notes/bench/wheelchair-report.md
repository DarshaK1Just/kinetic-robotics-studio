# Wheelchair arm benchmark: gate report, 1 January 2027

**Overall: first version. Cup handling checks pass; no person is modelled, so nothing here shows it is safe to use.**

An arm mounted on a wheelchair picks a cup off a side table and holds it level at drinking height.

| Gate | Status | Evidence (`wheelchair/qa-wheelchair.json`) |
|---|---|---|
| Cup stays level | PASS by construction | 0 degrees |
| Cup speed | PASS on a slower lift | 0.28 m/s against assumed 0.3; the first lift reached 0.36 |
| Arm and cup clear of the chair | PASS | 137 mm from the chair mesh |
| Over the table | PASS | Never below the table top |
| Camera sees the cup | PASS | No hidden frames |
| Frame integrity | PASS | 216 frames, none black, frozen or jumping |
| Person, drinking, force limiting, user control | UNVERIFIED | Not modelled |
| Photorealism | FAIL, narrow | Claude's judgement: flat leaves, uniform wood and walls, no cables on the chair |

The wheelchair is the CC0 Poly Haven model already in `assets/polyhaven/`.

# Meal assistance benchmark: gate report, 2 January 2027

**Overall: first version. Speed, clearance and view checks pass; nobody is modelled.**

The wheelchair arm scoops khichdi from a bowl and holds the spoon at mouth height.

| Gate | Status | Evidence (`meal/qa-meal.json`) |
|---|---|---|
| Spoon stays level | PASS | 0 deg, set by the script |
| Spoon speed within assumed limit | PASS | 0.246 m/s against 0.3 |
| Arm clears the chair | PASS | 169 mm |
| Spoon clears the dish wall | PASS | 10.9 mm |
| Film camera sees the spoon | PASS | No hidden frames |
| Frame integrity | PASS | 240 frames, none black, frozen or jumping |
| Person, mouth detection, force limiting | UNVERIFIED | No person is modelled; not a medical device |
| Food handling | UNVERIFIED | Food appears on the spoon by script and the bowl does not empty |
| Photorealism | FAIL | Claude's judgement: grainy toy-like food and plant, plain room |

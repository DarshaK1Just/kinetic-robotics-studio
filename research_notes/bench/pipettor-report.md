# Cartesian pipetting benchmark: gate report, 1 January 2027

**Overall: first version. Position and clearance checks pass; no liquid physics.**

A Cartesian lab robot draws reagent into eight tips and fills four columns of a 96-well plate.

| Gate | Status | Evidence (`pipettor/qa-pipettor.json`) |
|---|---|---|
| Tips stay off the well walls | PASS | At least 2.77 mm |
| Clear of plate and trough while travelling | PASS | 47.6 mm and 32.0 mm |
| Tips reach into the reagent | PASS | 7.0 mm |
| Camera sees the tips | PASS | No hidden frames |
| Frame integrity | See `pipettor/motion-frames.json` | First version had a fast pan at the start, then calmed |
| Dispensed volume accuracy, droplets, tip change | UNVERIFIED | 214 uL a well is the drawn geometry, not a measurement |
| Photorealism | FAIL, narrow | Claude's judgement: liquid barely reads in the wells from the film camera, no cables or wear |

Measured: stills 14 to 24 s; motion 2.6 s a frame, 163 frames in 7 min; 399 objects.

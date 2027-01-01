# Pharmaceutical filling benchmark: gate report, 1 January 2027

**Overall: first version. Geometry and motion checks pass; the close shots are the most product-like so far.**

Four needles fill 10 mL vials from the bottom up inside an isolator with glove ports; a SCARA arm takes stoppers from a
bowl feed and seats them downstream. The line indexes four vials every 3.6 s.

| Gate | Status | Evidence (`pharma/qa-pharma.json`) |
|---|---|---|
| Needle inside the vial neck | PASS | 4.8 mm radial clearance |
| Needles clear while the line moves | PASS | 27 mm above the vial rim |
| Needle tip stays above the liquid | PASS | 4 mm at the closest |
| Fill volume | PASS by construction | 10.0 mL, computed from the scripted level |
| Arm joint speed | PASS on third try | 540 deg/s against an assumed 600; first version asked 1,575 |
| Camera sees the vial neck | PASS | Hidden in 0 of 172 frames |
| Frame integrity | PASS | 172 frames, none black, frozen or jumping |
| Photorealism | FAIL, narrow | Claude's judgement: spotless and evenly lit, flat gloves, conveyor has no visible drive |
| Fluid, airflow, sterility, particles | UNVERIFIED | Nothing simulated; the isolator is not engineered and claims no cleanliness grade |
| Compared with real filling-line footage | UNVERIFIED | No footage studied |

Measured: stills 20 to 26 s; motion 3 s a frame, 172 frames in 9 min; 483 objects.

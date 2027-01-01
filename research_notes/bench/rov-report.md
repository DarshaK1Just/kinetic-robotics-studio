# Underwater benchmark: gate report, 1 January 2027

**Overall: first version. Arm and clearance checks pass; realism is close in stills but not checked against footage.**

An open-frame inspection vehicle with eight ducted thrusters, syntactic foam, pressure housings, camera dome, four lamps,
sonar, tether and a manipulator holding a cathodic-protection probe. It holds station over a fouled subsea pipeline and
touches an anode bracelet. Water is a real scattering and absorbing volume, with drifting particles.

| Gate | Status | Evidence (`rov/qa-rov.json`) |
|---|---|---|
| Arm inside its joint limits | PASS on second try | First hover position put the shoulder 9 deg past its limit |
| Probe reaches the target while the vehicle drifts | PASS | 0.1 mm at the mesh, analytic IK at 96 Hz, peak joint speed 20 deg/s |
| Vehicle clear of pipe and seabed | PASS, with limits | Closest 57.6 mm (the probe handle). Growth, rocks and tether not tested |
| Probe visible along the camera path | PASS, minor | Thin weed strands cross the tip in 17 of 120 frames |
| Frame integrity | PASS | 120 frames, none black, frozen or jumping |
| Motion shot framing | PASS on second try | First version ended with the vehicle mostly out of frame |
| Photorealism | FAIL, narrow | Claude's judgement: growth and water convince; rocks look like flat slates, vehicle too clean, no silt kicked up |
| Compared side by side with deployment photos | UNVERIFIED | No underwater photographs were studied beyond the earlier research text |
| Thrust, buoyancy, drag, tether forces, reading accuracy | UNVERIFIED | Motion is scripted, not simulated |
| Web version | NOT DONE | Blender only |

Measured: stills 14 to 22 s; motion 3.4 s a frame, 120 frames in 7 min; 12,548 objects.
Shows one task (anode reading). Hull, fish farm, reef and dam scenes still need their own sets.

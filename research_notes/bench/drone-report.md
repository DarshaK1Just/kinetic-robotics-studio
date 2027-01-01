# Inspection drone benchmark: gate report, 1 January 2027

**Overall: first version. Clearance, gimbal and framing checks pass; the hardware reads well, the scene does not yet pass as footage.**

A six-rotor aircraft with gimbal camera, lidar, satellite antennas and battery photographs the eroded leading edge of a
stopped wind turbine blade, descending 3.5 m along it in 5 s. The blade is about 50 m long with chips, pits and one crack.

| Gate | Status | Evidence (`drone/qa-drone.json`) |
|---|---|---|
| Rotors clear of the blade | PASS | Closest rim point 3.68 m from a blade vertex, 48 Hz |
| Gimbal inside its range and on target | PASS by construction | Pitch 4.8 to 8.1 deg; the pose is solved from the target, so this is not an independent test |
| Image detail on the blade | PASS on paper | 0.23 mm per pixel, assuming an 85 mm lens and an 8,192 px sensor |
| Drone visible to the film camera | PASS | Hidden in 0 of 120 frames |
| Frame integrity | PASS | 120 frames, none black, frozen or jumping |
| Motion shot framing | PASS on second try | First version set the drone against the white tower and cut off a rotor |
| Photorealism | FAIL | Claude's judgement: flat ground with streaks, clean airframe, blade reads as a pole in the motion shot, no haze |
| Compared with real inspection footage | UNVERIFIED | No footage studied |
| Flight dynamics, wind, GNSS error, rotor wash, battery | UNVERIFIED | Motion is scripted |
| Web version | NOT DONE | Blender only |

Measured: stills 8 to 12 s; motion 1.6 s a frame, 120 frames in 3 min; 11,440 objects.
Shows one task (blade). Bridge, power line, roof and stock-count scenes still need their own sets.

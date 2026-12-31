# Sources and third-party notices

The website's source links and `src/content.json` preserve the original owners,
URLs, context and visual-type labels. Manufacturer/reference photographs and
screenshots are loaded from original HTTPS URLs by default, not claimed as our
original photography. No rights clearance for commercial redistribution is implied.

Reference owners include Espressif Systems, Raspberry Pi Ltd, Adafruit Industries,
Open Robotics / Gazebo and ROS contributors, PlatformIO, NVIDIA, Hugging Face and
robot project contributors. University learning sources include MIT
OpenCourseWare, MIT Underactuated Robotics, Northwestern Modern Robotics and
Carnegie Mellon University's robotics curriculum.

YouTube is an optional third-party service. Python optionally downloads Pyodide
v314.0.4 from jsDelivr. Review their current licenses and privacy terms before
public deployment. No credentials or private repositories are bundled.

The three bundled silent teaching clips and conceptual robot are original
programmatic illustrations/computations. They are not passed off as real product
photographs or native simulator captures. Images within referenced third-party
projects may carry different terms from repository code.

## Robotics field guide

The standalone build includes Three.js r160 (MIT), a selection of Lucide icons
(ISC and upstream notices), and the Inter variable Latin font (SIL Open Font
License). License texts are in `src/vendor/*-LICENSE` and embedded in the
page under `third-party-licenses`. Field guide imagery is AI-generated editorial
illustration. It does not depict or authenticate any named deployment. The
workcell animation uses programmatic geometry and inverse kinematics.

## Robot models

`workbench/public/robots/` holds simplified GLB conversions of the Unitree G1, Unitree Go2, Universal Robots UR5e and KUKA LBR iiwa 14 models from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie). Each licence sits beside its model. Trademarks belong to their owners; no endorsement is implied. Regenerate with `node scripts/convert-robots.mjs <menagerie checkout>` from `workbench/`.

# Robotics from a first model to a supervised pilot

## How should a beginner choose a stack?

### Takeaway
Use one matched OS, ROS 2 and Gazebo combination throughout an exercise. Gazebo recommends Ubuntu 26.04, ROS 2 Lyrical and Gazebo Jetty for a new installation, and lists 24.04, Jazzy and Harmonic as the previous supported LTS combination. [Gazebo compatibility matrix](https://gazebosim.org/docs/latest/ros_installation/)

### Cited Findings
- ROS 2 vendor packages provide the default Gazebo version for supported pairs. Mixing a non-default pair can prevent use of precompiled ROS packages. [Gazebo installation](https://gazebosim.org/docs/latest/ros_installation/)
- A topic carries typed messages, an action supports feedback and cancellation, and a bag can record and replay a stream. [ROS topics](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Topics/Understanding-ROS2-Topics.rst), [actions](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Tutorials/Beginner-CLI-Tools/Understanding-ROS2-Actions/Understanding-ROS2-Actions.rst), [recording](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Tutorials/Beginner-CLI-Tools/Recording-And-Playing-Back-Data/Recording-And-Playing-Back-Data.rst)
- A time-buffered frame tree lets software convert sensor coordinates to another frame. A topic may appear silent when its quality of service policies conflict. [tf2](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Tf2.rst), [QoS](https://github.com/ros2/ros2_documentation/blob/jazzy/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst)

### Inferences
- Start the repository exercises on Jazzy because the [bundled publisher](../../native-labs/15_ros_talker.py) names it explicitly. Have the student inspect two status messages per second and replay a recording before diagnosing a mobile robot. Inspect the [cube model](../../native-labs/13_gazebo_world.sdf) separately from the [camera mount](../../native-labs/14_robot.urdf), which is a visual frame example.

### Gaps
- The teaching machine did not expose ros2 or gz commands. The ten Python checks in [17_fault_tests.py](../../native-labs/17_fault_tests.py) passed locally. Native simulator behavior, model performance and hardware response remain unverified.

## How do control, navigation and manipulation fit?

### Takeaway
Build a small closed loop, measure it, then add a goal or a task stage. [Gazebo drive](https://gazebosim.org/docs/latest/moving_robot/), [Nav2](https://docs.nav2.org/jazzy/getting_started/quickstart/quickstart/), [MoveIt](https://moveit.picknik.ai/main/doc/tutorials/pick_and_place_with_moveit_task_constructor/pick_and_place_with_moveit_task_constructor.html)

### Cited Findings
- A Gazebo base needs links, joints and physical properties. A simulated lidar can measure a wall before contact. ros_gz_bridge translates configured message pairs. [Model](https://gazebosim.org/docs/latest/building_robot/), [sensors](https://gazebosim.org/docs/latest/sensors/), [bridge](https://gazebosim.org/docs/latest/ros2_integration/)
- The controller manager binds controllers to hardware interfaces, and the DiffBot demo exposes wheel commands and state. [ros2_control architecture](https://control.ros.org/jazzy/doc/getting_started/getting_started.html), [DiffBot](https://control.ros.org/jazzy/doc/ros2_control_demos/example_2/doc/userdoc.html)
- The Nav2 demo requires an approximate initial pose before navigation. MoveIt Task Constructor composes planning stages. Open-RMF demonstrates coordination across mobile fleets and workcells. [Nav2 demo](https://docs.nav2.org/jazzy/getting_started/quickstart/quickstart/), [MoveIt task stages](https://moveit.picknik.ai/main/doc/tutorials/pick_and_place_with_moveit_task_constructor/pick_and_place_with_moveit_task_constructor.html), [Open-RMF](https://github.com/open-rmf/rmf_demos)

### Inferences
- Suggested capstone sequence: prove a measured wall offset, drive in simulation, cancel a trip, replan a blocked lift, delay a robot sharing a corridor. Record a trace for each expected refusal as well as each successful run.

### Gaps
- A simulated crossing cannot validate a site adapter, physical stopping distance or sustained throughput. Test each separately with local safeguards and authorization.

## Where should physical AI fit, and what requires independent verification?

### Takeaway
A model can propose actions under novel conditions. Independent checks should control task authority and physical risk. [OpenVLA](https://openvla.github.io/), [OSHA industrial robot safety](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4)

### Cited Findings
- LeRobot provides datasets, training and visualization tools. OpenVLA reports pretraining a 7B model on 970,000 robot episodes. Physical Intelligence reports generalization experiments in unfamiliar homes. [LeRobot](https://github.com/huggingface/lerobot), [OpenVLA](https://openvla.github.io/), [π0.5 project](https://www.pi.website/blog/pi05)
- Domain randomization demonstrated transfer for a specific object-localization task, with no universal guarantee for manipulation. [Tobin et al.](https://arxiv.org/abs/1703.06907)
- Nav2 documents that its Collision Monitor lacks hard real-time safety certification. OSHA highlights maintenance and troubleshooting as distinct exposure scenarios. [Nav2 Collision Monitor](https://docs.nav2.org/rolling/configuration_and_development/configuration_guide/core_servers/collision_monitor/configuring_collision_monitor_node/), [OSHA technical manual](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4)

### Inferences
- Keep scene and episode splits disjoint. Challenge a learned policy with distractors, missing targets and stale state. Compare successful tasks, wrong-object actions, abstentions, latency and operator interventions against a scripted baseline.
- For a future multi-vendor site, put independent safeguards below model decisions. Bind each job to an approved object, zone, time and operator. Require a fresh observation of the outcome before recording completion. A stale sensor, contested route or unexpected payload should enter a predesigned recovery state. Test and review maintenance, isolation and restart separately.

### Gaps
- No reviewed source establishes general reliability across sites or autonomous production readiness. A local qualified team must determine the hazards, controls and current requirements for a specific installation.

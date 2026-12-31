export const modules = [
  [
    'Baseline a real process',
    'Collect a full shift of arrivals, operator cycle times, rework, downtime, and part variability. Separate active handling time from the machine cycle. Estimate demand at the busiest interval. Deliver a process map, a time study, and a decision about which exception remains manual.',
    'https://www.nist.gov/el/intelligent-systems-division-73500/robotic-grasping-and-manipulation-assembly/assembly',
  ],
  [
    'Make the cell observable',
    'Create a machine-readable state model for requested, accepted, executing, held, complete and reconciled. Log command and observation timestamps separately. Verify one-to-one part traceability through a controller restart.',
    'https://docs.ros.org/en/jazzy/Concepts.html',
  ],
  [
    'Build a calibrated digital model',
    'Model real dimensions in URDF or SDF. Record uncertainty in extrinsics, workpiece pose, inertia and friction. Simulate nominal conditions and repeat with changed masses, sensor delay and a blocked route. Measure the transfer gap against observed traces.',
    'https://gazebosim.org/docs/latest/ros_installation/',
  ],
  [
    'Connect a mobile fleet',
    'Model traffic and destination reservations independently from motion authority. Replay network loss, a stale map and a blocked lift. Require a new observation before reconciling a delivery after a timeout.',
    'https://github.com/open-rmf',
  ],
  [
    'Integrate an arm and tool',
    'Use a controller that validates joint limits, tool geometry and a planning scene. Treat a successful path and a successful process as different claims. Require independent process evidence after motion.',
    'https://moveit.picknik.ai/main/doc/tutorials/tutorials.html',
  ],
  [
    'Evaluate a learned policy',
    'Establish a deterministic baseline. Compare policy outcomes on unseen environments, then test degraded sensors and out-of-distribution examples. In the learning lab, reset, train, replay and measure collisions under the same layout.',
    'https://robotics.farama.org/',
  ],
  [
    'Run Factory and Site Acceptance Tests',
    'Agree on test lots, run duration, pass rates and excluded faults before placing an order. The FAT confirms the supplied system against contract tests. The SAT confirms the integrated system at the actual site with representative operations and a signed exception log.',
    'https://www.osha.gov/otm/section-4-safety-hazards/chapter-4',
  ],
  [
    'Model the cost of running the cell',
    'Include tooling, integration, utilities, service, downtime, changeover and spares. Put ramp-up and sensitivity assumptions in the quote comparison. Evaluate labour capacity separately from cash savings.',
    'https://www.nist.gov/mep/advanced-manufacturing',
  ],
];

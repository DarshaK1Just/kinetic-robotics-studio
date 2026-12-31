# From application brief to purchase order

Start with a witnessed production run, a named process owner and one measurable outcome. At a print packing line, count undamaged cartons sent to dispatch per paid operator hour over a representative order mix. Pull at least one weak shift into the baseline so jam clearing, buffer starvation, changeovers and rework are visible. Preserve the raw event timeline and how each loss was classified. A robot’s advertised cycle time measures motion under the specified conditions. Your acceptance target should count good output from the whole workcell. [NIST assembly performance metrics](https://www.nist.gov/el/intelligent-systems-division-73500/robotic-grasping-and-manipulation-assembly/assembly)

## Walk the site

| Area | Capture during the visit | Acceptance evidence to request |
| --- | --- | --- |
| Work and demand | Part family and revision, incoming variation, dimensions and center of gravity, sequence by shift, peak arrival rate and downstream capacity | Representative production mix with rejected units and intervention time counted |
| Layout and services | Dimensioned plan, reach around fixtures, clear aisle and access widths, floor condition, anchoring limits, power, network, air, charging and environmental conditions | Marked installation drawing and interface schedule that match the shipped cell |
| Flow and people | Staffed crossings, maintenance and cleaning access, queue capacity, manual fallback, isolated commissioning area | Staff can identify the system state, follow recovery instructions and resume a known inventory state |
| Controls and data | Owning PLC or fleet manager, part ID, recipe versions, acknowledgement semantics, timeout behavior, who receives an exception and permissions for remote service | Trace from order to accepted part with a versioned controller backup and a demonstrated recovery |
| Service and supply | Local service technician, access hours, critical spares, replacement calibration, consumables and support renewal | Named contacts, spare part numbers, recovery demonstration and a handover pack |

Ask the site safety team and integrator to document the applicable risk assessment, the safeguarding boundary and responsibility for validation before freezing layout. Include foreseeable entry for maintenance and cleaning, and interrupted work that must be reconciled after restart. [OSHA robot systems technical manual](https://www.osha.gov/otm/section-4-safety-hazards/chapter-4)

## Issue one RFQ to qualified bidders

Use the same user requirements specification, drawings, sample parts, test quantities and assumptions for every bidder. Number each measurable requirement so suppliers can mark it met, conditional or excluded and attach evidence. Ask for a base configuration and a priced option for the highest-risk variant. A photo of a similar cell supports a discussion. Ask for a test with your sample material and acceptance criteria before committing to performance. [A3 integrator directory](https://www.automate.org/robotics/robotic-integrator-certification-program/meet-the-a3-certified-robot-integrators)

Include a named line item for the arm or vehicle, controller, tooling, fixtures and feeding, sensors, safeguarding, PLC or fleet integration, installation, freight, travel, commissioning, training, spares, warranties, software and recurring support. State currency, taxes, delivery milestones, trade terms, lead-time assumptions, source-code ownership and what triggers a change order. Require equivalent substitutions to carry evidence against the original requirement. Have the party quoting payload include the part, adapter, tooling and wiring, and verify the configured load against the actual posture and acceleration. [UR20 datasheet and load curves](https://www.universal-robots.com/manuals/EN/TechSheets/UR20_techsheet_pdf_online/UR20_techsheet_en.pdf)

### Compare cycle economics

Compute installed cost from the accepted scope. Divide it by annual net contribution, using measured hours recovered, recoverable throughput, demonstrated scrap savings and any incremental energy, staffing, consumables and support costs. Only count additional throughput at the contribution margin for volume the plant can actually sell. Check that throughput and labor savings do not monetize the same recovered time twice. Record operating hours, availability and the staffing assumptions beside every estimate.

| Example assumptions | Expected | Downside |
| --- | ---: | ---: |
| Installed investment | $150,000 | $175,000 |
| Redeployed time at $35 per hour | 2,000 h | 1,250 h |
| Annual scrap savings | $12,000 | $8,000 |
| Annual additional operating cost | $16,000 | $20,000 |
| Annual net contribution | $66,000 | $31,750 |
| Simple payback | 2.27 years | 5.51 years |

The example assumes no residual value, financing effects, or incremental sold units. Treat redeployed hours as value only when the site identifies what it can do with them. Compare leasing and ownership over the same term and workload with buyout, escalators, exit costs and service included.

## Tie acceptance to milestones

- **Factory acceptance test (FAT).** Test the assembled cell on nominated samples before delivery. Record software and recipe revisions, accepted parts, defect escapes, cycle-time distribution, interventions and recovery times. Simulate the agreed interface faults. Assign each open item an owner and due date.
- **Site acceptance test (SAT).** Repeat critical tests after installation with the real utilities, floor, tooling, network and operators. Confirm the agreed safeguarding validation independently of the production-rate run. Document unresolved deviations and retest criteria.
- **Site integration test (SIT).** Trace each part, job and alarm across production systems. Interrupt the expected acknowledgement and verify that reconciliation prevents duplicate counts or movements. Restore the last accepted configuration from backup.
- **Handover.** Deliver drawings, code and backup access, spare parts, training, service commitments and a method for recording problems after approval. Link milestone payment to the signed tests and contracted evidence.

The ISA process automation test framework is a useful reference for drafting test responsibilities. The applicable standards and contract depend on the equipment and jurisdiction. [ISA-62381](https://www.isa.org/standard/isa-62381)

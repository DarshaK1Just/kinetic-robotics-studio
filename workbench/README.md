# Kinetic Workbench

Kinetic Workbench is a local project workspace for evaluating a civilian robotics installation. Each application brings together a configurable concept simulation, equipment categories, sourcing references, site survey inputs, a comparable RFQ, quote records, and a commissioning checklist.

## Run locally

From this directory with a supported Node.js and npm installation:

```bash
npm ci
npm run build
npm run preview
```

Open http://127.0.0.1:8770. This serves the exported Next.js site from `out/`. For edits, use `npm run dev`. The build copies the original standalone learning studio to `field-guide.html`.

## Featured simulations

In Studio, choose a workcell below the timeline. The welding arm traces a clamped joint, the mobile robot delivers a carton to a roller conveyor, and the flatbed gantry prints a panel in passes. Drag to orbit or switch to overhead view. Use the timeline to inspect any point in a cycle. Block the station to hold the simulation, then clear it and press Play to resume.

## What the data covers

- 3,001 distinct application concepts across 30 sectors, organized into 151 operating patterns. Related task titles share a workcell archetype, inputs, procedure, stop condition and metric.
- 30 linked supplier and integration profiles. Price, coverage, availability and technical compatibility depend on a supplier's current written quote.
- Nine robot archetypes with real-time Three.js animation, time scrubbing, an obstruction exercise and 3840 × 2160 render export. The simulations visualize operating sequences. Forces, process quality, braking, and production timing require a suitable engineering simulation and site verification.
- An executable offline Python task controller and a browser Q-learning experiment. The controller replays task observations and logs its decision state. No hardware adapter is attached.

[Procurement field guide](PROCUREMENT.md) · [Catalog evidence](CATALOG-EVIDENCE.md) · [China and 2032+ research](../reports/Robotics%20beyond%202032.md)

## Project data and controller replay

Project details, supplier quotes and checklist state live in the current browser. Keep a copy by exporting JSON. Sending an RFQ and scheduling a site visit happen through your normal supplier and calendar channels.

Download the Python controller from the Controller tab, then use the project's JSON export:

```bash
python3 kinetic_controller.py --config project.json --demo
python3 kinetic_controller.py --config project.json --demo --fault
```

The first run ends with matching evidence and completion. The second injects a blockage and records a hold. The model does not implement a hardware safety function.

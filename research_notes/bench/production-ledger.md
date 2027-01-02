# Production ledger

One row per application. "Old" means the earlier scene is still what the project shows; it did not meet the standard.
References for each industry are in `research_notes/ledger/`; per-scene faults are in `research_notes/audit/decisions.md`.

## Architectures

| Architecture | Scenes | Model at benchmark level |
|---|---|---|
| Six-axis industrial arm | 6 | Yes: welding arm |
| Collaborative arm | 1 | Yes |
| SCARA | 1 | Yes |
| Delta picker | 1 | Yes |
| Cartesian robot | 1 | Yes |
| Gantry / CNC machine | 3 | Yes |
| Mobile robot (AMR) | 4 | Yes: under-ride |
| Row-travelling frame cleaner | 1 | Yes: solar cleaner |
| Bed-straddling field machine | 3 | Yes: weeder |
| Harvest and crop platform | 3 | Yes: greenhouse picker |
| Assistive wheelchair arm | 5 | Yes |
| Rehabilitation device | 1 | Yes |
| Underwater ROV | 6 | Yes: inspection vehicle |
| Inspection drone | 5 | Yes: six-rotor |
| Quadruped | 3 | Yes |
| Humanoid | 5 | Yes |
| Heavy tracked / wheeled machine | 5 | Yes |
| Surgical multi-arm system | new application | Yes |
| Pharma filling line in isolator | new application | Yes |

19 architectures planned, 19 built. Applications not marked below still show their old scene.

## Applications

| Application | Architecture | Decision | Status |
|---|---|---|---|
| welding | Six-axis industrial arm | BENCHMARK | Benchmark built; see `welding-report.md` |
| solar | Row-travelling frame cleaner | BENCHMARK | Benchmark built; see `solar-report.md` |
| weeding | Bed-straddling field machine | BENCHMARK | Benchmark built; see `weeder-report.md` |
| bridge | Inspection drone | REPLACE | Benchmark built; see `bridge-report.md` |
| care_meal | Assistive wheelchair arm | REPLACE | Benchmark built; see `meal-report.md` |
| care_rehab | Rehabilitation device | REPLACE | Benchmark built; see `rehab-report.md` |
| cleaning | Mobile robot (AMR) | REPLACE | Benchmark built; see `cleaning-report.md` |
| electronics | SCARA | REPLACE | Benchmark built; see `scara-report.md` |
| fishfarm | Underwater ROV | REPLACE | Benchmark built; see `fishfarm-report.md` |
| forestry | Harvest and crop platform | REPLACE | Benchmark built; see `forestry-report.md` |
| greenhouse | Harvest and crop platform | REPLACE | Benchmark built; see `harvest-report.md` |
| grinding | Six-axis industrial arm | REPLACE | Benchmark built; see `grind-report.md` |
| haulage | Heavy tracked / wheeled machine | REPLACE | Benchmark built; see `haulage-report.md` |
| hospital_delivery | Mobile robot (AMR) | REPLACE | Benchmark built; see `hospital-report.md` |
| hull | Underwater ROV | REPLACE | Benchmark built; see `hull-report.md` |
| lab_gantry | Cartesian robot | REPLACE | Benchmark built; see `pipettor-report.md` |
| mine | Heavy tracked / wheeled machine | REPLACE | Benchmark built; see `mine-report.md` |
| orchard | Harvest and crop platform | REPLACE | Benchmark built; see `orchard-report.md` |
| painting | Six-axis industrial arm | REPLACE | Benchmark built; see `paint-report.md` |
| palletising | Six-axis industrial arm | REPLACE | Benchmark built; see `palletise-report.md` |
| pipeline | Underwater ROV | REPLACE | Benchmark built; see `rov-report.md` |
| plant | Quadruped | REPLACE | Benchmark built; see `quadruped-report.md` |
| powerline | Inspection drone | REPLACE | Benchmark built; see `powerline-report.md` |
| printing | Gantry / CNC machine | REPLACE | Benchmark built; see `printing-report.md` |
| reef | Underwater ROV | REPLACE | Benchmark built; see `reef-report.md` |
| roof_survey | Inspection drone | REPLACE | Benchmark built; see `roof-report.md` |
| routing | Gantry / CNC machine | REPLACE | Benchmark built; see `cnc-report.md` |
| rubble | Heavy tracked / wheeled machine | REPLACE | Benchmark built; see `rubble-report.md` |
| server_room | Quadruped | REPLACE | Benchmark built; see `serverroom-report.md` |
| sorting | Delta picker | REPLACE | Benchmark built; see `delta-report.md` |
| substation | Quadruped | REPLACE | Benchmark built; see `substation-report.md` |
| tending | Six-axis industrial arm | REPLACE | Benchmark built; see `tending-report.md` |
| turbine | Inspection drone | REPLACE | Benchmark built; see `drone-report.md` |
| warehouse | Mobile robot (AMR) | REPLACE | Benchmark built; see `amr-report.md` |
| waterjet | Gantry / CNC machine | REPLACE | Benchmark built; see `waterjet-report.md` |
| bonding | Six-axis industrial arm | MERGE | Waits for its parent scene |
| care_drink | Assistive wheelchair arm | MERGE | Waits for its parent scene |
| care_kitchen | Assistive wheelchair arm | MERGE | Waits for its parent scene |
| care_reading | Assistive wheelchair arm | MERGE | Waits for its parent scene |
| crop_scout | Bed-straddling field machine | MERGE | Waits for its parent scene |
| dam | Underwater ROV | MERGE | Waits for its parent scene |
| fulfilment | Mobile robot (AMR) | MERGE | Waits for its parent scene |
| jacket | Underwater ROV | MERGE | Waits for its parent scene |
| line_feeding | Six-axis industrial arm | MERGE | Waits for its parent scene |
| stockcount | Inspection drone | MERGE | Waits for its parent scene |
| transplanting | Bed-straddling field machine | MERGE | Waits for its parent scene |
| classroom | Humanoid | HOLD | On hold |
| human_factory | Humanoid | HOLD | On hold |
| inspection_panel | Collaborative arm | HOLD | On hold |
| museum | Humanoid | HOLD | On hold |
| reception | Humanoid | HOLD | On hold |
| shelf_stocking | Humanoid | HOLD | On hold |
| care_workshop | Assistive wheelchair arm | DROP | Dropped |
| line_marking | Heavy tracked / wheeled machine | DROP | Dropped |
| snow | Heavy tracked / wheeled machine | DROP | Dropped |
| surgical assistance | Surgical multi-arm system | new | Benchmark built; see `surgical-report.md` |
| vial filling | Pharma filling line in isolator | new | Benchmark built; see `pharma-report.md` |

## Order of the next batches

1. Delta picker, quadruped, gantry machine, humanoid, heavy machine, then the remaining arms and assistive devices.
2. Reuse: transplanting and crop scouting on the weeder field; jacket and hull on the underwater kit; bridge, power line and roof for the drone; fulfilment in the warehouse.

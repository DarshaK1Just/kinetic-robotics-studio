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
| Harvest and crop platform | 3 | No |
| Assistive wheelchair arm | 5 | Yes |
| Rehabilitation device | 1 | Yes |
| Underwater ROV | 6 | Yes: inspection vehicle |
| Inspection drone | 5 | Yes: six-rotor |
| Quadruped | 3 | Yes |
| Humanoid | 5 | Yes |
| Heavy tracked / wheeled machine | 5 | Yes |
| Surgical multi-arm system | new application | Yes |
| Pharma filling line in isolator | new application | Yes |

19 architectures planned, 18 built.

## Applications

| Application | Architecture | Decision | Status |
|---|---|---|---|
| welding | Six-axis industrial arm | BENCHMARK | Benchmark built; see `welding-report.md` |
| solar | Row-travelling frame cleaner | BENCHMARK | Benchmark built; see `solar-report.md` |
| weeding | Bed-straddling field machine | BENCHMARK | Benchmark built; see `weeder-report.md` |
| bridge | Inspection drone | REPLACE | Not rebuilt (old) |
| care_meal | Assistive wheelchair arm | REPLACE | Not rebuilt (old) |
| care_rehab | Rehabilitation device | REPLACE | Not rebuilt (old) |
| cleaning | Mobile robot (AMR) | REPLACE | Not rebuilt (old) |
| electronics | SCARA | REPLACE | Not rebuilt (old) |
| fishfarm | Underwater ROV | REPLACE | Not rebuilt (old) |
| forestry | Harvest and crop platform | REPLACE | Not rebuilt (old) |
| greenhouse | Harvest and crop platform | REPLACE | Not rebuilt (old) |
| grinding | Six-axis industrial arm | REPLACE | Not rebuilt (old) |
| haulage | Heavy tracked / wheeled machine | REPLACE | Not rebuilt (old) |
| hospital_delivery | Mobile robot (AMR) | REPLACE | Not rebuilt (old) |
| hull | Underwater ROV | REPLACE | Not rebuilt (old) |
| lab_gantry | Cartesian robot | REPLACE | Not rebuilt (old) |
| mine | Heavy tracked / wheeled machine | REPLACE | Not rebuilt (old) |
| orchard | Harvest and crop platform | REPLACE | Not rebuilt (old) |
| painting | Six-axis industrial arm | REPLACE | Not rebuilt (old) |
| palletising | Six-axis industrial arm | REPLACE | Not rebuilt (old) |
| pipeline | Underwater ROV | REPLACE | Benchmark built; see `rov-report.md` |
| plant | Quadruped | REPLACE | Not rebuilt (old) |
| powerline | Inspection drone | REPLACE | Not rebuilt (old) |
| printing | Gantry / CNC machine | REPLACE | Not rebuilt (old) |
| reef | Underwater ROV | REPLACE | Not rebuilt (old) |
| roof_survey | Inspection drone | REPLACE | Not rebuilt (old) |
| routing | Gantry / CNC machine | REPLACE | Not rebuilt (old) |
| rubble | Heavy tracked / wheeled machine | REPLACE | Not rebuilt (old) |
| server_room | Quadruped | REPLACE | Not rebuilt (old) |
| sorting | Delta picker | REPLACE | Not rebuilt (old) |
| substation | Quadruped | REPLACE | Not rebuilt (old) |
| tending | Six-axis industrial arm | REPLACE | Not rebuilt (old) |
| turbine | Inspection drone | REPLACE | Benchmark built; see `drone-report.md` |
| warehouse | Mobile robot (AMR) | REPLACE | Benchmark built; see `amr-report.md` |
| waterjet | Gantry / CNC machine | REPLACE | Not rebuilt (old) |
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

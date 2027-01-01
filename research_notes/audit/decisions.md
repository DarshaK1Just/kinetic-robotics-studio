# Keep, redesign or replace: every application

Nothing from the 54 Blender scenes is kept as it is. "REPLACE" keeps the real-world task and discards the robot, set and camera.
Only the five benchmark topics have been researched. All other rows are provisional until their own research is done.

Totals: 2 BENCHMARK, 32 REPLACE, 11 MERGE, 3 DROP, 6 HOLD. Welding, surgical and pharma benchmarks are extra: they had no recipe in the 54.

## What stays
Simulation controls, path editing, blocking and stop logic, workflow data, learning and quotation content, the GLB loader and merge step.
The current site models stay live until a replacement passes the gates in `benchmarks.md`.

## Robots
| Current model | Decision | Replacement |
|---|---|---|
| Arm, welding cell | Replace | Welding benchmark arm, then payload variants |
| Field robot | Replace | Weeding benchmark machine |
| Gantry | Redesign | Proportions usable; needs real rails, drives and textures |
| Mobile robot | Replace | After benchmarks, from warehouse research |
| Drone, quadruped | Replace | Openly licensed engineering models as mechanical reference (`prod-071` to `prod-089`) |
| Underwater | Replace | Needs its own research |
| Assistive arm | Replace | Needs its own research, including mounting and safety |
| Humanoid | Hold | 20 of 3,001 use cases; highest risk of looking like a toy |

## Scenes
| Scene | Decision | Measured fault | What happens |
|---|---|---|---|
| solar | **BENCHMARK** | no textures, 40% bare floor, camera too close | Replace with row-travelling beam robot on single-axis tracker |
| weeding | **BENCHMARK** | no textures, 32% bare floor | Replace with bed-straddling weeder and hoe units, real crop bed |
| bridge | **REPLACE** | no textures, robot only 3% of frame | Keep the idea. Bearings, staining, traffic |
| care_meal | **REPLACE** | no textures | Needs a real person and wheelchair mounting |
| care_rehab | **REPLACE** | no textures | Clinical review of the task first |
| cleaning | **REPLACE** | no textures, 51% bare floor | Set was blank; needs a real public building |
| electronics | **REPLACE** | 36% bare floor | Small arm and board line; macro lens work |
| fishfarm | **REPLACE** | no textures, 42% bare floor, camera too close | Same underwater kit |
| forestry | **REPLACE** | no textures | Trees were not credible; needs scanned or grown trees |
| greenhouse | **REPLACE** | no textures, 45% bare floor | Real gutters, trusses and crop wires |
| grinding | **REPLACE** | 40% bare floor | Keep the idea. Needs real abrasive tooling research |
| haulage | **REPLACE** | no textures, 32% bare floor | Needs real dumper chassis |
| hospital_delivery | **REPLACE** | 36% bare floor | Shares hospital kit with surgical benchmark |
| hull | **REPLACE** | no textures | Needs fouling, turbidity and tether behaviour |
| lab_gantry | **REPLACE** | no textures, 43% bare floor, robot only 2% of frame | Shares cleanroom kit with pharma |
| mine | **REPLACE** | no textures | Keep the idea. Needs rock surface scans and haulage machines |
| orchard | **REPLACE** | no textures, 34% bare floor | Leaves were not joined to branches |
| painting | **REPLACE** | 59% bare floor | Keep the idea. Needs booth, filters and hollow-wrist paint arm |
| palletising | **REPLACE** | 52% bare floor | Keep the idea. New arm variant, real pallets with bearers, conveyor and fence |
| pipeline | **REPLACE** | no textures, 45% bare floor | Same underwater kit |
| plant | **REPLACE** | 42% empty | Keep the idea. Real pipe rack and gauges |
| powerline | **REPLACE** | no textures, 81% empty, robot only 5% of frame | Keep the idea. Insulator strings and conductor sag |
| printing | **REPLACE** | generic models and set | Needs real large-format print research |
| reef | **REPLACE** | no textures, 60% bare floor, camera too close | Needs licensed coral scans |
| roof_survey | **REPLACE** | no textures, robot only 3% of frame | Panels had no mounts |
| routing | **REPLACE** | generic models and set | Needs chip and dust behaviour |
| rubble | **REPLACE** | no textures | Keep the idea. Needs fractured concrete with rebar |
| server_room | **REPLACE** | no textures, 31% bare floor | Keep the idea |
| sorting | **REPLACE** | generic models and set | Needs real mixed-waste reference |
| substation | **REPLACE** | no textures, 32% bare floor | Keep the idea. Real insulators, busbars, gravel, fence |
| tending | **REPLACE** | 31% bare floor | Keep the idea. Needs a real CNC machine interior |
| turbine | **REPLACE** | no textures, 61% empty, robot only 6% of frame | Keep the idea. Blade scale and landscape |
| warehouse | **REPLACE** | 47% bare floor | Base set for all indoor logistics |
| waterjet | **REPLACE** | robot only 6% of frame | Needs tank, slats and spray reference |
| bonding | **MERGE** | 36% bare floor | Into painting/dispensing once the bead tool exists |
| care_drink | **MERGE** | no textures | Into care meal |
| care_kitchen | **MERGE** | no textures | Into care meal |
| care_reading | **MERGE** | no textures | Into care meal |
| crop_scout | **MERGE** | no textures, 35% bare floor, robot only 4% of frame | Into the field kit from weeding |
| dam | **MERGE** | no textures | Into hull; same wall-following task |
| fulfilment | **MERGE** | 52% bare floor | Into warehouse; same set, different task |
| jacket | **MERGE** | no textures, 32% bare floor, 26% empty | Into pipeline set |
| line_feeding | **MERGE** | 62% bare floor | Into factory hall, mobile robot variant |
| stockcount | **MERGE** | robot only 7% of frame | Into warehouse, drone variant |
| transplanting | **MERGE** | no textures, 44% bare floor | Into the field kit from weeding |
| classroom | **HOLD** | no textures | Same |
| human_factory | **HOLD** | 47% bare floor, 27% empty | Humanoid waits until hands and balance are credible |
| inspection_panel | **HOLD** | generic models and set | Same |
| museum | **HOLD** | no textures | Same |
| reception | **HOLD** | no textures | Same |
| shelf_stocking | **HOLD** | no textures | Same |
| care_workshop | **DROP** | 50% bare floor, 26% empty | Weakest case for an assistive arm |
| line_marking | **DROP** | no textures | Stadium steps hung in the air; low value |
| snow | **DROP** | no textures, 33% bare floor, camera too close | Lowest value; rebuild only if asked |

## Sets to build once, then reuse across the 30 industries
| Set | Industries |
|---|---|
| Fabrication hall (welding) | Manufacturing, metalworking, automotive, shipbuilding, aerospace, rail |
| Clean process room (pharma) | Healthcare labs, electronics, food processing, plastics |
| Hospital (surgical) | Healthcare, accessibility |
| Open field (weeding) | Agriculture, environment |
| Desert energy site (solar) | Energy, utilities |
| Later: warehouse | Logistics, retail, textiles, recycling, printing |
| Later: public interior | Hospitality, education, public spaces, entertainment, home |
| Later: rough ground | Mining, construction, emergency response |
| Later: water and airfield | Maritime, aviation |

## Revisited after the second research round (541 separate sources)
Researchers' readings; only a sample of links was rechecked. No video footage was watched.

| Scene or set | Change | Evidence |
|---|---|---|
| `sorting` (recycling) | Still REPLACE, but show detection plus belt handling with misses, not a flawless picker | inda-055 |
| Textile sorting by gantry | Redesign as belt with near-infrared scanner, or drop | inda-061 |
| `hull`, `pipeline`, `jacket`, `fishfarm`, `reef` | Murky water, close camera, dim lamps; no pool-clear water | inda-034, 037, 039 |
| `turbine` | Drone near a rotating blade, or blade crawler with vacuum feet | inda-045, 048 |
| `rubble`, `mine` | Dust and dark; do not assume legged robots are the default | inda-019, 022 |
| New candidate: tunnel progress scan by quadruped | Justified, not yet designed | inda-023 |
| Food handling | Compact arms over tray conveyors beside people | inda-068 |

Humanoid scenes stay on HOLD. Mining, underwater and retail still lack enough photographs to finalise.

# PrintSim 3D v1.2 Beta — verification
2026-12-25, Linux x86_64, Python 3.12, MuJoCo 3.3.7.
74 automated tests passed (65 prior, 9 new). Qt offscreen smoke test passed, including automatic playback start, pause, slider seek, rewind, close, the new crown test, prior examples, assembly, language and FEM. Offscreen OpenGL context unavailable; macOS interactive rendering of v1.2 not yet tested. Earlier v1.1 was run successfully by the user on macOS.

## Advanced geometry
Opt-in adaptive plane splitting with Manifold3D, per-cell convex hulls. Limits: up to 384 approximated pieces per part; maximum added volume 2% and maximum excess volume per leaf 0.2 mm³; 768 total contact pieces across the model. The geometric collision engine still uses original STL. The limits are volumetric, NOT local distance tolerances; small details can be enlarged or filled, internal contact seams can affect forces. original STL mass and inertia used for approximated moving bodies. The engine rejects original start overlap, approximate start overlap and numerical solver warnings. Complex models can be rejected by the partition budget. All dependencies local after initial setup.

## Original crown gear V8.1 vs fixed synthetic obstacle
Actual 30T m0.5 STL unchanged (copied into crown_contact); obstacle is a 0.4 × 0.25 × 0.4 mm box at (7.5, 0, 2.52) mm. Not the real motor pinion, not a print design.
187 pieces, 9.47744 mm³ added hull volume (~1.981%). Partition union covers original within 0.001 mm³, checked against original in test. No start overlap in original or proxy geometry.
Pivot (0,0,1.425) mm, Z, duration .06 s, density 1240 kg/m³, friction .4, torque ±.005 Nmm, zero gravity.

| Torque Nmm | dt s | End angle ° | Contact steps | Maximum numerical penetration mm |
|---:|---:|---:|---:|---:|
| .005 | .00005 | 2.0069 | 833 | .02862 |
| -.005 | .00005 | -1.9734 | 836 | .02848 |
| .005 | .000025 | 2.0069 | 1664 | .02937 |

This demonstrates numerical crown contact against a fixed obstacle, not conjugate gear meshing or verified motor performance.

## Actual V8.4 ratchet parts — original prescribed poses
| Part | Hull pieces | Added volume mm³ |
|---|---:|---:|
| 01_drivaxel.stl | 46 | 1.54450 |
| 03_testbas.stl | 340 | 27.65667 |
| 02_hjul.stl | 206 | 12.62928 |
| 04_sparr.stl | 16 | 1.07677 |

All four pass the approximation volume limits. The assembled original STL has actual overlaps: shaft/wheel **4.756200 mm³**, wheel/pawl **0.089068 mm³**. The simulation blocks before any dynamics. The full ratchet action, drive in both directions and motor pinion/crown engagement remain unverified. No new printable bandvagn models are supplied.

## Playback
Samples replay based on solver timestamps with elapsed monotonic time, speed 0.05×–2×, pause, seek and restart. Auto-start after calculation. Frame dropping can occur if rendering is slow. Playback is not a new physics calculation. Calculations themselves remain synchronous; complex decomposition may temporarily block UI.

## Regression
See docs/unit_test_log.txt, docs/gui_smoke_log.txt. Prior results preserved in TEST_RESULTS_v1.1.md and TEST_RESULTS_v1.0.md. Commands:
```
python -m unittest -v test_v12 test_v11 test_v10 test_planner test_train test_assembly test_gears test_mechanics test_simulation
QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py
bash -n Starta.command
```
No GitHub publication.

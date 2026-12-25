# PrintSim 3D v1.0 Beta — verification
Test date: 2026-12-25. Linux x86_64 / Python 3.12. Dependencies in test environment: numpy 2.3.5, scipy 1.17.0, trimesh 5.2.6, PySide6 6.12.1, pyvista 0.49.3, pyvistaqt 0.14.2, vtk 9.3.1, manifold3d 4.0.0, MuJoCo 3.3.7. Existing dependencies remain unpinned for cross-platform installation; MuJoCo pinned to tested release.

## Automated tests
57 passed (42 existing + 15 new).
- Real STL volume and assembly tests, four-part plan, gear train forward/reverse, 181 samples each.
- Physical contact, frictionless contact, half timestep comparison, analytic free torque motion, reverse torque, static bearing friction, passive contact-driven follower, initial-overlap and actual concave part rejection.
- 4 structural tests against analytical beam deflection/stress/reaction, torsion, mesh refinement and invalid assumptions.
- 2 language tests including format placeholder validation for the bilingual catalogue.
- Qt smoke test: live language switch and saved setting, physics dialog, slider, English FEM report, automatic gear proposal, assembly dialogs and status. QOpenGLWidget reported an unavailable context in offscreen Qt; application state and computations were exercised, but Mac interactive graphics were not verified.

## Contact reference, MuJoCo 3.3.7
Scaled convex motor arm and obstacle. 0.005 Nmm, 0.12 s, dt 0.00005 s.
| μ | Final angle (deg) | Peak sum normal (N) | Peak sum tangential (N) | Penetration (mm) |
|---|---:|---:|---:|---:|
| 0 | 66.7510 | 0.208326 | 0 | 0.035349 |
| 0.4 | 66.6200 | 0.226637 | 0.090655 | 0.034887 |
| 0.4, dt 0.000025 s | 66.2765 | 0.229643 | 0.091857 | 0.040820 |

Not calibrated to real prints. A small fixed viscous hinge damping was added for numerical stability; reported in the app. A more aggressive torque/time combination triggered MuJoCo warnings in evaluation and was not accepted. The default example is deliberately small and bounded. Contact penetration is not a physical PLA deformation calculation.

## Real bandvagn data
Preset V8.4 assembly: 4.7561999 mm³ overlap drive shaft/wheel; 0.0890677 mm³ overlap wheel/ratchet. Ratchet convex volume fractions: shaft 41.20%, base 89.92%, wheel 59.64%, pawl 35.00%; V8.1 crown gear 72.31%. Convex-hull dynamics would erase useful geometry; deliberately rejected. Existing geometry engine confirmed the overlapping pairs. A real body-contact solution and physical actuation of the bandvagn remain unverified.

## Strength reference
L=30, rectangular 4×4 mm, E=2500 MPa, tip force 1 N. 12-element FEM deflection 0.16875 mm, bending stress 2.8125 MPa, reaction -1 N, moment -30 Nmm. Analytic reference matches. No 3D solid-element or printed material certification.

## Commands
python -m unittest -v test_v10 test_planner test_train test_assembly test_gears test_mechanics test_simulation
QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py
bash -n Starta.command

No GitHub publication. macOS installer/runtime verification pending. Initial installation needs internet unless dependencies are already present.

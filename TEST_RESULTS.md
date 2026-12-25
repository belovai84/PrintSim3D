# PrintSim 3D v1.4 RC – verification
2026-12-25 · Linux x86_64 · Python 3.12.16 · MuJoCo 3.3.7

- **87/87 unit tests passed** (84.759 s), including the 79 previous tests and eight new multi-repair/diagnostic tests.
- Qt offscreen GUI logic smoke passed: existing physics, FEM, language, rotation and assembly; new fixed-part locks, before/after comparison, No/Yes confirmation, application and undo. OpenGL context unavailable in the headless test, so interactive graphics of v1.4 on macOS are not verified. v1.3 was manually run by the user on macOS.
- Launcher syntax check: `bash -n Starta.command`.
- The first installation downloads dependencies; no new dependencies in v1.4; no FreeCAD or app runtime network requirement. Not a signed standalone installer.

## New multi-part cases
Three-box model: fixed central box, two overlapping side boxes. Exactly two improvements, zero residual intersections, fixed part and input meshes unchanged. Additional tests: all fixed, no fixed rejected, no overlap (no changes), altered fixed-set rejection, conditional detected diameter estimate (6 mm shaft, 5.8 mm hole), English text.

Actual ratchet V8.4 with shaft and base fixed: two initial pairs (4.756200 and 0.089068 mm³); after an improvement, one remains (4.756200 mm³). No verified ratchet action. Geometric design advice is conditional; intersection extents are not cut dimensions, and candidate cylindrical features may not cause the collision. No automatic geometry redesign. The greedy search allows each moving part a single shift up to ±2 mm or rotation up to ±15°, does not preserve joints or verify insertion or rotation, and can miss feasible combined changes.

## Numerical regressions
Crown/approximate pinion (not measured motor pinion) at +0.001 Nmm: final angles 28.341124° and 9.663777°; −0.001 Nmm: −28.091988° and −9.627780°; half timestep: 28.319891° and 9.654817°. Positive case 943 contact steps; maximum numerical penetration 0.047423 mm. Numerical contact not verified manufacturing performance.

All original geometry, assembly, rotation, friction, beam FEM, translation, force-vector, playback and approximate concave decomposition tests passed. See logs in docs and prior TEST_RESULTS_v*.md files.

## Reproduce
```
python -m unittest discover -v
QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py
bash -n Starta.command
```
Limits: discrete geometry checks, valid closed STL required, conservative contact approximation may enlarge holes or other features, no calibrated forces or deformable parts, no motor curve or complete 3D FEM, no guarantee of functional assembly or printed strength. See both user guides. 

## MIT / bilingual distribution update
The full regression suite was rerun after adding the language-selecting launchers: **87/87 passed (86.665 s)**. See `docs/unit_test_log_mit.txt`. Shell syntax checks passed for all three scripts. Swedish and English launcher branches were exercised with stub Python executables, including environment reuse and skipping dependency installation on subsequent runs. Documentation links point to existing files. A real macOS first-install / GUI launch has not been tested for this package.

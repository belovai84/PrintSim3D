# PrintSim 3D v1.3 Beta — verification / verifiering
2026-12-25, Linux x86_64, Python 3.12.16, MuJoCo 3.3.7.
Previous reports: TEST_RESULTS_v1.2.md, TEST_RESULTS_v1.1.md, TEST_RESULTS_v1.0.md.

## Result classes and GUI
- The original four-part V8.4 assembly is rejected at start (two overlapping pairs). Actual original STL intersection meshes and outlines are added to the 3D scene.
- Physics output is yellow (numerical only), not green. Untested is grey. Green is reserved for a passed geometric check, not real-world fitness.
- Offscreen Qt smoke tested demo visibility, existing assembly and rotation dialogs, physics, FEM, language switch, contact arrow actor creation, rejection visualization, pose preview, explicit No/Yes confirmation, playback and status. Linux offscreen OpenGL widget context could not be created; actual interactive visual appearance on macOS remains unverified. GUI smoke is an application logic test, not a graphics certification.
- Contact force vectors transform the solver contact-frame force into world coordinates; arrows represent the force on the solver's second contact geometry. Up to six strongest contacts per displayed frame, relative arrow length with visibility floor; magnitudes labelled in N. Original STL overlap is only checked in displayed frames. Playback may become slower for complex meshes.
- Calculations can block the UI temporarily. No new dependencies, no FreeCAD/cloud API. First setup needs package downloads; no runtime network dependency. No platform-specific offline installer bundled.

## Pose suggestions
Search one chosen part at a time along world XYZ, up to 2 mm / 15°, rotation around the part bounding-box centre. Ranking: number of residual pairs, volume, normalized displacement. Only candidates that reduce total overlap without creating/worsening a pair beyond the volume threshold are offered. Tested with three boxes and actual V8.4 ratchet. No change until explicit preview and confirmation. A second check is run on apply. Does not verify insertion path, fit, tooth phase, contact physics or intent. It cannot change part shape.
Actual V8.4 start: shaft/wheel 4.756200 mm³; wheel/pawl 0.089068 mm³. Rotating wheel Z −15° removes wheel/pawl overlap but shaft/wheel remains 4.756200 mm³; no functional solution verified. A partial candidate must not be interpreted as print approval.

## Crown/pinion case
Original V8.1 crown unchanged; synthetic 10T m0.5 pinion from make_pinion_demo.py, nominal OD 6 mm, assumed 2 mm bore, 3.5 mm width, 20° pressure angle, simplified root without undercut. Perpendicular X driver at (7.5,0,5.3) mm; Z follower at (0,0,1.425) mm. Constant ±0.001 Nmm, friction 0.4, duration 0.06 s, density 1240 kg/m³, zero gravity, advanced approximate collision bodies. No initial original STL overlap; simulation also rejects initial proxy overlap. No imposed gear ratio. Test requirements: rotation in both directions, |crown/pinion| within 0.05 of 1/3, numerical penetration <0.08 mm; halving timestep changes angles by <0.2°. Verified finite sampled world force vectors with stored magnitudes. Solver numerical values can vary slightly across runs.
Not the measured motor pinion; gearing, local clearance, actual motor performance, material deformation and print fit remain unverified. No new bandvagn print recommended.

## Regression commands
```
python -m unittest -v test_v13 test_v12 test_v11 test_v10 test_planner test_train test_assembly test_gears test_mechanics test_simulation
QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py
bash -n Starta.command
```
See docs/unit_test_log.txt and docs/gui_smoke_log.txt. No GitHub publication.

## Final run
79/79 unit tests passed (51.186 s). Qt GUI logic smoke passed. Launcher syntax passed.
Measured pinion/crown final angles, degrees: positive 28.341124 / 9.663777; negative −28.091988 / −9.627780; positive half timestep 28.319891 / 9.654817. Nominal positive case: 943 contact steps; maximum numerical penetration 0.047423 mm.

# PrintSim 3D v1.4 RC – user guide

[Svensk bruksanvisning](BRUKSANVISNING_SV.md) · [Home](../README.md) · [Detailed English installation guide](INSTALLATION_EN.md)

## 1. What is PrintSim 3D?

PrintSim 3D is a local tool for makers who want to discover mechanical design problems before using filament. Inspect STL parts, test fit and insertion, evaluate sampled rotation and experiment with contact, friction and torque. A separate simplified beam strength estimator supports idealised PLA sections. The program helps to find issues; it cannot guarantee real-world function, fit or safety.

### Choose the right tool

| Question | Tool | What is measured |
|---|---|---|
| Do parts overlap? | Simulation → Analyze all parts | Volume overlap in current pose (mm³) |
| Which shaft fits which hole? | Assembly → Identify shafts and holes / Auto-assemble selected part | Round faceted features, clearance, geometric placement candidates |
| Can multiple parts be assembled? | Assembly → Assemble multiple parts | Sampled straight insertion paths and order |
| Can collisions be reduced by moving parts? | Assembly → Suggest pose adjustment / Improve multiple parts | Tested final poses and before/after overlap |
| Can parts rotate without geometrical collision? | Simulation → Simulate rotation | Sampled rotation using specified axes and ratios |
| Can a gear drive another through contact? | Simulation → Physics simulation | Numerical rigid-body dynamics, contact, friction and torque |
| How much does an ideal PLA beam bend? | Strength → PLA strength | Simplified beam FEM using specified material assumptions |

## 2. Installation and launch

**macOS:** Extract the ZIP to an ordinary directory. Python 3.12 must be available. Double-click `Start.command` for English or `Starta.command` for Swedish. If macOS prevents opening a downloaded script, review its contents and use Terminal in the extracted directory: `bash Start.command`. The first run creates a virtual environment and downloads dependencies. Thereafter the app normally works offline without FreeCAD, cloud services or accounts. This is a source distribution, not a signed .app bundle.

**Linux:** Run `bash Start.command` with Python 3.12 and a working graphical environment. Alternative:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
**Windows:** Manual Python installation may work, but Windows has not been verified for this RC:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
No Python runtime or dependency wheels are bundled. First installation requires an internet connection.

## 3. Interface and results

- The small Swedish 🇸🇪 and UK 🇬🇧 flags change the language while no motion test is running. Previously recorded tests retain their original language.
- The parts list has a colour swatch for each STL. Select a part before applying a tool.
- Open the sidebar categories **Project, Assembly, Simulation, Strength, Examples** by clicking them.
- In the 3D viewport drag with the left mouse button to orbit, scroll to zoom, and drag with the middle button to pan (standard VTK controls). These move the camera, not the parts.
- **Test history** shows results from the current session, not a certificate for the current model. Save reports before closing to retain them.

| Status | Meaning |
|---|---|
| Grey – not tested | No current verification, or a test could not run |
| Red – rejected assembly | Geometric overlap or failed geometric check |
| Yellow – warning | Numerical result or incomplete test requiring review |
| Green – geometric check passed | No collision detected within the scope of that particular check |
| Cyan | Test in progress, paused or assembly proposal |

Solid red areas are computed overlaps of the original STL solids. Red outlines identify affected parts. Orange arrows show numerical contact forces in N at the displayed physics frame, not measured forces. Arrow lengths are relative with a minimum visible length.

## 4. Importing your own STL parts

1. Export every part separately as a closed STL from your CAD program. Use millimetres: STL has no unit metadata. Check the scale.
2. Project → Import STL. Select the files. Original coordinates are retained; parts at a common origin may need manual positioning.
3. Assembly → More assembly tools → Translate XYZ (mm) / Rotate XYZ (degrees). Move the selected part. For round shaft/hole pairs try automatic assembly.
4. Analyze all parts. Read the collision pairs and volumes. If the geometry is not a valid closed solid, fix the mesh in CAD or re-export it.
5. Project → Save project writes a JSON containing paths to the STLs and transform matrices. It does not embed the STL content. Keep those original files at the same paths. Open project reads them again.

## 5. Assembly and position adjustments

### Auto-assemble one part
Open **Shaft and hole example**. Select the shaft, choose Auto-assemble selected part and select the holder as reference. Find suggestions; the default minimum diametral clearance is 0.20 mm. Preview and confirm the desired candidate. Inspect the insertion path. The example's Ø6 mm shaft and Ø6.4 mm hole give about 0.392 mm conservative geometric diametral clearance (STL facets reduce effective hole radius). D-shaped and other non-cylindrical surfaces may not be detected.

### Assemble multiple parts
Open **Multi-part example (4 parts)**. Select the fixed shaft. Choose Assemble multiple parts → Find assembly order. Preview/play the sequence; apply the plan only after checking position and order. The tool samples straight insertion paths, not arbitrary curves or flexible snaps. Even a complete sequence does not guarantee real-world fitting.

### Suggest pose adjustment
Load 2–8 parts. Select one movable part; all others stay fixed. Search single-axis shifts up to ±2 mm or rotations up to ±15°. Choose one of up to five improvements. Preview before applying. Candidates may not create or increase pairwise overlap beyond numerical tolerance.

### Improve multiple parts (new in v1.4)
1. Select the reference part in the main list, then open the tool from Assembly.
2. Check all parts that **must** stay fixed, e.g. the chassis and an installed shaft.
3. Click Search improvements for multiple parts. The algorithm tries one part at a time and selects improvements. Each non-fixed part can move or rotate at most once within the same bounds; up to eight parts.
4. Read the Before/After comparison of collision-pair count and volume. The list identifies each proposed change.
5. Use Show before and Show after to inspect the two poses in 3D. Click Apply suggestion only after inspecting the after pose and explicitly confirm. The program rechecks before applying. Undo through More assembly tools → Undo automatic assembly.
6. Remaining collisions are reported with XYZ extent and advice on dimensions to examine in CAD. If suitable circular surfaces are detected, the dialog reports a possible shaft/hole pair and estimated clearance. Those surfaces may not be the actual cause of the collision.

**Important:** Intersection extent is not the depth of material to remove. The greedy search does not preserve intended joints or function automatically and can miss better combined solutions. It edits positions only, not STL shapes. Re-test insertion and motion.

## 6. Geometrical rotation

Open **Gear train (3 parts)**. Choose Simulate rotation. Specify the driver, axis, pivot and direction. The suggested relative ratios are +1, −0.666667 and +1. Confirm or edit before running. A standard full turn at a 2° maximum step yields 181 samples. Pause and reset as needed. Geometrical rotation prescribes motion; it does not calculate whether the motor can drive the gears or how large tooth forces are.

**Motion test (example)** contains an arm and obstacle. The program should stop at a detected collision, render overlap red and report the angle. Smaller steps reduce the chance of missing collisions between samples but do not give continuous detection.

## 7. Physics: contact, friction and torque

Open **Physics test (arm and obstacle)** → Physics simulation. Keep the defaults:
- Driver: motor arm, Z axis, pivot XYZ = 0,0,0 mm.
- All other parts fixed; optionally choose a passive moving part with its own axis and pivot.
- Drive torque: +0.005 Nmm (negative reverses direction).
- Dry bearing friction: 0 Nmm; contact friction μ=0.4 (dimensionless).
- Density: 1240 kg/m³; duration: 0.12 s; timestep 0.00005 s.
- Advanced concave geometry is unnecessary for arm/obstacle; complex crown and ratchet meshes need experimental advanced mode if supported.

Click Run physics test. The yellow summary displays contact step count, maximum numerical penetration and final angles. Read forces (N), reaction torques (Nmm) and the model assumptions below. Try friction 0; tangential force should become zero. Play, pause and use the slider. Enable Show STL overlap and Show contact forces. Save results as text. Original STL overlap is checked in displayed frames, not all internal solver steps.

**Crown gear + pinion (beta)** defaults: synthetic 10T module 0.5 pinion (6 mm nominal OD, assumed 2 mm bore and 3.5 mm width), X driver axis at (7.5, 0, 5.3) mm; passive 30T crown around Z at (0, 0, 1.425) mm, +0.001 Nmm, 0.06 s. Advanced concave geometry is preselected. Run then change torque to −0.001 Nmm and run again. Reference end angles approximately +28.34°/+9.66° and −28.09°/−9.63°. Ratio is not imposed; motion follows computed contact. This is an approximate pinion, not a measured motor part or print design.

MuJoCo models rigid bodies with ideal hinges, constant drive torque, zero gravity, soft numerical contact and assumed material parameters. Up to eight parts and two moving hinges. Advanced mode approximates concavity with convex pieces; local gaps and forces may be inaccurate. Initial overlaps are rejected. A yellow result is not a print approval.

## 8. Simplified PLA strength

Open Strength → PLA strength. Select solid rectangular or circular cross-section. Enter actual free length, width/diameter, bending height, Young's modulus, assumed allowable stress and tip loads. Solid circular sections can also accept torque. If an STL is selected, suggested dimensions are from its bounding box; adjust them to represent an actual beam.

Reference calculation: L=30 mm, W=H=4 mm, E=2500 MPa, assumed stress limit 25 MPa, transverse force 1 N, axial force 0. Tip deflection 0.16875 mm, bending stress 2.8125 MPa. Ratio of the assumed limit to calculated stress is a model ratio, not a certified safety factor. Material inputs are assumptions, not guaranteed Bambu A1 Mini or PLA properties.

Linear elastic isotropic beam model; not full 3D FEM of an STL. Layer bonding, infill, anisotropy, buckling, fatigue, stress concentrations and cracks are not modelled. Use physical material testing.

## 9. All included examples

| Example | What it demonstrates |
|---|---|
| Multi-part example (4 parts) | Assembly order for shaft and rings |
| Gear train (3 parts) | Prescribed rotation in both directions |
| Shaft and hole example | Cylinders, clearance and straight insertion |
| Assemble dual ratchet (example) | Red overlap, pose suggestions and residual design problems |
| Motion test (example) | Geometric stoppage at an obstacle |
| Physics test (arm and obstacle) | Contact, friction, torque |
| Crown gear (V8.1) | Original geometry inspection |
| Crown gear against test obstacle | Advanced approximate contact |
| Crown gear + pinion (beta) | Contact-driven transmission both directions |
| Tooth contact (2 parts, beta) | Simplified 12/18T pair, contact-driven motion |

**Dual ratchet:** the preset assembly has two overlaps (4.756200 mm³ and 0.089068 mm³). Try Improve multiple parts with the base and drive shaft locked. The smaller overlap may be removed; the large one remains. This is an intentional failure case, not a printable vehicle design.

## 10. Checklist before printing

- [ ] Correct units, scale and valid STL solids.
- [ ] Correct assembly pose and true cross-sectional clearance.
- [ ] No detected volumetric overlap in intended final pose.
- [ ] Insertion paths checked; examine stops and catches.
- [ ] Correct rotation and directions in both senses.
- [ ] If relevant: contact physics and timestep, friction and load sensitivity.
- [ ] Real material, print layer orientation, tolerances and motor load considered.
- [ ] Small inexpensive trial print where needed before a full build.

## 11. Troubleshooting

- **App does not start:** use Terminal to run the launcher and read the output. Check Python 3.12 and dependencies.
- **Physics test blocked:** read the explanation. Red start overlap needs correction. If geometry is unsupported, try advanced mode or geometric checks. Do not use a whole convex hull across a concave hole just to force a test through.
- **No improvements:** the bounded search is limited. Lock the intended reference, try another part or change the CAD geometry.
- **Slow computation:** complex meshes and convex decomposition are CPU-intensive. Try smaller meshes, shorter simulated duration, or fewer parts. Calculations may temporarily block the GUI.
- **No force arrows:** select a contact frame. Arrows can be obscured by geometry; orbit the camera.
- **Missing project files:** restore the original STL paths or import them again. A JSON project does not embed mesh files.

## 12. Development and verification

Python, PySide6, PyVista/VTK, trimesh, Manifold3D, NumPy/SciPy and MuJoCo. Review [test results](../TEST_RESULTS.md). After dependency setup, run `python -m unittest discover -v` in the program folder. Qt widget/logic smoke on Linux: `QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py`. The smoke test does not verify graphics on macOS. No FreeCAD or runtime server dependencies.

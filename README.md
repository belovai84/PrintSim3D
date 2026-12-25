# PrintSim 3D — open-source 3D printing simulator (v1.4 RC)

**Test before you print. / Testa innan du skriver ut.**

PrintSim 3D är ett lokalt verktyg för att undersöka STL-delar, passning, monteringsvägar, rotation, mekanisk kontakt och förenklad balkhållfasthet. Det är gjort för 3D-printentusiaster som vill hitta geometriska problem innan de använder filament.

PrintSim 3D is a local tool for inspecting STL assemblies, fit, insertion paths, rotation, mechanical contact and simplified beam strength. It is designed to help makers detect geometry problems before using filament.

## Features / Funktioner

| English | Svenska |
|---|---|
| STL viewer and collision detection | STL-visning och kollisionskontroll |
| Automatic shaft/hole assembly suggestions | Automatiska monteringsförslag för axlar och hål |
| Multi-part assembly and pose adjustment | Flerdelsmontering och positionsjustering |
| Gear and rotational motion simulation | Kugghjuls- och rotationssimulering |
| Experimental MuJoCo physics: contact, friction and torque | Experimentell MuJoCo-fysik: kontakt, friktion och vridmoment |
| Simplified PLA beam FEM | Förenklad balk-FEM för PLA |
| Offline, independent of FreeCAD | Offline, oberoende av FreeCAD |

### Preview / Förhandsvisning

![Multi-part STL assembly example](docs/flerdelsmontering_klar.png)

![Collision detection for a tracked vehicle ratchet](docs/dubbelsp%C3%A4rr_kollisionsmarkering.png)

Generated test-model previews / Genererade exempelbilder.

## Bruksanvisning / User guide

- [Svenska – fullständig bruksanvisning](docs/BRUKSANVISNING_SV.md)
- [English – complete user guide](docs/USER_GUIDE_EN.md)
- [Test results and limitations](TEST_RESULTS.md)
- [Changelog](CHANGELOG.md)

## Installation / Installation

- [Installation på svenska](docs/INSTALLATION_SV.md)
- [Installation in English](docs/INSTALLATION_EN.md)

## Start / Quick start

1. [Download ZIP / Ladda ned ZIP](https://github.com/belovai84/PrintSim3D/archive/refs/heads/main.zip) and extract / packa upp.
2. Installera Python 3.12 om det behövs / Install Python 3.12 if needed.
3. På macOS: dubbelklicka **Starta.command** för svenska. On macOS: double-click **Start.command** for English. Both share the same local installation.
4. Välj den svenska eller brittiska flaggan / Choose the Swedish or UK flag.
5. Öppna / Open **Exempel / Examples** och prova / and try **Rörelsetest / Motion test**.

First setup downloads dependencies. Subsequently the application works offline; FreeCAD is not required. There is no bundled Python runtime or signed macOS installer.

## Nytt i v1.4 RC / What's new

- Improve multiple parts while maintaining selected fixed references.
- Before/after preview and collision volume comparison, explicit confirmation and undo.
- Residual overlap dimensions, conditional shaft/hole diagnostic and CAD revision suggestions.
- Compact physics result summary with contact count, numerical penetration and final angles.
- All existing tools and test models retained.

**Release Candidate:** intended for evaluation, not a validated engineering solver or print approval. Geometry tests use samples; physics is a rigid-body numerical approximation; PLA strength is a simplified beam model, not full 3D FEM. No automatic changes to STL shapes. The included tracked-vehicle ratchet still has an unresolved collision. Do not treat a green geometry result as proof of physical function.

## Verification / Verifiering

87 automated tests passed in the v1.4 RC MIT source package on Linux. See [test report](TEST_RESULTS.md). The latest macOS launcher has not been verified on a real Mac and Windows remains unverified.

87 automatiserade tester godkändes i v1.4 RC MIT-paketet på Linux. Se [testrapporten](TEST_RESULTS.md). Den nya startfilen är inte verifierad på en fysisk Mac och Windows är ännu inte verifierat.

## License / Licens

[MIT](LICENSE) applies to the project’s own source code, documentation and original examples. Dependencies retain their respective licenses.

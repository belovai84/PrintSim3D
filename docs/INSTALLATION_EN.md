# Installation and first launch – English

[Svensk installation](INSTALLATION_SV.md) · [English user guide](USER_GUIDE_EN.md)

## macOS (recommended route, including Apple Silicon)

1. Download the ZIP and double-click to extract it. You may move the folder to Documents. Run the program from that folder; this is not a signed .app bundle.
2. Install Python 3.12 from [python.org](https://www.python.org/downloads/) if needed. Check in Terminal: `python3.12 --version`.
3. Open the extracted program folder and double-click **Start.command**. The first run creates a local .venv and downloads dependencies (internet required).
4. Wait for the 3D window. Subsequent launches reuse the environment without downloading packages if dependencies are already present.
5. Click the Swedish flag to switch to Swedish, or launch **Starta.command** next time to start directly in Swedish. No separate installation is required.

If macOS does not open the script, first review the source; open Terminal in the program folder and run:
```bash
bash Start.command
```
To change to that folder, type `cd ` (with the trailing space), drag the folder into Terminal and press Enter. Run the command above. You do not need to disable macOS protections or use sudo.

## Linux
With Python 3.12 and a working graphical session, open a terminal in the folder:
```bash
bash Start.command
```
## Windows (manual setup; not verified for the RC)
Open PowerShell in the program folder with Python 3.12 installed:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PRINTSIM_LANGUAGE="en"
.venv\Scripts\python.exe app.py
```

## First test
- Open Examples → Shaft and hole example.
- Open Assembly → Auto-assemble selected part. Find suggestions and preview.
- Try Simulation → Analyze all parts.
- Read the complete [user guide](USER_GUIDE_EN.md) for all ten examples, physics, position adjustments and PLA estimates.

## Troubleshooting
- Missing Python: check that `python3.12` is available in Terminal.
- Package installation fails: verify internet connectivity and read the Terminal output.
- No 3D window: a working OpenGL graphics environment is required. Linux/offscreen logic has been tested; the new macOS launcher in v1.4 still needs real Mac testing.
- FreeCAD is not required. Initial setup needs internet, but the application itself runs locally.

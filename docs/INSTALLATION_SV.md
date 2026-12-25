# Installation och första start – svenska

[English installation](INSTALLATION_EN.md) · [Svensk bruksanvisning](BRUKSANVISNING_SV.md)

## macOS (rekommenderad väg, även Apple Silicon)

1. Ladda ned ZIP-filen och dubbelklicka för att packa upp den. Flytta gärna mappen till Dokument. Programmet körs från mappen; det är inte ett signerat .app-paket.
2. Installera Python 3.12 från [python.org](https://www.python.org/downloads/) om du saknar det. Kontrollera med Terminal: `python3.12 --version`.
3. Öppna den uppackade programmappen och dubbelklicka **Starta.command**. Första gången skapas en lokal miljö i .venv och paket laddas ned (internet behövs).
4. Vänta tills 3D-fönstret visas. Nästa start använder befintlig miljö utan ny nedladdning om beroendena redan finns.
5. Klicka på brittiska flaggan för engelska om du vill, eller öppna **Start.command** nästa gång för att starta direkt på engelska. Ingen separat installation behövs.

Om macOS inte öppnar skriptet: granska först källkoden och öppna Terminal i programmappen. Kör:
```bash
bash Starta.command
```
Om du behöver byta till mappen, skriv `cd ` (med mellanslag), dra programmappen till Terminal och tryck Enter. Kör kommandot ovan. Du behöver inte inaktivera macOS skydd eller använda sudo.

## Linux
Med Python 3.12 och en grafisk miljö, öppna Terminal i mappen:
```bash
bash Starta.command
```
## Windows (manuell installation; inte verifierad i RC)
Öppna PowerShell i programmappen, med Python 3.12 installerat:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PRINTSIM_LANGUAGE="sv"
.venv\Scripts\python.exe app.py
```

## Första testet
- Öppna Exempel → Axel- och hålexempel.
- Öppna Montering → Automontera vald del. Hitta monteringsförslag och förhandsvisa.
- Prova Simulering → Analysera alla delar.
- Läs hela [bruksanvisningen](BRUKSANVISNING_SV.md) för de tio exemplen, fysik, positionsförbättringar och PLA-beräkningar.

## Felsökning
- Python saknas: kontrollera att `python3.12` hittas i Terminal.
- Paketinstallation misslyckas: kontrollera nätanslutningen och läs feltexten i Terminal.
- Inget 3D-fönster: en fungerande OpenGL-grafisk miljö krävs. Linux/offscreen-logik testad; v1.4 med ny startfil behöver fortfarande testas på Mac. 
- Ingen FreeCAD krävs. En initial installation behöver internet, men själva programmet körs lokalt.

#!/bin/bash
set -e
cd "$(dirname "$0")" || exit 1
export PRINTSIM_LANGUAGE="${1:-sv}"
case "$PRINTSIM_LANGUAGE" in
  sv)
    missing='Python 3.12 behövs. Installera Python 3.12 från python.org och försök igen.'
    setup='Skapar lokal Python-miljö…'
    deps='Installerar beroenden. Internet behövs vid första installationen…'
    failure='Installationen eller starten misslyckades. Läs felmeddelandet ovan.'
    ready='Startar PrintSim 3D på svenska…'
    ;;
  en)
    missing='Python 3.12 is required. Install Python 3.12 from python.org and try again.'
    setup='Creating a local Python environment…'
    deps='Installing dependencies. Internet is required for first-time setup…'
    failure='Installation or launch failed. Read the error message above.'
    ready='Starting PrintSim 3D in English…'
    ;;
  *) echo 'Usage: bash launch.sh sv|en' >&2; exit 2 ;;
esac
trap 'echo "$failure" >&2' ERR
if [ ! -x .venv/bin/python ]; then
  if ! command -v python3.12 >/dev/null 2>&1; then
    echo "$missing" >&2
    exit 1
  fi
  echo "$setup"
  python3.12 -m venv .venv
fi
if ! .venv/bin/python -c 'import numpy, scipy, trimesh, PySide6, pyvista, pyvistaqt, vtk, manifold3d, mujoco' >/dev/null 2>&1; then
  echo "$deps"
  .venv/bin/python -m pip install -r requirements.txt
fi
echo "$ready"
exec .venv/bin/python app.py

#!/bin/sh
# Compila ObseX.exe desde Linux o Mac. Necesita zig (pip install ziglang).
# La versión sale del archivo VERSION de la raíz: si lanzador.rc no coincide, no compila.
set -e
cd "$(dirname "$0")"
python3 comprobar_version.py
cp ../static/icons/obsex.ico . 2>/dev/null || true
python3 -m ziglang build-exe lanzador.c lanzador.rc -target x86_64-windows-gnu -lc --subsystem windows -O ReleaseSmall -fstrip --name ObseX

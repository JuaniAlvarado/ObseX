#!/bin/sh
# Compila ObseX.exe desde Linux o Mac. Necesita zig (pip install ziglang).
cp ../static/icons/obsex.ico . 2>/dev/null
python3 -m ziglang build-exe lanzador.c lanzador.rc -target x86_64-windows-gnu -lc --subsystem windows -O ReleaseSmall -fstrip --name ObseX

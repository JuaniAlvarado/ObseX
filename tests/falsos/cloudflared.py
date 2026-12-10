#!/usr/bin/env python3
"""cloudflared de mentira para las pruebas, en Python para que corra también en Windows.

Imprime por stderr lo mismo que el real (con una dirección inventada) y queda corriendo.
Se usa con OBSEX_CLOUDFLARED=tests/falsos/cloudflared.py: obsex_pc.py lo ejecuta con el mismo Python.
Hace lo mismo que tests/falsos/cloudflared (bash), que sigue usando la integración continua de Linux.
Ignora los argumentos (tunnel, --url, --protocol...).
"""
import sys
import time


def decir(linea):
    print(linea, file=sys.stderr, flush=True)


decir("2026-12-09T13:20:00Z INF Thank you for trying Cloudflare Tunnel. Doing so, without a Cloudflare account, is a quick way to experiment")
decir("2026-12-09T13:20:00Z INF Requesting new quick Tunnel on trycloudflare.com...")
time.sleep(1)
decir("2026-12-09T13:20:02Z INF +--------------------------------------------------------------------------------------------+")
decir("2026-12-09T13:20:02Z INF |  Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):  |")
decir("2026-12-09T13:20:02Z INF |  https://prueba-obsex-demo-tunel.trycloudflare.com                                         |")
decir("2026-12-09T13:20:02Z INF +--------------------------------------------------------------------------------------------+")
try:
    time.sleep(600)
except KeyboardInterrupt:
    pass

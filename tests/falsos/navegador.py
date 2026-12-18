#!/usr/bin/env python3
"""Navegador de mentira para las pruebas, en Python para que corra también en Windows.

En vez de abrir la ventana de la aplicación, queda corriendo (ignora --app, --user-data-dir y el resto).
Se usa con OBSEX_NAVEGADOR=tests/falsos/navegador.py: obsex_pc.py lo ejecuta con el mismo Python.
Hace lo mismo que tests/falsos/navegador (bash), que sigue usando la integración continua de Linux.
"""
import time

try:
    time.sleep(600)
except KeyboardInterrupt:
    pass

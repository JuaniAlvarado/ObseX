#!/usr/bin/env python3
"""Regla 8: requirements.txt lleva solo fastapi, uvicorn y python-multipart, cada uno con versión fija (==).

Sumar una dependencia de ejecución pide una ADR aceptada (docs/decisiones/0001); este chequeo es el recordatorio.
"""
import re

from comun import Informe, argumentos

PERMITIDAS = {"fastapi", "uvicorn", "python-multipart"}
LINEA = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][0-9A-Za-z.+!-]*)$")


def normalizar(nombre):
    return re.sub(r"[-_.]+", "-", nombre).lower()


def main():
    a = argumentos(__doc__)
    inf = Informe("dependencias")
    ruta = a.raiz / "requirements.txt"
    if not ruta.exists():
        inf.falla("no existe requirements.txt", "requirements.txt")
        inf.terminar("")
    vistas = {}
    for n, cruda in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
        linea = cruda.split("#", 1)[0].strip()
        if not linea:
            continue
        m = LINEA.match(linea)
        if not m:
            inf.falla(f"'{linea}' no es nombre==versión (sin extras, rangos, URLs ni -r)", "requirements.txt", n)
            continue
        nombre = normalizar(m.group(1))
        if nombre not in PERMITIDAS:
            inf.falla(f"'{m.group(1)}' no está permitida en ejecución (regla 8: solo {', '.join(sorted(PERMITIDAS))}; "
                      "sumar una pide una ADR aceptada)", "requirements.txt", n)
        if nombre in vistas:
            inf.falla(f"'{m.group(1)}' está dos veces (líneas {vistas[nombre]} y {n})", "requirements.txt", n)
        vistas[nombre] = n
    for falta in sorted(PERMITIDAS - set(vistas)):
        inf.falla(f"falta '{falta}' con versión fija", "requirements.txt")
    inf.terminar(f"{len(vistas)} dependencias, todas permitidas y con versión fija.")


if __name__ == "__main__":
    main()

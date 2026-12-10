#!/usr/bin/env python3
"""Corre en la PC los mismos chequeos estáticos que .github/workflows/estatico.yml, en el mismo orden.

    python herramientas/ci/todos.py [--raiz CARPETA]

Tarda unos segundos y no levanta servidores. Sale con 1 si alguno falla.
"""
import subprocess
import sys
import time

from comun import RAIZ_REPO, argumentos

AQUI = RAIZ_REPO / "herramientas" / "ci"


def chequeos(raiz):
    r = ["--raiz", str(raiz)]
    return [
        ("compileall", [sys.executable, "-m", "compileall", "-q", str(raiz / "app"), str(raiz / "iniciar.py"),
                        str(raiz / "obsex_pc.py"), str(raiz / "tests")]),
        ("js_sintaxis", [sys.executable, str(AQUI / "js_sintaxis.py"), *r]),
        ("json_valido", [sys.executable, str(AQUI / "json_valido.py"), *r]),
        ("comprobar_version", [sys.executable, str(raiz / "fuentes_lanzador" / "comprobar_version.py")]),
        ("regla_12", [sys.executable, str(AQUI / "regla_12.py"), *r]),
        ("regla_11", [sys.executable, str(AQUI / "regla_11.py"), *r]),
        ("secretos", [sys.executable, str(AQUI / "secretos.py"), *r]),
        ("dependencias", [sys.executable, str(AQUI / "dependencias.py"), *r]),
        ("peso_static", [sys.executable, str(AQUI / "peso_static.py"), *r]),
    ]


def main():
    a = argumentos(__doc__)
    resultados = []
    for nombre, cmd in chequeos(a.raiz):
        print(f"\n> {nombre}", flush=True)
        t0 = time.time()
        codigo = subprocess.run(cmd, cwd=a.raiz).returncode
        resultados.append((nombre, codigo, time.time() - t0))
    print("\nResumen de los chequeos estáticos")
    for nombre, codigo, seg in resultados:
        print(f"  {nombre:<18} {'bien' if codigo == 0 else 'FALLA'}  {seg:5.1f} s")
    malos = [n for n, c, _ in resultados if c != 0]
    print(f"\n  {len(resultados) - len(malos)} bien, {len(malos)} con falla" + (f": {', '.join(malos)}" if malos else "."))
    sys.exit(1 if malos else 0)


if __name__ == "__main__":
    main()

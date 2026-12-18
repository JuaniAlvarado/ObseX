#!/usr/bin/env python3
"""Comprueba que la versión de lanzador.rc (y la de app/main.py, si está escrita a mano) coincide con el archivo
VERSION de la raíz (la fuente única).

  python fuentes_lanzador/comprobar_version.py

Sale con 0 si coinciden y con 1 (y dice qué cambiar) si no. Lo corre construir.sh antes de compilar ObseX.exe.
VERSION tiene la forma X.Y.Z; en lanzador.rc van FILEVERSION y PRODUCTVERSION como X,Y,Z,0 y las cadenas
FileVersion y ProductVersion como "X.Y.Z".
"""
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def leer_version():
    texto = (AQUI.parent / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", texto):
        sys.exit(f"VERSION tiene que ser X.Y.Z (por ejemplo 2.4.1) y dice {texto!r}.")
    return texto


def main():
    version = leer_version()
    numeros = version.replace(".", ",") + ",0"
    rc = (AQUI / "lanzador.rc").read_text(encoding="utf-8")
    esperado = {
        "FILEVERSION": (re.search(r"^\s*FILEVERSION\s+([\d,\s]+?)\s*$", rc, re.M), numeros),
        "PRODUCTVERSION": (re.search(r"^\s*PRODUCTVERSION\s+([\d,\s]+?)\s*$", rc, re.M), numeros),
        '"FileVersion"': (re.search(r'"FileVersion",\s*"([^"]*)"', rc), version),
        '"ProductVersion"': (re.search(r'"ProductVersion",\s*"([^"]*)"', rc), version),
    }
    malos = []
    for campo, (m, valor) in esperado.items():
        hallado = re.sub(r"\s", "", m.group(1)) if m else None
        if hallado != valor:
            malos.append(f"  lanzador.rc, {campo}: dice {hallado or '(no está)'} y tiene que decir {valor}")
    # Mientras app/main.py tenga la versión escrita a mano, también tiene que coincidir. Cuando la lea de VERSION, no hay nada que comparar.
    main_py = AQUI.parent / "app" / "main.py"
    m = re.search(r'^VERSION\s*=\s*"([^"]*)"', main_py.read_text(encoding="utf-8"), re.M) if main_py.exists() else None
    if m and m.group(1) != version:
        malos.append(f"  app/main.py, VERSION: dice {m.group(1)} y tiene que decir {version}")
    if malos:
        print(f"No coincide con VERSION ({version}):", file=sys.stderr)
        print("\n".join(malos), file=sys.stderr)
        sys.exit(1)
    print(f"lanzador.rc{' y app/main.py' if m else ''} coinciden con VERSION ({version}).")


if __name__ == "__main__":
    main()

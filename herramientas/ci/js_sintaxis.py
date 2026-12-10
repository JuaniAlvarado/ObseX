#!/usr/bin/env python3
"""node --check sobre cada static/*.js e integraciones/v0/*.js: que el JavaScript al menos se pueda leer.

Usa el Node que ya trae el runner (o el de la PC): no instala nada. Los archivos con import/export se revisan como
módulo (una copia temporal .mjs), así no depende de que la versión de Node lo detecte sola.
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from comun import Informe, argumentos

PATRONES = ("static/*.js", "integraciones/v0/*.js")
ES_MODULO = re.compile(r"^\s*(import\s[^(]|export\s)", re.M)


def main():
    a = argumentos(__doc__)
    inf = Informe("js_sintaxis")
    node = shutil.which("node")
    if not node:
        inf.falla("no encontré node en el PATH")
        inf.terminar("")
    archivos = sorted({p for patron in PATRONES for p in a.raiz.glob(patron)})
    if not archivos:
        inf.falla("no encontré archivos .js en static/ ni en integraciones/v0/")
    with tempfile.TemporaryDirectory(prefix="obsex-js-") as tmp:
        for ruta in archivos:
            rel = ruta.relative_to(a.raiz).as_posix()
            revisar = ruta
            if ES_MODULO.search(ruta.read_text(encoding="utf-8", errors="replace")):
                revisar = Path(tmp) / (ruta.stem + ".mjs")
                shutil.copyfile(ruta, revisar)
            r = subprocess.run([node, "--check", str(revisar)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                detalle = (r.stderr or r.stdout).strip().replace(str(revisar), rel)
                inf.falla("node --check: " + " | ".join(l for l in detalle.splitlines() if l.strip())[:500], rel)
            else:
                print(f"  ok     {rel}" + (" (módulo)" if revisar != ruta else ""))
    inf.terminar(f"{len(archivos)} archivos JavaScript sin errores de sintaxis.")


if __name__ == "__main__":
    main()

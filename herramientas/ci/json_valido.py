#!/usr/bin/env python3
"""Todo archivo .json de prompts/ y de docs/contratos/ (si existe) abre como JSON en UTF-8.

prompts/esquema_respuesta.json es la fuente de verdad de los campos de la ficha: si no abre, el servidor no estructura.
"""
import json

from comun import Informe, argumentos

CARPETAS = ("prompts", "docs/contratos")


def main():
    a = argumentos(__doc__)
    inf = Informe("json_valido")
    revisados = 0
    for carpeta in CARPETAS:
        base = a.raiz / carpeta
        if not base.is_dir():
            print(f"  (no hay {carpeta}/: nada que revisar ahí)")
            continue
        for ruta in sorted(base.rglob("*.json")):
            rel = ruta.relative_to(a.raiz).as_posix()
            revisados += 1
            try:
                json.loads(ruta.read_bytes().decode("utf-8-sig"))
            except UnicodeDecodeError as e:
                inf.falla(f"no es UTF-8: {e}", rel)
            except json.JSONDecodeError as e:
                inf.falla(f"JSON inválido: {e.msg} (columna {e.colno})", rel, e.lineno)
    if revisados == 0:
        inf.falla(f"no encontré ningún .json en {' ni '.join(CARPETAS)} (¿se movió prompts/esquema_respuesta.json?)")
    inf.terminar(f"{revisados} archivo(s) JSON abren bien.")


if __name__ == "__main__":
    main()

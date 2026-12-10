#!/usr/bin/env python3
"""Informe de ruff (ADR 0019) agrupado por dueño de cada archivo.

    ruff check --select F,E722 --target-version py310 --output-format json --exit-zero . > ruff.json
    python herramientas/ci/ruff_informe.py ruff.json [--frenar]

Lee la salida JSON de ruff y lista cada hallazgo con su archivo, línea, regla y el agente dueño del archivo
(según .claude/agents/). Hasta que termine H4 solo informa: sale con 0 aunque haya hallazgos, y si ruff no corrió
también sale con 0, con un aviso. Con --frenar sale con 1 si hay hallazgos (para cuando el equipo decida que frene).
En GitHub Actions deja cada hallazgo como aviso en el archivo y una tabla en el resumen del trabajo.
"""
import json
import os
from collections import defaultdict
from pathlib import Path

from comun import EN_GITHUB, RAIZ_REPO, Informe, argumentos

# Prefijo de ruta -> dueño. Gana el prefijo más largo. Sale de los "Archivos de los que sos dueño" de .claude/agents/.
DUENIOS = {
    "app/acceso.py": "seguridad-datos",
    "app/ia.py": "backend-ia",
    "app/db.py": "backend-ia",
    "app/bd/": "backend-ia",
    "app/validar.py": "backend-ia",
    "app/pc.py": "plataforma-entrega",
    "app/": "arquitectura",
    "obsex_pc.py": "plataforma-entrega",
    "iniciar.py": "plataforma-entrega",
    "fuentes_lanzador/": "plataforma-entrega",
    "herramientas/ci/": "plataforma-entrega",
    "tests/falsos/": "plataforma-entrega",
    "tests/": "calidad-pruebas",
    "scripts/": "calidad-pruebas",
    "herramientas/video/": "producto-docs",
    "integraciones/": "frontend-campo",
}
SIN_DUENIO = "arquitectura (sin dueño asignado)"


def duenio(ruta):
    previos = [p for p in DUENIOS if ruta == p or (p.endswith("/") and ruta.startswith(p))]
    return DUENIOS[max(previos, key=len)] if previos else SIN_DUENIO


def relativa(nombre, raiz):
    p = Path(nombre)
    try:
        return p.resolve().relative_to(raiz).as_posix()
    except ValueError:
        return p.as_posix()


def main():
    def extra(ap):
        ap.add_argument("salida_json", type=Path, help="archivo con la salida de ruff --output-format json")
        ap.add_argument("--frenar", action="store_true", help="salir con 1 si hay hallazgos (por ahora no se usa)")
    a = argumentos(__doc__, extra)
    inf = Informe("ruff")
    try:
        hallazgos = json.loads(a.salida_json.read_text(encoding="utf-8") or "[]")
    except (OSError, ValueError) as e:
        print(f"  aviso  no pude leer la salida de ruff ({e}): ¿se instaló y corrió? Esto no frena (ADR 0019, hasta H4).")
        if EN_GITHUB:
            print(f"::warning::ruff no dio una salida legible: {e}")
        return 0

    por_duenio = defaultdict(list)
    for h in hallazgos:
        ruta = relativa(h.get("filename", "?"), a.raiz)
        fila = (h.get("location") or {}).get("row")
        por_duenio[duenio(ruta)].append((ruta, fila, h.get("code") or "?", h.get("message", "")))

    if not hallazgos:
        print("ruff: sin hallazgos.")
    for d in sorted(por_duenio):
        lista = sorted(por_duenio[d], key=lambda x: (x[0], x[1] or 0))
        print(f"\n{d} ({len(lista)}):")
        for ruta, fila, codigo, mensaje in lista:
            print(f"  {ruta}:{fila}  {codigo}  {mensaje}")
            if EN_GITHUB:
                print(f"::warning file={ruta},line={fila or 1},title=ruff {codigo} ({d})::{mensaje}")

    resumen = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen:
        with open(resumen, "a", encoding="utf-8") as f:
            f.write(f"### ruff (informativo hasta H4): {len(hallazgos)} hallazgo(s)\n\n")
            if hallazgos:
                f.write("| Dueño | Archivo | Línea | Regla | Mensaje |\n|---|---|---|---|---|\n")
                for d in sorted(por_duenio):
                    for ruta, fila, codigo, mensaje in sorted(por_duenio[d], key=lambda x: (x[0], x[1] or 0)):
                        f.write(f"| {d} | `{ruta}` | {fila} | {codigo} | {mensaje.replace('|', '/')} |\n")

    total = len(hallazgos)
    print(f"\nruff: {total} hallazgo(s) en {len(por_duenio)} dueño(s)."
          + ("" if a.frenar else " Solo informa: no frena hasta que termine H4."))
    if a.frenar and total:
        inf.falla(f"{total} hallazgo(s) de ruff")
        inf.terminar("")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

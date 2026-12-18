#!/usr/bin/env python3
"""Peso total de static/: falla si pasa el límite, que es la base medida más un 15 %.

static/ es lo que baja el celular, muchas veces con poca señal, y lo que guarda el service worker. Si creció a
propósito, se sube BASE_BYTES a mano en este archivo (con la fecha y el motivo en el comentario), en el mismo cambio.

Los archivos de texto se miden con fin de línea \\n, así da lo mismo en Linux y en Windows.
"""
from comun import argumentos, Informe, es_binario

# Medido el 10/12/2026 sobre equipo-y-propuestas (18147db). Subirlo es una decisión: anotá fecha y motivo.
# 18/12/2026: sube por el módulo de flota, la página de informes, el fondo fijo del ingreso y los estilos de escritorio.
BASE_BYTES = 403_200
MARGEN = 0.15


def medir(raiz):
    tamanios = {}
    for ruta in (raiz / "static").rglob("*"):
        if not ruta.is_file() or "__pycache__" in ruta.parts:
            continue
        datos = ruta.read_bytes()
        if not es_binario(datos):
            datos = datos.replace(b"\r\n", b"\n")
        tamanios[ruta.relative_to(raiz).as_posix()] = len(datos)
    return tamanios


def kb(n):
    return f"{n / 1024:,.1f} KB".replace(",", ".")


def main():
    a = argumentos(__doc__)
    inf = Informe("peso_static")
    tamanios = medir(a.raiz)
    total = sum(tamanios.values())
    limite = int(BASE_BYTES * (1 + MARGEN))
    print(f"  static/: {len(tamanios)} archivos, {total:,} bytes ({kb(total)}); base {BASE_BYTES:,}, límite {limite:,} (+15 %)")
    for nombre, t in sorted(tamanios.items(), key=lambda x: -x[1])[:5]:
        print(f"    {kb(t):>10}  {nombre}")
    if total > limite:
        inf.falla(f"static/ pesa {total:,} bytes y el límite es {limite:,} ({(total / BASE_BYTES - 1) * 100:+.1f} % sobre la "
                  "base). Si el crecimiento es a propósito, subí BASE_BYTES en herramientas/ci/peso_static.py con fecha y motivo.",
                  "static")
    elif total < BASE_BYTES * 0.85:
        inf.aviso(f"static/ bajó a {total:,} bytes: conviene bajar BASE_BYTES para que el límite siga sirviendo.")
    inf.terminar(f"{(total / BASE_BYTES - 1) * 100:+.1f} % respecto de la base.")


if __name__ == "__main__":
    main()

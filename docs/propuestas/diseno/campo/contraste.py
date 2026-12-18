#!/usr/bin/env python3
"""expansión de campo: contraste WCAG 2.x de los pares que usan los prototipos y búsqueda de colores sueltos.

    python docs/propuestas/diseno/campo/contraste.py     # escribe contraste.md; sale con 1 si algo falla

Los valores se leen de static/estilos.css (los tokens de H8b): no hay copia que se pueda desfasar. Solo biblioteca estándar.
"""
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CSS = (AQUI.parents[3] / "static" / "estilos.css").read_text(encoding="utf-8")
# colores escritos a mano: hex, rgb/hsl y nombres sueltos como valor de una propiedad de color
SUELTO = re.compile(r"(?<![&\w])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])|\b(?:rgb|hsl)a?\(|"
                    r"(?:color|background|fill|stroke|border[a-z-]*|outline|box-shadow)\s*[:=][^;\"{}]*?\b(?:white|black|red|green|blue|yellow|orange|gr[ae]y)\b(?![-\w])")


def bloque(selector):
    m = re.search(re.escape(selector) + r"\s*\{(.*?)\n\}", CSS, re.S)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)))


SOL = bloque(":root")
NOCHE = {**SOL, **bloque(':root[data-tema="noche"]')}


def valor(tokens, nombre):
    v = tokens[nombre].strip()
    m = re.fullmatch(r"var\(--([\w-]+)\)", v)
    return valor(tokens, m.group(1)) if m else v


def lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return sum(k * (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4) for k, x in zip((0.2126, 0.7152, 0.0722), c))


def contraste(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (uso, primer plano, fondo, mínimo en sol, mínimo en noche). Cuerpo: 7:1 en sol y 4,5:1 en noche. No texto: 3:1.
PARES = [
    ("cuerpo sobre tarjetas y pantallas", "texto", "superficie", 7, 4.5),
    ("cuerpo sobre el fondo", "texto", "fondo", 7, 4.5),
    ("avisos, leyenda del estado crítico y sectores del plano", "texto", "superficie-2", 7, 4.5),
    ("aviso confidencial y chip prendido", "texto", "marca-suave", 7, 4.5),
    ("texto sobre la caja de urgencia", "texto", "riesgo-suave", 7, 4.5),
    ("texto secundario sobre tarjetas", "texto-2", "superficie", 7, 4.5),
    ("texto secundario sobre el fondo", "texto-2", "fondo", 7, 4.5),
    ("texto secundario sobre superficie 2", "texto-2", "superficie-2", 7, 4.5),
    ("enlaces sobre tarjetas", "marca-texto", "superficie", 4.5, 4.5),
    ("botón principal y tramo hecho", "marca-sobre", "marca", 4.5, 4.5),
    ("«Posible peligro» en la caja de urgencia", "riesgo", "riesgo-suave", 4.5, 4.5),
    ("etiqueta roja y chip alta", "riesgo-sobre", "riesgo-fondo", 4.5, 4.5),
    ("restricción, chip media y tramo con hallazgo", "media-sobre", "media-fondo", 4.5, 4.5),
    ("banda «Verificar bloqueo»", "invertido-texto", "invertido", 7, 4.5),
    ("barra de peligro inmediato", "peligro-texto", "peligro-fondo", 7, 7),
    ("borde y estrella de buena práctica (no texto)", "ok", "superficie", 3, 3),
    ("borde del aviso confidencial y casilla del chip (no texto)", "marca", "superficie", 3, 3),
    ("borde de campos, puntos y sectores (no texto)", "borde-control", "superficie", 3, 3),
    ("borde de sectores sobre superficie 2 (no texto)", "borde-control", "superficie-2", 3, 3),
    ("borde de la etiqueta roja y marca alta del plano (no texto)", "riesgo", "superficie", 3, 3),
    ("borde de restricción y de hallazgo (no texto)", "media", "superficie", 3, 3),
    ("anillo de foco (no texto)", "foco", "fondo", 3, 3),
]


def main():
    fallas = 0
    md = ["# Contraste de los prototipos de expansión de campo", "",
          "Generado por `contraste.py` con los tokens de `static/estilos.css`.", "",
          "| Uso | Par | Mínimo sol / noche | Sol | Noche |", "|---|---|---|---|---|"]
    for uso, a, b, ms, mn in PARES:
        s, n = contraste(valor(SOL, a), valor(SOL, b)), contraste(valor(NOCHE, a), valor(NOCHE, b))
        fallas += (s < ms) + (n < mn)
        md.append(f"| {uso} | `--{a}` / `--{b}` | {ms} / {mn} | {s:.2f}{'' if s >= ms else ' FALLA'} | {n:.2f}{'' if n >= mn else ' FALLA'} |")
    sueltos = []
    for ruta in sorted(AQUI.glob("*")):
        if ruta.suffix in (".html", ".css", ".js"):
            texto = re.sub(r"/\*.*?\*/", "", ruta.read_text(encoding="utf-8"), flags=re.S)
            sueltos += [f"{ruta.name}: {m.group(0)}" for m in SUELTO.finditer(texto)]
    md += ["", f"Pares: {len(PARES)} en cada tema, {fallas} fallas.", "",
           f"Colores sueltos en los HTML, CSS y JS de esta carpeta: {len(sueltos)}." + (" " + "; ".join(sueltos) if sueltos else ""), ""]
    (AQUI / "contraste.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print("\n".join(md[-5:]))
    return 1 if fallas or sueltos else 0


if __name__ == "__main__":
    sys.exit(main())

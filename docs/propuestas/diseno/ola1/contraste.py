#!/usr/bin/env python3
"""Ola 1 de diseño: calcula el contraste WCAG 2.x de cada par texto/fondo de los prototipos y verifica los colores.

    python docs/propuestas/diseno/ola1/contraste.py              # escribe contraste.md y tokens.md
    python docs/propuestas/diseno/ola1/contraste.py --verificar  # además falla si hay un color fuera de los tokens

Lee los valores de proto.css (bloque TOKENS), así la tabla nunca queda desfasada de los prototipos. Solo biblioteca estándar.
"""
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CSS = (AQUI / "proto.css").read_text(encoding="utf-8")
INI, FIN = "/* ==== TOKENS · inicio ==== */", "/* ==== TOKENS · fin ==== */"
TOKENS = CSS[CSS.index(INI):CSS.index(FIN)]


def bloque(selector_regex):
    m = re.search(selector_regex + r"\s*\{(.*?)\n\}", TOKENS, re.S)
    texto = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", texto))


BASE = bloque(r":root")
TEMAS = {"sol": bloque(r':root, \[data-tema="sol"\]'), "noche": bloque(r'\[data-tema="noche"\]')}


def valor(nombre, tema):
    v = TEMAS[tema].get(nombre, BASE.get(nombre))
    while v and v.startswith("var("):
        n = v[6:-1]
        v = TEMAS[tema].get(n, BASE.get(n))
    return v


def rgb(c):
    c = c.strip()
    if c.startswith("#"):
        h = c[1:]
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)), 1.0
    n = [float(x) for x in re.findall(r"[\d.]+", c)]
    return tuple(n[:3]), (n[3] if len(n) > 3 else 1.0)


def sobre(c, fondo):
    (a, al), (b, _) = rgb(c), rgb(fondo)
    return "#" + "".join(f"{round(al * x + (1 - al) * y):02x}" for x, y in zip(a, b))


def lum(c):
    (r, g, b), _ = rgb(c)
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (qué es, primer plano, fondo, tipo). Tipo: cuerpo (sol 7:1), texto (4,5:1), no-texto (3:1: bordes, íconos, foco).
# Un fondo "a+b" es el color a (con transparencia) apoyado sobre b.
PARES = [
    ("Texto de cuerpo sobre la superficie (tarjetas, ficha)", "texto", "superficie", "cuerpo"),
    ("Texto de cuerpo sobre el fondo de pantalla", "texto", "fondo", "cuerpo"),
    ("Texto de cuerpo sobre superficie 2 (cintas, encabezados de tabla)", "texto", "superficie-2", "cuerpo"),
    ("Texto secundario (metadatos, ayudas) sobre la superficie", "texto-2", "superficie", "cuerpo"),
    ("Texto secundario sobre el fondo", "texto-2", "fondo", "cuerpo"),
    ("Texto secundario sobre superficie 2", "texto-2", "superficie-2", "cuerpo"),
    ("Texto de un campo deducido (fondo marca suave)", "texto", "marca-suave", "cuerpo"),
    ("Texto de la barra de peligro inmediato", "peligro-texto", "peligro-fondo", "cuerpo"),
    ("Texto del rótulo simulado sobre la trama", "texto", "trama+superficie", "cuerpo"),
    ("Pantalla Grabando: texto sobre superficie invertida", "invertido-texto", "invertido", "cuerpo"),
    ("Pantalla Grabando: texto secundario", "invertido-texto-2", "invertido", "texto"),
    ("Botón Terminar: texto sobre su fondo", "invertido", "invertido-texto", "texto"),
    ("Botón principal y chip elegido: texto sobre la marca", "marca-sobre", "marca", "texto"),
    ("Enlaces y filtros activos (marca como texto) sobre la superficie", "marca-texto", "superficie", "texto"),
    ("Marca como texto sobre marca suave (filtro activo, deducido)", "marca-texto", "marca-suave", "texto"),
    ("Avisá ya, insignia Alta y chip de peligro elegido", "riesgo-sobre", "riesgo-fondo", "texto"),
    ("Rojo como texto (Peligro inmediato en la ficha) sobre la superficie", "riesgo", "superficie", "texto"),
    ("Rojo como texto sobre el fondo", "riesgo", "fondo", "texto"),
    ("Insignia Media", "media-sobre", "media-fondo", "texto"),
    ("Insignia Baja", "baja-sobre", "baja-fondo", "texto"),
    ("Texto de cuerpo sobre la insignia Baja", "texto", "baja-fondo", "texto"),
    ("Tapar rostro: texto sobre la tapa", "anotacion", "anotacion-borde", "texto"),
    ("Borde de campos y botones sobre la superficie", "borde-control", "superficie", "no-texto"),
    ("Borde de campos y botones sobre el fondo", "borde-control", "fondo", "no-texto"),
    ("Botón principal (marca) contra la superficie", "marca", "superficie", "no-texto"),
    ("Botón principal (marca) contra el fondo", "marca", "fondo", "no-texto"),
    ("Onda y punto de Grabando sobre la superficie invertida", "onda", "invertido", "no-texto"),
    ("Bloque Avisá ya contra la superficie", "riesgo-fondo", "superficie", "no-texto"),
    ("Tilde de Guardado y borde de Hecho (ok)", "ok", "superficie", "no-texto"),
    ("Chip de peligro sin elegir: borde rojo", "riesgo", "superficie", "no-texto"),
    ("Anillo de foco sobre la superficie", "foco", "superficie", "no-texto"),
    ("Anillo de foco sobre el fondo", "foco", "fondo", "no-texto"),
    ("Anillo de foco contra su filo", "foco", "foco-halo", "no-texto"),
    ("Filo del foco contra la marca (botón principal enfocado)", "foco-halo", "marca", "no-texto"),
    ("Marca de anotación (amarillo) contra su borde oscuro", "anotacion", "anotacion-borde", "no-texto"),
    ("Barra de peligro: filete inferior contra el fondo (sol)", "peligro-texto", "fondo", "no-texto", ("sol",)),
    ("Barra de peligro: amarillo contra el fondo (noche)", "peligro-fondo", "fondo", "no-texto", ("noche",)),
]
MEDIDOS = sum(len(p[4]) if len(p) > 4 else 2 for p in PARES)
MINIMO = {"cuerpo": {"sol": 7.0, "noche": 4.5}, "texto": {"sol": 4.5, "noche": 4.5}, "no-texto": {"sol": 3.0, "noche": 3.0}}


def color(expr, tema):
    if "+" in expr:
        a, b = expr.split("+")
        return sobre(valor(a, tema), valor(b, tema))
    return valor(expr, tema)


def nivel(c, tipo):
    if tipo == "no-texto":
        return "pasa 3:1" if c >= 3 else "NO"
    return "AAA" if c >= 7 else ("AA" if c >= 4.5 else "NO")


def tabla_contraste():
    filas, fallas = [], []
    for par in PARES:
        que, fg, bg, tipo = par[:4]
        temas = par[4] if len(par) > 4 else ("sol", "noche")
        celdas = []
        for tema in ("sol", "noche"):
            if tema not in temas:
                celdas.append("— | — | no aplica")
                continue
            a, b = color(fg, tema), color(bg, tema)
            c = contraste(a, b)
            ok = c >= MINIMO[tipo][tema]
            if not ok:
                fallas.append(f"{tema}: {que} ({c:.2f})")
            celdas.append(f"{a} / {b} | **{c:.2f}** | {nivel(c, tipo)}{'' if ok else ' ✗'}")
        filas.append(f"| {que} | `--{fg}` / `--{bg}` | {tipo} | " + " | ".join(celdas) + " |")
    return filas, fallas


def escribir():
    filas, fallas = tabla_contraste()
    md = ["# Contraste calculado (Ola 1)", "",
          "Generado por `contraste.py` a partir del bloque TOKENS de `proto.css` (fórmula de luminancia relativa de WCAG 2.x).",
          "Mínimos: **cuerpo** 7:1 en el tema sol y 4,5:1 en noche; **texto** 4,5:1; **no-texto** (bordes de controles, íconos,",
          "foco) 3:1 (WCAG 1.4.11). Un fondo `a+b` es el color `a` con transparencia sobre `b`. ✗ marca un par que no llega.", "",
          "| Par | Tokens | Tipo | Sol: colores | Sol | Nivel | Noche: colores | Noche | Nivel |",
          "|---|---|---|---|---|---|---|---|---|", *filas, "",
          f"Resultado: **{MEDIDOS - len(fallas)} de {MEDIDOS} pares llegan a su mínimo**." +
          ("" if not fallas else " No llegan: " + "; ".join(fallas) + "."), "",
          "Pares que no se miden a propósito: el filete de prioridad de 6 px y el ámbar o gris de las insignias contra la tarjeta son",
          "decorativos (la prioridad siempre va con forma y palabra, WCAG 1.4.1); las ilustraciones de las fotos de ejemplo no son texto.", ""]
    (AQUI / "contraste.md").write_text("\n".join(md), encoding="utf-8")
    semanticos = sorted(set(TEMAS["sol"]) | set(TEMAS["noche"]))
    tk = ["# Tokens propuestos (Ola 1)", "",
          "Generado por `contraste.py` desde `proto.css`. Los componentes solo usan la **capa semántica**; la **capa base** son los",
          "valores crudos y no se usa directo. El tema sol es el claro de alto contraste (celular, por defecto); noche es el oscuro sólido.", "",
          "## Capa semántica (cambia con el tema)", "", "| Token | Sol | Noche | Hoy en `static/estilos.css` |", "|---|---|---|---|"]
    hoy = {"fondo": "`--papel`", "superficie": "`--tarjeta`", "superficie-2": "`--tarjeta-2`", "texto": "`--tinta`", "texto-2": "`--suave`",
           "borde": "`--linea`", "borde-control": "`--linea` (no llega a 3:1)", "marca": "`--acento`", "marca-sobre": "`--acento-sobre`",
           "riesgo": "`--riesgo-texto`", "riesgo-fondo": "`--alta`", "media-fondo": "`--media`", "baja-fondo": "`--baja` (azul, sale)",
           "ok": "`--ok`", "peligro-fondo": "`--peligro-fondo`", "peligro-texto": "`--peligro-texto`", "foco": "`--foco`",
           "foco-halo": "`--foco-halo`"}
    for n in semanticos:
        tk.append(f"| `--{n}` | `{TEMAS['sol'].get(n, '')}` → {valor(n, 'sol')} | `{TEMAS['noche'].get(n, '')}` → {valor(n, 'noche')} | {hoy.get(n, 'nuevo')} |")
    tk += ["", "## Capa base y medidas (iguales en los dos temas)", "", "| Token | Valor |", "|---|---|"]
    tk += [f"| `--{k}` | `{v.strip()}` |" for k, v in BASE.items()]
    tk += ["", "Renombres respecto de hoy: `--papel` → `--fondo`, `--tarjeta` → `--superficie`, `--tinta` → `--texto`, `--suave` →",
           "`--texto-2`, `--linea` → `--borde` y `--borde-control`, `--acento` → `--marca`, `--alta` → `--riesgo-fondo`. Salen `--baja`",
           "azul, `--error` (pasa a `--riesgo` solo si es riesgo a personas; un error del sistema es neutro) y las variables de vidrio",
           "(`--vidrio`, `--vidrio-borde`, `--vidrio-brillo`, `--desenfoque`, `--foto`).", ""]
    (AQUI / "tokens.md").write_text("\n".join(tk), encoding="utf-8")
    return fallas


COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|(?<![-\w])(?:white|black|red|orange|yellow|green|blue|gray|grey)(?![-\w])")


def verificar():
    problemas = []
    resto = CSS.replace(TOKENS, "")
    resto = re.sub(r"/\*.*?\*/", "", resto, flags=re.S)
    for m in COLOR.finditer(resto):
        problemas.append(f"proto.css fuera de TOKENS: {m.group(0)!r}")
    for html in sorted(AQUI.glob("*.html")):
        t = html.read_text(encoding="utf-8")
        for m in re.finditer(r'(?:style|fill|stroke|color)="([^"]*)"', t):
            if COLOR.search(m.group(1)):
                problemas.append(f"{html.name}: color en atributo {m.group(0)!r}")
        for m in re.finditer(r"<style>(.*?)</style>", t, re.S):
            for c in COLOR.finditer(m.group(1)):
                problemas.append(f"{html.name}: color en <style>: {c.group(0)!r}")
    return problemas


if __name__ == "__main__":
    fallas = escribir()
    print(f"contraste: {MEDIDOS - len(fallas)} de {MEDIDOS} pares llegan a su mínimo")
    for f in fallas:
        print("  NO LLEGA", f)
    if "--verificar" in sys.argv:
        p = verificar()
        print(f"colores fuera de los tokens: {len(p)}")
        for x in p:
            print("  ", x)
        sys.exit(1 if (p or fallas) else 0)

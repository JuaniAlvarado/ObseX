#!/usr/bin/env python3
"""Regla 11 de CLAUDE.md: los colores salen de las variables de :root en static/estilos.css.

Busca colores escritos a mano (#hex, rgb(), rgba(), hsl(), hsla()):
- en static/*.css, en cualquier regla cuyo selector no sea :root (también dentro de @media);
- en static/*.html, en atributos style="..." y en bloques <style> (con el mismo criterio de :root);
- en static/*.js, dentro de cadenas de texto (estilos en línea, cssText, plantillas con style="...").

Lo que ya estaba el 10/12/2026 queda en EXCEPCIONES por archivo y color, con fecha: no se arregla acá, lo decide
diseno-ux (dueño de estilos.css) o el dueño del archivo. Un color nuevo, o uno conocido en otro archivo, falla.
"""
import re

from comun import Informe, argumentos

COLOR = re.compile(r"(?<![\w&-])(#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])|(?:rgba?|hsla?)\([^)]*\))")

# (archivo, color en minúsculas y sin espacios) -> fecha y motivo. Es larga: vive en su propio archivo.
from excepciones_regla_11 import EXCEPCIONES  # noqa: E402


def normal(color):
    return re.sub(r"\s+", "", color).lower()


def linea_de(texto, pos):
    return texto.count("\n", 0, pos) + 1


def sin_comentarios(texto, estilo):
    """Reemplaza los comentarios por espacios (conserva las posiciones y los saltos de línea)."""
    patron = r"/\*.*?\*/" if estilo == "css" else r"/\*.*?\*/|(?<![:\\'\"])//[^\n]*"
    return re.sub(patron, lambda m: re.sub(r"[^\n]", " ", m.group(0)), texto, flags=re.S)


def colores_css(texto, desplazamiento=0, fuente=None):
    """(posición, color) de cada color en declaraciones de reglas que no son :root. Recorre las llaves a mano."""
    texto = sin_comentarios(texto, "css")
    hallados, pila = [], []
    inicio_selector = 0      # dónde empieza el selector de la próxima regla anidada
    tramo = 0                # dónde empiezan las declaraciones del bloque abierto
    for i, c in enumerate(texto):
        if c == "{":
            if pila:
                hallados += _buscar(texto, tramo, inicio_selector, pila)
            pila.append(texto[inicio_selector:i].strip())
            inicio_selector = tramo = i + 1
        elif c == "}":
            if pila:
                hallados += _buscar(texto, tramo, i, pila)
                pila.pop()
            inicio_selector = tramo = i + 1
        elif c == ";":
            inicio_selector = i + 1
    return [(p + desplazamiento, col) for p, col in hallados]


def _buscar(texto, desde, hasta, pila):
    """Colores en las declaraciones entre desde y hasta, si el bloque más cercano no es :root ni una regla @."""
    selector = pila[-1] if pila else ""
    if not selector or selector.startswith("@") or ":root" in selector:
        return []
    tramo = texto[desde:hasta]
    # solo valores de declaraciones: lo que sigue a "propiedad:" hasta ";" (así un #id de un selector anidado no cuenta)
    res = []
    for m in re.finditer(r"[\w-]+\s*:([^;{}]*)", tramo):
        for c in COLOR.finditer(m.group(1)):
            res.append((desde + m.start(1) + c.start(), c.group(0)))
    return res


def colores_html(texto):
    res = []
    for m in re.finditer(r"<style[^>]*>(.*?)</style>", texto, re.S | re.I):
        res += colores_css(m.group(1), m.start(1))
    for m in re.finditer(r"""\sstyle\s*=\s*(["'])(.*?)\1""", texto, re.S | re.I):
        res += [(m.start(2) + c.start(), c.group(0)) for c in COLOR.finditer(m.group(2))]
    return res


CADENA_JS = re.compile(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"|`(?:[^`\\]|\\.)*`", re.S)


def colores_js(texto):
    texto = sin_comentarios(texto, "js")
    res = []
    for m in CADENA_JS.finditer(texto):
        for c in COLOR.finditer(m.group(0)):
            res.append((m.start() + c.start(), c.group(0)))
    return res


def main():
    a = argumentos(__doc__)
    inf = Informe("regla_11")
    static = a.raiz / "static"
    revisados, conocidos, usadas = 0, 0, set()
    for ruta in sorted(static.glob("*")):
        tipo = ruta.suffix.lower()
        if tipo not in (".css", ".html", ".js") or not ruta.is_file():
            continue
        rel = ruta.relative_to(a.raiz).as_posix()
        texto = ruta.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        revisados += 1
        hallados = {".css": colores_css, ".html": colores_html, ".js": colores_js}[tipo](texto)
        for pos, color in hallados:
            clave = (rel, normal(color))
            if clave in EXCEPCIONES:
                conocidos += 1
                usadas.add(clave)
                continue
            inf.falla(f"color escrito a mano {color}: usá una variable de :root de static/estilos.css "
                      "(regla 11); si tiene que quedar, sumalo a herramientas/ci/excepciones_regla_11.py con fecha y motivo",
                      rel, linea_de(texto, pos))
    for archivo, color in sorted(set(EXCEPCIONES) - usadas):
        inf.aviso(f"la excepción {color} ya no aparece: sacala de herramientas/ci/excepciones_regla_11.py", archivo)
    inf.terminar(f"{revisados} archivos revisados; {conocidos} usos de {len(usadas)} colores conocidos, en la lista de excepciones.")


if __name__ == "__main__":
    main()

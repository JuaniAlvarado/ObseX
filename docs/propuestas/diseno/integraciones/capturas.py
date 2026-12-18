#!/usr/bin/env python3
"""integraciones y avisos: abre cada prototipo sin red, en los dos temas y en dos anchos, saca la captura y verifica.

    python docs/propuestas/diseno/integraciones/capturas.py     # escribe capturas/*.png, capturas/*.pdf y verificacion.md

Necesita Playwright (requirements-dev.txt). Abre con file://; cualquier otro pedido se bloquea y cuenta como falla.
Verifica: sin pedidos externos ni fallidos, sin errores de consola, sin desborde horizontal, objetivos de 56 px en el
celular y 48 en escritorio (salvo enlaces dentro de un texto); controles type="button", sin <form>, sin nada preelegido,
sin on*= y sin otro script que tema.js; sin botones de baja o borrado; el historial sin relato; la importación dice 0 bajas;
y las planchas salen en PDF con las hojas A4 que corresponden y sin nada cortado dentro de una etiqueta.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "capturas"
SALIDA.mkdir(exist_ok=True)
PAGINAS = ["index", "a-reglas", "b-escalamiento", "c-destinos", "d-entregas", "e-importar", "f-plancha-2x4", "f-plancha-3x8"]
DE_CELULAR = set()
HOJAS = {"f-plancha-2x4": 2, "f-plancha-3x8": 1}
ANCHOS = {"celular": (390, 844, 56), "escritorio": (1366, 768, 48)}

MEDIR = """() => [...document.querySelectorAll('button, a[href], input:not([type=checkbox]), select, textarea, summary, [role=button], .eventos label')]
  .filter((e) => e.getClientRects().length && !e.closest('.cinta') && !(e instanceof HTMLAnchorElement && getComputedStyle(e).display === 'inline'))
  .map((e) => { const r = e.getBoundingClientRect(); return {txt: (e.innerText || e.getAttribute('aria-label') || e.id || e.tagName).trim().replace(/\\s+/g, ' ').slice(0, 30), w: Math.round(r.width), h: Math.round(r.height)}; })"""


def controles(nombre):
    h = (AQUI / f"{nombre}.html").read_text(encoding="utf-8")
    malos = []
    if re.search(r"<form\b", h): malos.append("hay <form> (Enter podría enviar)")
    if any('type="button"' not in b for b in re.findall(r"<button\b[^>]*>", h)): malos.append("botón sin type=button")
    if re.search(r"\s(checked|selected|autofocus)[\s>=]", h): malos.append("algo viene preelegido o con foco")
    if re.search(r"\son[a-z]+\s*=", h): malos.append("hay un manejador on*=")
    if re.findall(r"<script\b[^>]*>", h) != ['<script src="tema.js">']: malos.append("hay otro script además de tema.js")
    for atributos, t in re.findall(r"<button\b([^>]*)>(.*?)</button>", h):
        if re.search(r"dar de baja|eliminar|borrar", t, re.I): malos.append(f"botón que da de baja o borra: {t}")
        if re.fullmatch(r"revisar archivo|guardar en pausa|ver qué habría avisado|confirmar: 0 altas y 0 cambios", t, re.I) and "disabled" not in atributos:
            malos.append(f"debe nacer apagado: {t}")
    for primera in re.findall(r"<select\b[^>]*>\s*<option([^>]*)>", h):
        if 'value=""' not in primera: malos.append("un selector no empieza vacío")
    if nombre == "d-entregas" and re.search(r"pérdida de producto|tablero abierto|guarda de la correa|A\. Ejemplo|M\. Ejemplo", h, re.I):
        malos.append("el historial muestra relato o nombres")
    if nombre == "e-importar" and ("<b>0</b><span>bajas</span>" not in h or re.search(r"<b>[1-9]\d*</b><span>bajas", h)):
        malos.append("la importación no dice 0 bajas")
    if nombre.startswith("f-plancha") and "Esta dirección es pasajera" not in h:
        malos.append("falta el aviso de dirección pasajera")
    return malos


def main():
    filas, fallas = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for nombre in PAGINAS:
            malos = controles(nombre)
            for ancho, (w, h, base) in ANCHOS.items():
                minimo = 56 if nombre in DE_CELULAR else base
                for tema in ("sol", "noche"):
                    ctx = b.new_context(viewport={"width": w, "height": h}, locale="es-AR", is_mobile=ancho == "celular", has_touch=ancho == "celular")
                    externos, errores = [], []
                    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else (externos.append(r.request.url), r.abort()))
                    pg = ctx.new_page()
                    pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
                    pg.on("pageerror", lambda e: errores.append(str(e)))
                    pg.on("requestfailed", lambda r: errores.append("falló " + r.url))
                    pg.goto((AQUI / f"{nombre}.html").as_uri() + f"?tema={tema}")
                    pg.evaluate("document.fonts.ready")
                    pg.wait_for_timeout(300)
                    ok_tema = pg.evaluate("document.documentElement.dataset.tema") == tema
                    fondo = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                    desborde = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    chicos = [m for m in pg.evaluate(MEDIR) if m["w"] < minimo or m["h"] < minimo]
                    archivo = f"{nombre}-{ancho}-{tema}.png"
                    pg.screenshot(path=str(SALIDA / archivo), full_page=True)
                    problemas = (["tema"] if not ok_tema else []) + externos + errores + ([f"desborde {desborde} px"] if desborde > 0 else []) \
                        + [f"{c['txt']} {c['w']}x{c['h']}" for c in chicos] + malos
                    if problemas: fallas.append(archivo)
                    filas.append(f"| `{nombre}.html` | {ancho} {w}x{h} | {tema} | `{fondo}` | {minimo} px | {'bien' if not problemas else '; '.join(problemas)} |")
                    ctx.close()
            if nombre in HOJAS:
                pg = b.new_page(viewport={"width": 1366, "height": 900})
                pg.goto((AQUI / f"{nombre}.html").as_uri() + "?tema=noche")
                pg.evaluate("document.fonts.ready")
                pg.emulate_media(media="print")
                cortado = pg.evaluate("[...document.querySelectorAll('.etq')].filter(e => [...e.querySelectorAll('*')].some(h => h.getBoundingClientRect().bottom > e.getBoundingClientRect().bottom + 1 || h.getBoundingClientRect().right > e.getBoundingClientRect().right + 1)).length")
                pdf = pg.pdf(prefer_css_page_size=True, print_background=True)
                (SALIDA / f"{nombre}.pdf").write_bytes(pdf)
                hojas = len(re.findall(rb"/Type\s*/Page\b", pdf))
                ok = hojas == HOJAS[nombre] and not cortado
                if not ok: fallas.append(f"{nombre}.pdf")
                filas.append(f"| `{nombre}.html` | PDF A4 | noche, impreso en claro | — | — | {'bien' if ok else f'{hojas} hojas, esperadas {HOJAS[nombre]}; {cortado} etiquetas cortadas'} ({hojas} hoja/s) |")
                pg.close()
        b.close()
    md = ["# Verificación de los prototipos (integraciones y avisos)", "",
          "Generado por `capturas.py`: Chromium de Playwright, sin red, captura de la página entera. La cinta de arriba es del",
          "prototipo y no se mide; los enlaces dentro de un texto tampoco. Los PDF se generan con la impresión del navegador.", "",
          "| Prototipo | Ancho | Tema | Fondo calculado | Mínimo táctil | Resultado |", "|---|---|---|---|---|---|", *filas, "",
          f"Resultado: {len(filas) - len(fallas)} de {len(filas)} comprobaciones sin fallas." + (" Fallan: " + ", ".join(fallas) if fallas else ""), ""]
    (SALIDA / "verificacion.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print("\n".join([l for l in filas if "| bien" not in l] + md[-2:]))
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Ola 1 de diseño: abre cada prototipo sin red en Chromium, en los dos temas, saca la captura y mide los objetivos táctiles.

    python docs/propuestas/diseno/ola1/capturas.py            # escribe capturas/*.png y capturas/verificacion.md

Necesita Playwright (requirements-dev.txt). No usa servidor: abre los archivos con file://. Cualquier pedido que no sea
file:// se bloquea y se cuenta como falla (los prototipos tienen que abrir sin red).
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "capturas"
SALIDA.mkdir(exist_ok=True)
CELULAR = ["a-captura", "b-peligro", "c-foto", "d-chips", "e-cola", "h-comparador"]
ESCRITORIO = ["f-bandeja", "g-vistas"]
TOCABLE = "button, a[href], input, select, textarea, summary, [role=button], [role=slider], [role=tab]"

MEDIR = """(sel) => [...document.querySelectorAll(sel)].filter((e) => !e.closest('.cinta')).map((e) => {
  const r = e.getBoundingClientRect();
  return {txt: (e.innerText || e.getAttribute('aria-label') || e.tagName).trim().replace(/\\s+/g, ' ').slice(0, 40), w: Math.round(r.width), h: Math.round(r.height)};
})"""


def main():
    filas, fallas = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for nombre in CELULAR + ESCRITORIO:
            celular = nombre in CELULAR
            minimo = 56 if celular else 48
            for tema in ("sol", "noche"):
                ctx = b.new_context(viewport={"width": 390, "height": 844} if celular else {"width": 1366, "height": 768},
                                    device_scale_factor=2 if celular else 1, locale="es-AR", offline=True)
                externos, errores = [], []
                ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else (externos.append(r.request.url), r.abort()))
                pg = ctx.new_page()
                pg.on("console", lambda m: errores.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda e: errores.append(str(e)))
                pg.goto((AQUI / f"{nombre}.html").as_uri() + f"?tema={tema}")
                pg.wait_for_timeout(400)
                tema_real = pg.evaluate("document.documentElement.dataset.tema")
                fuente = pg.evaluate("document.fonts.check('16px \"Plus Jakarta Sans\"')")
                chicos = [m for m in pg.evaluate(MEDIR, TOCABLE) if m["w"] < minimo or m["h"] < minimo]
                archivo = f"{nombre}-{tema}.png"
                pg.screenshot(path=str(SALIDA / archivo), full_page=True)
                ok = tema_real == tema and not externos and not errores and not chicos
                if not ok:
                    fallas.append(nombre + "-" + tema)
                filas.append(f"| `{nombre}.html` | {tema} | `capturas/{archivo}` | {'sí' if not externos else 'NO: ' + ', '.join(externos)} | "
                             f"{'sí' if fuente else 'no (usa la del sistema)'} | {minimo} px: "
                             f"{'todos llegan' if not chicos else 'NO: ' + '; '.join(f'{c['txt']} {c['w']}x{c['h']}' for c in chicos)} | "
                             f"{'ninguno' if not errores else '; '.join(errores)} |")
                ctx.close()
        b.close()
    md = ["# Verificación de los prototipos (Ola 1)", "",
          "Generado por `capturas.py`: Chromium de Playwright, sin red (`offline` y todo pedido que no sea `file://` bloqueado),",
          "celular a 390x844 y escritorio a 1366x768, captura de la página entera. Mínimo táctil: 56 px en el celular (alto y ancho);",
          "48 px en el escritorio (se usa con mouse y teclado). La cinta gris de arriba es del prototipo, no de la aplicación, y no se mide.", "",
          "| Prototipo | Tema | Captura | Abre sin red | Tipografía embebida | Objetivos táctiles | Errores de consola |",
          "|---|---|---|---|---|---|---|", *filas, "",
          f"Resultado: {len(filas) - len(fallas)} de {len(filas)} aperturas sin fallas." + (" Fallan: " + ", ".join(fallas) if fallas else ""), ""]
    (SALIDA / "verificacion.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[-2:]))
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())

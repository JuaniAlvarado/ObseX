#!/usr/bin/env python3
"""expansión de campo: abre cada prototipo sin red, en los dos temas y en dos anchos, saca la captura y verifica.

    python docs/propuestas/diseno/campo/capturas.py     # escribe capturas/*.png y capturas/verificacion.md

Necesita Playwright (requirements-dev.txt). Abre con file://; cualquier otro pedido se bloquea y cuenta como falla.
Verifica: sin pedidos externos ni fallidos, sin errores de consola, sin desborde horizontal, objetivos de 56 px en el
celular y 48 en escritorio (salvo enlaces dentro de un texto), y los controles que deciden algo: todos type="button",
sin <form>, sin nada preelegido, sin botones de "todos" ni que levanten un estado, pedir una revelación apagado hasta que haya motivo,
sin on*= y sin otro script que tema.js.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "capturas"
SALIDA.mkdir(exist_ok=True)
PAGINAS = ["a-ronda", "b-parte-de-ronda", "c-estado-critico", "d-buena-practica", "e-confidencial", "f-plano", "g-poner-levantar"]
DE_CELULAR = {"a-ronda", "c-estado-critico", "d-buena-practica", "e-confidencial"}   # 56 px también en la captura ancha
ANCHOS = {"celular": (390, 844, 56), "escritorio": (1366, 768, 48)}

MEDIR = """() => [...document.querySelectorAll('button, a[href], input, select, textarea, summary, [role=button]')]
  .filter((e) => e.getClientRects().length && !e.closest('.cinta') && !(e instanceof HTMLAnchorElement && getComputedStyle(e).display === 'inline'))
  .map((e) => { const r = e.getBoundingClientRect(); return {txt: (e.innerText || e.getAttribute('aria-label') || e.id || e.tagName).trim().replace(/\\s+/g, ' ').slice(0, 30), w: Math.round(r.width), h: Math.round(r.height)}; })"""


# Texto fijo sin estados vigentes: la única frase que puede nombrar «liberado».
SIN_ESTADOS = "Esto no indica que el equipo esté liberado."


def controles(nombre):
    h = (AQUI / f"{nombre}.html").read_text(encoding="utf-8")
    malos = []
    if re.search(r"<form\b", h): malos.append("hay <form> (Enter podría enviar)")
    if any('type="button"' not in b for b in re.findall(r"<button\b[^>]*>", h)): malos.append("botón sin type=button")
    if re.search(r"\s(checked|selected|autofocus)[\s>=]", h): malos.append("algo viene preelegido o con foco")
    if re.search(r"\son[a-z]+\s*=", h): malos.append("hay un manejador on*=")
    if re.findall(r"<script\b[^>]*>", h) != ['<script src="tema.js">']: malos.append("hay otro script además de tema.js")
    for atributos, t in re.findall(r"<button\b([^>]*)>(.*?)</button>", h):
        if re.search(r"(vincular|aprobar|visto|crear|revelar|cerrar)\b.*\btod[oa]s?\b", t, re.I) and "igual" not in t: malos.append(f"botón en lote: {t}")
        if nombre != "g-poner-levantar" and re.search(r"liberar|levantar|quitar (el )?estado", t, re.I): malos.append(f"botón que levanta un estado: {t}")
        if re.fullmatch(r"enviar pedido de revelación|guardar como no accesible|guardar hallazgo|pasar a condición|usar el equipo elegido|guardar ubicación|guardar novedad|poner el estado", t, re.I) \
                and "disabled" not in atributos:
            malos.append(f"debe nacer apagado: {t}")
    for s, primera in re.findall(r'<select id="(prio|eq|mot|sec|tipo)">\s*<option([^>]*)>', h):
        if 'value=""' not in primera: malos.append(f"el selector {s} no empieza vacío")
    for primero in re.findall(r'aria-pressed="(true|false)"', h)[:1]:
        if primero != "false": malos.append("un conmutador arranca prendido")
    if re.search(r"visto\b.*\b(parte|ronda|tod[oa]s)\b", " ".join(re.findall(r"<button\b[^>]*>(.*?)</button>", h)), re.I):
        malos.append("«visto» en lote")
    if nombre in ("a-ronda", "c-estado-critico", "g-poner-levantar") and re.search(r"liberad|habilitad", h.replace(SIN_ESTADOS, ""), re.I):
        malos.append("dice «liberado» o «habilitado»")
    if nombre in ("a-ronda", "c-estado-critico", "g-poner-levantar") and "estado-eq" in h and "Solo informativo. Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: antes de intervenir, verificá en el equipo el candado y la tarjeta, y consultá al responsable del área." not in h:
        malos.append("falta la leyenda del contrato")
    if nombre == "c-estado-critico":
        if re.search(r"declarado|A\. Paz", h): malos.append("el QR muestra un nombre")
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
        b.close()
    md = ["# Verificación de los prototipos (expansión de campo)", "",
          "Generado por `capturas.py`: Chromium de Playwright, sin red, captura de la página entera. La cinta de arriba es del",
          "prototipo y no se mide; los enlaces dentro de un texto tampoco. Las pantallas de celular se miden con 56 px en los dos anchos.", "",
          "| Prototipo | Ancho | Tema | Fondo calculado | Mínimo táctil | Resultado |", "|---|---|---|---|---|---|", *filas, "",
          f"Resultado: {len(filas) - len(fallas)} de {len(filas)} aperturas sin fallas." + (" Fallan: " + ", ".join(fallas) if fallas else ""), ""]
    (SALIDA / "verificacion.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print("\n".join([l for l in filas if "| bien |" not in l] + md[-2:]))
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())

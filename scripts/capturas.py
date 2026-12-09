"""Genera las capturas de pantalla de docs/capturas/ con registros de ejemplo.

Uso (con la aplicación corriendo, idealmente recién iniciada con --limpiar y con las claves reales):
    python scripts/capturas.py http://127.0.0.1:8000 docs/capturas

Necesita las dependencias de requirements-dev.txt y `playwright install chromium`.
Carga cinco registros de ejemplo en la aplicación indicada.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from prueba_api import Cliente
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/capturas"); OUT.mkdir(parents=True, exist_ok=True)
c = Cliente(BASE)
relatos = [
    ("P-101", "Ana Gómez", "En la sala de bombas la P-101 pierde aceite por el sello, hay un charco en el piso al lado del pasillo y la gente pasa por ahí."),
    ("C-201", "Martín Ruiz", "El compresor C-201 tiene la guarda de la correa suelta, se puede meter la mano. Hay un operario trabajando cerca."),
    ("TE-401", "Lucía Pérez", "El tablero TE-401 tiene la puerta abierta y un cable pelado a la vista. Huele a quemado."),
    ("TK-301", "", "Escalera del tanque TK-301 con un peldaño flojo, nadie subiendo ahora."),
    ("P-101", "Ana Gómez", "Falta la señalización de uso obligatorio de protección auditiva en la entrada de la sala de bombas."),
]
ids = []
for eq, rep, txt in relatos:
    ids.append(c.alta(texto=txt, reportante=rep, equipo=eq)[0])
for r in ids: c.esperar(r)

with sync_playwright() as p:
    b = p.chromium.launch()
    movil = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="es-AR")
    pg = movil.new_page()
    pg.goto(BASE + "/e/P-101"); pg.wait_for_timeout(2500)
    pg.screenshot(path=str(OUT / "registro-celular.png"))
    pg.click('#eq-tabs button[data-t="informe"]'); pg.wait_for_timeout(1500)
    pg.screenshot(path=str(OUT / "informe-equipo.png"))
    pg.click('#eq-tabs button[data-t="instructivo"]'); pg.wait_for_timeout(1500)
    pasos = pg.locator("#pasos button")
    if pasos.count() > 1: pasos.nth(1).click(); pg.wait_for_timeout(1500)
    pg.screenshot(path=str(OUT / "instructivo-holograma.png"))
    esc = b.new_context(viewport={"width": 1366, "height": 820}, device_scale_factor=1.5, locale="es-AR")
    rv = esc.new_page(); rv.goto(BASE + "/revisor.html"); rv.wait_for_timeout(2000)
    rv.locator(".item").first.click(); rv.wait_for_timeout(1500)
    rv.screenshot(path=str(OUT / "panel-revisor.png"))
    pcp = esc.new_page(); pcp.goto(BASE + "/pc.html"); pcp.wait_for_timeout(2500)
    ahora_no = pcp.get_by_role("button", name="Ahora no")
    if ahora_no.count() and ahora_no.first.is_visible():
        pcp.screenshot(path=str(OUT / "inicio-sesion.png"))
        ahora_no.first.click(); pcp.wait_for_timeout(2000)
    marco = pcp.frame_locator("#marco")
    if marco.locator(".item").count(): marco.locator(".item").nth(2).click(); pcp.wait_for_timeout(1500)
    pcp.screenshot(path=str(OUT / "aplicacion-pc.png"))
    eqp = esc.new_page(); eqp.goto(BASE + "/equipos.html"); eqp.wait_for_timeout(2000)
    eqp.fill("#base", "https://obsex.ejemplo.com/"); eqp.wait_for_timeout(1500)
    eqp.screenshot(path=str(OUT / "equipos-qr.png"), full_page=True)
    b.close()
print("ok")

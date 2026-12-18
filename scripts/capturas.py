"""Genera las capturas de pantalla de docs/capturas/ con registros y vehículos de ejemplo (todos ficticios).

Uso, con la aplicación recién iniciada en modo de prueba y con una carpeta de datos vacía:
    MODO=simulado OBSEX_DATOS=/tmp/obsex-capturas python iniciar.py --puerto 8000 &
    python scripts/capturas.py http://127.0.0.1:8000 docs/capturas

Necesita las dependencias de requirements-dev.txt y `playwright install chromium`.
Carga siete registros de ejemplo y completa los datos de la flota de ejemplo. Las capturas muestran el rótulo
"simulado" del modo de prueba: no se recorta (regla 1 de CLAUDE.md).
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))
from prueba_api import Cliente
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/capturas"); OUT.mkdir(parents=True, exist_ok=True)
c = Cliente(BASE)

# Flota: vencimientos relativos a hoy, para que se vean "vencido" y "pronto".
hoy = date.today()
dia = lambda n: (hoy + timedelta(days=n)).isoformat()
vehiculos = [
    {"codigo": "ZZ901AA", "tipo": "camioneta", "nombre": "Camioneta 4x4 doble cabina (interno 12)", "modelo": "Camioneta 4x4 doble cabina",
     "anio": 2022, "km": 84200, "ubicacion": "Base de demostración", "responsable": "Supervisor de flota (ficticio)",
     "revision_vence": dia(170), "seguro_vence": dia(45), "service_vence": dia(20)},
    {"codigo": "ZZ902AA", "tipo": "camion", "nombre": "Camión con hidrogrúa (interno 21)", "modelo": "Camión con hidrogrúa",
     "anio": 2019, "km": 231500, "ubicacion": "Base de demostración", "responsable": "Supervisor de flota (ficticio)",
     "revision_vence": dia(-12), "seguro_vence": dia(18), "service_vence": dia(75), "fuera_servicio": True},
    {"codigo": "ZZ903AA", "tipo": "utilitario", "nombre": "Utilitario de mantenimiento (interno 30)", "modelo": "Furgón utilitario",
     "anio": 2023, "km": 15800, "ubicacion": "Base de demostración", "responsable": "Jefe de mantenimiento (ficticio)",
     "revision_vence": dia(300), "seguro_vence": dia(120), "service_vence": dia(140)},
]
for v in vehiculos:
    s, j = c.json("POST", "/api/equipos", json.dumps(dict(v, clase="vehiculo")).encode(), "application/json")
    assert s == 200, (s, j)

# Equipos: responsable y próximo service en algunos (la corrección manda la ficha completa)
s, act = c.json("GET", "/api/activos?clase=equipo")
extra = {"P-101": ("Jefe de planta (ficticio)", dia(25)), "C-201": ("Mantenimiento mecánico (ficticio)", dia(-5)),
         "TE-401": ("Mantenimiento eléctrico (ficticio)", dia(90)), "P-102": ("Jefe de planta (ficticio)", dia(160))}
for a in act.get("activos", []):
    if a["codigo"] in extra:
        ficha = {k: a.get(k) for k in ("codigo", "nombre", "tipo", "ubicacion", "marca", "modelo", "anio", "km", "fuera_servicio")}
        ficha.update(clase="equipo", responsable=extra[a["codigo"]][0], service_vence=extra[a["codigo"]][1])
        s, j = c.json("POST", "/api/equipos", json.dumps(ficha).encode(), "application/json")
        assert s == 200, (s, j)

relatos = [
    ("P-101", "Ana Gómez", "En la sala de bombas la P-101 pierde aceite por el sello, hay un charco en el piso al lado del pasillo y la gente pasa por ahí."),
    ("C-201", "Martín Ruiz", "El compresor C-201 tiene la guarda de la correa suelta, se puede meter la mano. Hay un operario trabajando cerca."),
    ("TE-401", "Lucía Pérez", "El tablero TE-401 tiene la puerta abierta y un cable pelado a la vista. Huele a quemado."),
    ("TK-301", "", "Escalera del tanque TK-301 con un peldaño flojo, nadie subiendo ahora."),
    ("P-101", "Ana Gómez", "Falta la señalización de uso obligatorio de protección auditiva en la entrada de la sala de bombas."),
    ("ZZ902AA", "Diego Sosa", "La hidrogrúa del camión pierde aceite hidráulico por una manguera, gotea sobre la plataforma de carga."),
    ("ZZ901AA", "Martín Ruiz", "La camioneta tiene la luz de freno trasera izquierda quemada."),
]
ids = []
for eq, rep, txt in relatos:
    ids.append(c.alta(texto=txt, reportante=rep, equipo=eq)[0])
for r in ids:
    c.esperar(r)

with sync_playwright() as p:
    b = p.chromium.launch()

    # Celular
    movil = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="es-AR")
    pg = movil.new_page()
    pg.goto(BASE + "/e/P-101"); pg.wait_for_timeout(2500)
    pg.screenshot(path=str(OUT / "registro-celular.png"))
    pg.click('#eq-tabs button[data-t="informe"]'); pg.wait_for_timeout(1500)
    pg.screenshot(path=str(OUT / "informe-equipo.png"))
    pg.click('#eq-tabs button[data-t="instructivo"]'); pg.wait_for_timeout(1500)
    pasos = pg.locator("#pasos button")
    if pasos.count() > 1:
        pasos.nth(1).click(); pg.wait_for_timeout(1500)
    pg.screenshot(path=str(OUT / "instructivo-holograma.png"))
    pg.goto(BASE + "/e/ZZ902AA"); pg.wait_for_timeout(2500)
    pg.locator("#equipo-cab").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT / "vehiculo-celular.png"))

    # Aplicación de PC
    esc = b.new_context(viewport={"width": 1366, "height": 820}, device_scale_factor=1.5, locale="es-AR")
    pcp = esc.new_page(); pcp.goto(BASE + "/pc.html"); pcp.wait_for_timeout(2500)
    ahora_no = pcp.get_by_role("button", name="Ahora no")
    if ahora_no.count() and ahora_no.first.is_visible():
        pcp.screenshot(path=str(OUT / "inicio-sesion.png"))
        ahora_no.first.click(); pcp.wait_for_timeout(2000)
    marco = pcp.frame_locator("#marco")
    marco.locator(".item").first.wait_for()
    items = marco.locator(".item")
    items.nth(min(1, items.count() - 1)).click(); pcp.wait_for_timeout(1500)
    pcp.screenshot(path=str(OUT / "aplicacion-pc.png"))

    pcp.click('#pc-nav button[data-v="flota"]'); pcp.wait_for_timeout(2500)
    marco.locator("#base").fill("https://obsex.ejemplo.com/"); pcp.wait_for_timeout(1000)
    pcp.screenshot(path=str(OUT / "flota.png"))

    pcp.click('#pc-nav button[data-v="informes"]'); pcp.wait_for_timeout(1500)
    marco.locator('#tipos button', has_text="Flota").click(); pcp.wait_for_timeout(2500)
    pcp.screenshot(path=str(OUT / "informe-flota.png"))

    # Equipos y hoja de QR, en página completa (fuera de la ventana de PC, para que entre la hoja entera)
    eqp = esc.new_page(); eqp.goto(BASE + "/equipos.html"); eqp.wait_for_timeout(2000)
    eqp.fill("#base", "https://obsex.ejemplo.com/"); eqp.wait_for_timeout(1500)
    eqp.screenshot(path=str(OUT / "equipos-qr.png"), full_page=True)
    b.close()
print("ok")

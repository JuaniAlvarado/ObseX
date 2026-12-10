#!/usr/bin/env python3
"""Prueba del inicio de sesión en un Chromium de verdad (Playwright).

  python tests/prueba_acceso.py http://127.0.0.1:8000 [carpeta_capturas]

Necesita una instalación recién creada, sin contraseña definida (carpeta datos sin acceso.json),
abierta con obsex_pc.py. La contraseña de la prueba se genera al azar y no se imprime.
"""
import json
import secrets
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

from comun import chequeo, esperador, terminar

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
capturas = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if capturas:
    capturas.mkdir(parents=True, exist_ok=True)
clave = secrets.token_urlsafe(9)
REMOTO = {"x-forwarded-for": "203.0.113.7"}   # el servidor lo trata como un pedido que no es de esta computadora
esperar = esperador(12, 0.25)


def pedir(ruta, cuerpo=None, cab=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(base + ruta, data=datos, headers={"Content-Type": "application/json", **(cab or {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def foto(pag, nombre):
    if capturas:
        pag.wait_for_timeout(600)   # que termine la transición
        pag.screenshot(path=str(capturas / nombre))


print("Antes de definir la contraseña")
st, e = pedir("/api/acceso/estado")
chequeo("la instalación empieza sin contraseña y se puede definir desde esta computadora", st == 200 and not e["configurado"] and e["puede_configurar"], e)
st, e = pedir("/api/acceso/estado", cab=REMOTO)
chequeo("desde afuera no se puede definir ni se ve la lista de correos", not e["puede_configurar"] and "usuarios" not in e, e)
st, _ = pedir("/api/acceso/definir", {"clave": "x" * 12}, REMOTO)
chequeo("definir la contraseña desde afuera se rechaza", st == 403, st)

with sync_playwright() as pw:
    nav = pw.chromium.launch()
    errores = []
    pc = nav.new_context(viewport={"width": 1320, "height": 860})
    pag = pc.new_page()
    pag.on("pageerror", lambda er: errores.append(str(er)))

    print("Primera vez, en la computadora")
    pag.goto(base + "/pc.html")
    chequeo("la aplicación ofrece definir la contraseña", esperar(lambda: "Definí la contraseña" in pag.inner_text(".acc")) is not None)
    chequeo("y muestra qué correos quedan habilitados", "hse@obsex.demo" in pag.inner_text(".acc") and "martin@obsex.demo" in pag.inner_text(".acc"))
    pag.fill('.acc input[placeholder="Contraseña nueva"]', "corta")
    pag.fill('.acc input[placeholder="Repetir la contraseña"]', "corta")
    pag.click(".acc-boton:not(.acc-suave)")
    chequeo("no acepta una contraseña corta", esperar(lambda: "al menos 6" in pag.inner_text(".acc-msj")) is not None, pag.inner_text(".acc-msj"))
    pag.fill('.acc input[placeholder="Contraseña nueva"]', clave)
    pag.fill('.acc input[placeholder="Repetir la contraseña"]', clave + "x")
    pag.click(".acc-boton:not(.acc-suave)")
    chequeo("ni dos contraseñas distintas", esperar(lambda: "no coinciden" in pag.inner_text(".acc-msj")) is not None, pag.inner_text(".acc-msj"))
    pag.fill('.acc input[placeholder="Contraseña nueva"]', clave)
    pag.fill('.acc input[placeholder="Repetir la contraseña"]', clave)
    foto(pag, "acceso_1_definir.png")
    pag.click(".acc-boton:not(.acc-suave)")
    chequeo("al guardar entra como revisor", esperar(lambda: pag.locator(".acc").count() == 0 and "Responsable de HSE" in pag.inner_text("#pc-usuario")) is not None)
    marco = pag.frame_locator("#marco")
    chequeo("y recién ahí carga la bandeja", esperar(lambda: marco.locator("#lista").count() == 1 and marco.locator("#tabs").is_visible()) is not None)
    foto(pag, "acceso_2_pc_adentro.png")

    print("Lo que queda protegido")
    for ruta in ("/api/bandeja", "/api/export.csv", "/api/observaciones/nada/0"):
        st, _ = pedir(ruta, cab=REMOTO)
        chequeo(f"sin sesión, {ruta} responde 401", st == 401, st)
    st, _ = pedir("/api/registros/" + "0" * 32 + "/reintentar", {}, REMOTO)
    chequeo("sin sesión, el botón Reintentar responde 401", st == 401, st)
    st, _ = pedir("/api/bandeja")
    chequeo("tampoco abre directo desde la propia computadora", st == 401, st)
    st, j = pedir("/api/acceso/entrar", {"email": "hse@obsex.demo", "clave": clave + "no"}, {"cf-connecting-ip": "198.51.100.20"})
    st2, j2 = pedir("/api/acceso/entrar", {"email": "nadie@otra.empresa", "clave": clave}, {"cf-connecting-ip": "198.51.100.21"})
    chequeo("contraseña mal y correo no habilitado dan el mismo mensaje", st == st2 == 401 and j.get("detail") == j2.get("detail"), (st, j, st2, j2))
    cods = [pedir("/api/acceso/entrar", {"email": "hse@obsex.demo", "clave": "mal"}, {"cf-connecting-ip": "198.51.100.9"})[0] for _ in range(6)]
    chequeo("al quinto intento fallido se bloquea ese origen", cods[:5] == [401] * 5 and cods[5] == 429, cods)
    st, _ = pedir("/api/acceso/entrar", {"email": "hse@obsex.demo", "clave": clave}, {"cf-connecting-ip": "198.51.100.9"})
    chequeo("y bloqueado no entra ni con la contraseña buena", st == 429, st)
    st, tok = pedir("/api/acceso/entrar", {"email": "HSE@obsex.demo ", "clave": clave}, {"cf-connecting-ip": "198.51.100.30"})
    chequeo("el correo entra sin importar mayúsculas", st == 200 and tok.get("rol") == "revisor", st)
    st, _ = pedir("/api/bandeja", cab={"Authorization": "Bearer " + tok.get("token", "")})
    chequeo("con la sesión, la bandeja responde", st == 200, st)

    print("Cerrar sesión y volver a entrar (lo que se muestra en la demo)")
    pag.click("#pc-salir")
    chequeo("vuelve la pantalla de ingreso con el usuario y el correo puestos", esperar(lambda: pag.inner_text(".acc-nombre") == "Responsable de HSE" and pag.input_value(".acc-campo") == "hse@obsex.demo") is not None)
    chequeo("el cursor queda en la contraseña", esperar(lambda: pag.evaluate("document.activeElement && document.activeElement.type") == "password", 4) is not None)
    chequeo("la bandeja no se cargó detrás", pag.evaluate("document.getElementById('marco').src") == "about:blank")
    chequeo("y lo de atrás no se ve mientras no se entra", pag.is_hidden("#pc-nav"))
    foto(pag, "acceso_3_pc_ingreso.png")
    pag.keyboard.type("no-es-esta")
    pag.keyboard.press("Enter")
    chequeo("con la contraseña mal avisa sin decir qué falló", esperar(lambda: pag.inner_text(".acc-msj") == "Correo o contraseña incorrectos") is not None, pag.inner_text(".acc-msj"))
    t0 = time.time()
    pag.keyboard.type(clave)
    pag.keyboard.press("Enter")
    chequeo("con la buena entra", esperar(lambda: pag.locator(".acc").count() == 0 and marco.locator("#tabs").is_visible()) is not None)
    print(f"         (desde escribir la contraseña hasta ver la bandeja: {time.time() - t0:.1f} s)")
    pag.click('#pc-nav button[data-v="equipos"]')
    chequeo("la pantalla de equipos abre sin pedir nada más", esperar(lambda: marco.locator(".etiqueta-qr").count() >= 5) is not None)

    print("En el celular")
    cel = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, extra_http_headers=REMOTO)
    pc2 = cel.new_page()
    pc2.on("pageerror", lambda er: errores.append(str(er)))
    pc2.goto(base + "/")
    chequeo("pide iniciar sesión, sin mostrar correos", esperar(lambda: pc2.locator(".acc").count() == 1 and pc2.input_value(".acc-campo") == "") is not None and "obsex.demo" not in pc2.inner_text(".acc"))
    foto(pc2, "acceso_4_celular_ingreso.png")
    pc2.fill(".acc-campo", "martin@obsex.demo")
    pc2.fill('.acc-clave input', clave)
    pc2.keyboard.press("Enter")
    chequeo("entra el operador y la pantalla lo saluda", esperar(lambda: pc2.locator(".acc").count() == 0 and pc2.inner_text("#saludo") == "Hola, Martín") is not None, pc2.inner_text("#saludo"))
    chequeo("ya no pide el nombre y ofrece cerrar sesión", pc2.is_hidden("#fila-nombre") and pc2.is_visible("#btn-salir"))
    foto(pc2, "acceso_5_celular_adentro.png")
    rid = str(uuid.uuid4())
    r = pc2.request.post(base + "/api/registros", multipart={"id": rid, "creado": "2026-12-09T14:00:00Z", "reportante": "Otro nombre", "texto": "En la bomba P-101 hay una pérdida de aceite debajo del sello."})
    chequeo("el registro se guarda", r.ok, r.status)
    def firmado():
        st, b = pedir("/api/bandeja?filtro=todas", cab={"Authorization": "Bearer " + tok.get("token", "")})
        t = json.dumps(b, ensure_ascii=False)
        return rid in t and "Martín" in t and "Otro nombre" not in t
    chequeo("y queda firmado con el nombre de la sesión, no con el que mande el celular", esperar(firmado, 20) is not None)
    r = pc2.request.get(base + "/api/bandeja")
    chequeo("el operador no puede leer la bandeja", r.status == 401, r.status)
    r = pc2.request.post(base + "/api/registros/" + rid + "/reintentar")
    chequeo("ni usar Reintentar (es del revisor)", r.status == 401, r.status)
    pc2.goto(base + "/revisor.html")
    chequeo("el panel del revisor le pide otra credencial", esperar(lambda: "para el revisor" in pc2.inner_text(".acc-msj")) is not None)
    pc2.fill(".acc-campo", "martin@obsex.demo")
    pc2.fill('.acc-clave input', clave)
    pc2.keyboard.press("Enter")
    chequeo("y no lo deja pasar con la del operador", esperar(lambda: "correo de revisor" in pc2.inner_text(".acc-msj")) is not None, pc2.inner_text(".acc-msj"))

    print("Sin conexión")
    pc3 = cel.new_page()
    cortados = []
    pc3.route("**/api/acceso/estado", lambda ruta: (cortados.append(ruta.request.url), ruta.abort()))
    pc3.goto(base + "/")
    # en vez de una pausa fija: que la consulta se haya cortado de verdad y que la página termine de reaccionar a eso
    esperar(lambda: cortados)
    try:
        pc3.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass    # si la página sigue consultando algo, el chequeo de abajo igual mira el estado real
    # en modo de prueba sin transcripción la captura abre en texto: vale grabar o escribir, lo que importa es poder capturar
    puede = esperar(lambda: pc3.is_visible("#btn-grabar") or pc3.is_visible("#texto"))
    chequeo("si no puede consultar al servidor, no bloquea la captura",
            bool(cortados) and pc3.locator(".acc").count() == 0 and bool(puede), (len(cortados), pc3.locator(".acc").count()))

    chequeo("sin errores de JavaScript", not errores, errores)
    nav.close()

terminar()

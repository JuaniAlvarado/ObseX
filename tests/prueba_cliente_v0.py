#!/usr/bin/env python3
"""Prueba del cliente para interfaces externas (integraciones/v0/obsex-cliente.js) desde otro origen.

La página de ejemplo se sirve en un puerto y la API de ObseX en otro, como pasa con una interfaz hecha en v0:

    python iniciar.py --puerto 8000 &                                             # API, en modo de prueba y sin inicio de sesión
    python -m http.server 8050 --bind 127.0.0.1 --directory integraciones/v0 &   # la página de ejemplo
    python tests/prueba_cliente_v0.py http://127.0.0.1:8050 http://127.0.0.1:8000

Cubre: CORS, lista de equipos, corte de conexión, grabación con micrófono simulado, cola en el celular, envío único al volver
la conexión y respuesta a la repregunta. QUÉ NO PRUEBA: un proyecto real de v0 o Next.js ni una publicación en Vercel.
"""
import json, sys, time, urllib.request
from playwright.sync_api import sync_playwright
from comun import chequeo, esperador, terminar
front = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8050").rstrip("/")
api = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000").rstrip("/")
esperar = esperador(25, 0.4)
def bandeja():
    return json.loads(urllib.request.urlopen(api + "/api/bandeja?filtro=todas").read())["items"]
with sync_playwright() as pw:
    nav = pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    ctx = nav.new_context(permissions=["microphone"], viewport={"width": 390, "height": 844})
    pag = ctx.new_page(); errores = []
    pag.on("pageerror", lambda e: errores.append(str(e)))
    pag.on("console", lambda m: errores.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text else None)
    # antes de abrir la página, que la API conteste (si no, el primer chequeo mediría el servidor y no el cliente)
    esperar(lambda: json.loads(urllib.request.urlopen(api + "/api/estado", timeout=5).read()).get("ok"), 30)
    pag.goto(front + "/ejemplo.html?api=" + api)
    # El cliente reconsulta el servidor en cada latido (3 s): con la computadora cargada, 10 s a veces no alcanzaban.
    # Un error de CORS de verdad no se tapa con más tiempo: no conecta nunca y además lo agarra "sin errores de JavaScript".
    chequeo("desde otro origen, ve el servidor (CORS) y dice 'Con conexión'", esperar(lambda: pag.inner_text("#red") == "Con conexión", 30) is not None, pag.inner_text("#red"))
    chequeo("trae la lista de equipos", esperar(lambda: pag.locator("#equipo option").count() >= 6, 30) is not None, pag.locator("#equipo option").count())
    items_antes = bandeja()                     # el servidor puede venir con registros de otras pruebas
    previos = {i["registro_id"] for i in items_antes}
    antes = len(items_antes)                    # la bandeja trae una fila por observación, no por registro
    ctx.set_offline(True)
    esperar(lambda: "Sin conexión" in pag.inner_text("#red"), 10)
    chequeo("sin conexión lo avisa", "Sin conexión" in pag.inner_text("#red"), pag.inner_text("#red"))
    pag.select_option("#equipo", "P-101")
    pag.click("#grabar"); time.sleep(2.5); pag.click("#grabar")
    esperar(lambda: "Audio listo" in pag.inner_text("#tiempo"), 8)
    chequeo("graba audio", "Audio listo" in pag.inner_text("#tiempo"), pag.inner_text("#tiempo"))
    pag.fill("#texto", "Hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado.")
    pag.click("#guardar")
    chequeo("queda guardado en el celular", esperar(lambda: "Guardado en el celular" in pag.inner_text("#lista") and "1 sin enviar" in pag.inner_text("#pend"), 8) is not None, pag.inner_text("#lista"))
    chequeo("el servidor no recibió nada", len(bandeja()) == antes)
    pag.reload() if False else None
    ctx.set_offline(False); pag.evaluate("window.dispatchEvent(new Event('online'))")
    chequeo("al volver la conexión llega, una vez", esperar(lambda: len(bandeja()) == antes + 1, 30) is not None, len(bandeja()))
    # sin dormir: cuando el cliente ya no tiene nada pendiente no va a reenviar, y recién ahí se cuenta
    esperar(lambda: pag.evaluate("obsex.estado().pendientes") == 0, 30)
    chequeo("no se duplica", len(bandeja()) == antes + 1, len(bandeja()))
    # el lugar lo completa el servidor al ordenar el relato: se espera a que esté, en vez de leer la bandeja una sola vez
    def el_nuevo():
        return next((i for i in bandeja() if i["registro_id"] not in previos), None)
    nuevo = esperar(lambda: (lambda i: i if i and i["lugar"] else None)(el_nuevo()), 25) or el_nuevo() or {}
    chequeo("llega con equipo, audio y lugar del QR", nuevo["tiene_audio"] and "P-101" in (nuevo["lugar"] or ""), nuevo)
    chequeo("la interfaz recibe la prioridad", esperar(lambda: "Prioridad" in pag.inner_text("#lista"), 25) is not None, pag.inner_text("#lista"))
    pag.click("#verinforme")
    chequeo("trae el informe del equipo", esperar(lambda: '"en_revision"' in pag.inner_text("#informe"), 10) is not None, pag.inner_text("#informe")[:200])
    e = pag.evaluate("obsex.estado()")
    chequeo("estado() expone lo que necesita la interfaz", e["listo"] and e["registros"][0]["servidor"]["observaciones"][0]["prioridad"] in ("alta", "media", "baja") and e["pendientes"] == 0, e["registros"][0])
    chequeo("sin errores de JavaScript", not errores, errores)
    nav.close()
terminar()

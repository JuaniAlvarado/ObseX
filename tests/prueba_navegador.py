#!/usr/bin/env python3
"""Prueba de la pantalla del celular y del revisor en un Chromium de verdad (Playwright).

  python tests/prueba_navegador.py http://127.0.0.1:8000 [carpeta_capturas]

Usa un micrófono falso (un tono), corta la conexión, graba, vuelve la conexión y mira que
llegue una sola vez. Prueba lo que se pueda probar sin celular: no reemplaza probar en el celular real.
"""
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from comun import chequeo, esperador, terminar

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
capturas = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if capturas:
    capturas.mkdir(parents=True, exist_ok=True)
esperar = esperador(25, 0.4)


def estado():
    with urllib.request.urlopen(base + "/api/estado", timeout=10) as r:
        return json.loads(r.read())


def foto_jpeg():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (2400, 1800), "#7a8b99")
    d = ImageDraw.Draw(im)
    d.rectangle([600, 500, 1800, 1300], fill="#d4a017")
    d.text((700, 800), "FOTO DE PRUEBA", fill="black")
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return b.getvalue()


def captura(pag, nombre):
    if capturas:
        pag.screenshot(path=str(capturas / nombre), full_page=True)


def escribir(pag, texto):
    """Pasa a la vista de texto (si no está ya: sin transcripción es la primera) y escribe el relato."""
    if pag.is_visible("#btn-escribir"):
        pag.click("#btn-escribir")
    pag.fill("#texto", texto)


with sync_playwright() as pw:
    nav = pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    ctx = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, permissions=["microphone"],
                          locale="es-AR", is_mobile=True, has_touch=True)
    pag = ctx.new_page()
    errores = []
    pag.on("pageerror", lambda e: errores.append("pageerror: " + str(e)))
    pag.on("console", lambda m: errores.append("console.error: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text else None)

    print("Carga y service worker")
    pag.goto(base + "/")
    pag.wait_for_selector("#captura")
    pag.evaluate("navigator.serviceWorker.ready.then(() => true)")
    sin_voz = estado()["modo_transcripcion"] != "real"
    if sin_voz:
        print("Sin transcripción: escribir primero")
        chequeo("sin transcripción, abre en la vista de texto", esperar(lambda: pag.is_visible("#vista-texto"), 8) is not None)
        chequeo("y el botón de grabar no es lo primero que se ofrece", pag.is_hidden("#btn-grabar"))
        chequeo("la bajada invita a escribir", "Escribí qué viste" in pag.inner_text("#bajada"), pag.inner_text("#bajada"))
        chequeo("el rótulo de modo de prueba sigue a la vista", pag.is_visible("#modo") and "Modo de prueba" in pag.inner_text("#modo"), pag.inner_text("#modo"))
        chequeo("se puede grabar igual, avisando que no se pasa a texto", "no se pasa a texto" in pag.inner_text("#btn-voz"), pag.inner_text("#btn-voz"))
        pag.click("#btn-voz")
        chequeo("al elegir voz aparece el botón de grabar", pag.is_visible("#btn-grabar"))
        chequeo("con la explicación de que queda solo el audio", "no se pasa a texto" in pag.inner_text("#ayuda"), pag.inner_text("#ayuda"))
    chequeo("la página abre y tiene botón de grabar", pag.is_visible("#btn-grabar"))
    chequeo("la barra de peligro inmediato está", "Peligro inmediato" in pag.inner_text(".peligro"))
    chequeo("muestra 'Conectado'", esperar(lambda: "Conectado" in pag.inner_text("#red")) is not None, pag.inner_text("#red"))
    captura(pag, "01_inicio.png")
    inicial = estado()["registros"]
    aprobadas_antes = estado()["aprobadas"]

    print("Micrófono y movimiento reducido")
    pag.emulate_media(reduced_motion="reduce")
    pag.click("#btn-grabar")
    pag.wait_for_selector("#btn-grabar.grabando", timeout=5000)
    chequeo("con movimiento reducido, el botón que graba no late", pag.evaluate("getComputedStyle(document.getElementById('btn-grabar')).animationName") == "none",
            pag.evaluate("getComputedStyle(document.getElementById('btn-grabar')).animationName"))
    time.sleep(1.5)
    pag.click("#btn-escribir")
    chequeo("al pasar a escribir, el micrófono se detiene", esperar(lambda: pag.evaluate("!grabador.activo() && !nuevo.grabando"), 5) is not None)
    chequeo("y queda la vista de texto", esperar(lambda: pag.is_visible("#vista-texto"), 5) is not None)
    if pag.is_visible("#btn-regrabar"):
        pag.click("#btn-regrabar")       # lo grabado hasta ahí se conservó; acá se descarta para seguir
    pag.click("#btn-voz")
    pag.wait_for_selector("#btn-grabar", state="visible", timeout=5000)
    pag.emulate_media(reduced_motion="no-preference")

    print("Sin conexión: grabar y guardar")
    ctx.set_offline(True)
    esperar(lambda: "Sin conexión" in pag.inner_text("#red"), 8)
    chequeo("avisa 'Sin conexión: se guarda en el celular'", "Sin conexión" in pag.inner_text("#red"), pag.inner_text("#red"))
    pag.click("#btn-grabar")
    pag.wait_for_selector("#btn-grabar.grabando", timeout=5000)
    chequeo("el botón pasa a 'grabando'", pag.is_visible("#btn-grabar.grabando"))
    chequeo("sin preferencia de movimiento, el botón late", pag.evaluate("getComputedStyle(document.getElementById('btn-grabar')).animationName") != "none")
    time.sleep(3.2)
    pag.click("#btn-grabar")
    pag.wait_for_selector("#vista-listo:not([hidden])", timeout=8000)
    chequeo("queda 'Relato grabado' con duración", "Relato grabado" in pag.inner_text("#vista-listo"), pag.inner_text("#vista-listo"))
    pag.set_input_files("#foto", files=[{"name": "foto.jpg", "mimeType": "image/jpeg", "buffer": foto_jpeg()}])
    esperar(lambda: pag.is_visible("#miniatura"), 8)
    chequeo("la foto se adjunta y se ve la miniatura", pag.is_visible("#miniatura"))
    captura(pag, "02_relato_listo.png")
    pag.fill("#reportante", "Operador de prueba")
    pag.click("#btn-enviar")
    esperar(lambda: pag.locator(".reg").count() >= 1, 8)
    # text_content (el DOM) y no inner_text (lo dibujado): con la computadora cargada, inner_text a veces todavía no traía
    # la línea de estado de la tarjeta recién pintada, aunque ya estaba (se vio en el detalle de la falla, un instante después)
    guardado = esperar(lambda: "Guardado en el celular" in (pag.locator("#lista").text_content() or ""), 15)
    chequeo("aparece en la lista como guardado en el celular", guardado is not None, pag.locator("#lista").text_content())
    if sin_voz:
        chequeo("después de guardar vuelve a ofrecer escribir primero", pag.is_visible("#vista-texto") and pag.is_hidden("#btn-grabar"))
    # segundo registro, escrito
    escribir(pag, "Hay una pérdida en una manguera.")
    pag.click("#btn-enviar")
    esperar(lambda: pag.locator(".reg").count() >= 2, 8)
    chequeo("dos registros guardados sin conexión", pag.locator(".reg").count() == 2, pag.locator(".reg").count())
    chequeo("el contador dice '2 sin enviar'", "2 sin enviar" in pag.inner_text("#cuenta"), pag.inner_text("#cuenta"))
    captura(pag, "03_sin_conexion_cola.png")
    chequeo("el servidor no recibió nada todavía", estado()["registros"] == inicial)

    print("Recargar sin conexión")
    pag.reload()
    pag.wait_for_selector("#vista-texto" if sin_voz else "#btn-grabar", timeout=8000)
    chequeo("la aplicación abre sin conexión (service worker)", pag.is_visible("#captura") and pag.is_visible(".peligro"))
    if sin_voz:
        chequeo("sin conexión recuerda que no hay transcripción y ofrece escribir", pag.is_visible("#vista-texto") and pag.is_hidden("#btn-grabar"))
    chequeo("la cola sobrevive a la recarga", pag.locator(".reg").count() == 2, pag.locator(".reg").count())

    print("Vuelve la conexión")
    ctx.set_offline(False)
    pag.evaluate("window.dispatchEvent(new Event('online'))")
    llegaron = esperar(lambda: estado()["registros"] == inicial + 2, 30)
    chequeo("llegan los 2 registros, una sola vez cada uno", bool(llegaron), estado())
    # sin dormir 8 s: cuando el celular ya no tiene nada sin enviar no va a reenviar, y recién ahí se cuenta
    esperar(lambda: "sin enviar" not in pag.inner_text("#cuenta"), 15)
    chequeo("no se duplican con los reintentos", estado()["registros"] == inicial + 2, estado())
    chequeo("el contador de pendientes se vacía", "sin enviar" not in pag.inner_text("#cuenta"), pag.inner_text("#cuenta"))
    chequeo("se ve 'Prioridad' ya ordenada por el servidor", esperar(lambda: "Prioridad" in pag.inner_text("#lista"), 25) is not None, pag.inner_text("#lista"))

    print("Repregunta")
    esperar(lambda: pag.locator(".pregunta").count() >= 1, 20)
    chequeo("aparece la pregunta para completar un dato", pag.locator(".pregunta").count() >= 1, pag.inner_text("#lista"))
    captura(pag, "04_con_repregunta.png")
    if pag.locator(".pregunta").count():
        if sin_voz:
            chequeo("sin transcripción, la repregunta no ofrece 'Responder con voz'", "Responder con voz" not in pag.inner_text("#lista"), pag.inner_text("#lista"))
            chequeo("y muestra directamente dónde escribir la respuesta", pag.locator(".pregunta textarea").first.is_visible())
        else:
            pag.locator(".pregunta button.enlace").first.click()
        pag.locator(".pregunta textarea").first.fill("Es una manguera hidráulica en el pad 3, sin nadie cerca.")
        pag.route("**/api/registros/*/respuesta", lambda r: r.fulfill(status=409, content_type="application/json",
                                                                      body='{"detail": "Este registro ya no admite respuesta"}'))
        pag.locator(".pregunta button.secundario").last.click()
        chequeo("con un 409 a la respuesta, el registro dice 'Requiere atención'",
                esperar(lambda: "Requiere atención" in pag.inner_text("#lista") and "La respuesta no se pudo enviar" in pag.inner_text("#lista"), 15) is not None,
                pag.inner_text("#lista")[:400])
        chequeo("y ofrece reintentar la respuesta", pag.locator("button", has_text="Reintentar respuesta").count() == 1)
        captura(pag, "04b_respuesta_requiere_atencion.png")
        pag.unroute("**/api/registros/*/respuesta")
        pag.locator("button", has_text="Reintentar respuesta").click()
        esperar(lambda: pag.locator(".pregunta").count() == 0, 15)
        chequeo("al responder, desaparece la pregunta", pag.locator(".pregunta").count() == 0)
        esperar(lambda: "pad 3" in json.dumps(json.loads(urllib.request.urlopen(base + "/api/bandeja?filtro=todas").read())), 20)

    print("Urgente en pantalla")
    escribir(pag, "Siento olor a gas fuerte cerca del separador y hay dos personas al lado.")
    pag.click("#btn-enviar")
    chequeo("se muestra 'Avisar ya' en rojo", esperar(lambda: pag.locator(".avisar").count() >= 1, 25) is not None)
    captura(pag, "05_avisar_ya.png")

    print("Panel del revisor")
    rev = ctx.new_page()
    rev.on("pageerror", lambda e: errores.append("pageerror revisor: " + str(e)))
    rev.set_viewport_size({"width": 1280, "height": 900})
    rev.goto(base + "/revisor.html")
    esperar(lambda: rev.locator(".item").count() >= 3, 15)
    chequeo("la bandeja lista las observaciones", rev.locator(".item").count() >= 3, rev.locator(".item").count())
    chequeo("lo urgente aparece primero", "AVISAR YA" in rev.locator(".item").first.inner_text(), rev.locator(".item").first.inner_text())

    print("Revisor: el detalle no queda colgado al filtrar")
    rev.locator(".item").first.click()
    rev.wait_for_selector("#f-resumen", timeout=8000)
    vacia = estado()["aprobadas"] == 0
    rev.click('#tabs button[data-f="aprobadas"]')
    chequeo("al filtrar y no quedar el registro abierto, el detalle se vacía", esperar(lambda: rev.locator("#f-resumen").count() == 0, 8) is not None, rev.inner_text("#detalle")[:200])
    esperado = "No hay observaciones en este filtro" if vacia else "no está en este filtro"
    chequeo("y muestra un estado vacío claro", esperado in rev.inner_text("#detalle"), rev.inner_text("#detalle")[:200])
    captura(rev, "06a_revisor_filtro_vacio.png")
    rev.click('#tabs button[data-f="pendientes"]')
    esperar(lambda: rev.locator(".item").count() >= 3, 8)
    rev.locator(".item").first.click()
    rev.wait_for_selector("#f-resumen", timeout=8000)
    captura(rev, "06_revisor_detalle.png")
    html_det = rev.inner_html("#detalle")
    chequeo("el detalle urgente dice 'Peligro inmediato.' con la clase de texto de riesgo",
            rev.locator("#detalle .texto-riesgo", has_text="Peligro inmediato.").count() == 1, rev.inner_text("#detalle")[:300])
    chequeo("no queda color:var(--alta) en línea en el detalle", "color:var(--alta)" not in html_det.replace(" ", ""))
    chequeo("el revisor muestra el rótulo simulado", rev.is_visible("#modo.simulado") or not sin_voz, rev.inner_text("#modo"))
    chequeo("el detalle trae audio/relato y campos editables", rev.is_visible("#f-descripcion"))
    rev.fill("#f-lugar", "Pad 3, separador")
    chequeo("al editar, el botón pasa a 'Corregir y aprobar'", "Corregir" in rev.inner_text(".rev-acciones .primario"), rev.inner_text(".rev-acciones .primario"))
    refrescos = []
    rev.on("response", lambda r: refrescos.append(r.url) if "/api/bandeja" in r.url else None)
    marca_refresco = 0
    rev.click(".rev-acciones .primario")
    chequeo("queda corregida", esperar(lambda: "corregida" in rev.inner_text("#detalle"), 8) is not None, rev.inner_text("#detalle")[:200])
    n_apr = estado()["aprobadas"]
    chequeo("el servidor cuenta 1 aprobada más", n_apr == aprobadas_antes + 1, (aprobadas_antes, n_apr))
    # en vez de 4,5 s fijos: esperar a que la bandeja se haya refrescado sola al menos una vez después de aprobar
    # (la acción pide una lista enseguida; la segunda respuesta ya es la del refresco periódico de 4 s)
    esperar(lambda: len(refrescos) >= marca_refresco + 2, 15)
    chequeo("lo que se acaba de aprobar sigue a la vista aunque salió de 'Pendientes'", "corregida" in rev.inner_text("#detalle"), rev.inner_text("#detalle")[:200])
    rev.locator(".item").first.click()
    rev.wait_for_selector("#f-resumen", timeout=8000)
    rev.click('#tabs button[data-f="aprobadas"]')
    chequeo("con otra en la lista, avisa que la abierta no está en este filtro", esperar(lambda: "no está en este filtro" in rev.inner_text("#detalle"), 8) is not None, rev.inner_text("#detalle")[:200])
    chequeo("y ningún ítem queda marcado como abierto", rev.locator(".item.sel").count() == 0)
    # un item con foto
    rev.click('#tabs button[data-f="pendientes"]')
    # se espera un ítem con foto, no "al menos uno": la lista de "Aprobadas" que estaba a la vista ya cumple eso
    # y, si se lee antes de que llegue la de "Pendientes", la foto no aparece (falla intermitente)
    def items_con_foto():
        return [i for i in range(rev.locator(".item").count()) if "foto" in rev.locator(".item").nth(i).inner_text()]
    esperar(lambda: items_con_foto() or None, 8)
    con_foto = items_con_foto()
    if con_foto:
        rev.locator(".item").nth(con_foto[0]).click()
        rev.wait_for_selector("#detalle img.foto", timeout=8000)
        rev.wait_for_function("document.querySelector('#detalle img.foto').complete && document.querySelector('#detalle img.foto').naturalWidth > 0", timeout=8000)
        chequeo("la foto se ve en el detalle", True)
        captura(rev, "07_revisor_con_foto.png")
    else:
        chequeo("hay un registro con foto en la bandeja", False)
    csv = urllib.request.urlopen(base + "/api/export.csv?filtro=todas").read().decode("utf-8-sig")
    chequeo("exporta CSV con filas", len(csv.strip().splitlines()) >= 4, csv[:200])

    print("Revisor: audio, foto y CSV sin el PIN en la dirección (H3)")
    href = rev.get_attribute("#exportar", "href") or ""
    chequeo("el enlace del CSV no lleva PIN", href.startswith("/api/export.csv") and "pin" not in href.lower(), href)
    r = rev.request.get(base + href)
    chequeo("y descarga el CSV", r.ok and r.text().lstrip("\ufeff").startswith("registro_id;"), r.status)
    src = rev.evaluate("document.querySelector('#detalle img.foto') ? document.querySelector('#detalle img.foto').getAttribute('src') : ''")
    chequeo("la dirección de la foto no lleva PIN", bool(src) and "pin" not in src.lower(), src)
    items_todas = json.loads(rev.request.get(base + "/api/bandeja?filtro=todas").text()).get("items", [])
    con_audio = next((i for i in items_todas if i.get("tiene_audio")), None)
    if con_audio:
        ra = rev.request.get(base + "/api/registros/" + con_audio["registro_id"] + "/audio")
        chequeo("el audio se sirve con su tipo y nosniff", ra.ok and ra.headers.get("content-type", "").startswith(("audio/", "video/"))
                and ra.headers.get("x-content-type-options") == "nosniff", (ra.status, ra.headers.get("content-type")))
    else:
        chequeo("hay un registro con audio en la bandeja", False)

    print("Equipo por QR: abrir, registrar sin conexión, informe")
    pag.goto(base + "/e/P-101")
    pag.wait_for_selector("#equipo-cab:not([hidden])", timeout=8000)
    chequeo("la dirección del QR abre el equipo con su nombre", "Bomba centrífuga de transferencia P-101" in pag.inner_text("#equipo-cab"), pag.inner_text("#equipo-cab"))
    chequeo("muestra las pestañas Registrar, Informe e Instructivo", pag.locator("#eq-tabs button").count() == 3)
    ctx.set_offline(True)
    pag.goto(base + "/e/P-102")          # un QR que este celular nunca abrió, sin conexión
    pag.wait_for_selector("#equipo-cab:not([hidden])", timeout=8000)
    chequeo("sin conexión, otro QR igual abre y conoce el equipo (lista guardada)", "Bomba centrífuga de reserva P-102" in pag.inner_text("#equipo-cab"), pag.inner_text("#equipo-cab"))
    escribir(pag, "Hay una pérdida de aceite debajo del sello y el operador está limpiando al lado.")
    pag.click("#btn-enviar")
    # la tarjeta pasa por "Enviando…" aun sin señal: esperar a que vuelva a "Guardado", no solo a que aparezca el código
    esperar(lambda: all(t in pag.inner_text("#lista") for t in ("P-102", "Guardado en el celular")), 8)
    chequeo("el registro queda en la cola con el código del equipo", "P-102" in pag.inner_text("#lista") and "Guardado en el celular" in pag.inner_text("#lista"), pag.inner_text("#lista")[:200])
    captura(pag, "08_equipo_sin_conexion.png")
    pag.click('#eq-tabs button[data-t="informe"]')
    esperar(lambda: "sin enviar" in pag.inner_text("#informe"), 8)
    chequeo("el informe, sin conexión, avisa que hay un registro propio sin enviar", "sin enviar" in pag.inner_text("#informe"), pag.inner_text("#informe"))
    ctx.set_offline(False)
    pag.evaluate("window.dispatchEvent(new Event('online'))")

    def en_bandeja():
        b = json.loads(urllib.request.urlopen(base + "/api/bandeja?filtro=todas").read())
        return [i for i in b["items"] if i.get("equipo") == "P-102"]
    chequeo("al volver la conexión llega ligado al equipo", esperar(lambda: en_bandeja(), 30) is not None)
    it = (en_bandeja() or [{}])[0]
    chequeo("el lugar del registro sale del QR", "P-102" in (it.get("lugar") or ""), it)
    chequeo("el informe muestra la condición 'En revisión'", esperar(lambda: "En revisión" in pag.inner_text("#informe") and "Prioridad" in pag.inner_text("#informe"), 20) is not None, pag.inner_text("#informe"))
    captura(pag, "09_informe.png")

    print("Instructivo tipo holograma")
    pag.click('#eq-tabs button[data-t="instructivo"]')
    pag.wait_for_selector("#holo", state="visible", timeout=8000)
    MEDIR = """() => { const c = document.getElementById('holo'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      let claros = 0, ambar = 0; for (let i = 0; i < d.length; i += 4) { if (d[i] + d[i+1] + d[i+2] > 260) claros++; if (d[i] > 190 && d[i+1] > 130 && d[i+2] < 150 && d[i] > d[i+2] + 60) ambar++; }
      return { claros, ambar, w: c.width, h: c.height }; }"""
    m1 = esperar(lambda: (lambda m: m if m["claros"] > 3000 else None)(pag.evaluate(MEDIR)), 10) or pag.evaluate(MEDIR)
    chequeo("el modelo 3D se dibuja", m1["claros"] > 3000, m1)
    a1 = pag.evaluate("document.getElementById('holo').toDataURL().length")
    a2 = esperar(lambda: (lambda a: a if a != a1 else None)(pag.evaluate("document.getElementById('holo').toDataURL().length")), 5) or a1
    chequeo("y se mueve (dos cuadros distintos)", a1 != a2, (a1, a2))
    chequeo("arranca en 'Cómo funciona'", "impulsor" in pag.inner_text("#paso-detalle"), pag.inner_text("#paso-detalle"))
    pag.screenshot(path=str(capturas / "10_instructivo.png")) if capturas else None
    pag.locator(".paso", has_text="Guarda del acople").click()
    m2 = esperar(lambda: (lambda m: m if m["ambar"] > m1["ambar"] + 150 else None)(pag.evaluate(MEDIR)), 10) or pag.evaluate(MEDIR)
    chequeo("al elegir un paso cambia el texto", "colocada y firme" in pag.inner_text("#paso-detalle"), pag.inner_text("#paso-detalle"))
    chequeo("y la parte se resalta en ámbar", m2["ambar"] > m1["ambar"] + 150, (m1, m2))
    pag.screenshot(path=str(capturas / "11_instructivo_guarda.png")) if capturas else None
    # tocar un punto numerado en el dibujo (el 5, motor)
    p5 = pag.evaluate("(() => { const r = document.getElementById('holo').getBoundingClientRect(); return [r.left + holo.pp[4][0], r.top + holo.pp[4][1]]; })()")
    pag.mouse.click(p5[0], p5[1])
    chequeo("tocar un punto del dibujo abre su paso", esperar(lambda: "Ruido distinto" in pag.inner_text("#paso-detalle"), 5) is not None, pag.inner_text("#paso-detalle"))
    pag.goto(base + "/e/TE-401")
    pag.wait_for_selector("#equipo-cab:not([hidden])", timeout=8000)
    pag.click('#eq-tabs button[data-t="instructivo"]')
    esperar(lambda: pag.locator(".paso").count() >= 3, 5)
    chequeo("un equipo sin modelo 3D muestra la lista de qué mirar y lo aclara", pag.is_hidden("#holo-caja") and "todavía no tiene modelo 3D" in pag.inner_text("#nota-inst"), pag.inner_text("#nota-inst"))

    print("Hoja de QR")
    rev.goto(base + "/equipos.html")
    esperar(lambda: rev.locator(".etiqueta-qr svg").count() >= 5, 10)
    chequeo("hay un QR por equipo", rev.locator(".etiqueta-qr svg").count() >= 5, rev.locator(".etiqueta-qr svg").count())
    chequeo("avisa que 127.0.0.1 no sirve para un celular", rev.is_visible("#aviso-base"), rev.inner_text("#aviso-base"))
    rev.fill("#base", "https://demo-obsex.trycloudflare.com/")
    esperar(lambda: rev.is_hidden("#aviso-base"), 5)
    chequeo("con una dirección https el aviso desaparece", rev.is_hidden("#aviso-base"))
    url_esperada = rev.locator('.etiqueta-qr[data-codigo="P-101"]').get_attribute("data-url")
    chequeo("la etiqueta apunta a la dirección indicada", url_esperada == "https://demo-obsex.trycloudflare.com/e/P-101", url_esperada)
    try:
        import zxingcpp
        from PIL import Image
        png = rev.locator('.etiqueta-qr[data-codigo="P-101"] svg').screenshot()
        leidos = zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))
        chequeo("el QR, leído con un lector de verdad, dice esa dirección", bool(leidos) and leidos[0].text == url_esperada, [x.text for x in leidos])
    except ImportError:
        print("   (sin zxing-cpp: no se verificó la lectura del QR)")
    captura(rev, "12_hoja_qr.png")

    print("Revisor: equipo y resuelta")
    rev.goto(base + "/revisor.html")
    esperar(lambda: rev.locator(".item", has_text="P-102").count() >= 1, 15)
    chequeo("la bandeja marca el equipo", rev.locator(".item", has_text="P-102").count() >= 1)
    rev.locator(".item", has_text="P-102").first.click()
    rev.wait_for_selector("#f-resumen", timeout=8000)
    chequeo("el detalle muestra el equipo leído del QR", "Bomba centrífuga de reserva P-102" in rev.inner_text("#detalle"), rev.inner_text("#detalle")[:300])
    rev.click(".rev-acciones .primario")
    esperar(lambda: rev.locator(".rev-acciones button", has_text="Marcar resuelta").count() == 1, 8)
    rev.locator(".rev-acciones button", has_text="Marcar resuelta").click()
    def inf102():
        return json.loads(urllib.request.urlopen(base + "/api/equipos/P-102/informe").read())
    chequeo("al marcar resuelta, el informe del equipo lo refleja", esperar(lambda: inf102()["totales"]["resueltas"] == 1, 8) is not None, inf102()["totales"])
    captura(rev, "13_revisor_equipo.png")

    print("Revisor: Reintentar un registro que quedó 'a mano'")
    if estado()["modo_transcripcion"] == "simulado":
        import uuid
        rid_r = str(uuid.uuid4())
        r = rev.request.post(base + "/api/registros", multipart={
            "id": rid_r, "creado": "2026-12-09T15:00:00Z", "reportante": "Prueba reintento",
            "audio": {"name": "audio.webm", "mimeType": "audio/webm", "buffer": bytes([0x1A, 0x45, 0xDF, 0xA3]) + b"0" * 3000}})
        chequeo("un audio sin clave de voz entra", r.ok, r.status)
        rev.goto(base + "/revisor.html")
        item = rev.locator(".item", has_text="Prueba reintento")
        esperar(lambda: item.count() >= 1, 20)
        item.first.click()
        rev.wait_for_selector("#f-resumen", timeout=8000)
        chequeo("en un registro 'a mano' por falla aparece el botón Reintentar", rev.is_visible("#btn-reintentar"), rev.inner_text("#detalle")[:300])
        captura(rev, "14_revisor_reintentar.png")
        rev.click("#btn-reintentar")
        chequeo("mientras reintenta, el botón lo dice y no se puede volver a apretar",
                esperar(lambda: rev.locator("#btn-reintentar[disabled]").count() == 1 or rev.is_visible("#reintento-msj"), 5) is not None)
        chequeo("si vuelve a fallar, muestra el motivo y deja reintentar de nuevo",
                esperar(lambda: rev.is_visible("#reintento-msj") and "No se pudo ordenar otra vez" in rev.inner_text("#reintento-msj")
                        and rev.locator("#btn-reintentar:not([disabled])").count() == 1, 20) is not None,
                rev.inner_text("#detalle")[:400])
        captura(rev, "15_revisor_reintento_fallido.png")
        rev.locator(".item").filter(has_not_text="a mano").first.click()
        esperar(lambda: rev.locator("#f-resumen").count() == 1 and "Prueba reintento" not in rev.inner_text("#detalle"), 8)
        chequeo("en una ficha que ordenó la IA no aparece", rev.locator("#btn-reintentar").count() == 0)
    else:
        print("   (con clave de voz no hay forma segura de forzar la falla: se omite)")

    print("Celular: nada se pierde ni se traba")
    pag.goto(base + "/")
    pag.wait_for_selector("#captura")
    esperar(lambda: pag.locator(".reg").count() >= 1, 10)
    # un registro que el servidor no conoce (como si se hubiera reiniciado con otra carpeta de datos)
    perdido = pag.evaluate("""async () => { const u = crypto.randomUUID(); await guardar({ uuid: u, tipo: 'registro', creado: new Date().toISOString(),
        reportante: '', texto: 'Prueba: registro que el servidor no tiene, con una manguera pinchada.', equipo: '', audio: null, duracion: 0, foto: null,
        estado: 'enviado', intentos: 0, ultimo_error: '', server: { estado: 'procesando' } }); return u; }""")

    def existe(u):
        try:
            return urllib.request.urlopen(base + "/api/registros/" + u, timeout=5).status == 200
        except Exception:
            return False
    chequeo("un 404 al consultar no deja 'Se está ordenando…': se vuelve a enviar y llega", esperar(lambda: existe(perdido), 30) is not None)
    # un registro que el servidor rechaza: queda en error, "Requiere atención", y Quitar pide confirmación
    pag.route("**/api/registros", lambda r: r.fulfill(status=400, content_type="application/json", body='{"detail": "rechazado en la prueba"}')
              if r.request.method == "POST" else r.continue_())
    escribir(pag, "Prueba: registro que el servidor rechaza.")
    pag.click("#btn-enviar")
    tarjeta_err = pag.locator(".reg", has_text="rechazado en la prueba")
    chequeo("un registro rechazado se ve como 'Requiere atención'", esperar(lambda: tarjeta_err.count() == 1 and "Requiere atención" in tarjeta_err.inner_text(), 15) is not None,
            pag.inner_text("#lista")[:300])
    n_antes = pag.locator(".reg").count()
    dialogos = []
    pag.once("dialog", lambda d: (dialogos.append(d.message), d.dismiss()))
    tarjeta_err.locator("button", has_text="Quitar de la lista").click()
    esperar(lambda: dialogos, 5)
    chequeo("'Quitar' un registro sin enviar pide confirmación", bool(dialogos) and "se pierde" in dialogos[0], dialogos)
    chequeo("cancelar 'Quitar' conserva el registro", pag.locator(".reg").count() == n_antes and tarjeta_err.count() == 1, pag.locator(".reg").count())
    captura(pag, "16_requiere_atencion.png")
    pag.unroute("**/api/registros")
    tarjeta_err.locator("button", has_text="Reintentar").first.click()
    chequeo("al reintentar sin el rechazo, llega", esperar(lambda: pag.locator(".reg", has_text="rechazado en la prueba").count() == 0, 15) is not None)
    chequeo("el chip 'simulado' sigue a la vista en el celular", not sin_voz or esperar(lambda: pag.locator("#lista .chip.simulado").first.is_visible(), 15) is not None)
    chequeo("la barra de peligro inmediato sigue a la vista", pag.is_visible(".peligro") and "Peligro inmediato" in pag.inner_text(".peligro"))

    print("H19: avisos de campo y límites legales")
    # El informe del QR no muestra quién reportó: el registro de P-102 se hizo a nombre de "Operador de prueba".
    de_p102 = [i for i in json.loads(urllib.request.urlopen(base + "/api/bandeja?filtro=todas").read())["items"] if i.get("equipo") == "P-102"]
    chequeo("el registro de P-102 tiene reportante (para que el chequeo sirva)", any(i.get("reportante") == "Operador de prueba" for i in de_p102), de_p102[:1])
    pag.goto(base + "/e/P-102")
    pag.wait_for_selector("#equipo-cab:not([hidden])", timeout=8000)
    pag.click('#eq-tabs button[data-t="informe"]')
    esperar(lambda: "Prioridad" in pag.inner_text("#informe"), 15)
    chequeo("el informe del QR no muestra el nombre de quien reportó", "Prioridad" in pag.inner_text("#informe") and "Operador de prueba" not in pag.inner_text("#informe"),
            pag.inner_text("#informe")[:300])
    # Celular nuevo, sin sesión y sin conexión.
    ctx_av = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR", is_mobile=True, has_touch=True)
    av = ctx_av.new_page()
    av.on("pageerror", lambda e: errores.append("pageerror avisos: " + str(e)))
    av.goto(base + "/")
    av.wait_for_selector("#captura")
    av.evaluate("navigator.serviceWorker.ready.then(() => true)")
    av.reload()
    av.wait_for_selector("#captura")
    ctx_av.set_offline(True)
    av.reload()
    av.wait_for_selector("#captura", timeout=8000)
    esperar(lambda: "Sin conexión" in av.inner_text("#red"), 8)
    chequeo("sin conexión y sin sesión: aviso de áreas clasificadas visible",
            av.is_visible("#aviso-campo") and "áreas clasificadas salvo que sea un equipo certificado" in av.inner_text("#aviso-campo"), av.inner_text("#aviso-campo"))
    chequeo("aviso de no grabar manejando visible", "No grabes manejando: detenete o contalo después" in av.inner_text("#aviso-campo"))
    chequeo("junto a la barra de peligro: no reemplaza los avisos obligatorios",
            av.is_visible("#aviso-legal") and "ObseX no reemplaza los avisos obligatorios (ART, SRT, Secretaría de Energía, autoridad provincial)" in av.inner_text("#aviso-legal"),
            av.inner_text("#aviso-legal"))
    chequeo("la barra de peligro inmediato sigue visible y con su texto", av.is_visible(".peligro") and "Peligro inmediato" in av.inner_text(".peligro"))
    # T5: qué se envía a quién, legible sin sesión y sin conexión, con lo que de verdad sale hacia cada servicio.
    chequeo("aviso de qué se envía y a quién visible sin conexión",
            av.is_visible("#aviso-datos summary") and "Qué se envía y a quién" in av.inner_text("#aviso-datos summary"))
    av.click("#aviso-datos summary")
    datos_txt = av.inner_text("#aviso-datos")
    chequeo("el aviso nombra a ElevenLabs, Anthropic y Cloudflare y aclara el modo de prueba",
            all(t in datos_txt for t in ("ElevenLabs", "Anthropic", "Cloudflare", "En modo de prueba no se manda nada")), datos_txt)
    chequeo("el aviso no usa clases de riesgo", av.evaluate("!document.getElementById('aviso-datos').closest('.peligro, .avisar, .texto-riesgo')"))
    av.click("#aviso-datos summary")
    chequeo("los avisos no usan clases de riesgo (nada en rojo que no sea riesgo a personas)",
            av.evaluate("['aviso-campo','aviso-legal'].every((id) => !document.getElementById(id).closest('.peligro, .avisar, .texto-riesgo'))"))
    if av.is_hidden("#btn-grabar") and av.is_visible("#btn-voz"):
        av.click("#btn-voz")
    captura(av, "17_avisos_sin_conexion.png")
    TAPA = """() => { const g = document.getElementById('btn-grabar').getBoundingClientRect();
      const choca = (s) => [...document.querySelectorAll(s)].some((n) => { const r = n.getBoundingClientRect();
        return r.width && r.height && r.left < g.right && r.right > g.left && r.top < g.bottom && r.bottom > g.top; });
      const x = g.left + g.width / 2, y = g.top + g.height / 2;
      const arriba = y >= 0 && y < innerHeight ? document.elementFromPoint(x, y) : null;
      return { choca: choca('#aviso-campo, #aviso-legal, #aviso-datos, .peligro'), arriba: arriba ? !!arriba.closest('#btn-grabar') : null }; }"""
    m0 = av.evaluate(TAPA)
    av.locator("#btn-grabar").scroll_into_view_if_needed()
    m1 = av.evaluate(TAPA)
    chequeo("en 390x844 ningún aviso tapa el botón de grabar", not m0["choca"] and not m1["choca"] and m1["arriba"] is True and m0["arriba"] is not False, (m0, m1))
    ctx_av.close()

    print("Tema sol y noche, y colores de las variables")
    ctx_t = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="es-AR", is_mobile=True, has_touch=True)
    # anota qué tema había puesto cuando recién aparece <body>: si es el elegido, no hay parpadeo
    ctx_t.add_init_script("new MutationObserver((_, o) => { if (document.body) { window.__temaAlPintar = document.documentElement.getAttribute('data-tema'); o.disconnect(); } }).observe(document, { childList: true, subtree: true });")
    t = ctx_t.new_page()
    t.on("pageerror", lambda e: errores.append("pageerror tema: " + str(e)))
    VAR = "(n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim()"
    FONDO = "getComputedStyle(document.body).backgroundColor"
    t.goto(base + "/")
    t.wait_for_selector("#captura")
    chequeo("el celular abre en sol", t.evaluate("document.documentElement.dataset.tema") == "sol" and t.evaluate("window.__temaAlPintar") == "sol")
    fondo_sol = t.evaluate(FONDO)
    boton = t.locator(".cab [data-boton-tema]")
    chequeo("el botón de la cabecera ofrece pasar a noche", boton.get_attribute("aria-label") == "Cambiar a tema noche", boton.get_attribute("aria-label"))
    caja = boton.bounding_box()
    chequeo("y mide 56 px o más (guantes)", caja["width"] >= 56 and caja["height"] >= 56, caja)
    esperar(lambda: "Conectado" in t.inner_text("#red"), 8)
    captura(t, "18_tema_sol.png")
    boton.click()
    chequeo("al tocarlo pasa a noche", t.evaluate("document.documentElement.dataset.tema") == "noche" and t.evaluate(FONDO) != fondo_sol, (fondo_sol, t.evaluate(FONDO)))
    chequeo("la barra del navegador acompaña", t.get_attribute('meta[name="theme-color"]', "content") == t.evaluate(VAR, "--superficie"))
    chequeo("el logo toma los colores de la marca, no los escritos a mano",
            t.evaluate("getComputedStyle(document.querySelector('.cab .marca svg circle')).fill !== 'rgb(255, 122, 26)'"))
    captura(t, "19_tema_noche.png")
    t.reload()
    t.wait_for_selector("#captura")
    chequeo("al recargar sigue en noche, puesta antes de pintar", t.evaluate("window.__temaAlPintar") == "noche", t.evaluate("window.__temaAlPintar"))
    t.evaluate("navigator.serviceWorker.ready.then(() => true)")
    t.reload()
    t.wait_for_selector("#captura")
    ctx_t.set_offline(True)
    t.reload()
    t.wait_for_selector("#captura", timeout=8000)
    chequeo("sin conexión también abre en noche, sin parpadeo",
            t.evaluate("window.__temaAlPintar") == "noche" and t.evaluate(FONDO) != fondo_sol, t.evaluate("window.__temaAlPintar"))
    t.locator(".cab [data-boton-tema]").click()
    t.reload()
    t.wait_for_selector("#captura", timeout=8000)
    chequeo("sin conexión se vuelve a sol y queda guardado", t.evaluate("window.__temaAlPintar") == "sol" and t.evaluate(FONDO) == fondo_sol)
    ctx_t.set_offline(False)

    # la bandeja: abre en sol y la noche es opcional; las pestañas del mismo equipo se acompañan
    ctx_r = nav.new_context(viewport={"width": 1280, "height": 900}, locale="es-AR")
    r1, r2 = ctx_r.new_page(), ctx_r.new_page()
    for hoja in (r1, r2):
        hoja.on("pageerror", lambda e: errores.append("pageerror tema revisor: " + str(e)))
    r1.goto(base + "/revisor.html")
    r2.goto(base + "/equipos.html")
    r1.wait_for_selector(".item", timeout=10000)
    chequeo("la bandeja abre en sol", r1.evaluate("document.documentElement.dataset.tema") == "sol")
    captura(r1, "20_bandeja_sol.png")
    r1.click("[data-boton-tema]")
    chequeo("la bandeja pasa a noche", r1.evaluate("document.documentElement.dataset.tema") == "noche" and r1.inner_text("[data-boton-tema]") == "Tema sol")
    captura(r1, "21_bandeja_noche.png")
    chequeo("la otra pestaña (equipos) la acompaña", esperar(lambda: r2.evaluate("document.documentElement.dataset.tema") == "noche", 5) is not None)
    r1.reload()
    r1.wait_for_selector(".item", timeout=10000)
    chequeo("la bandeja recuerda la noche", r1.evaluate("document.documentElement.dataset.tema") == "noche")
    esperar(lambda: r2.locator(".etiqueta-qr svg").count() >= 5, 10)
    qr = r2.evaluate("(() => { const s = document.querySelector('.etiqueta-qr svg'); return [getComputedStyle(s.querySelector('rect')).fill, getComputedStyle(s.querySelector('path')).fill]; })()")
    chequeo("en noche el QR sigue con papel blanco y tinta oscura", qr == ["rgb(255, 255, 255)", "rgb(16, 20, 26)"], qr)
    captura(r2, "22_equipos_noche.png")
    ctx_t.close()
    ctx_r.close()

    print("Errores de consola")
    chequeo("sin errores de JavaScript", not errores, errores)
    nav.close()

terminar()

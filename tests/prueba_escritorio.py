#!/usr/bin/env python3
"""Prueba de la aplicación de escritorio (la ventana de PC) en un Chromium de verdad (Playwright).

Necesita una instalación recién creada (carpeta de datos vacía), en modo de prueba, abierta con obsex_pc.py
y con el túnel y el navegador de mentira de tests/falsos (así no depende de cloudflared ni de Chrome):

    chmod +x tests/falsos/*
    MODO=simulado OBSEX_DATOS=/tmp/obsex-escritorio \\
      OBSEX_CLOUDFLARED=tests/falsos/cloudflared OBSEX_NAVEGADOR=tests/falsos/navegador \\
      python obsex_pc.py --puerto 8040 &
    python tests/prueba_escritorio.py http://127.0.0.1:8040 [carpeta_capturas]

Cubre: oferta de definir la contraseña y "Ahora no", barra de estado, bandeja dentro de la ventana, hoja de QR con la
dirección del túnel, pestaña Celular (QR, claves, PIN), foto de fondo (elegir, rechazar lo que no es imagen, quitar) y apagado.
QUÉ NO PRUEBA: Windows, el lanzador ObseX.exe, Chrome en modo aplicación ni un cloudflared real.
"""
import io, json, sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright
base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8040").rstrip("/")
out = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="obsex-escritorio-")
ok = fallos = 0
def chequeo(n, c, d=""):
    global ok, fallos
    if c: ok += 1; print("  ok   ", n)
    else: fallos += 1; print("  FALLA", n, d)
def esperar(f, seg=15):
    t0 = time.time()
    while time.time() - t0 < seg:
        try:
            v = f()
            if v: return v
        except Exception: pass
        time.sleep(0.3)
    return None
# un registro para que la bandeja tenga algo
import uuid
rid = str(uuid.uuid4()); b = uuid.uuid4().hex
cuerpo = "".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in {"id": rid, "texto": "En la bomba P-101 hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado.", "equipo": "P-101"}.items()) + f"--{b}--\r\n"
urllib.request.urlopen(urllib.request.Request(base + "/api/registros", data=cuerpo.encode(), headers={"Content-Type": f"multipart/form-data; boundary={b}"}))
with sync_playwright() as pw:
    nav = pw.chromium.launch()
    pag = nav.new_page(viewport={"width": 1320, "height": 880}); errores = []
    pag.on("pageerror", lambda e: errores.append(str(e)))
    pag.goto(base + "/pc.html")
    chequeo("la primera vez ofrece definir la contraseña", esperar(lambda: "Definí la contraseña" in pag.inner_text(".acc")) is not None)
    pag.click(".acc-suave")   # "Ahora no"
    chequeo("con 'Ahora no' la aplicación abre como antes", esperar(lambda: pag.locator(".acc").count() == 0 and pag.is_visible("#pc-activar")) is not None)
    chequeo("la barra muestra el estado (IA, voz, celular)", esperar(lambda: "Celular: conectado" in pag.inner_text("#pc-estado") and "IA simulada" in pag.inner_text("#pc-estado")) is not None, pag.inner_text("#pc-estado"))
    marco = pag.frame_locator("#marco")
    chequeo("la bandeja se ve adentro de la ventana", esperar(lambda: marco.locator(".item").count() >= 1) is not None)
    chequeo("sin pedir PIN en esta computadora", marco.locator("#pin-caja").is_hidden())
    chequeo("sin título ni enlaces repetidos", marco.locator(".rev-cab h1").is_hidden() and marco.locator(".rev-cab a.enlace").first.is_hidden())
    chequeo("el contador de pendientes aparece en el menú", esperar(lambda: pag.inner_text("#pc-pend").strip() == "1", 8) is not None, pag.inner_text("#pc-pend"))
    marco.locator(".item").first.click(); marco.locator("#f-resumen").wait_for(timeout=8000)
    pag.screenshot(path=out + "/pc_bandeja.png")
    pag.click('#pc-nav button[data-v="equipos"]')
    chequeo("la hoja de QR usa sola la dirección del túnel", esperar(lambda: marco.locator('.etiqueta-qr[data-codigo="P-101"]').get_attribute("data-url") == "https://prueba-obsex-demo-tunel.trycloudflare.com/e/P-101") is not None, marco.locator("#base").input_value())
    chequeo("y no muestra aviso de dirección", marco.locator("#aviso-base").is_hidden())
    pag.click('#pc-nav button[data-v="celular"]')
    esperar(lambda: pag.locator("#qr-cel svg").count() == 1)
    chequeo("la pestaña Celular muestra la dirección", pag.inner_text("#url-cel") == "https://prueba-obsex-demo-tunel.trycloudflare.com", pag.inner_text("#url-cel"))
    import zxingcpp
    from PIL import Image
    leidos = zxingcpp.read_barcodes(Image.open(io.BytesIO(pag.locator("#qr-cel svg").screenshot())))
    chequeo("el QR para el celular, leído con un lector, es esa dirección", bool(leidos) and leidos[0].text == "https://prueba-obsex-demo-tunel.trycloudflare.com", [x.text for x in leidos])
    chequeo("dice qué claves faltan y dónde van", "ANTHROPIC_API_KEY" in pag.inner_text("#claves-caja") and "ELEVENLABS_API_KEY" in pag.inner_text("#claves-caja") and ".env" in pag.inner_text("#claves-caja"))
    chequeo("muestra el PIN para otros equipos", pag.is_visible("#pin-caja2") and len(pag.inner_text(".pc-pin").strip()) == 6)
    pag.screenshot(path=out + "/pc_celular.png")
    # foto de fondo
    import urllib.error
    def cod(req):
        try: return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e: return e.code
    chequeo("sin foto elegida, /portada.jpg no existe y se usa el dibujo", cod(base + "/portada.jpg") == 404)
    from PIL import Image as _I
    _I.new("RGB", (3000, 2000), (200, 90, 20)).save(out + "/foto_prueba.png")
    pag.set_input_files("#foto-archivo", out + "/foto_prueba.png")
    pag.wait_for_load_state("load")
    def foto_ok():
        r = urllib.request.urlopen(base + "/portada.jpg"); d = r.read()
        return r.headers.get("content-type") == "image/jpeg" and d[:3] == b"\xff\xd8\xff" and _I.open(io.BytesIO(d)).size == (1920, 1280)
    chequeo("al elegir una foto queda como fondo, achicada a 1920 px y en JPG", esperar(foto_ok, 10) is not None)
    chequeo("un archivo que no es imagen se rechaza", cod(urllib.request.Request(base + "/api/pc/portada", data=b"esto no es una imagen", method="POST")) == 415)
    chequeo("desde afuera no se puede cambiar", cod(urllib.request.Request(base + "/api/pc/portada", data=b"\xff\xd8\xff0000", method="POST", headers={"x-forwarded-for": "203.0.113.7"})) == 403)
    pag.click(".acc-suave") if pag.locator(".acc-suave").count() else None
    pag.click('#pc-nav button[data-v="celular"]'); pag.wait_for_timeout(700)
    pag.screenshot(path=out + "/pc_con_foto.png")
    pag.click("#foto-quitar"); pag.wait_for_load_state("load")
    chequeo("'Volver al dibujo' la quita", esperar(lambda: cod(base + "/portada.jpg") == 404, 8) is not None)
    chequeo("sin errores de JavaScript", not errores, errores)
    nav.close()
print(f"\n{ok} chequeos bien, {fallos} con falla"); sys.exit(1 if fallos else 0)

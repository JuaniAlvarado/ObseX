#!/usr/bin/env python3
"""Prueba de la aplicación de escritorio (la ventana de PC) en un Chromium de verdad (Playwright).

Necesita una instalación recién creada (carpeta de datos vacía), en modo de prueba, abierta con obsex_pc.py
y con el túnel y el navegador de mentira de tests/falsos (así no depende de cloudflared ni de Chrome):

    python -m tests escritorio            # lo arma todo el orquestador (tests/__main__.py), en Windows, Linux o Mac

o a mano:

    MODO=simulado OBSEX_DATOS=/tmp/obsex-escritorio \\
      OBSEX_CLOUDFLARED=tests/falsos/cloudflared.py OBSEX_NAVEGADOR=tests/falsos/navegador.py \\
      python obsex_pc.py --puerto 8040 &
    python tests/prueba_escritorio.py http://127.0.0.1:8040 [carpeta_capturas]

Cubre: oferta de definir la contraseña y "Ahora no", barra de estado, bandeja dentro de la ventana, hoja de QR con la
dirección del túnel, pestaña Celular (QR, claves, PIN), foto de fondo (elegir, rechazar lo que no es imagen, quitar) y apagado.
Con OBSEX_CONFIG definida, el archivo de claves que muestra tiene que estar en esa carpeta.
QUÉ NO PRUEBA: Windows, el lanzador ObseX.exe, Chrome en modo aplicación ni un cloudflared real.
"""
import io, json, os, sys, tempfile, urllib.request, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright
from comun import chequeo, esperar, multipart, terminar
base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8040").rstrip("/")
out = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="obsex-escritorio-")
# un registro para que la bandeja tenga algo
cuerpo, tipo = multipart({"id": str(uuid.uuid4()), "texto": "En la bomba P-101 hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado.", "equipo": "P-101"})
urllib.request.urlopen(urllib.request.Request(base + "/api/registros", data=cuerpo, headers={"Content-Type": tipo}))
with sync_playwright() as pw:
    nav = pw.chromium.launch()
    pag = nav.new_page(viewport={"width": 1320, "height": 880}); errores = []
    pag.on("pageerror", lambda e: errores.append(str(e)))
    pag.goto(base + "/pc.html")
    chequeo("la primera vez ofrece definir la contraseña", esperar(lambda: "Definí la contraseña" in pag.inner_text(".acc")) is not None)
    pag.click(".acc-suave")   # "Ahora no"
    chequeo("con 'Ahora no' la aplicación abre como antes", esperar(lambda: pag.locator(".acc").count() == 0 and pag.is_visible("#pc-activar")) is not None)
    # text_content y no inner_text: el rótulo "simulado" se muestra en mayúsculas por CSS (H8b) y lo que importa es el texto.
    chequeo("la barra muestra el estado (IA, voz, celular)", esperar(lambda: "Celular: conectado" in pag.text_content("#pc-estado") and "IA simulada" in pag.text_content("#pc-estado")) is not None, pag.text_content("#pc-estado"))
    marco = pag.frame_locator("#marco")
    chequeo("la bandeja se ve adentro de la ventana", esperar(lambda: marco.locator(".item").count() >= 1) is not None)
    chequeo("sin pedir PIN en esta computadora", marco.locator("#pin-caja").is_hidden())
    # 18/12/2026: cada pantalla muestra su título (la barra lateral solo marca dónde estás); los enlaces sueltos siguen ocultos
    chequeo("sin enlaces repetidos con la barra lateral", marco.locator(".rev-cab .nav-suelta").first.is_hidden())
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
    # con el tema noche el QR sigue siendo papel blanco y tinta oscura (tokens --qr-*), y el lector lo lee
    pag.evaluate("document.documentElement.dataset.tema = 'noche'")
    papel = pag.evaluate("getComputedStyle(document.querySelector('#qr-cel svg rect')).fill")
    noche = zxingcpp.read_barcodes(Image.open(io.BytesIO(pag.locator("#qr-cel svg").screenshot())))
    chequeo("en tema noche el QR sigue blanco y se lee", papel == "rgb(255, 255, 255)" and bool(noche) and noche[0].text == leidos[0].text, [papel, [x.text for x in noche]])
    pag.evaluate("delete document.documentElement.dataset.tema")
    chequeo("dice qué claves faltan y dónde van", "ANTHROPIC_API_KEY" in pag.inner_text("#claves-caja") and "ELEVENLABS_API_KEY" in pag.inner_text("#claves-caja") and ".env" in pag.inner_text("#claves-caja"))
    env_esperado = Path(os.environ.get("OBSEX_CONFIG") or Path(__file__).resolve().parent.parent) / ".env"
    chequeo("el archivo de claves está en OBSEX_CONFIG (o en la carpeta del programa) y existe",
            pag.inner_text(".pc-ruta").strip() == str(env_esperado) and env_esperado.is_file(), pag.inner_text(".pc-ruta"))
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
terminar()

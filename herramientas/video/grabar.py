#!/usr/bin/env python3
"""Graba el video de demostración de ObseX: una escena de 1920x1080 con la aplicación real adentro (celular y PC).

Ver herramientas/video/README.md para el armado completo. Uso directo, con las dos instancias ya abiertas y sin contraseña definida:

    python herramientas/video/grabar.py --cel http://localhost:8201 --pc http://127.0.0.1:8202 --salida /tmp/toma1 \\
        [--foto foto.jpg] [--wav relato.wav] [--seg 6.5] [--modo-prueba] [--corta]

El celular se abre por "localhost" y la PC por "127.0.0.1" a propósito: así cada uno tiene su propia sesión.
La contraseña de cada instancia se define al azar en la toma y no se imprime.
"""
import argparse, asyncio, base64, json, os, secrets, time, urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--escena", default="http://127.0.0.1:8300/herramientas/video/escena.html")
ap.add_argument("--cel", required=True); ap.add_argument("--pc", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--foto"); ap.add_argument("--wav"); ap.add_argument("--seg", type=float, default=6.5)
ap.add_argument("--zoom-cel", type=float, default=1.0); ap.add_argument("--zoom-pc", type=float, default=1.0)
ap.add_argument("--cita", default="«En la bomba P-101 hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado.»")
ap.add_argument("--corta", action="store_true", help="toma de prueba: tiempos reducidos")
ap.add_argument("--modo-prueba", action="store_true", help="la instancia de PC está en modo de prueba (sin claves): se dice en pantalla")
a = ap.parse_args()
out = Path(a.salida); (out / "cuadros").mkdir(parents=True, exist_ok=True)
K = 0.35 if a.corta else 1.0


def definir(base):
    """Define la contraseña de la instancia de la toma (al azar) y la devuelve."""
    clave = secrets.token_urlsafe(8)
    req = urllib.request.Request(base.replace("localhost", "127.0.0.1") + "/api/acceso/definir", data=json.dumps({"clave": clave}).encode(), headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req).read()
    return clave


async def main():
    clave_cel, clave_pc = definir(a.cel), definir(a.pc)
    marcas = {}
    async with async_playwright() as pw:
        args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--hide-scrollbars"]
        if a.wav:
            args.append("--use-file-for-fake-audio-capture=" + os.path.abspath(a.wav) + "%noloop")
        nav = await pw.chromium.launch(args=args)
        ctx = await nav.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1, locale="es-AR", timezone_id="America/Argentina/Buenos_Aires")
        pag = await ctx.new_page()
        errores = []
        pag.on("pageerror", lambda e: errores.append(str(e)))
        sin_senal = {"on": False}

        async def ruta(r):
            if sin_senal["on"] and r.request.url.startswith(a.cel):
                await r.abort("internetdisconnected")
            else:
                await r.continue_()
        await pag.route("**/*", ruta)
        await pag.goto(a.escena)
        await pag.evaluate("(z) => { document.documentElement.style.setProperty('--cw', Math.round(390 * z) + 'px'); document.documentElement.style.setProperty('--ch', Math.round(Math.min(1000, 844 * z)) + 'px'); }", a.zoom_cel)
        await pag.evaluate("([c, p]) => { document.getElementById('marco-cel').src = c; document.getElementById('marco-pc').src = p; }", [a.cel + "/", a.pc + "/pc.html"])
        cel = pag.frame_locator("#marco-cel"); pc = pag.frame_locator("#marco-pc"); bandeja = pc.frame_locator("#marco")
        fcel = None
        for _ in range(60):
            fcel = next((f for f in pag.frames if f.url.startswith(a.cel)), None)
            fpc = next((f for f in pag.frames if f.url.startswith(a.pc) and "pc.html" in f.url), None)
            if fcel and fpc: break
            await pag.wait_for_timeout(200)
        if a.zoom_cel != 1: await fcel.add_style_tag(content="html{zoom:%s}" % a.zoom_cel)
        if a.zoom_pc != 1: await fpc.add_style_tag(content="html{zoom:%s}" % a.zoom_pc)
        # ---- preparación (no se graba): el operador entra en el celular
        await cel.locator(".acc-campo").fill("martin@obsex.demo")
        await cel.locator(".acc-clave input").fill(clave_cel)
        await cel.locator(".acc-clave input").press("Enter")
        await cel.locator("#btn-salir").wait_for(state="visible", timeout=10000)
        await pc.locator(".acc-clave input").wait_for(state="visible", timeout=10000)
        await pag.wait_for_timeout(1500)
        # sin señal para el celular
        sin_senal["on"] = True
        await fcel.evaluate("window.dispatchEvent(new Event('offline'))")
        await cel.locator("#red.off").wait_for(timeout=5000)

        # ---- grabación de pantalla
        cdp = await ctx.new_cdp_session(pag)
        cuadros = []

        async def cuadro(ev):
            n = len(cuadros)
            cuadros.append(ev["metadata"]["timestamp"])
            (out / "cuadros" / ("c%06d.jpg" % n)).write_bytes(base64.b64decode(ev["data"]))
            try: await cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception: pass
        cdp.on("Page.screencastFrame", lambda ev: asyncio.ensure_future(cuadro(ev)))

        async def esperar(ms): await pag.wait_for_timeout(int(ms * K))
        def marca(nombre): marcas[nombre] = time.time()

        async def apuntar(loc, toque=True, pausa=650):
            await loc.scroll_into_view_if_needed()
            b = await loc.bounding_box()
            await pag.evaluate("([x, y]) => puntero(x, y)", [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2])
            await esperar(pausa + 250)
            if toque: await pag.evaluate("toque()")
            await esperar(180)

        if a.modo_prueba:
            await pag.evaluate("document.getElementById('nota-datos').textContent = 'Video grabado en modo de prueba: la ficha en pantalla sale de reglas simples, no del modelo. Relatos, personas y equipos ficticios.'")
        await pag.evaluate("mostrar('portada')")
        await pag.wait_for_timeout(400)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 93, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        marca("inicio")
        await esperar(4200)
        await pag.evaluate("mostrar('problema')"); marca("problema")
        await esperar(6000)

        # ---- paso 1
        await pag.evaluate("([c]) => celular(1, 'Graba sin señal', 'Martín toca Grabar y lo cuenta como lo diría por radio. Queda guardado en el celular.', c)", [a.cita]); marca("paso1")
        await esperar(2400)
        await apuntar(cel.locator("#btn-grabar"))
        await cel.locator("#btn-grabar").click(); marca("graba")
        await pag.wait_for_timeout(int(a.seg * 1000) if not a.corta else 2500)
        await pag.evaluate("toque()")
        await cel.locator("#btn-grabar").click(); marca("fin_graba")
        await cel.locator("#vista-listo").wait_for(state="visible", timeout=8000)
        await pag.evaluate("puntero(960, 1200, false)")
        await esperar(1200)
        if a.foto:
            await cel.locator("#foto").set_input_files(a.foto)
            await cel.locator("#miniatura").wait_for(state="visible", timeout=8000)
            await esperar(1300)
        await apuntar(cel.locator("#btn-enviar"))
        await cel.locator("#btn-enviar").click(); marca("guarda")
        await cel.locator(".reg").first.wait_for(timeout=8000)
        await pag.evaluate("puntero(960, 1200, false)")
        await esperar(500)
        await fcel.evaluate("document.querySelector('.titulo-lista').scrollIntoView({behavior: 'smooth', block: 'center'})")
        await esperar(3000)

        # ---- paso 2
        await pag.evaluate("celular(2, 'Se envía solo', 'Cuando vuelve la señal, el registro sale sin que nadie haga nada más.', '')"); marca("paso2")
        await fcel.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await esperar(1500)
        sin_senal["on"] = False
        await fcel.evaluate("window.dispatchEvent(new Event('online'))"); marca("senal")
        await cel.locator("#red.on").wait_for(timeout=8000)
        await esperar(1600)
        await fcel.evaluate("document.querySelector('.titulo-lista').scrollIntoView({behavior: 'smooth', block: 'center'})")
        await esperar(3200)

        # ---- acceso del referente
        await pag.evaluate("pc(0, 'Solo personal habilitado', 'El referente de HSE entra con su correo laboral y su contraseña.')"); marca("acceso")
        await esperar(1900)
        campo = pc.locator(".acc-clave input")
        await campo.click()
        for ch in clave_pc:
            await campo.press_sequentially(ch); await pag.wait_for_timeout(70)
        await esperar(450)
        await campo.press("Enter")
        await bandeja.locator(".item").first.wait_for(timeout=15000)
        await esperar(900)

        # ---- paso 3
        txt3 = ("En vivo, ElevenLabs transcribe y Claude arma la ficha. Este video se grabó en modo de prueba, sin las claves." if a.modo_prueba
                else "ElevenLabs pasa la voz a texto. Claude arma la ficha: tarea, lugar, condición y prioridad sugerida.")
        await pag.evaluate("(t) => pc(3, 'La IA lo ordena', t)", txt3); marca("paso3")
        await esperar(1500)
        await apuntar(bandeja.locator(".item").first)
        await bandeja.locator(".item").first.click()
        await bandeja.locator("#f-resumen").wait_for(timeout=10000)
        await pag.evaluate("puntero(1500, 620, false)")
        await esperar(1500)
        await pag.evaluate("acercar(true)"); marca("cerca")      # la cámara se acerca a la ficha
        await esperar(5200)
        fban = next((f for f in pag.frames if "revisor.html" in f.url), None)
        await fban.evaluate("window.scrollBy({top: 300, behavior: 'smooth'})")
        await esperar(4300)
        await fban.evaluate("window.scrollBy({top: 300, behavior: 'smooth'})")
        await esperar(3600)
        await pag.evaluate("acercar(false)")
        await esperar(1400)

        # ---- paso 4
        await pag.evaluate("pc(4, 'Decide una persona', 'El referente lee, corrige si hace falta y aprueba. Nada queda aprobado sin una persona.')"); marca("paso4")
        await esperar(1500)
        aprobar = bandeja.locator(".rev-acciones .primario")
        await apuntar(aprobar)
        await aprobar.click(); marca("aprueba")
        await esperar(1700)
        await pag.evaluate("puntero(1500, 620, false)")
        try:
            await bandeja.locator('#tabs button[data-f="aprobadas"]').click(timeout=3000)
        except Exception: pass
        await esperar(2600)

        # ---- cierre
        await pag.evaluate("mostrar('cierre')"); marca("cierre")
        await esperar(6500)
        await cdp.send("Page.stopScreencast")
        await pag.wait_for_timeout(500)
        marca("fin")
        (out / "tiempos.json").write_text(json.dumps({"cuadros": cuadros, "marcas": marcas, "errores": errores}), encoding="utf-8")
        print("cuadros:", len(cuadros), "| duración:", round(cuadros[-1] - cuadros[0], 1), "s | errores JS:", errores[:3])
        await nav.close()

asyncio.run(main())

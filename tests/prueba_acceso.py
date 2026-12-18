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


def listo_para_escribir(p):
    """acceso.js pone el foco en un campo 60 ms después de abrir el ingreso. Si eso cae en medio de un fill(), el texto va a
    parar a otro campo: antes de escribir, esperar a que el foco ya esté puesto."""
    esperar(lambda: p.evaluate("!!document.activeElement.closest('.acc') && document.activeElement.tagName === 'INPUT'"))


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

# --- S3 (H3): PIN del revisor, antes de definir la contraseña ---------------------------------------------------------
# obsex_pc.py genera un PIN si no hay contraseña. Se lee desde esta computadora, como lo ve la persona en la ventana.

def pedir_h3(metodo, ruta, cuerpo=None, cab=None, ctype="application/json"):
    """Como pedir(), con método y Content-Type elegidos; devuelve también las cabeceras de la respuesta."""
    datos = cuerpo if isinstance(cuerpo, bytes) else (json.dumps(cuerpo).encode() if cuerpo is not None else None)
    req = urllib.request.Request(base + ruta, data=datos, method=metodo, headers={"Content-Type": ctype, **(cab or {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def alta_h3(texto, foto_png=None):
    """Alta sin sesión (regla 4), con foto opcional, y espera a que termine de procesarse."""
    rid = str(uuid.uuid4())
    borde = uuid.uuid4().hex
    partes = [f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
              for k, v in {"id": rid, "creado": "2026-12-10T10:00:00Z", "texto": texto}.items()]
    if foto_png:
        partes.append((f'--{borde}\r\nContent-Disposition: form-data; name="foto"; filename="f.png"\r\n'
                       "Content-Type: image/png\r\n\r\n").encode() + foto_png + b"\r\n")
    partes.append(f"--{borde}--\r\n".encode())
    st, _, _ = pedir_h3("POST", "/api/registros", b"".join(partes), ctype=f"multipart/form-data; boundary={borde}")
    esperar(lambda: json.loads(pedir_h3("GET", "/api/registros/" + rid)[1])["estado"] in ("listo", "a_mano"), 20)
    return rid, st


PNG_H3 = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
          b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")

print("PIN del revisor (S3), antes de definir la contraseña")
st, pc_e = pedir("/api/pc/estado")
pin_h3 = (pc_e or {}).get("pin") or ""
chequeo("sin contraseña, la aplicación generó un PIN", st == 200 and len(pin_h3) == 6, st)
rid_pin, st = alta_h3("Hay una pérdida de aceite en la bomba P-101, prueba del PIN.", PNG_H3)
chequeo("enviar un registro sigue sin pedir PIN ni sesión", st == 201, st)
AFUERA = {"cf-connecting-ip": "203.0.113.40"}
st, _, _ = pedir_h3("GET", "/api/bandeja", cab=AFUERA)
chequeo("desde afuera, sin PIN, la bandeja responde 401", st == 401, st)
st, _, _ = pedir_h3("GET", "/api/bandeja?pin=" + pin_h3, cab=AFUERA)
chequeo("el PIN en la dirección (?pin=) se rechaza", st == 401, st)
st, _, _ = pedir_h3("GET", "/api/registros/" + rid_pin + "/foto?pin=" + pin_h3, cab=AFUERA)
chequeo("también para la foto", st == 401, st)
st, _, _ = pedir_h3("GET", "/api/bandeja", cab={**AFUERA, "X-Pin": pin_h3})
chequeo("con el PIN en la cabecera X-Pin, la bandeja responde", st == 200, st)
mal = str((int(pin_h3) + 1) % 900000 + 100000) if pin_h3 else "000000"
ATACANTE = {"cf-connecting-ip": "203.0.113.66"}
cods = [pedir_h3("GET", "/api/bandeja", cab={**ATACANTE, "X-Pin": mal})[0] for _ in range(6)]
chequeo("cinco PIN equivocados dan 401 y el sexto queda bloqueado (429)", cods[:5] == [401] * 5 and cods[5] == 429, cods)
st, _, _ = pedir_h3("GET", "/api/bandeja", cab={**ATACANTE, "X-Pin": pin_h3})
chequeo("bloqueado, ni el PIN correcto pasa", st == 429, st)
st, _, _ = pedir_h3("GET", "/api/bandeja", cab={**AFUERA, "X-Pin": pin_h3})
chequeo("el bloqueo es de ese origen: otro sigue entrando", st == 200, st)
st, _, h = pedir_h3("POST", "/api/acceso/pin", cab={**AFUERA, "X-Pin": pin_h3})
galleta = (h.get("Set-Cookie") or "") if h else ""
chequeo("el PIN se cambia por un pase en una cookie HttpOnly que no contiene el PIN",
        st == 200 and galleta.startswith("obsex_pin=") and "httponly" in galleta.lower() and pin_h3 not in galleta, (st, galleta[:40]))
pase = galleta.split(";")[0]
st, cuerpo_foto, hf = pedir_h3("GET", "/api/registros/" + rid_pin + "/foto", cab={**AFUERA, "Cookie": pase})
chequeo("con el pase, la foto se abre sin PIN en la dirección", st == 200 and cuerpo_foto == PNG_H3 and "nosniff" in (hf.get("X-Content-Type-Options") or ""), st)
st, _, _ = pedir_h3("GET", "/api/export.csv?filtro=todas", cab={**AFUERA, "Cookie": "obsex_pin=inventado"})
chequeo("un pase inventado no sirve", st == 401, st)

with sync_playwright() as pw:
    nav = pw.chromium.launch()
    errores_pin = []
    ctx_pin = nav.new_context(viewport={"width": 1280, "height": 860}, extra_http_headers={"cf-connecting-ip": "203.0.113.41"})
    rev = ctx_pin.new_page()
    rev.on("pageerror", lambda er: errores_pin.append(str(er)))
    rev.goto(base + "/revisor.html")
    chequeo("en el navegador, desde afuera, la bandeja pide el PIN", esperar(lambda: rev.is_visible("#pin-caja")) is not None)
    rev.fill("#pin", mal)
    rev.click("#pin-ok")
    chequeo("con un PIN equivocado avisa y no abre", esperar(lambda: rev.is_visible("#pin-error") and rev.is_visible("#pin-caja")) is not None)
    rev.fill("#pin", pin_h3)
    rev.click("#pin-ok")
    chequeo("con el PIN bueno abre la bandeja", esperar(lambda: rev.locator(".item").count() >= 1) is not None)
    n_foto = esperar(lambda: [i for i in range(rev.locator(".item").count()) if "foto" in rev.locator(".item").nth(i).inner_text()] or None, 8)
    if n_foto:
        rev.locator(".item").nth(n_foto[0]).click()
        ok_foto = esperar(lambda: rev.evaluate("(() => { const i = document.querySelector('#detalle img.foto'); return !!(i && i.complete && i.naturalWidth > 0); })()"), 8)
        chequeo("la foto se ve en el detalle con el pase", ok_foto is not None)
        src = rev.evaluate("document.querySelector('#detalle img.foto') ? document.querySelector('#detalle img.foto').src : ''")
        chequeo("y su dirección no lleva el PIN", src and "pin" not in src.lower(), src)
    else:
        chequeo("hay un registro con foto en la bandeja", False)
    href = rev.get_attribute("#exportar", "href") or ""
    chequeo("el enlace del CSV no lleva el PIN", "pin" not in href.lower(), href)
    r = rev.request.get(base + href)
    chequeo("y el CSV se descarga con el pase", r.ok and r.text().lstrip(chr(0xFEFF)).startswith("registro_id;"), (r.status, r.text()[:60]))
    chequeo("la cookie del pase no guarda el PIN", all(ck["value"] != pin_h3 for ck in ctx_pin.cookies() if ck["name"] == "obsex_pin")
            and any(ck["name"] == "obsex_pin" and ck["httpOnly"] for ck in ctx_pin.cookies()))
    chequeo("sin errores de JavaScript en la bandeja con PIN", not errores_pin, errores_pin)
    nav.close()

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
    listo_para_escribir(pag)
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

    print("La firma del revisor sale de la sesión (S5)")
    rid_s5, _ = alta_h3("Hay una pérdida de aceite en el pad 3, prueba de la firma del revisor.")
    sesion_h3 = {"Authorization": "Bearer " + tok.get("token", "")}
    st, _, _ = pedir_h3("PUT", f"/api/observaciones/{rid_s5}/0", {"accion": "aprobar", "revisor": "Otra Persona"}, sesion_h3)
    st2, det_s5, _ = pedir_h3("GET", f"/api/observaciones/{rid_s5}/0", cab=sesion_h3)
    firma = json.loads(det_s5).get("revisor") if st2 == 200 else None
    chequeo("aprobar guarda el correo de la sesión aunque el cuerpo diga otro nombre", st == 200 and firma == "hse@obsex.demo", (st, firma))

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
    tema_pc = "document.documentElement.dataset.tema || 'sol'"
    marco.locator("[data-boton-tema]").click()
    chequeo("al pasar la bandeja a noche, la ventana de PC acompaña", esperar(lambda: pag.evaluate(tema_pc) == "noche") is not None, pag.evaluate(tema_pc))
    marco.locator("[data-boton-tema]").click()
    chequeo("y vuelve a sol junto con ella", esperar(lambda: pag.evaluate(tema_pc) == "sol") is not None, pag.evaluate(tema_pc))
    pag.click('#pc-nav button[data-v="equipos"]')
    chequeo("la pantalla de equipos abre sin pedir nada más", esperar(lambda: marco.locator(".etiqueta-qr").count() >= 5) is not None)

    print("En el celular")
    cel = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, extra_http_headers=REMOTO)
    pc2 = cel.new_page()
    pc2.on("pageerror", lambda er: errores.append(str(er)))
    pc2.goto(base + "/")
    chequeo("pide iniciar sesión, sin mostrar correos", esperar(lambda: pc2.locator(".acc").count() == 1 and pc2.input_value(".acc-campo") == "") is not None and "obsex.demo" not in pc2.inner_text(".acc"))
    foto(pc2, "acceso_4_celular_ingreso.png")
    listo_para_escribir(pc2)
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
    listo_para_escribir(pc2)
    pc2.fill(".acc-campo", "martin@obsex.demo")
    pc2.fill('.acc-clave input', clave)
    pc2.keyboard.press("Enter")
    chequeo("y no lo deja pasar con la del operador", esperar(lambda: "correo de revisor" in pc2.inner_text(".acc-msj")) is not None, pc2.inner_text(".acc-msj"))

    print("Registrar sin entrar (regla 4)")
    se = nav.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, extra_http_headers=REMOTO)
    ps = se.new_page()
    ps.on("pageerror", lambda er: errores.append(str(er)))
    ps.goto(base + "/")
    ps.evaluate("localStorage.setItem('obsex.nombre', 'Persona anterior')")   # quedó de otra sesión en este celular
    ps.reload()
    sin_entrar = ps.locator(".acc button", has_text="Registrar sin entrar")
    chequeo("la pantalla de ingreso ofrece 'Registrar sin entrar'", esperar(lambda: sin_entrar.count() == 1) is not None)
    chequeo("y la barra de peligro sigue visible encima del ingreso", ps.is_visible(".peligro"))
    foto(ps, "acceso_6_registrar_sin_entrar.png")
    rev_se = se.new_page()
    rev_se.on("pageerror", lambda er: errores.append(str(er)))
    rev_se.goto(base + "/revisor.html")
    chequeo("el panel del revisor no ofrece registrar sin entrar",
            esperar(lambda: rev_se.locator(".acc").count() == 1) is not None and rev_se.locator(".acc button", has_text="Registrar sin entrar").count() == 0)
    rev_se.close()
    sin_entrar.click()
    chequeo("al elegirlo queda la pantalla de captura", esperar(lambda: ps.locator(".acc").count() == 0 and ps.is_visible("#captura")) is not None)
    chequeo("no pide nombre y ofrece 'Entrar'", ps.is_hidden("#fila-nombre") and ps.is_visible("#btn-entrar") and ps.is_hidden("#btn-salir"))
    chequeo("no usa el nombre que había quedado guardado", ps.inner_text("#saludo") == "Hola", ps.inner_text("#saludo"))
    ps.reload()
    chequeo("al recargar no vuelve a pedir el ingreso", esperar(lambda: ps.is_visible("#btn-entrar") and ps.locator(".acc").count() == 0) is not None)
    foto(ps, "acceso_7_sin_entrar_captura.png")
    # se guarda con el envío cortado, alguien entra en el mismo celular y recién ahí sale
    ps.route("**/api/registros", lambda r: r.abort() if r.request.method == "POST" else r.continue_())
    if ps.is_visible("#btn-escribir"):
        ps.click("#btn-escribir")
    ps.fill("#texto", "Registro sin entrar: pérdida de aceite en la bomba.")
    ps.click("#btn-enviar")
    chequeo("se guarda en el celular sin haber entrado", esperar(lambda: ps.locator(".reg").count() == 1) is not None)
    ps.click("#btn-entrar")
    chequeo("'Entrar' vuelve a mostrar el ingreso", esperar(lambda: ps.locator(".acc").count() == 1) is not None)
    listo_para_escribir(ps)
    ps.fill(".acc-campo", "martin@obsex.demo")
    ps.fill('.acc-clave input', clave)
    ps.keyboard.press("Enter")
    chequeo("después puede entrar", esperar(lambda: ps.locator(".acc").count() == 0 and ps.inner_text("#saludo") == "Hola, Martín") is not None, ps.inner_text("#saludo"))
    ps.unroute("**/api/registros")
    ps.click("#btn-sync")

    def sin_firma():
        _, b = pedir("/api/bandeja?filtro=todas", cab={"Authorization": "Bearer " + tok.get("token", "")})
        return [i for i in b.get("items", []) if "Registro sin entrar" in (i.get("resumen") or "")]
    llego = esperar(sin_firma, 25)
    chequeo("lo registrado sin entrar llega al servidor", bool(llego))
    chequeo("y queda sin firma, aunque después se haya entrado en el celular", bool(llego) and not llego[0].get("reportante"), llego and llego[0].get("reportante"))
    se.close()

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

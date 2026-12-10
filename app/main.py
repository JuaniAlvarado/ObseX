"""ObseX: registro de condiciones observadas en campo (HSE).

Una sola aplicación: sirve la página del celular, la del revisor, la de equipos y la API, con SQLite.
Arranque:  python iniciar.py      (o: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000)
"""
import hmac
import re
import subprocess
import sys
import threading
import ipaddress
from contextlib import asynccontextmanager
from urllib.parse import urlparse, urlsplit

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import acceso, config
from .bd import esquema as bd_esquema
from . import pc as pc_app
from .servicios import archivos, equipos, procesamiento, registros, revision
from .servicios.exportar import csv_observaciones
from .servicios.errores import Rechazo



def _leer_version():
    """La versión sale del archivo VERSION de la raíz: es la misma que usan el lanzador y las Releases."""
    try:
        return (config.RAIZ / "VERSION").read_text(encoding="utf-8").strip() or "desconocida"
    except OSError:
        return "desconocida"


VERSION = _leer_version()
ID_OK = re.compile(r"^[0-9a-fA-F-]{8,64}$")

bd_esquema.iniciar()


@asynccontextmanager
async def _ciclo(_app):
    """Al arrancar retoma lo que quedó a medio procesar (corte de luz, cierre de la ventana)."""
    pendientes = procesamiento.pendientes_al_arrancar()
    if pendientes:
        threading.Thread(target=procesamiento.retomar, args=(pendientes,), name="obsex-retomar", daemon=True).start()
    yield


app = FastAPI(title="ObseX", version=VERSION, lifespan=_ciclo)

# Permite que una interfaz servida desde otra dirección (por ejemplo, la hecha en v0 y publicada en Vercel)
# llame a esta API. Para la demostración se acepta cualquier origen; para un piloto, poner la lista en
# ORIGENES_PERMITIDOS (separados por coma).
_origenes = [o.strip() for o in config.clave("ORIGENES_PERMITIDOS").split(",") if o.strip()] or ["*"]
app.add_middleware(CORSMiddleware, allow_origins=_origenes, allow_methods=["*"], allow_headers=["*"])


_LOCALES_HOST = ("localhost", "127.0.0.1", "::1")
DOMINIO_TUNEL_RAPIDO = ".trycloudflare.com"


def _host_permitido(host):
    """Hosts que se aceptan: esta computadora, cualquier IP escrita como número (la de la red local con --red),
    el túnel rápido de cloudflared (*.trycloudflare.com, que reenvía el Host público) y el de URL_PUBLICA.
    Un nombre ajeno se rechaza: es lo que usa un ataque de DNS rebinding contra 127.0.0.1."""
    if not host:
        return True                       # HTTP/1.0 sin Host: no lo manda un navegador, no sirve para rebinding
    try:
        nombre = (urlsplit("//" + host).hostname or "").rstrip(".").lower()
    except ValueError:
        return False
    if not nombre:
        return False
    if nombre in _LOCALES_HOST or nombre.endswith(".localhost"):
        return True
    try:
        ipaddress.ip_address(nombre)
        return True
    except ValueError:
        pass
    if nombre.endswith(DOMINIO_TUNEL_RAPIDO):
        return True
    publica = (urlsplit(config.url_publica()).hostname or "").lower() if config.url_publica() else ""
    return bool(publica) and nombre == publica


@app.middleware("http")
async def validar_host(request: Request, call_next):
    if not _host_permitido(request.headers.get("host", "")):
        return JSONResponse({"detail": "Host no permitido"}, status_code=400)
    return await call_next(request)


@app.middleware("http")
async def sin_cache(request: Request, call_next):
    resp = await call_next(request)
    if not request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.exception_handler(Rechazo)
async def rechazo(_request: Request, e: Rechazo):
    """Un servicio rechazó el pedido: la misma respuesta que daba HTTPException."""
    return JSONResponse({"detail": e.detalle}, status_code=e.codigo)


# ------------------------------------------------------------------ utilidades

_LOCALES = ("127.0.0.1", "::1", "localhost")


def _es_local(request: Request):
    """True si el pedido viene de esta misma computadora: no de la red, no por el túnel
    (que agrega sus cabeceras) y no desde una página de otro sitio abierta en el navegador."""
    cli = request.client.host if request.client else ""
    if cli not in _LOCALES:
        return False
    h = request.headers
    if h.get("cf-connecting-ip") or h.get("x-forwarded-for") or h.get("forwarded") or h.get("x-real-ip"):
        return False
    origen = h.get("origin")
    if origen and (urlparse(origen).hostname or "") not in _LOCALES:
        return False
    return True


def _token(request: Request):
    aut = request.headers.get("authorization") or ""
    if aut.lower().startswith("bearer "):
        return aut[7:].strip()
    return request.cookies.get("obsex_sesion") or ""


def _sesion(request: Request):
    """La sesión iniciada (correo, nombre, rol) o None."""
    return acceso.sesion(_token(request))


COOKIE_PIN = "obsex_pin"


def _comprobar_pin(request: Request, pin, aceptar_pase=True):
    """PIN del revisor: solo en la cabecera X-Pin (nunca en la dirección) o con el pase de la cookie.
    Cinco PIN equivocados seguidos bloquean ese origen 30 segundos: el sexto ya no se compara."""
    origen = "pin:" + _origen(request)
    espera = acceso.bloqueado(origen)
    if espera:
        raise HTTPException(429, f"Demasiados intentos. Probá de nuevo en {espera} segundos.")
    if aceptar_pase and acceso.pase_ok(request.cookies.get(COOKIE_PIN), pin):
        return
    dado = request.headers.get("x-pin") or ""
    if dado and hmac.compare_digest(dado.encode("utf-8"), pin.encode("utf-8")):
        acceso.olvidar_fallos(origen)
        return
    if dado:                              # sin PIN no cuenta como intento: la página lo pide antes de mandarlo
        acceso.registrar_fallo(origen)
    raise HTTPException(401, "PIN incorrecto")


def exigir_pin(request: Request):
    """Todo lo del revisor. Con el inicio de sesión configurado hace falta una sesión de revisor.
    Sin configurar, vale lo anterior: abre directo desde esta computadora y pide PIN desde afuera."""
    if acceso.configurado():
        s = _sesion(request)
        if s and s["rol"] == "revisor":
            return
        raise HTTPException(401, "Hace falta iniciar sesión como revisor")
    pin = config.clave("PIN_REVISOR")
    if not pin or _es_local(request):
        return
    _comprobar_pin(request, pin)


NOSNIFF = {"X-Content-Type-Options": "nosniff"}


# ------------------------------------------------------------------ API pública (celular)

@app.get("/api/estado")
def estado(request: Request):
    return {
        "ok": True, "version": VERSION,
        "modo_estructura": config.modo_estructura(),
        "modo_transcripcion": config.modo_transcripcion(),
        "modelo": config.modelo_anthropic() if config.modo_estructura() == "real" else None,
        "stt_modelo": config.modelo_stt() if config.modo_transcripcion() == "real" else None,
        "requiere_pin": (not acceso.configurado()) and bool(config.clave("PIN_REVISOR")) and not _es_local(request),
        "requiere_sesion": acceso.configurado(),
        "url_publica": config.url_publica() or None,
        **registros.contadores(),
    }


@app.post("/api/registros")
async def crear_registro(request: Request, bg: BackgroundTasks, id: str = Form(...), creado: str = Form(""),
                         reportante: str = Form(""), texto: str = Form(""), equipo: str = Form(""),
                         audio: UploadFile | None = File(None), foto: UploadFile | None = File(None)):
    if not ID_OK.match(id):
        raise HTTPException(400, "id inválido")
    quien = _sesion(request)
    if quien:
        reportante = quien["nombre"]          # con sesión, el registro queda a nombre de quien la inició
    audio_datos = await audio.read() if audio is not None else b""
    foto_datos = await foto.read() if foto is not None else b""
    audio_tipo = audio.content_type if audio is not None else None
    resp, nuevo = registros.recibir(id, creado, reportante, texto, audio_datos, audio_tipo, foto_datos, equipo)
    if not nuevo:
        return resp
    bg.add_task(procesamiento.procesar_seguro, id)
    return JSONResponse(resp, status_code=201)


@app.get("/api/registros/{rid}")
def ver_registro(rid: str):
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    return registros.ver(rid)


@app.post("/api/registros/{rid}/respuesta")
async def responder(rid: str, bg: BackgroundTasks, resp_id: str = Form(""), texto: str = Form(""),
                    audio: UploadFile | None = File(None)):
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    audio_datos = await audio.read() if audio is not None else b""
    audio_tipo = audio.content_type if audio is not None else None
    resp, nueva = registros.responder(rid, texto, audio_datos, audio_tipo)
    if not nueva:
        return resp
    bg.add_task(procesamiento.reprocesar_seguro, rid)
    return JSONResponse(resp, status_code=201)


# ------------------------------------------------------------------ inicio de sesión

def _origen(request: Request):
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")


def _respuesta_sesion(request: Request, token, usuario):
    resp = JSONResponse({"ok": True, "token": token, "email": usuario["email"], "nombre": usuario["nombre"], "rol": usuario["rol"]})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie("obsex_sesion", token, max_age=acceso.DURACION_S, httponly=True, samesite="lax", secure=seguro, path="/")
    return resp


@app.get("/api/acceso/estado")
def acceso_estado(request: Request):
    s = _sesion(request)
    local = _es_local(request)
    out = {"configurado": acceso.configurado(), "puede_configurar": local and not acceso.configurado(),
           "sesion": {"email": s["email"], "nombre": s["nombre"], "rol": s["rol"]} if s else None}
    if local:   # la lista de correos habilitados solo se muestra en la propia computadora
        out["usuarios"] = list(acceso.usuarios().values())
    return out


@app.post("/api/acceso/definir")
async def acceso_definir(request: Request):
    """Primera vez: define la contraseña de acceso. Solo desde la propia computadora."""
    _solo_local(request)
    if acceso.configurado():
        s = _sesion(request)
        if not s or s["rol"] != "revisor":
            raise HTTPException(401, "Para cambiar la contraseña hay que iniciar sesión como revisor")
    cuerpo = await request.json()
    clave = str(cuerpo.get("clave") or "")
    if len(clave) < 6:
        raise HTTPException(400, "La contraseña tiene que tener al menos 6 caracteres")
    acceso.definir(clave)
    revisores = [u for u in acceso.usuarios().values() if u["rol"] == "revisor"] or list(acceso.usuarios().values())
    if not revisores:
        raise HTTPException(500, "No hay correos habilitados (USUARIOS en el archivo .env)")
    return _respuesta_sesion(request, acceso.abrir_sesion(revisores[0]), revisores[0])


@app.post("/api/acceso/entrar")
async def acceso_entrar(request: Request):
    if not acceso.configurado():
        raise HTTPException(409, "El inicio de sesión todavía no está configurado en esta instalación")
    origen = _origen(request)
    espera = acceso.bloqueado(origen)
    if espera:
        raise HTTPException(429, f"Demasiados intentos. Probá de nuevo en {espera} segundos.")
    cuerpo = await request.json()
    token, usuario = acceso.entrar(str(cuerpo.get("email") or ""), str(cuerpo.get("clave") or ""), origen)
    if not token:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    return _respuesta_sesion(request, token, usuario)


@app.post("/api/acceso/pin")
def acceso_pin(request: Request):
    """Cambia el PIN (cabecera X-Pin) por un pase de 2 horas en una cookie, para abrir audio, foto y CSV
    sin poner el PIN en la dirección."""
    if acceso.configurado():
        raise HTTPException(409, "Esta instalación usa inicio de sesión, no PIN")
    pin = config.clave("PIN_REVISOR")
    if not pin or _es_local(request):
        return {"ok": True, "pase": False}
    _comprobar_pin(request, pin, aceptar_pase=False)
    resp = JSONResponse({"ok": True, "pase": True, "dura_s": acceso.DURACION_PASE_S})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie(COOKIE_PIN, acceso.abrir_pase(pin), max_age=acceso.DURACION_PASE_S, httponly=True,
                    samesite="strict", secure=seguro, path="/api/")
    return resp


@app.post("/api/acceso/salir")
def acceso_salir(request: Request):
    acceso.salir(_token(request))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("obsex_sesion", path="/")
    return resp


# ------------------------------------------------------------------ equipos y QR

@app.get("/api/equipos")
def listar_equipos():
    return {"equipos": equipos.listar()}


@app.post("/api/equipos")
async def guardar_equipo(request: Request):
    """Alta o corrección de un equipo (con PIN si está configurado)."""
    exigir_pin(request)
    cuerpo = await request.json()
    return {"ok": True, "codigo": equipos.guardar(cuerpo)}


@app.get("/api/equipos/{codigo}/informe")
def informe_equipo(codigo: str):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese equipo. Sin nombres de personas."""
    return equipos.informe(codigo)


# ------------------------------------------------------------------ API del revisor

@app.get("/api/bandeja")
def bandeja(request: Request, filtro: str = "pendientes"):
    exigir_pin(request)
    return revision.bandeja(filtro)


@app.get("/api/observaciones/{rid}/{idx}")
def detalle(request: Request, rid: str, idx: int):
    exigir_pin(request)
    return revision.detalle(rid, idx)


@app.put("/api/observaciones/{rid}/{idx}")
async def revisar(request: Request, rid: str, idx: int):
    exigir_pin(request)
    cuerpo = await request.json()
    return revision.revisar(rid, idx, cuerpo, _sesion(request))


@app.post("/api/registros/{rid}/reintentar")
def reintentar(request: Request, rid: str, bg: BackgroundTasks):
    """Botón Reintentar del revisor: vuelve a ordenar un registro que quedó 'a mano' por una falla del servicio.
    Idempotente: si ya se está procesando o ya quedó listo, no lanza otro proceso. Si una persona ya revisó
    la observación, no la pisa (regla 2) y responde 409."""
    exigir_pin(request)
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    resp, previo = revision.pedir_reintento(rid)
    if previo is None:
        return resp
    bg.add_task(procesamiento.reintentar_proceso, rid, *previo)
    return JSONResponse(resp, status_code=202)


@app.get("/api/registros/{rid}/audio")
def ver_audio(request: Request, rid: str):
    exigir_pin(request)
    ruta, tipo = archivos.audio_del_registro(rid)
    return FileResponse(ruta, media_type=tipo, headers=NOSNIFF)


@app.get("/api/registros/{rid}/foto")
def ver_foto(request: Request, rid: str):
    exigir_pin(request)
    ruta, tipo = archivos.foto_del_registro(rid)
    return FileResponse(ruta, media_type=tipo, headers=NOSNIFF)


@app.get("/api/export.csv")
def exportar(request: Request, filtro: str = "aprobadas"):
    exigir_pin(request)
    return Response(csv_observaciones(filtro), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="observaciones.csv"'})


# ------------------------------------------------------------------ aplicación de PC (solo desde esta computadora)

def _solo_local(request: Request):
    if not _es_local(request):
        raise HTTPException(403, "Solo desde esta computadora")


@app.get("/api/pc/estado")
def pc_estado(request: Request):
    _solo_local(request)
    e = pc_app.ESTADO
    return {
        "version": VERSION, "gestionado": e["gestionado"], "puerto": e.get("puerto"), "tunel": e["tunel"],
        "url_publica": config.url_publica() or None,
        "pin": config.clave("PIN_REVISOR") or None, "pin_generado": bool(e.get("pin_generado")),
        "carpeta": str(config.RAIZ), "archivo_claves": str(config.ruta_env()),
        "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion(),
        "modelo": config.modelo_anthropic(), "stt_modelo": config.modelo_stt(),
    }


@app.post("/api/pc/abrir-claves")
def pc_abrir_claves(request: Request):
    """Abre el archivo .env en el editor de texto de esta computadora, para pegar las claves."""
    _solo_local(request)
    ruta = config.asegurar_env()
    try:
        if sys.platform == "win32":
            subprocess.Popen(["notepad.exe", str(ruta)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-t", str(ruta)])
        else:
            subprocess.Popen(["xdg-open", str(ruta)])
    except OSError as e:
        raise HTTPException(500, f"No se pudo abrir el editor: {e}. El archivo es {ruta}")
    return {"ok": True, "archivo": str(ruta)}


@app.post("/api/pc/apagar")
def pc_apagar(request: Request):
    """Apaga la aplicación de PC (servidor, túnel y ventana)."""
    _solo_local(request)
    ev = pc_app.ESTADO.get("apagar")
    if ev is None:
        raise HTTPException(409, "Este servidor no se abrió como aplicación de PC: cerralo desde su consola.")
    ev.set()
    return {"ok": True}


@app.post("/api/pc/recargar-claves")
def pc_recargar_claves(request: Request):
    """Vuelve a leer las claves del .env sin reiniciar (reiniciar cambiaría la dirección del túnel)."""
    _solo_local(request)
    config.cargar_env(pisar=True)
    return {"ok": True, "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion()}


# ------------------------------------------------------------------ foto de fondo

@app.get("/portada.jpg")
def portada():
    ruta, tipo = archivos.portada()
    if not ruta:
        raise HTTPException(404, "Sin foto de fondo: se usa el dibujo")
    return FileResponse(ruta, media_type=tipo, headers={"Cache-Control": "no-cache"})


@app.post("/api/pc/portada")
async def pc_portada(request: Request):
    """Cambia la foto de fondo. Solo desde esta computadora (con sesión de revisor si el ingreso está activado)."""
    _solo_local(request)
    exigir_pin(request)
    datos = await request.body()
    return {"ok": True, "bytes": archivos.guardar_portada(datos)}


@app.delete("/api/pc/portada")
def pc_portada_quitar(request: Request):
    """Vuelve al dibujo propio."""
    _solo_local(request)
    exigir_pin(request)
    archivos.quitar_portada()
    return {"ok": True}


# ------------------------------------------------------------------ páginas

@app.get("/revisor")
def revisor_redir():
    return RedirectResponse("/revisor.html")


@app.get("/e/{codigo}")
def pagina_equipo(codigo: str):
    """Destino de los QR: la misma pantalla del celular, que lee el código de la dirección."""
    return FileResponse(config.ESTATICOS / "index.html", media_type="text/html")


app.mount("/", StaticFiles(directory=str(config.ESTATICOS), html=True), name="static")

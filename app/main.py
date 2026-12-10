"""ObseX: registro de condiciones observadas en campo (HSE).

Una sola aplicación: sirve la página del celular, la del revisor, la de equipos y la API, con SQLite.
Arranque:  python iniciar.py      (o: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000)
"""
import subprocess
import sys
import threading
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import config
from .bd import esquema as bd_esquema
from . import pc as pc_app
from .rutas import acceso as rutas_acceso, celular as rutas_celular, equipos as rutas_equipos
from .rutas.dependencias import ID_OK, exigir_pin, host_permitido, sesion, solo_local
from .servicios import archivos, procesamiento, revision
from .servicios.exportar import csv_observaciones
from .servicios.errores import Rechazo

bd_esquema.iniciar()


@asynccontextmanager
async def _ciclo(_app):
    """Al arrancar retoma lo que quedó a medio procesar (corte de luz, cierre de la ventana)."""
    pendientes = procesamiento.pendientes_al_arrancar()
    if pendientes:
        threading.Thread(target=procesamiento.retomar, args=(pendientes,), name="obsex-retomar", daemon=True).start()
    yield


app = FastAPI(title="ObseX", version=config.VERSION, lifespan=_ciclo)

# Permite que una interfaz servida desde otra dirección (por ejemplo, la hecha en v0 y publicada en Vercel)
# llame a esta API. Para la demostración se acepta cualquier origen; para un piloto, poner la lista en
# ORIGENES_PERMITIDOS (separados por coma).
_origenes = [o.strip() for o in config.clave("ORIGENES_PERMITIDOS").split(",") if o.strip()] or ["*"]
app.add_middleware(CORSMiddleware, allow_origins=_origenes, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def validar_host(request: Request, call_next):
    if not host_permitido(request.headers.get("host", "")):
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


NOSNIFF = {"X-Content-Type-Options": "nosniff"}


# ------------------------------------------------------------------ rutas del celular, del inicio de sesión y de equipos (app/rutas)

app.include_router(rutas_celular.router)
app.include_router(rutas_acceso.router)
app.include_router(rutas_equipos.router)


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
    return revision.revisar(rid, idx, cuerpo, sesion(request))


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

@app.get("/api/pc/estado")
def pc_estado(request: Request):
    solo_local(request)
    e = pc_app.ESTADO
    return {
        "version": config.VERSION, "gestionado": e["gestionado"], "puerto": e.get("puerto"), "tunel": e["tunel"],
        "url_publica": config.url_publica() or None,
        "pin": config.clave("PIN_REVISOR") or None, "pin_generado": bool(e.get("pin_generado")),
        "carpeta": str(config.RAIZ), "archivo_claves": str(config.ruta_env()),
        "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion(),
        "modelo": config.modelo_anthropic(), "stt_modelo": config.modelo_stt(),
    }


@app.post("/api/pc/abrir-claves")
def pc_abrir_claves(request: Request):
    """Abre el archivo .env en el editor de texto de esta computadora, para pegar las claves."""
    solo_local(request)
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
    solo_local(request)
    ev = pc_app.ESTADO.get("apagar")
    if ev is None:
        raise HTTPException(409, "Este servidor no se abrió como aplicación de PC: cerralo desde su consola.")
    ev.set()
    return {"ok": True}


@app.post("/api/pc/recargar-claves")
def pc_recargar_claves(request: Request):
    """Vuelve a leer las claves del .env sin reiniciar (reiniciar cambiaría la dirección del túnel)."""
    solo_local(request)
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
    solo_local(request)
    exigir_pin(request)
    datos = await request.body()
    return {"ok": True, "bytes": archivos.guardar_portada(datos)}


@app.delete("/api/pc/portada")
def pc_portada_quitar(request: Request):
    """Vuelve al dibujo propio."""
    solo_local(request)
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

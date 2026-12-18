"""Rutas del celular: el estado del servidor, el alta de un registro, lo que ve de cada uno y la respuesta a la repregunta.

Ninguna pide sesión (regla 4: capturar y enviar no puede depender de la red ni de una sesión). Si hay una sesión iniciada,
el registro queda a nombre de esa persona.
"""
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from .. import acceso, config
from ..servicios import procesamiento, registros
from .dependencias import ID_OK, es_local, sesion

router = APIRouter()


@router.get("/api/estado")
def estado(request: Request):
    return {
        "ok": True, "version": config.VERSION,
        "modo_estructura": config.modo_estructura(),
        "modo_transcripcion": config.modo_transcripcion(),
        "modelo": config.modelo_anthropic() if config.modo_estructura() == "real" else None,
        "stt_modelo": config.modelo_stt() if config.modo_transcripcion() == "real" else None,
        "requiere_pin": (not acceso.configurado()) and bool(config.clave("PIN_REVISOR")) and not es_local(request),
        "requiere_sesion": acceso.configurado(),
        "url_publica": config.url_publica() or None,
        **registros.contadores(),
    }


@router.post("/api/registros")
async def crear_registro(request: Request, bg: BackgroundTasks, id: str = Form(...), creado: str = Form(""),
                         reportante: str = Form(""), texto: str = Form(""), equipo: str = Form(""),
                         audio: UploadFile | None = File(None), foto: UploadFile | None = File(None)):
    if not ID_OK.match(id):
        raise HTTPException(400, "id inválido")
    quien = sesion(request)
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


@router.get("/api/registros/{rid}")
def ver_registro(rid: str):
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    return registros.ver(rid)


@router.post("/api/registros/{rid}/respuesta")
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

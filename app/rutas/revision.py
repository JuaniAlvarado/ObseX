"""Rutas del revisor: la bandeja, el detalle y la revisión de cada ficha, Reintentar, el audio y la foto, y el CSV.

Todas piden la sesión de revisor (o el PIN, si el ingreso no está configurado) con exigir_revisor al principio. La IA propone,
decide una persona (regla 2): la lógica está en app/servicios/revision.py.
"""
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from ..servicios import archivos, procesamiento, revision
from ..servicios.exportar import csv_observaciones
from .dependencias import ID_OK, exigir_revisor, sesion

router = APIRouter()

NOSNIFF = {"X-Content-Type-Options": "nosniff"}


@router.get("/api/bandeja")
def bandeja(request: Request, filtro: str = "pendientes"):
    exigir_revisor(request)
    return revision.bandeja(filtro)


@router.get("/api/observaciones/{rid}/{idx}")
def detalle(request: Request, rid: str, idx: int):
    exigir_revisor(request)
    return revision.detalle(rid, idx)


@router.put("/api/observaciones/{rid}/{idx}")
async def revisar(request: Request, rid: str, idx: int):
    exigir_revisor(request)
    cuerpo = await request.json()
    return revision.revisar(rid, idx, cuerpo, sesion(request))


@router.post("/api/registros/{rid}/reintentar")
def reintentar(request: Request, rid: str, bg: BackgroundTasks):
    """Botón Reintentar del revisor: vuelve a ordenar un registro que quedó 'a mano' por una falla del servicio.
    Idempotente: si ya se está procesando o ya quedó listo, no lanza otro proceso. Si una persona ya revisó
    la observación, no la pisa (regla 2) y responde 409."""
    exigir_revisor(request)
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    resp, previo = revision.pedir_reintento(rid)
    if previo is None:
        return resp
    bg.add_task(procesamiento.reintentar_proceso, rid, *previo)
    return JSONResponse(resp, status_code=202)


@router.get("/api/registros/{rid}/audio")
def ver_audio(request: Request, rid: str):
    exigir_revisor(request)
    ruta, tipo = archivos.audio_del_registro(rid)
    return FileResponse(ruta, media_type=tipo, headers=NOSNIFF)


@router.get("/api/registros/{rid}/foto")
def ver_foto(request: Request, rid: str):
    exigir_revisor(request)
    ruta, tipo = archivos.foto_del_registro(rid)
    return FileResponse(ruta, media_type=tipo, headers=NOSNIFF)


@router.get("/api/export.csv")
def exportar(request: Request, filtro: str = "aprobadas"):
    exigir_revisor(request)
    return Response(csv_observaciones(filtro), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="observaciones.csv"'})

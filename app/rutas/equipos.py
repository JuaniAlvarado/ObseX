"""Rutas de equipos y del QR. La lista y el informe son públicos: lo que se les sume lo ve cualquiera (ADR 0025).

Las rutas nuevas de estado crítico de equipo (ADR 0025, sección 8) van acá, con su lógica en app/servicios.
"""
from fastapi import APIRouter, Request

from ..servicios import equipos
from .dependencias import exigir_revisor

router = APIRouter()


@router.get("/api/equipos")
def listar_equipos():
    return {"equipos": equipos.listar()}


@router.post("/api/equipos")
async def guardar_equipo(request: Request):
    """Alta o corrección de un equipo (con PIN si está configurado)."""
    exigir_revisor(request)
    cuerpo = await request.json()
    return {"ok": True, "codigo": equipos.guardar(cuerpo)}


@router.get("/api/equipos/{codigo}/informe")
def informe_equipo(codigo: str):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese equipo. Sin nombres de personas."""
    return equipos.informe(codigo)

"""Rutas de equipos, vehículos y del QR. La lista y el informe son públicos: lo que se les sume lo ve cualquiera (ADR 0025).
El estado completo de cada activo (responsable, km, vencimientos) y el alta, la corrección y la baja piden revisor.
"""
from fastapi import APIRouter, Request

from ..servicios import equipos
from .dependencias import exigir_revisor

router = APIRouter()


@router.get("/api/equipos")
def listar_equipos(clase: str = ""):
    return {"equipos": equipos.listar(clase if clase in ("equipo", "vehiculo") else None)}


@router.post("/api/equipos")
async def guardar_equipo(request: Request):
    """Alta o corrección de un equipo o vehículo (con sesión de revisor, o PIN si está configurado)."""
    exigir_revisor(request)
    cuerpo = await request.json()
    return {"ok": True, "codigo": equipos.guardar(cuerpo)}


@router.delete("/api/equipos/{codigo}")
def borrar_equipo(request: Request, codigo: str):
    """Baja de un equipo o vehículo. Sus registros quedan, con el código."""
    exigir_revisor(request)
    return {"ok": True, "codigo": equipos.borrar(codigo)}


@router.get("/api/activos")
def estado_activos(request: Request, clase: str = ""):
    """Equipos o vehículos con todos sus datos, las fichas abiertas y los vencimientos (para las páginas de equipos y flota)."""
    exigir_revisor(request)
    return {"activos": equipos.estado_activos(clase if clase in ("equipo", "vehiculo") else None)}


@router.get("/api/equipos/{codigo}/informe")
def informe_equipo(codigo: str):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese equipo. Sin nombres de personas."""
    return equipos.informe(codigo)

"""Rutas de la aplicación de PC: estado, abrir el archivo de claves, apagar, recargar las claves y la foto de fondo.

Solo desde esta computadora (solo_local): el túnel expone el resto, esto no. Es código de plataforma-entrega; usa app/pc.py.
"""
import subprocess
import sys

from fastapi import APIRouter, HTTPException, Request

from .. import config, pc as pc_app
from ..servicios import archivos
from .dependencias import exigir_revisor, solo_local

router = APIRouter()


@router.get("/api/pc/estado")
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


@router.post("/api/pc/abrir-claves")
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


@router.post("/api/pc/apagar")
def pc_apagar(request: Request):
    """Apaga la aplicación de PC (servidor, túnel y ventana)."""
    solo_local(request)
    ev = pc_app.ESTADO.get("apagar")
    if ev is None:
        raise HTTPException(409, "Este servidor no se abrió como aplicación de PC: cerralo desde su consola.")
    ev.set()
    return {"ok": True}


@router.post("/api/pc/recargar-claves")
def pc_recargar_claves(request: Request):
    """Vuelve a leer las claves del .env sin reiniciar (reiniciar cambiaría la dirección del túnel)."""
    solo_local(request)
    config.cargar_env(pisar=True)
    return {"ok": True, "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion()}


@router.post("/api/pc/portada")
async def pc_portada(request: Request):
    """Cambia la foto de fondo. Solo desde esta computadora (con sesión de revisor si el ingreso está activado)."""
    solo_local(request)
    exigir_revisor(request)
    datos = await request.body()
    return {"ok": True, "bytes": archivos.guardar_portada(datos)}


@router.delete("/api/pc/portada")
def pc_portada_quitar(request: Request):
    """Vuelve al dibujo propio."""
    solo_local(request)
    exigir_revisor(request)
    archivos.quitar_portada()
    return {"ok": True}

"""Lo que no es un archivo de static/ tal cual: la foto de fondo, /revisor y el destino de los QR (/e/{codigo}).

El resto de static/ lo sirve el mount de app/main.py, que va último: si quedara antes, static/portada.jpg taparía
/portada.jpg, que primero mira la foto elegida en la carpeta de datos.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

from .. import config
from ..servicios import archivos

router = APIRouter()


@router.get("/portada.jpg")
def portada():
    ruta, tipo = archivos.portada()
    if not ruta:
        raise HTTPException(404, "Sin foto de fondo: se usa el dibujo")
    return FileResponse(ruta, media_type=tipo, headers={"Cache-Control": "no-cache"})


@router.get("/revisor")
def revisor_redir():
    return RedirectResponse("/revisor.html")


@router.get("/e/{codigo}")
def pagina_equipo(codigo: str):
    """Destino de los QR: la misma pantalla del celular, que lee el código de la dirección."""
    return FileResponse(config.ESTATICOS / "index.html", media_type="text/html")

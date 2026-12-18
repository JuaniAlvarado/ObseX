"""Rutas del inicio de sesión: estado, primera contraseña, entrar, PIN del revisor por un pase y salir.

Acá solo está lo que es HTTP (cuerpo, cookies, códigos). La lógica sigue en app/acceso.py, que es de seguridad-datos.
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from .. import acceso, config
from .dependencias import COOKIE_PIN, comprobar_pin, es_local, origen_pedido, sesion, solo_local, token

router = APIRouter()


def _respuesta_sesion(request: Request, token_nuevo, usuario):
    resp = JSONResponse({"ok": True, "token": token_nuevo, "email": usuario["email"], "nombre": usuario["nombre"], "rol": usuario["rol"]})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie("obsex_sesion", token_nuevo, max_age=acceso.DURACION_S, httponly=True, samesite="lax", secure=seguro, path="/")
    return resp


@router.get("/api/acceso/estado")
def acceso_estado(request: Request):
    s = sesion(request)
    local = es_local(request)
    out = {"configurado": acceso.configurado(), "puede_configurar": local and not acceso.configurado(),
           "sesion": {"email": s["email"], "nombre": s["nombre"], "rol": s["rol"]} if s else None}
    if local:   # la lista de correos habilitados solo se muestra en la propia computadora
        out["usuarios"] = list(acceso.usuarios().values())
    return out


@router.post("/api/acceso/definir")
async def acceso_definir(request: Request):
    """Primera vez: define la contraseña de acceso. Solo desde la propia computadora."""
    solo_local(request)
    if acceso.configurado():
        s = sesion(request)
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


@router.post("/api/acceso/entrar")
async def acceso_entrar(request: Request):
    if not acceso.configurado():
        raise HTTPException(409, "El inicio de sesión todavía no está configurado en esta instalación")
    origen = origen_pedido(request)
    espera = acceso.bloqueado(origen)
    if espera:
        raise HTTPException(429, f"Demasiados intentos. Probá de nuevo en {espera} segundos.")
    cuerpo = await request.json()
    token_nuevo, usuario = acceso.entrar(str(cuerpo.get("email") or ""), str(cuerpo.get("clave") or ""), origen)
    if not token_nuevo:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    return _respuesta_sesion(request, token_nuevo, usuario)


@router.post("/api/acceso/pin")
def acceso_pin(request: Request):
    """Cambia el PIN (cabecera X-Pin) por un pase de 2 horas en una cookie, para abrir audio, foto y CSV
    sin poner el PIN en la dirección."""
    if acceso.configurado():
        raise HTTPException(409, "Esta instalación usa inicio de sesión, no PIN")
    pin = config.clave("PIN_REVISOR")
    if not pin or es_local(request):
        return {"ok": True, "pase": False}
    comprobar_pin(request, pin, aceptar_pase=False)
    resp = JSONResponse({"ok": True, "pase": True, "dura_s": acceso.DURACION_PASE_S})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie(COOKIE_PIN, acceso.abrir_pase(pin), max_age=acceso.DURACION_PASE_S, httponly=True,
                    samesite="strict", secure=seguro, path="/api/")
    return resp


@router.post("/api/acceso/salir")
def acceso_salir(request: Request):
    acceso.salir(token(request))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("obsex_sesion", path="/")
    return resp

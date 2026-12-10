"""Lo que comparten las rutas y es solo HTTP: el Host, de dónde viene el pedido, la sesión y el PIN del revisor.

Las rutas llaman a exigir_revisor y a solo_local explícitamente al principio, no con Depends: así los errores salen en el mismo
orden que siempre (un 401 antes que un 422 por un formulario incompleto; ADR 0009). La lógica del acceso (contraseña,
sesiones, bloqueo por intentos) está en app/acceso.py.
"""
import hmac
import ipaddress
import re
from urllib.parse import urlparse, urlsplit

from fastapi import HTTPException, Request

from .. import acceso, config

ID_OK = re.compile(r"^[0-9a-fA-F-]{8,64}$")


_LOCALES_HOST = ("localhost", "127.0.0.1", "::1")
DOMINIO_TUNEL_RAPIDO = ".trycloudflare.com"


def host_permitido(host):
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


_LOCALES = ("127.0.0.1", "::1", "localhost")


def es_local(request: Request):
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


def token(request: Request):
    aut = request.headers.get("authorization") or ""
    if aut.lower().startswith("bearer "):
        return aut[7:].strip()
    return request.cookies.get("obsex_sesion") or ""


def sesion(request: Request):
    """La sesión iniciada (correo, nombre, rol) o None."""
    return acceso.sesion(token(request))


COOKIE_PIN = "obsex_pin"


def comprobar_pin(request: Request, pin, aceptar_pase=True):
    """PIN del revisor: solo en la cabecera X-Pin (nunca en la dirección) o con el pase de la cookie.
    Cinco PIN equivocados seguidos bloquean ese origen 30 segundos: el sexto ya no se compara."""
    origen = "pin:" + origen_pedido(request)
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


def exigir_revisor(request: Request):
    """Todo lo del revisor. Con el inicio de sesión configurado hace falta una sesión de revisor.
    Sin configurar, vale lo anterior: abre directo desde esta computadora y pide PIN desde afuera."""
    if acceso.configurado():
        s = sesion(request)
        if s and s["rol"] == "revisor":
            return
        raise HTTPException(401, "Hace falta iniciar sesión como revisor")
    pin = config.clave("PIN_REVISOR")
    if not pin or es_local(request):
        return
    comprobar_pin(request, pin)


def solo_local(request: Request):
    if not es_local(request):
        raise HTTPException(403, "Solo desde esta computadora")


def origen_pedido(request: Request):
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")

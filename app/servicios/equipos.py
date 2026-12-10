"""Equipos: el código, la lista, el alta o la corrección desde la página de equipos y el informe que ve quien escanea el QR.

Lo que la ola de campo sume sobre equipos (estado crítico, ADR 0025 y 0026) entra acá o en un servicio al lado que este lee:
la lista y el informe del QR son públicos, así que todo lo que se les agregue lo ve cualquiera.
"""
import json
import re

from ..bd import equipos as bd_equipos, observaciones as bd_observaciones
from ..bd.conexion import ahora, conexion
from .errores import Rechazo

EQ_OK = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,23}$")
TIPOS_EQUIPO = ("bomba_centrifuga", "compresor", "tanque", "tablero", "otro")


def normalizar_codigo(texto):
    """El código en mayúsculas si es válido (letras, números, guion o guion bajo, hasta 24 caracteres); si no, None."""
    cod = (texto or "").strip().upper()
    return cod if EQ_OK.match(cod) else None


def listar():
    with conexion() as c:
        equipos = bd_equipos.listar(c)
    return equipos


def guardar(cuerpo):
    """Alta o corrección de un equipo con lo que manda la página de equipos. Devuelve el código guardado."""
    codigo = normalizar_codigo(cuerpo.get("codigo"))
    nombre = str(cuerpo.get("nombre") or "").strip()[:90]
    tipo = cuerpo.get("tipo") if cuerpo.get("tipo") in TIPOS_EQUIPO else "otro"
    ubicacion = str(cuerpo.get("ubicacion") or "").strip()[:90]
    if not codigo:
        raise Rechazo(400, "Código inválido: letras, números, guion o guion bajo, hasta 24 caracteres")
    if not nombre:
        raise Rechazo(400, "Falta el nombre")
    with conexion() as c:
        bd_equipos.guardar(c, codigo, nombre, tipo, ubicacion, ahora())
    return codigo


def informe(codigo):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese equipo. Sin nombres de personas."""
    codigo = (codigo or "").strip().upper()
    with conexion() as c:
        eq = bd_equipos.uno(c, codigo)
        filas = bd_observaciones.de_equipo(c, codigo)
    if not eq and not filas:
        raise Rechazo(404, "Equipo no encontrado")
    items = []
    tot = {"total": 0, "en_revision": 0, "abiertas": 0, "resueltas": 0, "urgentes_abiertas": 0}
    for f in filas:
        if f["estado"] == "descartada":
            continue
        fin = json.loads(f["datos_final"])
        est = "resuelta" if f["resuelta_en"] else ("en_revision" if f["estado"] == "pendiente" else "revisada")
        tot["total"] += 1
        tot["en_revision"] += est == "en_revision"
        tot["resueltas"] += est == "resuelta"
        tot["abiertas"] += est != "resuelta"
        tot["urgentes_abiertas"] += bool(fin["urgente_ahora"]) and est != "resuelta"
        items.append({"resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"], "urgente": bool(fin["urgente_ahora"]),
                      "estado": est, "recibido": f["recibido"], "resuelta_en": f["resuelta_en"]})
    return {"equipo": eq or {"codigo": codigo, "nombre": None, "tipo": None, "ubicacion": None}, "registrado": bool(eq),
            "items": items, "totales": tot}

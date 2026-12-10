"""Registros desde el celular: el alta (con su audio y su foto), la respuesta a la repregunta y lo que el celular ve de cada uno.

Sin señal primero (regla 4): el alta es idempotente por el identificador que pone el celular, y una foto que no sirve no
frena el registro. Lo que la ola de campo sume sobre registros (ronda de inspección, ADR 0025) entra acá o en un servicio al
lado que este llama.
"""
import json

from ..bd import equipos as bd_equipos, observaciones as bd_observaciones, registros as bd_registros
from ..bd.conexion import ahora, conexion
from . import archivos
from .equipos import normalizar_codigo
from .errores import Rechazo

MAX_AUDIO = 25 * 1024 * 1024
MAX_FOTO = 8 * 1024 * 1024


def contadores():
    """Los números de /api/estado."""
    with conexion() as c:
        return {
            "procesando": bd_registros.contar_en_curso(c),
            "pendientes": bd_observaciones.contar_por_estado(c, "pendiente"),
            "aprobadas": bd_observaciones.contar_por_estado(c, "aprobada", "corregida"),
            "registros": bd_registros.contar(c),
            "equipos": bd_equipos.contar(c),
        }


def recibir(rid, creado, reportante, texto, audio_datos, audio_tipo, foto_datos, equipo):
    """Alta de un registro desde el celular. Devuelve (respuesta, nuevo): nuevo es False si el registro ya estaba (el
    celular lo volvió a mandar) y entonces no hay nada que procesar."""
    texto = (texto or "").strip()[:4000]
    if not audio_datos and not texto:
        raise Rechazo(400, "Falta el audio o el texto")
    if len(audio_datos) > MAX_AUDIO:
        raise Rechazo(413, "Archivo demasiado grande")
    with conexion() as c:
        existente = bd_registros.uno(c, rid)
    if existente:
        return {"id": rid, "estado": existente["estado"], "duplicado": True}, False
    a_nombre = a_tipo = f_nombre = f_tipo = None
    foto_descartada = False
    if audio_datos:
        a_tipo = archivos.tipo_audio(audio_tipo)
        a_nombre = f"{rid}.{archivos.EXT_AUDIO[a_tipo]}"
        archivos.guardar("audios", a_nombre, audio_datos)
    if foto_datos:
        # El tipo sale de los bytes, no del Content-Type del cliente. Si no es JPG, PNG ni WebP, o pasa de 8 MB, el
        # registro entra igual sin la foto (regla 4: un 4xx haría que el celular lo descarte entero).
        f_tipo = archivos.tipo_foto(foto_datos[:16]) if len(foto_datos) <= MAX_FOTO else None
        if f_tipo:
            f_nombre = f"{rid}.{archivos.EXT_FOTO[f_tipo]}"
            archivos.guardar("fotos", f_nombre, foto_datos)
        else:
            foto_descartada = True
    with conexion() as c:
        nuevo = bd_registros.insertar(c, rid, creado[:40], ahora(), reportante.strip()[:60], texto or None,
                                      a_nombre, a_tipo, f_nombre, f_tipo, normalizar_codigo(equipo))
    if not nuevo:   # el mismo registro llegó dos veces a la vez: entró el otro
        return {"id": rid, "estado": "recibido", "duplicado": True}, False
    resp = {"id": rid, "estado": "recibido", "duplicado": False}
    if foto_descartada:
        resp["foto_descartada"] = True
    return resp, True


def vista(c, row):
    """Lo que el celular ve de un registro: sus fichas, las preguntas de la IA y si todavía se puede responder."""
    items, preguntas = [], []
    revisado = False
    for o in bd_observaciones.de_registro(c, row["id"]):
        ia_d = json.loads(o["datos_ia"])
        fin = json.loads(o["datos_final"])
        if o["estado"] != "pendiente":
            revisado = True
        if ia_d.get("repregunta") and ia_d["repregunta"] not in preguntas:
            preguntas.append(ia_d["repregunta"])
        items.append({
            "idx": o["idx"], "resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"],
            "urgente": bool(fin["urgente_ahora"]), "motivo": fin["motivo_prioridad"],
            "faltantes": fin["faltantes"], "lugar": fin["lugar"], "estado_revision": o["estado"],
            "origen": o["origen"], "resuelta": bool(o["resuelta_en"]),
        })
    return {
        "id": row["id"], "estado": row["estado"], "modo": row["modo"], "error": row["error"], "equipo": row["equipo"],
        "transcripcion": row["transcripcion"], "transcripcion_limpia": row["transcripcion_limpia"],
        "observaciones": items, "preguntas": preguntas, "respondido": bool(row["respondido"]),
        "puede_responder": row["estado"] == "listo" and not row["respondido"] and not revisado and bool(preguntas),
    }


def ver(rid):
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        if not row:
            raise Rechazo(404, "No existe")
        return vista(c, row)


def responder(rid, texto, audio_datos, audio_tipo):
    """Respuesta de la persona a la repregunta. Devuelve (respuesta, nueva): nueva es False si ya había una (la misma que
    llegó dos veces, o dos a la vez) y entonces no hay que volver a ordenar el registro."""
    texto = (texto or "").strip()[:2000]
    if not audio_datos and not texto:
        raise Rechazo(400, "Falta el audio o el texto")
    if len(audio_datos) > MAX_AUDIO:
        raise Rechazo(413, "Archivo demasiado grande")
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        if not row:
            raise Rechazo(404, "No existe el registro")
        if row["respondido"]:
            return {"id": rid, "duplicado": True}, False
        if not vista(c, row)["puede_responder"]:
            raise Rechazo(409, "Este registro ya no admite respuesta")
    # Se reserva con un solo UPDATE condicionado: de dos respuestas simultáneas, una sola lanza el reproceso.
    with conexion() as c:
        if not bd_registros.reservar_respuesta(c, rid):
            return {"id": rid, "duplicado": True}, False
    nombre = tipo = None
    if audio_datos:
        tipo = archivos.tipo_audio(audio_tipo)
        nombre = f"{rid}-respuesta.{archivos.EXT_AUDIO[tipo]}"
        archivos.guardar("audios", nombre, audio_datos)
    with conexion() as c:
        bd_registros.guardar_respuesta(c, rid, texto or None, nombre, tipo)
    return {"id": rid, "duplicado": False}, True

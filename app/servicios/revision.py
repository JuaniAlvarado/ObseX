"""Revisión: la bandeja, el detalle de una ficha, aprobar o corregir o descartar o resolver, y el pedido de Reintentar.

La IA propone, decide una persona (regla 2): una ficha solo cambia de estado acá, por una acción del revisor, y queda lo que
propuso el modelo (datos_ia) al lado de lo que quedó (datos_final).
"""
import json

from .. import ia
from ..bd import equipos as bd_equipos, observaciones as bd_observaciones, registros as bd_registros
from ..bd.conexion import ahora, conexion
from ..validar import validar
from .errores import Rechazo

RANGO = {"alta": 0, "media": 1, "baja": 2}


def puede_reintentar(estado_registro, origen, estado_obs):
    """Solo lo que quedó 'a mano' por una falla del servicio y nadie revisó todavía."""
    return estado_registro == "a_mano" and origen == "manual" and estado_obs == "pendiente"


def item_bandeja(f):
    fin = json.loads(f["o_final"])
    return {
        "registro_id": f["id"], "idx": f["o_idx"], "resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"],
        "urgente": bool(fin["urgente_ahora"]), "lugar": fin["lugar"], "tipo": fin["tipo_condicion"],
        "estado": f["o_estado"], "origen": f["o_origen"], "recibido": f["recibido"], "modo": f["modo"],
        "reportante": f["reportante"], "tiene_foto": bool(f["foto"]), "tiene_audio": bool(f["audio"]),
        "faltantes": fin["faltantes"], "respondido": bool(f["respondido"]), "equipo": f["equipo"],
        "equipo_nombre": f["e_nombre"], "resuelta": bool(f["o_resuelta"]),
        "registro_estado": f["estado"], "puede_reintentar": puede_reintentar(f["estado"], f["o_origen"], f["o_estado"]),
    }


def bandeja(filtro):
    with conexion() as c:
        filas = bd_observaciones.para_bandeja(c)
        procesando = bd_registros.contar_en_curso(c)
        # Registros que todavía no tienen ninguna observación y no terminaron: no salen en el JOIN de arriba,
        # así que van aparte para que nada quede invisible (un "olor a gas" sin ordenar se tiene que ver).
        sueltos = bd_registros.sin_observaciones(c)
    sin_ordenar = [] if filtro == "aprobadas" else [{
        "registro_id": f["id"], "estado": f["estado"], "recibido": f["recibido"], "reportante": f["reportante"],
        "equipo": f["equipo"], "equipo_nombre": f["e_nombre"], "modo": f["modo"], "error": f["error"],
        "relato": ia.cortar_por_palabra(" ".join(x for x in (f["texto_tipeado"], f["transcripcion"]) if x), 140),
        "tiene_foto": bool(f["foto"]), "tiene_audio": bool(f["audio"]),
    } for f in sueltos]
    items = []
    for f in filas:
        it = item_bandeja(f)
        if filtro == "pendientes" and it["estado"] != "pendiente":
            continue
        if filtro == "aprobadas" and it["estado"] not in ("aprobada", "corregida"):
            continue
        items.append(it)
    items.sort(key=lambda x: (not x["urgente"], RANGO.get(x["prioridad"], 1), x["recibido"]))
    return {"items": items, "procesando": procesando, "sin_ordenar": sin_ordenar}


def detalle(rid, idx):
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        o = bd_observaciones.una(c, rid, idx)
        if not row or not o:
            raise Rechazo(404, "No existe")
        total = bd_observaciones.contar_de_registro(c, rid)
        eq = bd_equipos.uno(c, row["equipo"])
    return {
        "registro_id": rid, "idx": idx, "estado": o["estado"], "origen": o["origen"], "revisado_en": o["revisado_en"],
        "revisor": o["revisor"], "resuelta_en": o["resuelta_en"],
        "datos_ia": json.loads(o["datos_ia"]), "datos_final": json.loads(o["datos_final"]),
        "recibido": row["recibido"], "creado_cliente": row["creado_cliente"], "reportante": row["reportante"],
        "texto_tipeado": row["texto_tipeado"], "transcripcion": row["transcripcion"],
        "transcripcion_limpia": row["transcripcion_limpia"], "respuesta": row["respuesta_transcripcion"] or row["respuesta_texto"],
        "modo": row["modo"], "modo_stt": row["modo_stt"], "error": row["error"], "intentos_ia": row["intentos_ia"],
        "ms_total": row["ms_total"], "tiene_audio": bool(row["audio"]), "tiene_foto": bool(row["foto"]),
        "observaciones_en_registro": total, "registro_estado": row["estado"],
        "puede_reintentar": puede_reintentar(row["estado"], o["origen"], o["estado"]),
        "equipo": (dict(eq, registrado=True) if eq else
                   ({"codigo": row["equipo"], "nombre": None, "ubicacion": None, "registrado": False} if row["equipo"] else None)),
    }


def revisar(rid, idx, cuerpo, quien):
    """Una acción del revisor sobre una ficha. quien es la sesión iniciada (correo, nombre, rol) o None."""
    accion = cuerpo.get("accion")
    if accion not in ("aprobar", "descartar", "resolver", "reabrir"):
        raise Rechazo(400, "accion inválida")
    esq_obs = ia.esquema()["properties"]["observaciones"]["items"]
    with conexion() as c:
        o = bd_observaciones.una(c, rid, idx)
        if not o:
            raise Rechazo(404, "No existe")
        if accion in ("resolver", "reabrir"):
            if o["estado"] not in ("aprobada", "corregida"):
                raise Rechazo(409, "Primero hay que aprobarla")
            bd_observaciones.marcar_resuelta(c, rid, idx, ahora() if accion == "resolver" else None)
            return {"ok": True, "estado": o["estado"], "resuelta": accion == "resolver"}
        final = json.loads(o["datos_final"])
        if accion == "aprobar":
            if "datos" in cuerpo:
                errs = validar(esq_obs, cuerpo["datos"])
                if errs:
                    raise Rechazo(422, "; ".join(errs[:5]))
                final = cuerpo["datos"]
            estado = "aprobada" if final == json.loads(o["datos_ia"]) else "corregida"
        else:
            estado = "descartada"
        # Quién revisó: con sesión, el correo de la sesión (el cuerpo no cuenta). Sin sesión, el nombre que escribió
        # la persona, rotulado como declarado: nadie lo comprobó.
        if quien:
            firma = quien["email"]
        else:
            nombre = str(cuerpo.get("revisor") or "").strip()[:40]
            firma = f"{nombre} (nombre declarado)" if nombre else ""
        # El control va en el mismo UPDATE: si el registro se está procesando, esta ficha puede estar por cambiar.
        if not bd_observaciones.guardar_revision(c, rid, idx, final, estado, ahora(), firma):
            raise Rechazo(409, "El registro se está volviendo a ordenar. Esperá a que termine y abrilo de nuevo.")
    return {"ok": True, "estado": estado}


def pedir_reintento(rid):
    """Botón Reintentar: toma un registro que quedó 'a mano' por una falla del servicio para volver a ordenarlo.
    Devuelve (respuesta, previo): previo es None si no hay nada que lanzar (ya se está procesando o ya quedó listo), o el
    (error, intentos) del intento que falló, que el reintento conserva. Si una persona ya revisó la observación, no la
    pisa (regla 2): 409."""
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        if not row:
            raise Rechazo(404, "No existe")
        if row["estado"] != "a_mano":
            return {"id": rid, "estado": row["estado"], "duplicado": True}, None
        # El cambio de estado y el control de "nadie la revisó" van en el mismo UPDATE: dos clics lanzan un solo proceso.
        if not bd_registros.tomar_para_reintento(c, rid):
            actual = bd_registros.uno(c, rid)
            if actual["estado"] == "a_mano":
                raise Rechazo(409, "Una persona ya revisó este registro: no se vuelve a ordenar")
            return {"id": rid, "estado": actual["estado"], "duplicado": True}, None
    return {"id": rid, "estado": "procesando", "duplicado": False}, (row["error"], row["intentos_ia"])

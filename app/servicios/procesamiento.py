"""Procesamiento en segundo plano de un registro: voz a texto, estructura con la IA y fichas listas para revisar.

Lo lanzan las rutas (alta, respuesta a la repregunta, Reintentar) como tareas de fondo y el arranque (retomar lo que quedó
en curso). Corre dentro de guardianes: pase lo que pase, ningún registro queda en "procesando" (hito H0). Si la IA no da
una ficha válida, el registro queda "a mano" con el motivo: nunca se inventa un resultado (regla 3).
"""
import json
import sys
import time
import traceback

from .. import config, ia
from ..bd import equipos as bd_equipos, observaciones as bd_observaciones, registros as bd_registros
from ..bd.conexion import conexion
from . import archivos


def relato_de(row):
    """Texto del relato: lo tipeado y/o lo transcripto del audio."""
    partes = []
    if row["texto_tipeado"]:
        partes.append(row["texto_tipeado"].strip())
    if row["transcripcion"]:
        partes.append(row["transcripcion"].strip())
    return "\n".join(p for p in partes if p)


def transcribir_archivo(carpeta, nombre, tipo):
    """Devuelve (texto, modo_stt, error)."""
    if config.modo_transcripcion() != "real":
        return "", "simulado", ("Sin clave de transcripción (ELEVENLABS_API_KEY): no se puede pasar el audio a texto. "
                                "Escribí el relato o cargá la clave.")
    ruta = config.datos_dir() / carpeta / nombre
    try:
        texto = ia.transcribir(ruta.read_bytes(), nombre, tipo)
    except ia.ErrorIA as e:
        return "", "real", str(e)
    if not texto:
        return "", "real", "La transcripción vino vacía (no se escuchó nada)."
    return texto, "real", None


def _con_previo(estado, error, intentos, previo):
    """Historia de un reintento (previo = {"error", "intentos"} de la vez anterior), para escribirla en el mismo UPDATE
    que el estado final: nunca se ve 'listo' o 'a_mano' sin los intentos sumados ni la nota."""
    if not previo:
        return error, intentos
    intentos = (intentos or 0) + (previo.get("intentos") or 0)
    if estado == "listo":
        nota = "Ordenada al reintentar. Antes había fallado: " + (previo.get("error") or "sin detalle")
        error = f"{error} · {nota}" if error else nota
    return error, intentos


def procesar(rid, previo=None):
    """Corre en segundo plano: transcribe, estructura y deja las observaciones listas para revisar.
    previo: lo de la vez anterior cuando es un reintento (se suma en la misma escritura del estado final)."""
    t0 = time.time()
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        if not row:
            return
        bd_registros.marcar_procesando(c, rid)
        equipo = bd_equipos.uno(c, row["equipo"])
    error_stt, modo_stt = None, "sin_audio"
    transcripcion = row["transcripcion"] or ""
    if row["audio"] and not transcripcion:
        transcripcion, modo_stt, error_stt = transcribir_archivo("audios", row["audio"], row["audio_tipo"])
    with conexion() as c:
        bd_registros.guardar_transcripcion(c, rid, transcripcion, modo_stt)
        row = bd_registros.uno(c, rid)
    relato = relato_de(row)
    if not relato:
        dejar_a_mano(rid, "", error_stt or "No hay texto para procesar.", t0, "simulado", equipo=equipo, previo=previo)
        return
    salida, intentos, error, modo = ia.estructurar(relato, archivos.cargar_foto(row), equipo)
    if salida is None:
        dejar_a_mano(rid, relato, error, t0, modo, intentos, equipo, previo=previo)
        return
    error_final, intentos = _con_previo("listo", error_stt, intentos, previo)
    with conexion() as c:
        bd_observaciones.reemplazar_pendientes(c, rid, salida["observaciones"], "ia")
        bd_registros.marcar_listo(c, rid, modo, error_final, intentos, int((time.time() - t0) * 1000),
                                  salida.get("transcripcion_limpia"))


def dejar_a_mano(rid, relato, error, t0, modo, intentos=0, equipo=None, previo=None):
    obs = ia.observacion_manual(relato, error, equipo)
    error, intentos = _con_previo("a_mano", error, intentos, previo)
    with conexion() as c:
        bd_observaciones.reemplazar_pendientes(c, rid, [obs], "manual")
        bd_registros.marcar_a_mano(c, rid, modo, error, intentos, int((time.time() - t0) * 1000))


def reintentar_proceso(rid, error_previo, intentos_previos):
    """Segundo plano del botón Reintentar: vuelve a procesar el relato y el audio guardados.
    Conserva lo anterior: los intentos se suman y, si esta vez sale, queda escrito por qué había fallado,
    en la misma escritura que el estado final (sin un segundo paso que alguien pueda leer a medias)."""
    procesar_seguro(rid, previo={"error": error_previo, "intentos": intentos_previos})


def reprocesar_con_respuesta(rid):
    """Incorpora la respuesta de la persona a la repregunta y vuelve a estructurar."""
    t0 = time.time()
    with conexion() as c:
        row = bd_registros.uno(c, rid)
        obs = bd_observaciones.de_registro(c, rid)
        equipo = bd_equipos.uno(c, row["equipo"])
    respuesta = (row["respuesta_texto"] or "").strip()
    error_resp = None
    if row["respuesta_audio"]:
        texto, _, err = transcribir_archivo("audios", row["respuesta_audio"], row["respuesta_tipo"])
        if texto:
            respuesta = (respuesta + "\n" + texto).strip()
        error_resp = err
    with conexion() as c:
        bd_registros.guardar_respuesta_transcripcion(c, rid, respuesta)
    preguntas = []
    for o in obs:
        p = json.loads(o["datos_ia"]).get("repregunta")
        if p and p not in preguntas:
            preguntas.append(p)
    if not respuesta:
        with conexion() as c:
            bd_registros.volver_a_listo(c, rid, error_resp or "La respuesta vino vacía.")
        return
    relato = (relato_de(row) + "\n\nPregunta que se le hizo a la persona: " + " ".join(preguntas)
              + "\nRespuesta de la persona: " + respuesta)
    salida, intentos, error, modo = ia.estructurar(relato, archivos.cargar_foto(row), equipo)
    with conexion() as c:
        if salida is None:
            bd_registros.volver_a_listo(c, rid, "No se pudo incorporar la respuesta (el revisor la ve aparte): " + (error or ""))
            return
        bd_observaciones.reemplazar_pendientes(c, rid, salida["observaciones"], "ia")
        bd_registros.marcar_listo_con_respuesta(c, rid, modo, intentos, int((time.time() - t0) * 1000),
                                                salida.get("transcripcion_limpia"))


def _avisar_falla(rid, e):
    print(f"ObseX: falla al procesar el registro {rid}:", file=sys.stderr)
    traceback.print_exception(type(e), e, e.__traceback__, file=sys.stderr)


def procesar_seguro(rid, previo=None):
    """Guardián de `procesar`: pase lo que pase, el registro no queda en 'procesando'. Si algo falla fuera de lo previsto,
    queda "a mano" con el motivo y el revisor puede usar Reintentar."""
    t0 = time.time()
    try:
        procesar(rid, previo)
    except Exception as e:
        _avisar_falla(rid, e)
        motivo = f"Falla interna al procesar ({type(e).__name__}: {e}). Se puede reintentar."
        try:
            with conexion() as c:
                row = bd_registros.uno(c, rid)
                equipo = bd_equipos.uno(c, row["equipo"])
            dejar_a_mano(rid, relato_de(row), motivo, t0, row["modo"] or config.modo_estructura(), equipo=equipo,
                         previo=previo)
        except Exception as e2:   # último recurso: al menos que no quede colgado
            _avisar_falla(rid, e2)
            with conexion() as c:
                bd_registros.soltar(c, rid, "a_mano", motivo)


def reprocesar_seguro(rid):
    """Guardián de `reprocesar_con_respuesta`. No borra observaciones: si falla, el registro vuelve a 'listo' con
    las que tenía y el aviso; la respuesta de la persona queda guardada y el revisor la ve aparte."""
    try:
        reprocesar_con_respuesta(rid)
    except Exception as e:
        _avisar_falla(rid, e)
        with conexion() as c:
            bd_registros.soltar(c, rid, "listo", f"No se pudo incorporar la respuesta (falla interna: {type(e).__name__}: {e}). "
                                "El revisor la ve aparte.")


def pendientes_al_arrancar():
    """Registros que quedaron en 'recibido' o 'procesando' cuando se apagó el servidor: (id, respondido)."""
    with conexion() as c:
        filas = bd_registros.pendientes(c)
    return [(f["id"], bool(f["respondido"])) for f in filas]


def retomar(pendientes):
    """Los vuelve a procesar de a uno por vez, para no saturar los servicios con muchos pendientes.
    Con respuesta a la repregunta (respondido=1) va al reproceso con la respuesta; si no, al proceso completo."""
    for rid, respondido in pendientes:
        if respondido:
            reprocesar_seguro(rid)
        else:
            procesar_seguro(rid)

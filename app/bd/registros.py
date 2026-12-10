"""Consultas de la tabla registros (un registro = lo que mandó el celular: relato, audio, foto y su estado).

Cada función recibe la conexión `c`: la transacción la decide quien llama (hoy, un `with conexion()` por operación).
Las que se reservan algo con un UPDATE condicionado devuelven True si lo tomaron: de dos pedidos a la vez, gana uno.
"""
import sqlite3

# Un registro está "en curso" mientras el servidor lo procesa: nadie lo revisa y al arrancar se retoma.
EN_CURSO = "('recibido','procesando')"


def uno(c, rid):
    return c.execute("SELECT * FROM registros WHERE id=?", (rid,)).fetchone()


def insertar(c, rid, creado_cliente, recibido, reportante, texto, audio, audio_tipo, foto, foto_tipo, equipo):
    """Alta en 'recibido'. Devuelve False si el id ya existe (el mismo registro enviado dos veces a la vez):
    el identificador lo genera el celular y es la clave primaria (regla 4)."""
    try:
        c.execute("INSERT INTO registros (id, creado_cliente, recibido, reportante, texto_tipeado, audio, audio_tipo, "
                  "foto, foto_tipo, estado, equipo) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (rid, creado_cliente, recibido, reportante, texto, audio, audio_tipo, foto, foto_tipo, "recibido", equipo))
    except sqlite3.IntegrityError:
        return False
    return True


def marcar_procesando(c, rid):
    c.execute("UPDATE registros SET estado='procesando' WHERE id=?", (rid,))


def guardar_transcripcion(c, rid, transcripcion, modo_stt):
    c.execute("UPDATE registros SET transcripcion=?, modo_stt=? WHERE id=?", (transcripcion, modo_stt, rid))


def marcar_listo(c, rid, modo, error, intentos, ms_total, transcripcion_limpia):
    c.execute("UPDATE registros SET estado='listo', modo=?, error=?, intentos_ia=?, ms_total=?, "
              "transcripcion_limpia=? WHERE id=?", (modo, error, intentos, ms_total, transcripcion_limpia, rid))


def marcar_a_mano(c, rid, modo, error, intentos, ms_total):
    c.execute("UPDATE registros SET estado='a_mano', modo=?, error=?, intentos_ia=?, ms_total=? WHERE id=?",
              (modo, error, intentos, ms_total, rid))


def guardar_respuesta_transcripcion(c, rid, texto):
    c.execute("UPDATE registros SET respuesta_transcripcion=? WHERE id=?", (texto, rid))


def volver_a_listo(c, rid, error):
    """El reproceso con la respuesta no pudo cambiar las fichas: el registro vuelve a 'listo' con las que tenía y el aviso."""
    c.execute("UPDATE registros SET estado='listo', error=? WHERE id=?", (error, rid))


def marcar_listo_con_respuesta(c, rid, modo, intentos, ms, transcripcion_limpia):
    """Listo después de incorporar la respuesta a la repregunta: los intentos y el tiempo se suman a los de antes."""
    c.execute("UPDATE registros SET estado='listo', modo=?, error=NULL, intentos_ia=intentos_ia+?, "
              "ms_total=COALESCE(ms_total,0)+?, transcripcion_limpia=? WHERE id=?",
              (modo, intentos, ms, transcripcion_limpia, rid))


def soltar(c, rid, estado, error):
    """Último recurso de los guardianes: pasa a `estado` con el motivo, solo si el registro sigue en curso."""
    c.execute(f"UPDATE registros SET estado=?, error=? WHERE id=? AND estado IN {EN_CURSO}", (estado, error, rid))


def pendientes(c):
    """Lo que quedó en curso al apagarse el servidor, del más viejo al más nuevo: filas (id, respondido)."""
    return c.execute(f"SELECT id, respondido FROM registros WHERE estado IN {EN_CURSO} ORDER BY recibido").fetchall()


def contar(c):
    return c.execute("SELECT COUNT(*) FROM registros").fetchone()[0]


def contar_en_curso(c):
    return c.execute(f"SELECT COUNT(*) FROM registros WHERE estado IN {EN_CURSO}").fetchone()[0]


def reservar_respuesta(c, rid):
    """Toma el registro para incorporar la respuesta a la repregunta (una sola vez y solo si está 'listo')."""
    cur = c.execute("UPDATE registros SET respondido=1, estado='procesando' WHERE id=? AND respondido=0 AND estado='listo'",
                    (rid,))
    return cur.rowcount > 0


def guardar_respuesta(c, rid, texto, audio, audio_tipo):
    c.execute("UPDATE registros SET respuesta_texto=?, respuesta_audio=?, respuesta_tipo=? WHERE id=?",
              (texto, audio, audio_tipo, rid))


def tomar_para_reintento(c, rid):
    """Pasa a 'procesando' un registro 'a mano' cuya ficha manual nadie revisó. El cambio de estado y el control van en
    el mismo UPDATE: dos clics en Reintentar lanzan un solo proceso, y lo que revisó una persona no se pisa (regla 2)."""
    cur = c.execute("UPDATE registros SET estado='procesando' WHERE id=? AND estado='a_mano' AND NOT EXISTS "
                    "(SELECT 1 FROM observaciones WHERE registro_id=? AND (estado!='pendiente' OR origen!='manual'))",
                    (rid, rid))
    return cur.rowcount > 0


def sin_observaciones(c):
    """Registros que no terminaron y todavía no tienen ninguna ficha (con el nombre del equipo, si está cargado)."""
    return c.execute(
        "SELECT r.id, r.estado, r.recibido, r.reportante, r.equipo, r.modo, r.error, r.texto_tipeado, r.transcripcion, "
        "r.foto, r.audio, e.nombre AS e_nombre FROM registros r LEFT JOIN equipos e ON e.codigo=r.equipo "
        "WHERE r.estado != 'listo' AND NOT EXISTS (SELECT 1 FROM observaciones o WHERE o.registro_id=r.id) "
        "ORDER BY r.recibido").fetchall()

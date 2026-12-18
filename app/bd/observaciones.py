"""Consultas de la tabla observaciones (una ficha por condición observada) y de sus JOIN con registros y equipos.

Cada función recibe la conexión `c`. La ficha se guarda y se devuelve como JSON: qué campos tiene lo decide el esquema
(prompts/esquema_respuesta.json), no este módulo. Se guardan las dos versiones: lo que propuso la IA (`datos_ia`) y lo que
quedó después de la revisión (`datos_final`) (regla 2).
"""
from .conexion import jd


def de_registro(c, rid):
    return c.execute("SELECT * FROM observaciones WHERE registro_id=? ORDER BY idx", (rid,)).fetchall()


def una(c, rid, idx):
    return c.execute("SELECT * FROM observaciones WHERE registro_id=? AND idx=?", (rid, idx)).fetchone()


def contar_de_registro(c, rid):
    return c.execute("SELECT COUNT(*) FROM observaciones WHERE registro_id=?", (rid,)).fetchone()[0]


def contar_por_estado(c, *estados):
    marcas = ",".join("?" * len(estados))
    return c.execute(f"SELECT COUNT(*) FROM observaciones WHERE estado IN ({marcas})", estados).fetchone()[0]


def insertar(c, rid, idx, ficha, origen):
    """Una ficha nueva, pendiente de revisión: entra igual en datos_ia y en datos_final."""
    c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen) VALUES (?,?,?,?,?,?)",
              (rid, idx, jd(ficha), jd(ficha), "pendiente", origen))


def reemplazar_pendientes(c, rid, fichas, origen):
    """Cambia las fichas que nadie revisó por las nuevas. Lo que ya aprobó, corrigió o descartó una persona
    no se borra (regla 2); las nuevas van a continuación."""
    c.execute("DELETE FROM observaciones WHERE registro_id=? AND estado='pendiente'", (rid,))
    base = c.execute("SELECT COALESCE(MAX(idx) + 1, 0) FROM observaciones WHERE registro_id=?", (rid,)).fetchone()[0]
    for i, ficha in enumerate(fichas):
        insertar(c, rid, base + i, ficha, origen)


def de_equipo(c, codigo):
    """Fichas de los registros hechos sobre un equipo (QR), de la más nueva a la más vieja, con la hora de recepción."""
    return c.execute("SELECT r.recibido, r.modo AS modo_registro, o.* FROM observaciones o JOIN registros r ON r.id=o.registro_id "
                     "WHERE r.equipo=? ORDER BY r.recibido DESC, o.idx", (codigo,)).fetchall()


def para_bandeja(c):
    """Cada ficha con los datos de su registro (r.*) y el nombre del equipo, para la bandeja del revisor."""
    return c.execute(
        "SELECT r.*, o.idx AS o_idx, o.datos_final AS o_final, o.estado AS o_estado, o.origen AS o_origen, "
        "o.resuelta_en AS o_resuelta, e.nombre AS e_nombre FROM observaciones o "
        "JOIN registros r ON r.id=o.registro_id LEFT JOIN equipos e ON e.codigo=r.equipo").fetchall()


def para_exportar(c):
    return c.execute("SELECT r.recibido, r.reportante, r.modo, r.equipo, e.nombre AS e_nombre, o.* FROM observaciones o "
                     "JOIN registros r ON r.id=o.registro_id LEFT JOIN equipos e ON e.codigo=r.equipo "
                     "ORDER BY r.recibido, o.idx").fetchall()


def marcar_resuelta(c, rid, idx, cuando):
    """Resuelta (cuando = fecha) o reabierta (cuando = None)."""
    c.execute("UPDATE observaciones SET resuelta_en=? WHERE registro_id=? AND idx=?", (cuando, rid, idx))


def guardar_revision(c, rid, idx, ficha_final, estado, revisado_en, revisor):
    """Lo que decidió la persona. El control va en el mismo UPDATE: si el registro está en curso, la ficha puede estar por
    cambiar y no se guarda. Devuelve True si se guardó."""
    cur = c.execute("UPDATE observaciones SET datos_final=?, estado=?, revisado_en=?, revisor=? WHERE registro_id=? AND idx=? "
                    "AND NOT EXISTS (SELECT 1 FROM registros WHERE id=? AND estado IN ('recibido','procesando'))",
                    (jd(ficha_final), estado, revisado_en, revisor, rid, idx, rid))
    return cur.rowcount > 0

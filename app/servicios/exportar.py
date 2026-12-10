"""CSV de las observaciones, para abrir en una planilla."""
import csv
import io
import json

from ..bd import observaciones as bd_observaciones
from ..bd.conexion import conexion

# Marca de orden de bytes (U+FEFF) al principio: sin ella Excel abre el CSV como si no fuera UTF-8 y rompe los acentos.
# Va escrita como escape, no como el carácter invisible, para que nadie la borre sin darse cuenta.
BOM = "\ufeff"

COLUMNAS = ["registro_id", "n", "recibido", "reportante", "equipo_codigo", "equipo_nombre", "estado_revision",
            "corregida_por_revisor", "resuelta_en", "resumen", "tipo_condicion", "lugar", "tarea_en_curso", "descripcion",
            "potencial_dano", "exposicion_personas", "control_afectado", "accion_inmediata", "casi_accidente_o_evento",
            "urgente_ahora", "prioridad_final", "prioridad_sugerida_ia", "motivo_prioridad", "faltantes", "inferido",
            "modo_ia", "revisado_en"]


INICIO_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def celda(v):
    """Una celda de texto que una planilla tomaría como fórmula lleva un apóstrofo adelante."""
    if isinstance(v, str) and v.startswith(INICIO_FORMULA):
        return "'" + v
    return v


def csv_observaciones(filtro):
    """El CSV entero (con la marca de orden de bytes): solo las aprobadas o corregidas, o todas con filtro distinto."""
    with conexion() as c:
        filas = bd_observaciones.para_exportar(c)
    sal = io.StringIO()
    w = csv.writer(sal, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    w.writerow(COLUMNAS)
    for f in filas:
        if filtro == "aprobadas" and f["estado"] not in ("aprobada", "corregida"):
            continue
        fin, orig = json.loads(f["datos_final"]), json.loads(f["datos_ia"])
        w.writerow(celda(v) for v in [f["registro_id"], f["idx"] + 1, f["recibido"], f["reportante"], f["equipo"] or "", f["e_nombre"] or "",
                   f["estado"], "sí" if f["estado"] == "corregida" else "no", f["resuelta_en"] or "", fin["resumen"],
                   fin["tipo_condicion"], fin["lugar"] or "", fin["tarea_en_curso"] or "", fin["descripcion"],
                   fin["potencial_dano"] or "", fin["exposicion_personas"], fin["control_afectado"] or "",
                   fin["accion_inmediata"] or "", "sí" if fin["casi_accidente_o_evento"] else "no",
                   "sí" if fin["urgente_ahora"] else "no", fin["prioridad_sugerida"], orig["prioridad_sugerida"],
                   fin["motivo_prioridad"], ", ".join(fin["faltantes"]), ", ".join(fin["inferido"]), f["modo"],
                   f["revisado_en"] or ""])
    return BOM + sal.getvalue()

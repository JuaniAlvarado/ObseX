"""Comprueba los contratos de docs/contratos/ con el validador del proyecto (app/validar.py), sin dependencias.

Uso, desde la raíz del repositorio:  python docs/contratos/comprobar.py

Qué hace:
1. Cada esquema usa solo palabras que entiende app/validar.py (si no, lo anota).
2. Cada ejemplo valido_*.json pasa el esquema y el chequeo de coherencia; cada invalido_*.json falla en alguno de los dos.
3. La máquina de estados de la cola (cola_transiciones.json): cada estado tiene una entrada y una salida hacia otro nodo,
   todos se alcanzan desde 'inicio' y desde todos se llega a 'fin'. El estado crítico (ADR 0025) y el QR de seguridad/
   (ADR 0026) tienen la misma leyenda, los mismos tipos y el mismo tope del texto.
4. Las migraciones del ADR 0013 (y las de campo, ADR 0025, y de la IA proactiva, ADR 0020 a 0022, en el orden de su tabla):
   aplica los bloques '-- subir' sobre una base temporal con el esquema de hoy, prueba los CHECK y los triggers con filas
   ficticias, aplica los '-- bajar' al revés y verifica que el esquema quede igual.

No importa app.bd ni app.config (no lee .env): el esquema de hoy son las tablas de la migración 0001
(app/bd/migraciones/m0001_esquema_2_4_1.py), leídas del texto del archivo.
"""
import ast
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ))
from app.validar import validar  # noqa: E402  (solo funciones puras, sin configuración)

PALABRAS_DEL_VALIDADOR = {"type", "enum", "required", "properties", "additionalProperties", "items", "maxItems", "maxLength"}
ANOTACIONES = {"$schema", "$id", "title", "description"}
ESQUEMAS = {
    "ficha_v2": "ficha_v2.schema.json",
    "observacion_v1": "observacion_v1.schema.json",
    "cola": "cola.schema.json",
    "cola_transiciones": "cola_transiciones.schema.json",
    "capa": "capa.schema.json",
    "traspaso": "traspaso.schema.json",
    "grupo": "grupo.schema.json",
    "copiloto_pregunta": "copiloto_pregunta.schema.json",
    "copiloto_respuesta": "copiloto_respuesta.schema.json",
    "alerta_patron": "alerta_patron.schema.json",
    "sugerencia_capa": "sugerencia_capa.schema.json",
    "estado_equipo": "estado_equipo.schema.json",
    "ronda_lote": "ronda_lote.schema.json",
    "ronda_lote_respuesta": "ronda_lote_respuesta.schema.json",
    "webhook_evento": "webhook_evento.schema.json",
    "destino": "destino.schema.json",
    "regla_aviso": "regla_aviso.schema.json",
    "entrega": "entrega.schema.json",
    "ronda": "ronda.schema.json",
}
ESTADO_POR_FUENTE = {"relato": "dicho", "declarado": "dicho", "foto": "deducido", "deducido": "deducido", None: "faltante"}

bien = 0
fallas = []


def chequeo(nombre, ok, detalle=""):
    global bien
    if ok:
        bien += 1
        print("  bien   " + nombre)
    else:
        fallas.append(nombre)
        print("  FALLA  " + nombre + ("  " + detalle if detalle else ""))


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ coherencia (lo que el esquema no puede decir)

def _coherencia_campo(nombre, cm):
    errs = []
    esperado = ESTADO_POR_FUENTE.get(cm.get("fuente"), "?")
    if cm.get("estado") != esperado:
        errs.append(f"{nombre}: fuente {cm.get('fuente')!r} pide estado {esperado!r} y dice {cm.get('estado')!r}")
    if (cm.get("valor") is None) != (cm.get("estado") == "faltante"):
        errs.append(f"{nombre}: valor {cm.get('valor')!r} con estado {cm.get('estado')!r}")
    return errs


# ADR 0025, decisión 3: en una positiva estos campos no corresponden (los dos de riesgo arman la prioridad)
NO_APLICA_POSITIVA = ("potencial_dano", "prioridad_sugerida", "riesgo_probabilidad", "riesgo_severidad")


def es_positiva(o):
    """Sin el campo, con valor nulo o false, es una condición (fichas viejas)."""
    return (o["campos"].get("positiva") or {}).get("valor") is True


def _coherencia_positiva(o, ruta):
    """La declara el operario o la dice el relato; sin prioridad, potencial de daño ni urgencia (ADR 0025)."""
    if not es_positiva(o):
        return []
    errs = []
    fuente = o["campos"]["positiva"]["fuente"]
    if fuente not in ("declarado", "relato"):
        errs.append(f"{ruta}.campos.positiva: una positiva no se deduce (fuente {fuente!r}): la declara el operario o la "
                    "dice el relato")
    for k in NO_APLICA_POSITIVA:
        if o["campos"][k]["valor"] is not None:
            errs.append(f"{ruta}.campos.{k}: una positiva no lleva {k}")
    pi = o["peligro_inmediato"]
    if pi.get("valor") is True or pi.get("confirmar_urgencia"):
        errs.append(f"{ruta}.peligro_inmediato: una positiva no es urgente")
    if o["motivo_prioridad"]:
        errs.append(f"{ruta}.motivo_prioridad: una positiva no lleva motivo de prioridad")
    return errs


def _coherencia_obs(o, ruta):
    errs = []
    for k, cm in o["campos"].items():
        errs += _coherencia_campo(f"{ruta}.campos.{k}", cm)
    errs += _coherencia_campo(f"{ruta}.peligro_inmediato", o["peligro_inmediato"])
    errs += _coherencia_positiva(o, ruta)
    return errs


def coherencia_ficha(f):
    """Reglas de ADR 0014, sección 6. Devuelve la lista de errores."""
    errs = []
    for i, o in enumerate(f["observaciones"]):
        errs += _coherencia_obs(o, f"$.observaciones[{i}]")
    if f["resultado"] == "a_mano" and f["aclaraciones"]:
        errs.append("$.aclaraciones: una ficha a mano no lleva aclaraciones")
    for j, a in enumerate(f["aclaraciones"]):
        if not 0 <= a["observacion_idx"] < len(f["observaciones"]):
            errs.append(f"$.aclaraciones[{j}]: la observación {a['observacion_idx']} no existe")
            continue
        estado = f["observaciones"][a["observacion_idx"]]["campos"][a["campo"]]["estado"]
        if estado not in ("faltante", "deducido"):
            errs.append(f"$.aclaraciones[{j}]: pregunta por '{a['campo']}', que está '{estado}'")
    return errs


def coherencia_observacion_v1(x):
    errs = []
    if x["id"] != f"{x['registro_id']}:{x['idx']}":
        errs.append("$.id no es {registro_id}:{idx}")
    errs += _coherencia_obs(x["ficha"], "$.ficha")
    if x["propuesta_ia"] is not None:
        errs += _coherencia_obs(x["propuesta_ia"], "$.propuesta_ia")
    campos = x["ficha"]["campos"]
    positiva = es_positiva(x["ficha"])
    # 'positiva' no es un dato que falte ni que se infiera; en una positiva, los campos que no corresponden tampoco faltan
    no_cuentan = {"positiva"} | (set(NO_APLICA_POSITIVA) if positiva else set())
    if sorted(x["faltantes"]) != sorted(k for k, v in campos.items() if v["estado"] == "faltante" and k not in no_cuentan):
        errs.append("$.faltantes no coincide con los campos 'faltante' de la ficha")
    if sorted(x["inferido"]) != sorted(k for k, v in campos.items() if v["estado"] == "deducido" and k != "positiva"):
        errs.append("$.inferido no coincide con los campos 'deducido' de la ficha")
    if x.get("positiva", False) != positiva:
        errs.append("$.positiva no coincide con ficha.campos.positiva (sin el campo, es una condición)")
    if positiva and (x["resuelta"] or x["resuelta_en"] is not None):
        errs.append("una positiva no se resuelve: queda fuera de abiertas y de resueltas")
    if positiva and x["peligro_inmediato"]["valor"] is True:
        errs.append("$.peligro_inmediato: una positiva no es urgente")
    h = campos["hora_observacion"]
    if (x["hora_observacion"]["valor"], x["hora_observacion"]["estado"]) != (h["valor"], h["estado"]):
        errs.append("$.hora_observacion no coincide con la de la ficha")
    return errs


def coherencia_capa(a):
    errs = []
    despues = any(e["momento"] == "despues" for e in a["evidencias"])
    if a["estado"] in ("cierre_propuesto", "verificada"):
        if not a["cierre_propuesto_por"]:
            errs.append("falta cierre_propuesto_por")
        if not despues:
            errs.append("cierre sin evidencia 'despues'")
    if a["estado"] == "verificada":
        if not a["verificada_por"]:
            errs.append("verificada sin verificada_por")
        elif a["verificada_por"] == a["cierre_propuesto_por"]:
            errs.append("quien propuso el cierre no puede verificarlo")
    if a["estado"] in ("rechazada", "anulada") and not a["motivo"]:
        errs.append("rechazo o anulación sin motivo")
    return errs


def coherencia_traspaso(t):
    errs = []
    if t["estado"] == "confirmado" and not (t["confirmado_por"] and t["confirmado_en"]):
        errs.append("confirmado sin confirmado_por o confirmado_en")
    if t["borrador_ia"]:
        ids = {i["observacion_id"] for i in t["items"]}
        inventados = [x for x in t["borrador_ia"]["ids_citados"] if x not in ids]
        if inventados:
            errs.append(f"el borrador cita ids que no están en la lista: {inventados}")
    return errs


# ---- IA proactiva (ADR 0020 a 0022)

ORDEN_PRIORIDAD = {None: 0, "baja": 1, "media": 2, "alta": 3}
NO_PERSONAS = {"ia", "reglas", "sistema"}


def _puntaje(r):
    """ADR 0020, sección 2: QR 3, equipo 2, lugar o ubicación padre 2, mismo tipo 1, texto 0 a 1."""
    return (3 * r["mismo_qr"] + 2 * r["mismo_equipo"] + 2 * (r["mismo_lugar"] or r["misma_ubicacion_padre"])
            + r["mismo_tipo"] + r["rango_texto"])


def _razones_miembro(g, m, ids):
    """ADR 0020, sección 8: cada sugerencia dice por qué, parte por parte, y el puntaje es la suma."""
    errs = []
    f, r = m["ficha"], m["razones"]
    if f["id"] != m["id"]:
        errs.append(f"{m['id']}: la ficha corta es de otro reporte")
    if f["sitio"] != g["sitio"]:
        errs.append(f"{m['id']}: la ficha es de otro sitio que el grupo (ADR 0016)")
    if m["sugerido_por"] == "persona":
        if r is not None or m["puntaje"] is not None:
            errs.append(f"{m['id']}: lo agregó una persona y no lleva razones ni puntaje")
        return errs
    if r is None:
        return errs + [f"{m['id']}: sugerido por '{m['sugerido_por']}' sin razones"]
    if m["puntaje"] is None or abs(m["puntaje"] - _puntaje(r)) > 0.01:
        errs.append(f"{m['id']}: el puntaje {m['puntaje']} no es la suma de sus razones ({round(_puntaje(r), 2)})")
    if r["comparado_con"] == m["id"] or r["comparado_con"] not in ids:
        errs.append(f"{m['id']}: comparado con un reporte que no es otro miembro del grupo")
    if not 0 <= r["rango_texto"] <= 1:
        errs.append(f"{m['id']}: rango de texto fuera de 0 a 1")
    if m["sugerido_por"] == "ia" and r["comparacion"] is None:
        errs.append(f"{m['id']}: sugerido por la IA sin lo que dijo el modelo")
    if m["sugerido_por"] == "reglas" and (r["comparacion"] is not None or r["motivo"] is not None):
        errs.append(f"{m['id']}: sugerido por reglas con una comparación del modelo")
    if m["sugerido_por"] == "ia" and g["modo"] != "real":
        errs.append(f"{m['id']}: en modo '{g['modo']}' no compara el modelo")
    return errs


def coherencia_grupo(g):
    """ADR 0020: urgencia = máxima de los miembros sugeridos o vinculados; vincular exige una persona."""
    errs = []
    activos = [m for m in g["miembros"] if m["estado"] in ("sugerido", "vinculado")]
    esperado = {"peligro_inmediato": any(m["peligro_inmediato"] is True for m in activos),
                "confirmar_urgencia": any(m["confirmar_urgencia"] for m in activos),
                "prioridad": max((m["prioridad"] for m in activos), key=lambda p: ORDEN_PRIORIDAD[p], default=None)}
    if g["urgencia"] != esperado:
        errs.append(f"la urgencia del grupo {g['urgencia']} no es la máxima de sus miembros {esperado} (regla 5)")
    ids = [m["id"] for m in g["miembros"]]
    if len(ids) != len(set(ids)):
        errs.append("un reporte figura dos veces en el grupo")
    for m in g["miembros"]:
        errs += _razones_miembro(g, m, ids)
        if m["estado"] != "sugerido" and (not m["decidido_por"] or m["decidido_por"] in NO_PERSONAS):
            errs.append(f"{m['id']}: '{m['estado']}' sin una persona que lo decida (regla 2)")
        if m["estado"] == "desvinculado" and not m["motivo"]:
            errs.append(f"{m['id']}: desvinculado sin motivo")
    vinculados = sum(m["estado"] == "vinculado" for m in g["miembros"])
    if g["estado"] in ("confirmado", "cerrado") and (vinculados < 2 or not g["confirmado_por"]):
        errs.append("un grupo confirmado necesita dos reportes vinculados y quién lo confirmó")
    if g["estado"] == "propuesto" and vinculados:
        errs.append("un grupo propuesto no puede tener reportes vinculados")
    if g["estado"] == "anulado" and not g["motivo"]:
        errs.append("grupo anulado sin motivo")
    if g["modo"] == "simulado" and "simulado" not in (g["rotulo"] or ""):
        errs.append("modo simulado sin el rótulo (regla 1)")
    return errs


COPILOTO_FIJOS = {
    "sin_datos": "No encontré observaciones que respondan esa pregunta en tu sitio y en el período consultado.",
    "peligro": "Si hay peligro inmediato, avisá por radio o teléfono. Para registrarlo, usá la captura.",
    "no_disponible": "El copiloto no está disponible en esta instalación.",
    "personas": "El copiloto no informa quién reporta ni quién revisa.",
    "tope": "Llegaste al tope de hoy.",
}
COPILOTO_SIN_CONSULTAR = ("peligro", "no_disponible", "personas")
COPILOTO_ROTULO = "Respuesta generada por IA a partir de las fichas citadas. Revisá las fichas antes de decidir."
REQUERIDO_POR_HERRAMIENTA = {"contar": "unidad", "buscar_texto": "texto", "detalle": "id", "listar": "orden"}


def _marcas_copiloto(r):
    """ADR 0021, sección 3: cada cita dice dónde está su [n]; cada [n] del texto es de una cita; numeradas por aparición."""
    errs, texto, declaradas = [], r["texto"], set()
    if [c["numero"] for c in r["citas"]] != list(range(1, len(r["citas"]) + 1)):
        errs.append("las citas no están numeradas 1, 2, 3…")
    if len({c["id"] for c in r["citas"]}) != len(r["citas"]):
        errs.append("la misma ficha citada dos veces con números distintos")
    for c in r["citas"]:
        marca = f"[{c['numero']}]"
        if c["ficha"]["id"] != c["id"]:
            errs.append(f"cita {marca}: la ficha corta es de otro reporte")
        if not c["posiciones"]:
            errs.append(f"cita {marca}: no tiene marca en el texto")
        for p in c["posiciones"]:
            if texto[p:p + len(marca)] != marca:
                errs.append(f"cita {marca}: la marca no está en la posición {p}")
            declaradas.add((p, c["numero"]))
    for m in re.finditer(r"\[(\d+)\]", texto):
        if (m.start(), int(m.group(1))) not in declaradas:
            errs.append(f"la marca {m.group(0)} del texto no tiene cita")
    primeras = [min(c["posiciones"]) for c in r["citas"] if c["posiciones"]]
    if primeras != sorted(primeras):
        errs.append("las citas no están numeradas en el orden en que aparecen")
    return errs


def coherencia_copiloto(r):
    """ADR 0021: citas y cifras salen de las consultas de la misma pregunta; respuestas fijas; rótulo."""
    errs = []
    consultas = {q["id"]: q for q in r["consultas"]}
    if len(consultas) != len(r["consultas"]):
        errs.append("dos consultas con el mismo id")
    for q in r["consultas"]:
        par = q["parametros"]
        falta = REQUERIDO_POR_HERRAMIENTA[q["herramienta"]]
        if falta not in par:
            errs.append(f"{q['id']}: '{q['herramienta']}' sin '{falta}'")
        if "limite" in par and not 1 <= par["limite"] <= 20:
            errs.append(f"{q['id']}: límite fuera de 1 a 20")
        if q["herramienta"] == "contar" and q["resultado"]["ids"]:
            errs.append(f"{q['id']}: 'contar' no devuelve ids")
    for c in r["citas"]:
        vistos = set()
        for qid in c["consultas"]:
            q = consultas.get(qid)
            if q is None:
                errs.append(f"cita {c['id']}: la consulta {qid} no existe")
            elif q["herramienta"] == "contar":
                errs.append(f"cita {c['id']}: {qid} es un conteo y no da fichas")
            else:
                vistos |= set(q["resultado"]["ids"])
        if c["id"] not in vistos:
            errs.append(f"cita {c['id']}: no salió de ninguna consulta de esta pregunta")
    errs += _marcas_copiloto(r)
    valores = set()
    for f in r["cifras"]:
        q = consultas.get(f["consulta"])
        if q is None:
            errs.append(f"cifra {f['marca']}: la consulta no existe")
            continue
        res = q["resultado"]
        real = res["n"] if f["clave"] is None else next((g["n"] for g in res["grupos"] if g["clave"] == f["clave"]), None)
        if real != f["valor"]:
            errs.append(f"cifra {f['marca']}: dice {f['valor']} y la consulta da {real}")
        valores.add(f["valor"])
    for num in re.findall(r"\b\d+\b", re.sub(r"\[\d+\]", "", r["texto"])):
        if int(num) not in valores:
            errs.append(f"el texto dice {num} y no es una cifra de las consultas")
    if "{{" in r["texto"]:
        errs.append("quedó una marca sin reemplazar")
    fijo = COPILOTO_FIJOS.get(r["estado"])
    if fijo and r["texto"] != fijo:
        errs.append(f"estado '{r['estado']}' con un texto distinto del fijo")
    if r["estado"] in COPILOTO_FIJOS and (r["citas"] or r["cifras"]):
        errs.append(f"estado '{r['estado']}' con citas o cifras")
    if r["estado"] == "sin_datos" and any(q["resultado"]["ids"] or q["resultado"]["n"] or q["resultado"]["grupos"]
                                          for q in r["consultas"]):
        errs.append("'sin_datos' con consultas que sí devolvieron algo")
    if r["estado"] in COPILOTO_SIN_CONSULTAR and r["consultas"]:
        errs.append(f"estado '{r['estado']}' no consulta")
    if r["estado"] == "respondida" and r["modo"] != "simulado" and r["rotulo"] != COPILOTO_ROTULO:
        errs.append("respuesta redactada sin el rótulo")
    if r["modo"] == "simulado" and "simulado" not in (r["rotulo"] or ""):
        errs.append("modo simulado sin el rótulo (regla 1)")
    if (r["citas_quitadas"] or r["cifras_quitadas"]) and not r["avisos"]:
        errs.append("se quitaron citas o cifras sin avisar")
    return errs


EJES_POR_TIPO = {"equipo_tipo_turno": [{"equipo", "tipo_condicion", "turno"}],
                 "leves_en_aumento": [{"tipo_condicion"}, {"sector"}],
                 "vencidas_por_sector": [{"sector"}]}


def _miembros_alerta(a):
    """ADR 0022, sección 1: cada miembro es del sitio, revisado y real, del tipo que pide la alerta y dentro de la ventana."""
    errs, ejes, desde, hasta = [], a["ejes"], a["ventana"]["desde"][:10], a["ventana"]["hasta"][:10]
    for m in a["miembros"]:
        f, es_accion = m["ficha"], m["tipo"] == "accion"
        if f["sitio"] != a["sitio"]:
            errs.append(f"{m['id']}: de otro sitio que la alerta")
        if not f["revisada"] or f["simulada"]:
            errs.append(f"{m['id']}: un patrón cuenta solo fichas revisadas y reales")
        if es_accion != (a["tipo"] == "vencidas_por_sector") or es_accion != (m["accion"] is not None):
            errs.append(f"{m['id']}: las acciones van solo en 'vencidas_por_sector', con su vencimiento")
        if m["reportes"] < 1:
            errs.append(f"{m['id']}: una condición tiene al menos un reporte")
        if es_accion:
            if m["accion"] and m["accion"]["vence_en"][:10] >= hasta:
                errs.append(f"{m['id']}: la acción no está vencida")
            continue
        if not desde <= f["fecha"][:10] <= hasta:
            errs.append(f"{m['id']}: fuera de la ventana")
        for eje in ("equipo", "tipo_condicion"):
            if eje in ejes and f[eje] != ejes[eje]:
                errs.append(f"{m['id']}: no es del {eje} de la alerta")
        if a["tipo"] == "leves_en_aumento" and f["prioridad"] != "baja":
            errs.append(f"{m['id']}: 'leves_en_aumento' cuenta solo prioridad baja")
    if (a["tipo"] == "equipo_tipo_turno" and not a["turno_desde_recibido"]
            and any(m["ficha"]["fecha_origen"] == "recibido" for m in a["miembros"])):
        errs.append("un turno sacado de la hora de recepción sin avisarlo")
    return errs


def coherencia_alerta(a):
    """ADR 0022: n = miembros, n >= umbral, ejes según el tipo, leves con el doble, miembros que encajan, revisión con persona."""
    errs = []
    ids = [m["id"] for m in a["miembros"]]
    if a["n"] != len(ids) or len(set(ids)) != len(ids):
        errs.append(f"n = {a['n']} y hay {len(set(ids))} miembros distintos")
    errs += _miembros_alerta(a)
    if a["n"] < a["umbral"]["valor"]:
        errs.append("una alerta bajo el umbral")
    if not any(req <= set(a["ejes"]) for req in EJES_POR_TIPO[a["tipo"]]):
        errs.append(f"'{a['tipo']}' sin los ejes que le corresponden")
    if a["tipo"] == "leves_en_aumento":
        if a["n_anterior"] is None or a["n"] < 2 * a["n_anterior"]:
            errs.append("'leves_en_aumento' sin el doble que la ventana anterior")
    elif a["n_anterior"] is not None:
        errs.append("n_anterior solo va en 'leves_en_aumento'")
    if a["estado"] == "nueva" and (a["revisada_por"] or a["revisada_en"]):
        errs.append("una alerta nueva no tiene revisión")
    if a["estado"] != "nueva" and not (a["revisada_por"] and a["revisada_en"]):
        errs.append(f"'{a['estado']}' sin quién o sin cuándo (HU-111)")
    if a["estado"] == "descartada" and not a["motivo"]:
        errs.append("descartada sin motivo")
    return errs


SIN_ANTECEDENTES = "No hay acciones cerradas y verificadas parecidas en tu sitio. La acción se define sin antecedentes."
SUGERENCIA_SIN_IA = "Casos parecidos por reglas, sin IA."


def coherencia_sugerencia(s):
    """ADR 0022: cada ítem cita casos que están en la lista; 'sin antecedentes' sin casos ni ítems y con el aviso fijo."""
    errs = []
    refs = [c["ref"] for c in s["casos"]]
    if len(refs) != len(set(refs)):
        errs.append("dos casos con la misma ref")
    items = [("contencion", i) for i in s["contencion"]] + [("causa_raiz", i) for i in s["causa_raiz"]]
    for lista, it in items:
        if not it["citas"]:
            errs.append(f"{lista}: un ítem sin cita")
        for c in it["citas"]:
            if c not in refs:
                errs.append(f"{lista}: cita {c} que no está entre los casos")
    if s["sin_antecedentes"]:
        if s["casos"] or items:
            errs.append("'sin antecedentes' con casos o ítems")
        if SIN_ANTECEDENTES not in s["avisos"]:
            errs.append("'sin antecedentes' sin el aviso fijo")
    elif not s["casos"]:
        errs.append("sin casos y sin marcar 'sin antecedentes'")
    if (s["condicion"]["observacion"] is None) == (s["condicion"]["grupo_id"] is None):
        errs.append("la condición es una observación o un grupo, una de las dos")
    if items and s["modo"] != "simulado" and not s["rotulo"]:
        errs.append("sugerencia redactada sin rótulo")
    if s["modo"] == "simulado" and "simulado" not in (s["rotulo"] or ""):
        errs.append("modo simulado sin el rótulo (regla 1)")
    if s["items_quitados"] and not s["avisos"]:
        errs.append("se quitaron ítems sin avisar")
    for c in s["casos"]:
        if not c["ficha"]["revisada"]:
            errs.append(f"caso {c['ref']}: su condición no está revisada")
    if s["modo"] == "sin_ia":
        if items or s["items_quitados"]:
            errs.append("sin IA externa no se redacta contención ni causa raíz: solo la lista de casos")
        if s["modelo"] is not None:
            errs.append("sin IA externa no hay modelo")
        if s["casos"] and s["rotulo"] != SUGERENCIA_SIN_IA:
            errs.append(f"la lista sin IA va con el rótulo '{SUGERENCIA_SIN_IA}'")
    return errs


# ---- Capacidades de campo (ADR 0025)

def coherencia_estado_equipo(e):
    """Decisión 2 y ADR 0026: la vista pública lleva tipo, texto y fecha con la hora de la copia, solo de lo vigente, sin id,
    sitio ni persona; la interna lleva id, sitio y persona, sin copia_en; poner pide texto."""
    errs = []
    if e["vista"] == "publica":
        for campo, que in (("actor", "quién lo puso"), ("id", "ids internos"), ("sitio", "el sitio")):
            if campo in e:
                errs.append(f"la vista pública (QR, lista de equipos) no publica {que} ({campo})")
        if e["accion"] != "puesto":
            errs.append("la vista pública muestra solo lo vigente")
        if not e.get("copia_en"):
            errs.append("la vista pública lleva la hora de la copia (copia_en)")
    else:
        for campo in ("actor", "id", "sitio"):
            if campo not in e:
                errs.append(f"la vista interna lleva {campo}")
        if "copia_en" in e:
            errs.append("copia_en es solo de la vista pública")
    if e["accion"] == "puesto" and not (e["texto"] or "").strip():
        errs.append("poner un estado crítico pide texto")
    return errs


def _coherencia_resultado(resultado, motivo, ruta):
    if (resultado == "no_accesible") != bool((motivo or "").strip()):
        return [f"{ruta}: el motivo va solo y siempre en 'no_accesible'"]
    return []


def coherencia_ronda(r):
    """Decisión 4: ordena la secuencia; motivo en no_accesible; registro en con_novedad, que no se marca visto; huecos a la
    vista."""
    errs = []
    secs = [i["secuencia"] for i in r["items"]]
    if any(s < 1 for s in secs):
        errs.append("la secuencia empieza en 1")
    if len(set(secs)) != len(secs):
        errs.append("dos ítems con la misma secuencia")
    if secs != sorted(secs):
        errs.append("los ítems van en orden de secuencia, no de hora")
    for i in r["items"]:
        ruta = f"$.items[secuencia {i['secuencia']}]"
        errs += _coherencia_resultado(i["resultado"], i["motivo"], ruta)
        if (i["resultado"] == "con_novedad") != (i["registro_id"] is not None):
            errs.append(f"{ruta}: el registro va solo y siempre en 'con_novedad'")
        if i["resultado"] == "con_novedad" and i["visto"] is not None:
            errs.append(f"{ruta}: una novedad no se marca vista: se revisa en la bandeja")
        if i["resultado"] == "con_novedad" and i["id"] != i["registro_id"]:
            errs.append(f"{ruta}: una novedad no tiene id aparte: su id es el del registro (ADR 0025, 5.4)")
    if (r["cerrada_cliente"] is None) != (r["items_declarados"] is None):
        errs.append("cerrada_cliente e items_declarados van juntos")
    if r["items_declarados"] is not None and secs and max(secs) > r["items_declarados"]:
        errs.append("hay una secuencia mayor que items_declarados")
    tope = r["items_declarados"] if r["items_declarados"] is not None else max(secs, default=0)
    esperado = sorted(set(range(1, tope + 1)) - set(secs))
    if sorted(r["faltan"]) != esperado:
        errs.append(f"faltan dice {sorted(r['faltan'])} y los huecos son {esperado}: un hueco no se saltea")
    return errs


CAMPOS_RONDA_COLA = ("ronda_id", "secuencia", "resultado", "motivo", "como", "items_declarados", "iniciada_cliente",
                     "cerrada_cliente")


def coherencia_cola(it):
    """ADR 0025: un ítem de ronda lleva secuencia; la novedad va como registro; el cierre lleva cuántos ítems hubo. 5.1 a
    5.5: el respaldo guarda solo registros y aclaraciones sin enviar; con sesión, el nombre es el de la sesión; solo un
    registro guarda la vista del servidor, y un urgente con su motivo; un ítem de ronda nunca va por la ruta vieja."""
    errs = []
    g = it.get
    if it["estado"] == "en_respaldo":
        if it["tipo"] not in ("registro", "aclaracion") or g("ronda_id"):
            errs.append("el respaldo guarda registros y aclaraciones; la ronda no anota mientras obsex no abre (5.1)")
        if it["intentos"] or it["metadatos_confirmados"] or g("ultimo_status") is not None:
            errs.append("lo del respaldo no se envió todavía: se envía cuando pasa a la cola (5.1)")
    if g("usuario_al_guardar") and not (g("reportante") or "").strip():
        errs.append("con sesión, el nombre es el de la sesión (5.2)")
    vista = g("vista_servidor")
    if vista is not None:
        if it["tipo"] != "registro":
            errs.append("solo un registro guarda lo que dijo el servidor (5.3)")
        if any(o["urgente"] and not (o["motivo"] or "").strip() for o in vista["observaciones"]):
            errs.append("un urgente guarda su motivo: es el texto del 'Avisar ya' (5.3, regla 5)")
    if it["tipo"] in ("ronda_item", "ronda_cierre") and it.get("reenvios_404", 0):
        errs.append("un ítem de ronda nunca va por la ruta vieja: espera a que el servidor reciba rondas (5.5)")
    sec = g("secuencia")
    sec_ok = isinstance(sec, int) and not isinstance(sec, bool) and sec >= 1
    if it["tipo"] == "ronda_item":
        if not g("ronda_id"):
            errs.append("un ítem de ronda lleva ronda_id")
        if not sec_ok:
            errs.append("un ítem de ronda lleva secuencia entera desde 1 (la hora del celular no ordena)")
        if g("resultado") not in ("sin_novedad", "no_accesible"):
            errs.append("un ronda_item es 'sin_novedad' o 'no_accesible'; una novedad va como registro, con su relato")
        errs += _coherencia_resultado(g("resultado"), g("motivo"), "$")
        if not g("como") or not g("equipo"):
            errs.append("un ítem de ronda dice qué equipo y cómo se identificó (qr o selector)")
        if it["adjuntos"]:
            errs.append("un ítem de ronda sin relato no lleva adjuntos")
    elif it["tipo"] == "ronda_cierre":
        n = g("items_declarados")
        if not g("ronda_id") or not g("cerrada_cliente") or not isinstance(n, int) or isinstance(n, bool) or n < 0:
            errs.append("el cierre lleva ronda_id, cerrada_cliente e items_declarados")
        if sec is not None or it["adjuntos"]:
            errs.append("el cierre no lleva secuencia ni adjuntos")
    elif it["tipo"] == "registro" and g("ronda_id"):
        if not sec_ok or g("resultado") != "con_novedad" or not g("como"):
            errs.append("un registro de una ronda es 'con_novedad', con su secuencia y cómo se identificó el equipo")
        if g("motivo") is not None or g("items_declarados") is not None:
            errs.append("una novedad no lleva motivo ni items_declarados")
    else:
        errs += [f"{k} es solo de la ronda" for k in CAMPOS_RONDA_COLA if g(k) is not None]
    return errs


def coherencia_ronda_lote(lote):
    """ADR 0025, 5.6 y 5.8: al menos un ítem, en orden de secuencia, sin ids repetidos; motivo solo en no_accesible."""
    errs = []
    secs = [i["secuencia"] for i in lote["items"]]
    if not secs:
        errs.append("un lote lleva al menos un ítem")
    if any(s < 1 for s in secs) or any(b <= a for a, b in zip(secs, secs[1:])):
        errs.append("los ítems del lote van en orden de secuencia, desde 1 y sin repetir")
    ids = [i["id"] for i in lote["items"]]
    if len(set(ids)) != len(ids):
        errs.append("dos ítems del lote con el mismo id")
    for i in lote["items"]:
        errs += _coherencia_resultado(i["resultado"], i["motivo"], f"$.items[secuencia {i['secuencia']}]")
    return errs


def coherencia_ronda_lote_respuesta(r):
    """ADR 0025, 5.8: un resultado por ítem; el error va solo y siempre en 400 y 409."""
    errs = []
    ids = [x["id"] for x in r["resultados"]]
    if len(set(ids)) != len(ids):
        errs.append("dos resultados para el mismo ítem")
    for x in r["resultados"]:
        if (x["status"] in (400, 409)) != bool((x["error"] or "").strip()):
            errs.append(f"{x['id']}: el error va solo y siempre en 400 y 409")
    return errs


TIPO_EVENTO = {"observacion.aprobada": ("observacion", ("aprobada",), False),
               "observacion.corregida": ("observacion", ("corregida",), False),
               "observacion.descartada": ("observacion", ("descartada",), False),
               "observacion.resuelta": ("observacion", ("aprobada", "corregida"), True),
               "accion.creada": ("accion", ("abierta",), False),
               "accion.verificada": ("accion", ("verificada",), False)}


def coherencia_webhook_evento(e):
    """ADR 0027, sección 4: el tipo dice el objeto y el estado; el texto va solo con incluye_texto; un confidencial, con la
    fecha sola y sin texto (ADR 0026)."""
    errs = []
    d = e["data"]
    objeto, estados, resuelta = TIPO_EVENTO[e["type"]]
    if d["objeto"] != objeto or d["estado"] not in estados:
        errs.append(f"'{e['type']}' es de una {objeto} en {' o '.join(estados)}, no de una {d['objeto']} en {d['estado']}")
    if objeto == "observacion":
        if d["resuelta"] != resuelta or (d["horas"]["resuelta"] is not None) != resuelta:
            errs.append("'resuelta' y su hora van solo y siempre en observacion.resuelta")
        if d["id"] != d["observacion_id"] or d["nivel"] is not None or d["horas"]["vence"] is not None:
            errs.append("una observación es su propio observacion_id, sin nivel ni vencimiento")
    elif d["nivel"] is None or d["horas"]["vence"] is None or d["id"] == d["observacion_id"]:
        errs.append("una acción lleva su nivel, su vencimiento y la observación de la que nace")
    if d["texto"] is not None and not d["incluye_texto"]:
        errs.append("el texto viaja solo con incluye_texto, que aprueba una segunda persona (decisión 5)")
    if d["confidencial"]:
        if d["texto"] is not None:
            errs.append("un confidencial no lleva texto, aunque el destino tenga incluye_texto (ADR 0026)")
        if any(h is not None and len(h) != 10 for h in d["horas"].values()):
            errs.append("un confidencial lleva las horas solo con la fecha (AAAA-MM-DD), como el CSV (ADR 0026)")
    return errs


def _ref_env(v):
    return isinstance(v, str) and re.fullmatch(r"OBSEX_[A-Z0-9_]+", v) is not None


def coherencia_destino(d):
    """ADR 0027, sección 6: cada tipo con lo suyo; los secretos en .env, por nombre; el texto solo en un webhook y con dos
    personas; encendido solo con el aviso T5 al día."""
    errs = []
    t = d["tipo"]
    if (t == "webhook") != (d["url"] is not None) or (t == "webhook") != (d["ref_secreto"] is not None):
        errs.append("un webhook lleva su url y la referencia a su secreto; los otros tipos no")
    if d["url"] is not None:
        if not d["url"].startswith("https://"):
            errs.append("la url de un webhook es https")
        elif "@" in d["url"].split("/")[2]:
            errs.append("la url no lleva usuario ni clave: el secreto va en .env")
    for k in ("ref_secreto", "ref_url"):
        if d[k] is not None and not _ref_env(d[k]):
            errs.append(f"{k} es el nombre de una variable de .env (OBSEX_…), nunca el secreto ni la URL (regla 6)")
    if (t == "teams") != (d["ref_url"] is not None):
        errs.append("Teams lleva la referencia a la URL de su flujo, y solo Teams")
    if t != "correo" and d["para"] is not None:
        errs.append("una dirección fija ('para') es solo de un correo")
    if t == "webhook" and d["uso"] != "eventos":
        errs.append("un webhook es de eventos; los avisos salen por Teams o por correo")
    if (d["uso"] == "avisos") != (d["escalon"] is not None):
        errs.append("un destino de avisos dice su escalón, y solo ese")
    if (d["uso"] == "eventos") != bool(d["eventos"]) or len(set(d["eventos"] or [])) != len(d["eventos"] or []):
        errs.append("un destino de eventos dice qué tipos recibe, sin repetir")
    if d["escalon"] == 3 and t != "teams" and not d["para"]:
        errs.append("el jefe de sitio no tiene bandeja: necesita Teams o una dirección de correo")
    it = d["incluye_texto"]
    if it["activo"]:
        if t != "webhook":
            errs.append("Teams y el correo nunca llevan el texto de la ficha (decisión 9)")
        if not it["pedido_por"] or not it["aprobado_por"] or not it["en"] or it["pedido_por"] == it["aprobado_por"]:
            errs.append("incluye_texto lo pide una persona y lo aprueba otra, con fecha (decisión 5)")
    if d["activo"] and not d["aviso_t5"]:
        errs.append("un destino se enciende con el aviso T5 ('qué se envía a quién') al día (decisión 5)")
    return errs


DESTINATARIO_ESCALON = {1: "analista_hse", 2: "supervisor_turno", 3: "jefe_sitio"}


def coherencia_regla_aviso(r):
    """ADR 0027, sección 3: escala solo lo crítico, en tres escalones en orden; el resumen va por turno y no escala."""
    errs = []
    if r["disparo"] == "resumen_turno":
        if r["escalones"]:
            errs.append("el resumen por turno no escala")
        if not r["turnos"]:
            errs.append("el resumen por turno dice sus turnos")
    else:
        if r["nivel"] != "critico":
            errs.append("solo escala lo crítico; la prioridad alta va al resumen por turno (decisión 2)")
        if r["turnos"] is not None:
            errs.append("los turnos son del resumen; el escalamiento usa los del sitio para el tope")
        esc = r["escalones"]
        if [e["escalon"] for e in esc] != [1, 2, 3] or any(DESTINATARIO_ESCALON[e["escalon"]] != e["destinatario"]
                                                           for e in esc):
            errs.append("tres escalones en orden: analista_hse, supervisor_turno y jefe de sitio (decisión 6)")
        horas = [e["horas"] for e in esc]
        if horas != sorted(horas) or (horas and (horas[0] < 0 or horas[-1] > 720)):
            errs.append("las horas de los escalones van de menor a mayor, desde 0 y hasta 720")
    for tr in r["turnos"] or []:
        if not all(re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", tr[k]) for k in ("desde", "hasta")) \
                or tr["desde"] == tr["hasta"]:
            errs.append(f"el turno {tr['nombre']} va de HH:MM a otra HH:MM")
    if len({tr["nombre"] for tr in r["turnos"] or []}) != len(r["turnos"] or []):
        errs.append("dos turnos con el mismo nombre")
    if not -720 <= r["desfase_min"] <= 840:
        errs.append("el desfase del sitio va de -720 a 840 minutos (UTC-12 a UTC+14)")
    if not 0 <= r["silencio_horas"] <= 72 or not 1 <= r["tope_por_rol_turno"] <= 100:
        errs.append("el silencio va de 0 a 72 horas y el tope de 1 a 100")
    return errs


def coherencia_entrega(e):
    """ADR 0027, sección 5: con un evento o con un aviso; intentos numerados; entregada solo con un 2xx al final; pendiente con
    su próximo intento. Una bloqueada puede tener intentos: el destino dejó de aceptar lo simulado, o la dirección pasó a ser
    privada."""
    errs = []
    if (e["evento_id"] is None) == (e["aviso_id"] is None):
        errs.append("una entrega es de un evento o de un aviso, no de los dos")
    if e["tipo_destino"] == "webhook" and e["evento_id"] is None:
        errs.append("un webhook solo lleva eventos")
    its = e["intentos"]
    if [i["n"] for i in its] != list(range(1, len(its) + 1)):
        errs.append("los intentos van numerados desde 1, sin huecos")
    if any(not re.fullmatch(r"[0-9a-f]{64}", i["hash_cuerpo"]) for i in its):
        errs.append("el hash del cuerpo es un sha256 en hexadecimal")
    ok = [i["status"] is not None and 200 <= i["status"] <= 299 for i in its]
    est = e["estado"]
    if est == "entregada":
        if not ok or not ok[-1] or any(ok[:-1]) or not e["entregada_en"]:
            errs.append("entregada es el último intento con un 2xx (y ninguno antes), con su hora")
    elif any(ok) or e["entregada_en"]:
        errs.append("sin entregar no hay ningún 2xx ni hora de entrega")
    if (est == "pendiente") != (e["proximo_intento"] is not None):
        errs.append("el próximo intento va solo y siempre en una pendiente")
    if est == "fallida" and not its:
        errs.append("una fallida tiene al menos un intento")
    return errs


COHERENCIA = {"ficha_v2": coherencia_ficha, "observacion_v1": coherencia_observacion_v1,
              "capa": coherencia_capa, "traspaso": coherencia_traspaso, "grupo": coherencia_grupo,
              "copiloto_respuesta": coherencia_copiloto, "alerta_patron": coherencia_alerta,
              "sugerencia_capa": coherencia_sugerencia, "estado_equipo": coherencia_estado_equipo,
              "ronda": coherencia_ronda, "cola": coherencia_cola, "ronda_lote": coherencia_ronda_lote,
              "ronda_lote_respuesta": coherencia_ronda_lote_respuesta,
              "webhook_evento": coherencia_webhook_evento, "destino": coherencia_destino,
              "regla_aviso": coherencia_regla_aviso, "entrega": coherencia_entrega}


# ------------------------------------------------------------------ 1 y 2: esquemas y ejemplos

def palabras_fuera(esq, ruta="$"):
    """Palabras de JSON Schema que app/validar.py ignoraría en silencio."""
    fuera = []
    if isinstance(esq, dict):
        for k, v in esq.items():
            if k not in PALABRAS_DEL_VALIDADOR | ANOTACIONES:
                fuera.append(f"{ruta}.{k}")
            if k == "properties":
                for p, sub in v.items():
                    fuera += palabras_fuera(sub, f"{ruta}.properties.{p}")
            elif k == "items":
                fuera += palabras_fuera(v, f"{ruta}.items")
    return fuera


def comprobar_ejemplos():
    print("Esquemas y ejemplos")
    for nombre, archivo in ESQUEMAS.items():
        esq = leer(AQUI / archivo)
        fuera = palabras_fuera(esq)
        chequeo(f"{archivo}: solo usa palabras de app/validar.py", not fuera, "anotar: " + ", ".join(fuera[:5]))
        ejemplos = sorted((AQUI / "ejemplos" / nombre).glob("*.json"))
        if nombre == "cola_transiciones":
            ejemplos = [AQUI / "cola_transiciones.json"] + ejemplos
        validos = [e for e in ejemplos if not e.name.startswith("invalido")]
        invalidos = [e for e in ejemplos if e.name.startswith("invalido")]
        chequeo(f"{nombre}: al menos 1 ejemplo inválido", len(invalidos) >= 1)
        chequeo(f"{nombre}: al menos 2 ejemplos válidos (cola_transiciones: el archivo real)",
                len(validos) >= (1 if nombre == "cola_transiciones" else 2))
        coh = COHERENCIA.get(nombre)
        for e in validos:
            datos = leer(e)
            errs = validar(esq, datos)
            chequeo(f"{nombre}/{e.name}: pasa el esquema", not errs, "; ".join(errs[:3]))
            if coh and not errs:
                ce = coh(datos)
                chequeo(f"{nombre}/{e.name}: pasa la coherencia", not ce, "; ".join(ce[:3]))
        for e in invalidos:
            datos = leer(e)
            errs = validar(esq, datos)
            ce = coh(datos) if (coh and not errs) else []
            por = "el esquema" if errs else ("la coherencia" if ce else "nada")
            chequeo(f"{nombre}/{e.name}: falla (por {por})", bool(errs or ce),
                    "un ejemplo inválido pasó todo")
            if e.name.startswith("invalido_coherencia"):
                chequeo(f"{nombre}/{e.name}: pasa el esquema y lo frena la coherencia", not errs and bool(ce))


# ------------------------------------------------------------------ 3: máquina de estados de la cola

def comprobar_maquina():
    print("Máquina de estados de la cola")
    m = leer(AQUI / "cola_transiciones.json")
    estados = [e["id"] for e in m["estados"]]
    enum_item = leer(AQUI / "cola.schema.json")["properties"]["estado"]["enum"]
    chequeo("los estados de la máquina son los del ítem de la cola", sorted(estados) == sorted(enum_item))
    chequeo("no hay estados repetidos", len(estados) == len(set(estados)))
    for e in estados:
        entra = [t for t in m["transiciones"] if t["hacia"] == e and t["desde"] != e]
        sale = [t for t in m["transiciones"] if t["desde"] == e and t["hacia"] != e]
        chequeo(f"'{e}' tiene una transición de entrada", bool(entra))
        chequeo(f"'{e}' tiene una transición de salida", bool(sale))

    def alcanzables(desde, aristas):
        vistos, pila = {desde}, [desde]
        while pila:
            n = pila.pop()
            for a, b in aristas:
                if a == n and b not in vistos:
                    vistos.add(b)
                    pila.append(b)
        return vistos

    ida = [(t["desde"], t["hacia"]) for t in m["transiciones"]]
    vuelta = [(b, a) for a, b in ida]
    desde_inicio = alcanzables("inicio", ida)
    hasta_fin = alcanzables("fin", vuelta)
    chequeo("todos los estados se alcanzan desde 'inicio'", set(estados) <= desde_inicio,
            str(set(estados) - desde_inicio))
    chequeo("desde todos los estados se puede llegar a 'fin' (ninguno atrapa)", set(estados) <= hasta_fin,
            str(set(estados) - hasta_fin))


def comprobar_estado_y_qr():
    """El estado crítico (ADR 0025) y el QR público (ADR 0026, seguridad-datos) dicen lo mismo: leyenda, tipos y tope del texto."""
    print("Estado crítico: el contrato del modelo y el del QR")
    e = leer(AQUI / "estado_equipo.schema.json")["properties"]
    q = leer(AQUI / "seguridad" / "qr_estado_equipo.schema.json")["properties"]
    qe = q["estados"]["items"]["properties"]
    chequeo("la leyenda fija es la misma en los dos", e["leyenda"]["enum"] == q["leyenda"]["enum"])
    chequeo("los tipos son los mismos", e["tipo"]["enum"] == qe["tipo"]["enum"])
    chequeo("el tope del texto es el mismo", e["texto"]["maxLength"] == qe["texto"]["maxLength"])
    chequeo("el aviso sin estados no muestra el equipo como liberado",
            all("no indica" in a for a in q["aviso_sin_estados"]["enum"]))


# ------------------------------------------------------------------ 4: migraciones del ADR 0013

MIGRACION_0001 = RAIZ / "app" / "bd" / "migraciones" / "m0001_esquema_2_4_1.py"


def _esquema_de_hoy():
    arbol = ast.parse(MIGRACION_0001.read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", None) == "TABLAS" for t in nodo.targets):
            return ";\n".join(ast.literal_eval(nodo.value)) + ";\n"
    raise RuntimeError(f"no encontré TABLAS en {MIGRACION_0001.relative_to(RAIZ).as_posix()}")


ADR_CON_MIGRACIONES = ["0013-modelo-de-datos-extendido.md", "0025-capacidades-de-campo.md", "0020-agrupacion-de-reportes.md",
                       "0021-copiloto-preguntale-a-obsex.md", "0022-patrones-y-sugerencia-de-capa.md",
                       "0027-integraciones-y-avisos.md"]


def _bloques_sql():
    texto = "".join((RAIZ / "docs" / "decisiones" / f).read_text(encoding="utf-8") for f in ADR_CON_MIGRACIONES)
    bloques = {}
    for b in re.findall(r"```sql\n(.*?)```", texto, re.S):
        m = re.match(r"-- (subir|bajar) (\w+)\n", b)
        if m:
            bloques[(m.group(1), m.group(2))] = b[m.end():]
    return bloques


def _sentencias(sql):
    actual, salida = "", []
    for linea in sql.splitlines(keepends=True):
        actual += linea
        if sqlite3.complete_statement(actual):
            salida.append(actual.strip())
            actual = ""
    if actual.strip():
        raise ValueError("sentencia incompleta: " + actual[:80])
    return salida


def _foto(c):
    tablas = c.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name").fetchall()
    columnas = {}
    for (tipo, nombre, _) in tablas:
        if tipo == "table":
            columnas[nombre] = c.execute(f"PRAGMA table_info({nombre})").fetchall()
    return tablas, columnas


def _falla_sql(c, sql, args=(), por=None):
    """True si la base rechaza la sentencia; con `por`, solo si el error dice ese texto (para saber qué la frenó)."""
    try:
        c.execute(sql, args)
        return False
    except sqlite3.DatabaseError as e:
        return por is None or por in str(e)


CERO = "0" * 64
CADENA = RAIZ / "docs" / "contratos" / "seguridad" / "ejemplos" / "cadena-valida.jsonl"
COLUMNAS_AUDITORIA = ["secuencia", "id", "momento", "tipo", "actor", "objeto", "sitio", "datos", "hash_anterior", "hash",
                      "sello", "version_esquema"]


def _fila_auditoria(ev):
    """Un evento de la cadena de ejemplo como fila de la tabla: actor, objeto y datos van como JSON."""
    return tuple(json.dumps(ev[k], ensure_ascii=False, sort_keys=True) if k in ("actor", "objeto", "datos") else ev[k]
                 for k in COLUMNAS_AUDITORIA)


def _comprobar_seguridad(c):
    """Tablas de los ADR 0016 y 0017 que suma la conciliación: usuarios, dispositivos, versiones_ficha y auditoria."""
    # las columnas de auditoria son exactamente los campos del evento (evento_auditoria.schema.json)
    esquema = json.loads((AQUI / "seguridad" / "evento_auditoria.schema.json").read_text(encoding="utf-8"))
    cols = [f[1] for f in c.execute("PRAGMA table_info(auditoria)")]
    chequeo("auditoria tiene una columna por campo del evento y nada más",
            sorted(cols) == sorted(esquema["required"]) == sorted(COLUMNAS_AUDITORIA), str(cols))
    chequeo("el sitio reservado 'sin_sitio' existe",
            c.execute("SELECT COUNT(*) FROM sitios WHERE id='sin_sitio'").fetchone()[0] == 1)
    us = ("INSERT INTO usuarios (id, correo, nombre, rol, todos_los_sitios, creado, modificado_en) "
          "VALUES (?, ?, 'Persona ficticia', ?, ?, 'c', 'm')")
    chequeo("un rol fuera de la matriz se rechaza ('revisor' pasa a 'analista_hse')",
            _falla_sql(c, us, ("u0", "u0@ejemplo.test", "revisor", 0)))
    chequeo("un Operario con alcance 'todos' se rechaza (ADR 0016)",
            _falla_sql(c, us, ("u1", "u1@ejemplo.test", "operario", 1)))
    chequeo("una Analista HSE con alcance 'todos' se guarda",
            not _falla_sql(c, us, ("u2", "u2@ejemplo.test", "analista_hse", 1)))
    chequeo("el correo no se repite aunque cambien las mayúsculas",
            _falla_sql(c, us, ("u3", "U2@Ejemplo.test", "operario", 0)))
    chequeo("un usuario se asigna a un sitio",
            not _falla_sql(c, "INSERT INTO usuarios_sitios (usuario_id, sitio) VALUES ('u2', 'principal')"))
    disp = ("INSERT INTO dispositivos (id, token_hash, estado, creado_en, revocado_en, motivo) VALUES (?, ?, ?, 'c', ?, ?)")
    chequeo("un dispositivo revocado sin fecha ni motivo se rechaza",
            _falla_sql(c, disp, ("d1", "a" * 64, "revocado", None, None)))
    chequeo("un token que no es un SHA-256 en hexadecimal se rechaza",
            _falla_sql(c, disp, ("d2", "token-en-claro", "activo", None, None)))
    chequeo("un dispositivo activo se guarda", not _falla_sql(c, disp, ("d3", "b" * 64, "activo", None, None)))
    chequeo("el Administrador no queda como rol de quien aprobó (CHECK)",
            _falla_sql(c, "UPDATE observaciones SET revisor_rol='administrador' WHERE registro_id='r1'"))
    chequeo("una firma fuera de la lista se rechaza",
            _falla_sql(c, "UPDATE registros SET firma='correo' WHERE id='r1'"))
    # versiones_ficha: carga inicial y solo agregado
    chequeo("versiones_ficha trae la versión 1 de cada observación vieja",
            c.execute("SELECT COUNT(*) FROM versiones_ficha WHERE version=1").fetchone()[0]
            == c.execute("SELECT COUNT(*) FROM observaciones").fetchone()[0])
    chequeo("una versión de la ficha no se edita (trigger)",
            _falla_sql(c, "UPDATE versiones_ficha SET datos='{\"x\":1}' WHERE registro_id='r1'"))
    vf = ("INSERT INTO versiones_ficha (registro_id, idx, version, origen, datos, creada_en) "
          "VALUES ('r1', 0, ?, ?, '{}', 'c')")
    chequeo("una versión nueva se agrega", not _falla_sql(c, vf, (2, "revisor")))
    chequeo("la misma versión no se agrega dos veces", _falla_sql(c, vf, (2, "revisor")))
    chequeo("un origen de versión fuera de la lista se rechaza", _falla_sql(c, vf, (3, "otro")))
    # auditoria: la cadena de ejemplo entra entera y en orden
    eventos = [json.loads(linea) for linea in CADENA.read_text(encoding="utf-8").splitlines() if linea.strip()]
    ins = f"INSERT INTO auditoria ({', '.join(COLUMNAS_AUDITORIA)}) VALUES ({', '.join('?' * len(COLUMNAS_AUDITORIA))})"
    chequeo("un primer evento con hash_anterior distinto de 64 ceros se rechaza",
            _falla_sql(c, ins, _fila_auditoria({**eventos[0], "hash_anterior": "1" * 64})))
    chequeo("un primer evento con secuencia 2 se rechaza",
            _falla_sql(c, ins, _fila_auditoria({**eventos[0], "secuencia": 2})))
    entraron = all(not _falla_sql(c, ins, _fila_auditoria(ev)) for ev in eventos)
    chequeo(f"la cadena de ejemplo de seguridad-datos entra entera ({len(eventos)} eventos)", entraron)
    ultimo = eventos[-1]
    sig = {**ultimo, "secuencia": ultimo["secuencia"] + 1, "id": "00000000-0000-4000-8000-0000000000ff",
           "hash_anterior": ultimo["hash"], "hash": "f" * 64}
    chequeo("un evento con hueco en la secuencia se rechaza",
            _falla_sql(c, ins, _fila_auditoria({**sig, "secuencia": sig["secuencia"] + 1})))
    chequeo("un evento que no apunta al hash del último se rechaza",
            _falla_sql(c, ins, _fila_auditoria({**sig, "hash_anterior": eventos[0]["hash"]})))
    chequeo("un evento con un id repetido se rechaza",
            _falla_sql(c, ins, _fila_auditoria({**sig, "id": eventos[0]["id"]})))
    chequeo("un hash que no tiene 64 caracteres se rechaza", _falla_sql(c, ins, _fila_auditoria({**sig, "hash": "abc"})))
    n = len(eventos)
    chequeo("UPDATE en auditoria se rechaza (trigger)",
            _falla_sql(c, "UPDATE auditoria SET tipo='acceso.salida' WHERE secuencia=1"))
    chequeo("DELETE en auditoria se rechaza (trigger)", _falla_sql(c, "DELETE FROM auditoria WHERE secuencia=1"))
    chequeo("DELETE de toda la tabla se rechaza (trigger)", _falla_sql(c, "DELETE FROM auditoria"))
    chequeo("INSERT OR REPLACE sobre un evento existente se rechaza",
            _falla_sql(c, "INSERT OR REPLACE " + ins[len("INSERT "):], _fila_auditoria(eventos[0])))
    chequeo("después de los intentos, la cadena sigue igual",
            c.execute("SELECT COUNT(*), MAX(secuencia) FROM auditoria").fetchone() == (n, n)
            and c.execute("SELECT hash FROM auditoria WHERE secuencia=1").fetchone()[0] == eventos[0]["hash"])
    chequeo("el evento que sigue la cadena se agrega", not _falla_sql(c, ins, _fila_auditoria(sig)))


def _comprobar_ia_proactiva(c):
    """Migraciones 0020 a 0024 (ADR 0020 a 0022): FTS5, grupos, sugerencias,
    patrones y copiloto."""
    chequeo("la carga inicial de fichas_texto trae las observaciones de antes",
            c.execute("SELECT COUNT(*) FROM fichas_texto WHERE registro_id='r1'").fetchone()[0] == 1)
    c.execute("INSERT INTO fichas_texto (texto, registro_id, idx, sitio) "
              "VALUES ('Pérdida de aceite en la bomba P-101', 'r9', 0, 'principal')")
    chequeo("FTS5 encuentra 'perdida' sin tilde (unicode61 remove_diacritics)",
            c.execute("SELECT registro_id FROM fichas_texto WHERE fichas_texto MATCH '\"perdida\"'").fetchall() == [("r9",)])
    gr = ("INSERT INTO grupos (id, titulo, estado, modo, creado_en, confirmado_por, modificado_en) "
          "VALUES (?, 'Pérdida en P-101', ?, ?, 'c', ?, 'm')")
    chequeo("un grupo confirmado sin persona se rechaza", _falla_sql(c, gr, ("g0", "confirmado", "real", None)))
    chequeo("un grupo con modo fuera de la lista se rechaza", _falla_sql(c, gr, ("g0", "propuesto", "ia", None)))
    chequeo("un grupo propuesto se guarda", not _falla_sql(c, gr, ("g1", "propuesto", "real", None)))
    chequeo("otro grupo propuesto se guarda", not _falla_sql(c, gr, ("g2", "propuesto", "reglas", None)))
    mi = ("INSERT INTO grupo_miembros (grupo_id, registro_id, idx, sitio, estado, sugerido_por, puntaje, razones, sugerido_en, "
          "decidido_por, decidido_en, motivo) VALUES (?, 'r1', 0, 'principal', ?, 'ia', 5, '{\"mismo_qr\": true}', 's', ?, ?, ?)")
    chequeo("una sugerencia de la IA sin razones se rechaza",
            _falla_sql(c, mi.replace("'{\"mismo_qr\": true}'", "NULL"), ("g1", "sugerido", None, None, None)))
    chequeo("un miembro de otro sitio que el grupo se rechaza (trigger al insertar, ADR 0023)",
            _falla_sql(c, mi.replace("0, 'principal'", "0, 'pad-07'"), ("g1", "sugerido", None, None, None), por="mismo sitio"))
    chequeo("un miembro sugerido se guarda", not _falla_sql(c, mi, ("g1", "sugerido", None, None, None)))
    chequeo("vincular sin persona se rechaza (regla 2)",
            _falla_sql(c, "UPDATE grupo_miembros SET estado='vinculado' WHERE grupo_id='g1'"))
    chequeo("vincular con decidido_por 'ia' se rechaza (regla 2)",
            _falla_sql(c, "UPDATE grupo_miembros SET estado='vinculado', decidido_por='ia', decidido_en='d' WHERE grupo_id='g1'"))
    chequeo("una persona vincula",
            not _falla_sql(c, "UPDATE grupo_miembros SET estado='vinculado', decidido_por='usr-hse-01', decidido_en='d' "
                              "WHERE grupo_id='g1'"))
    chequeo("vincular cuando el sitio del grupo ya no coincide se rechaza (trigger al vincular)",
            not _falla_sql(c, "INSERT INTO grupos (id, sitio, titulo, estado, modo, creado_en, modificado_en) "
                              "VALUES ('g3', 'principal', 't', 'propuesto', 'real', 'c', 'm')")
            and not _falla_sql(c, mi, ("g3", "sugerido", None, None, None))
            and not _falla_sql(c, "UPDATE grupos SET sitio='pad-07' WHERE id='g3'")
            and _falla_sql(c, "UPDATE grupo_miembros SET estado='vinculado', decidido_por='usr-hse-01', decidido_en='d' "
                              "WHERE grupo_id='g3'", por="mismo sitio"))
    chequeo("el mismo reporte no se vincula a dos grupos (índice único parcial)",
            _falla_sql(c, mi, ("g2", "vinculado", "usr-hse-01", "d", None)))
    chequeo("pero sí puede quedar sugerido en otro grupo", not _falla_sql(c, mi, ("g2", "sugerido", None, None, None)))
    chequeo("desvincular sin motivo se rechaza",
            _falla_sql(c, "UPDATE grupo_miembros SET estado='desvinculado' WHERE grupo_id='g1'"))
    chequeo("desvincular con motivo se guarda",
            not _falla_sql(c, "UPDATE grupo_miembros SET estado='desvinculado', motivo='Es otra bomba' WHERE grupo_id='g1'"))
    chequeo("una acción guarda el grupo de su condición",
            not _falla_sql(c, "UPDATE acciones SET grupo_id='g1' WHERE id='a1'"))
    chequeo("un tipo de acción fuera de la lista se rechaza",
            _falla_sql(c, "UPDATE acciones SET tipo_accion='preventiva' WHERE id='a1'"))
    sg = ("INSERT INTO sugerencias_capa (id, sitio, registro_id, idx, grupo_id, pedida_por, pedida_en, casos, "
          "sin_antecedentes, contencion, modo) VALUES (?, 'principal', ?, 0, NULL, 'usr-hse-01', 'p', ?, ?, ?, 'real')")
    chequeo("una sugerencia sin condición se rechaza", _falla_sql(c, sg, ("s0", None, "[]", 1, "[]")))
    chequeo("'sin antecedentes' con ítems se rechaza", _falla_sql(c, sg, ("s0", "r1", "[]", 1, '[{"texto":"x"}]')))
    chequeo("'sin antecedentes' vacía se guarda", not _falla_sql(c, sg, ("s1", "r1", "[]", 1, "[]")))
    sgs = sg.replace("'real')", "'sin_ia')")
    chequeo("sin IA externa, una sugerencia con contención redactada se rechaza",
            _falla_sql(c, sgs, ("s2", "r1", '[{"ref":"k1"}]', 0, '[{"texto":"x"}]')))
    chequeo("sin IA externa, la lista de casos sola se guarda",
            not _falla_sql(c, sgs, ("s3", "r1", '[{"ref":"k1"}]', 0, "[]")))
    al = ("INSERT INTO alertas_patron (id, sitio, tipo, clave, ventana_desde, ventana_hasta, n, n_anterior, umbral, miembros, "
          "detectada_en) VALUES (?, 'principal', ?, ?, 'd', '2026-12-10', ?, ?, 3, '[]', 'x')")
    chequeo("una alerta bajo el umbral se rechaza", _falla_sql(c, al, ("al0", "equipo_tipo_turno", "k", 2, None)))
    chequeo("'leves_en_aumento' sin el doble se rechaza", _falla_sql(c, al, ("al0", "leves_en_aumento", "k", 4, 3)))
    chequeo("una alerta válida se guarda", not _falla_sql(c, al, ("al1", "equipo_tipo_turno", "k", 3, None)))
    chequeo("la misma alerta no se crea dos veces (idempotente)",
            _falla_sql(c, al, ("al2", "equipo_tipo_turno", "k", 3, None)))
    chequeo("descartar sin persona ni motivo se rechaza",
            _falla_sql(c, "UPDATE alertas_patron SET estado='descartada' WHERE id='al1'"))
    chequeo("marcar 'útil' sin quién ni cuándo se rechaza (HU-111)",
            _falla_sql(c, "UPDATE alertas_patron SET estado='util' WHERE id='al1'"))
    chequeo("el estado 'convertida' ya no existe (una alerta no crea acciones)",
            _falla_sql(c, "UPDATE alertas_patron SET estado='convertida', revisada_por='usr-hse-01', revisada_en='r' "
                          "WHERE id='al1'"))
    chequeo("una persona marca 'no útil' con quién y cuándo",
            not _falla_sql(c, "UPDATE alertas_patron SET estado='no_util', revisada_por='usr-hse-01', revisada_en='r' "
                              "WHERE id='al1'"))
    chequeo("un resumen 'sin_ia' con texto se rechaza",
            _falla_sql(c, "INSERT INTO resumenes_semanales (id, sitio, semana, numeros, texto, modo, generado_en) "
                          "VALUES ('rs1', 'principal', '2026-W50', '{}', 'hola', 'sin_ia', 'g')"))
    cp = ("INSERT INTO consultas_copiloto (id, sitio, usuario_id, momento, pregunta, estado, modo, borrar_desde) "
          "VALUES (?, 'principal', 'usr-hse-01', 'm', ?, ?, 'real', 'b')")
    chequeo("una pregunta de más de 500 caracteres se rechaza", _falla_sql(c, cp, ("cp0", "x" * 501, "respondida")))
    chequeo("un estado de consulta fuera de la lista se rechaza", _falla_sql(c, cp, ("cp0", "hola", "inventada")))
    chequeo("una consulta del copiloto se guarda", not _falla_sql(c, cp, ("cp1", "¿Cuántas eléctricas?", "respondida")))


def _comprobar_campo(c):
    """Migraciones 0015 a 0017 (ADR 0025): estado crítico de equipo, positivas y ronda."""
    c.execute("INSERT OR IGNORE INTO sitios (id, nombre, creado) VALUES ('pad-07', 'Locación de ejemplo', 'c')")
    c.execute("INSERT INTO equipos (codigo, nombre, sitio) VALUES ('K-7', 'Compresor de otro sitio', 'pad-07')")
    ee = ("INSERT INTO estados_equipo (id, sitio, equipo, accion, tipo, texto, usuario_id, rol, en) "
          "VALUES (?, 'principal', ?, ?, ?, ?, 'usr-sup-01', ?, 'e')")
    chequeo("estado crítico: un texto de más de 200 caracteres se rechaza (el QR publica hasta 200, ADR 0026)",
            _falla_sql(c, ee, ("e0", "P-101", "puesto", "etiqueta_roja", "x" * 201, "supervisor_turno"), por="200"))
    chequeo("estado crítico: poner sin texto se rechaza",
            _falla_sql(c, ee, ("e0", "P-101", "puesto", "etiqueta_roja", " ", "supervisor_turno")))
    chequeo("estado crítico: un operario no lo pone",
            _falla_sql(c, ee, ("e0", "P-101", "puesto", "etiqueta_roja", "x", "operario")))
    chequeo("estado crítico: la IA no lo pone (no es un rol)",
            _falla_sql(c, ee, ("e0", "P-101", "puesto", "etiqueta_roja", "x", "ia")))
    chequeo("estado crítico: una supervisora pone una etiqueta roja",
            not _falla_sql(c, ee, ("e1", "P-101", "puesto", "etiqueta_roja", "Sello con pérdida", "supervisor_turno")))
    chequeo("estado crítico: poner otra vez la misma vigente se rechaza",
            _falla_sql(c, ee, ("e2", "P-101", "puesto", "etiqueta_roja", "otra", "analista_hse"), por="vigente"))
    chequeo("estado crítico: levantar un tipo que no está vigente se rechaza",
            _falla_sql(c, ee, ("e2", "P-101", "levantado", "restriccion", None, "analista_hse"), por="vigente"))
    chequeo("estado crítico: un equipo de otro sitio se rechaza",
            _falla_sql(c, ee, ("e2", "K-7", "puesto", "restriccion", "x", "analista_hse"), por="sitio"))
    chequeo("estado crítico: se levanta y se vuelve a poner, y quedan las tres filas",
            not _falla_sql(c, ee, ("e3", "P-101", "levantado", "etiqueta_roja", None, "analista_hse"))
            and not _falla_sql(c, ee, ("e4", "P-101", "puesto", "etiqueta_roja", "Otra vez", "analista_hse"))
            and c.execute("SELECT COUNT(*) FROM estados_equipo WHERE equipo='P-101'").fetchone()[0] == 3)
    chequeo("estado crítico: el historial no se edita",
            _falla_sql(c, "UPDATE estados_equipo SET texto='x' WHERE id='e1'", por="solo agregado"))
    chequeo("estado crítico: el historial no se borra",
            _falla_sql(c, "DELETE FROM estados_equipo WHERE id='e1'", por="solo agregado"))
    chequeo("estado crítico: no toca equipos.estado (convive con 0012)",
            c.execute("SELECT estado FROM equipos WHERE codigo='P-101'").fetchone()[0] == "activo")
    # positivas
    c.execute("INSERT INTO registros (id, recibido, estado) VALUES ('r3', '2026-12-10T12:00:00+00:00', 'listo')")
    c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen) "
              "VALUES ('r3', 0, '{}', '{}', 'aprobada', 'ia')")
    chequeo("positiva: las observaciones de antes quedan como condición",
            c.execute("SELECT positiva FROM observaciones WHERE registro_id='r1'").fetchone()[0] == 0)
    chequeo("positiva: sin quién la marcó se rechaza",
            _falla_sql(c, "UPDATE observaciones SET positiva=1 WHERE registro_id='r3'"))
    chequeo("positiva: la IA no la marca (solo propone)",
            _falla_sql(c, "UPDATE observaciones SET positiva=1, positiva_por='ia' WHERE registro_id='r3'"))
    chequeo("positiva: la declara el operario",
            not _falla_sql(c, "UPDATE observaciones SET positiva=1, positiva_por='operario' WHERE registro_id='r3'"))
    chequeo("positiva: no entra a una serie de recurrencia",
            _falla_sql(c, "UPDATE observaciones SET serie='r3/0', serie_por='reglas' WHERE registro_id='r3'"))
    chequeo("positiva: no lleva CAPA (trigger)",
            _falla_sql(c, "INSERT INTO acciones (id, registro_id, idx, descripcion, responsable, nivel, plazo_horas, "
                          "plazo_rotulo, vence_en, creada_por, creada_en, modificado_en) VALUES ('a9', 'r3', 0, 'x', 'm', "
                          "'bajo', 72, 'ejemplo', 'v', 'h', 'c', 'm')", por="positiva"))
    chequeo("positiva: una observación con CAPA vigente no pasa a positiva",
            _falla_sql(c, "UPDATE observaciones SET positiva=1, positiva_por='revisor', serie=NULL, serie_por=NULL "
                          "WHERE registro_id='r1'", por="CAPA"))
    # ronda
    ro = ("INSERT INTO rondas (id, sitio, reportante, usuario_id, firma, recibida, modificado_en) "
          "VALUES (?, 'principal', 'Operario de ejemplo', ?, ?, 'r', 'm')")
    chequeo("ronda: firma 'sesion' sin usuario se rechaza", _falla_sql(c, ro, ("ro0", None, "sesion")))
    chequeo("ronda: sin sesión se guarda como 'declarado' (regla 4)", not _falla_sql(c, ro, ("ro1", None, "declarado")))
    it = ("INSERT INTO ronda_items (id, ronda_id, sitio, secuencia, equipo, como, resultado, motivo, registro_id, huella, "
          "recibido) VALUES (?, 'ro1', ?, ?, 'P-101', 'qr', ?, ?, ?, 'h', 'r')")
    chequeo("ronda: un ítem sin secuencia se rechaza", _falla_sql(c, it, ("i0", "principal", None, "sin_novedad", None, None)))
    chequeo("ronda: la secuencia empieza en 1", _falla_sql(c, it, ("i0", "principal", 0, "sin_novedad", None, None)))
    chequeo("ronda: un 'sin_novedad' sin texto ni audio se guarda",
            not _falla_sql(c, it, ("i1", "principal", 1, "sin_novedad", None, None)))
    chequeo("ronda: dos ítems con la misma secuencia se rechazan",
            _falla_sql(c, it, ("i2", "principal", 1, "sin_novedad", None, None)))
    chequeo("ronda: 'no_accesible' sin motivo se rechaza",
            _falla_sql(c, it, ("i2", "principal", 2, "no_accesible", "  ", None)))
    chequeo("ronda: 'no_accesible' con motivo se guarda",
            not _falla_sql(c, it, ("i2", "principal", 2, "no_accesible", "Área con permiso de trabajo", None)))
    c.execute("INSERT INTO registros (id, recibido, estado) VALUES ('r4', '2026-12-10T12:05:00+00:00', 'recibido')")
    chequeo("ronda: una novedad sin su registro se rechaza",
            _falla_sql(c, it, ("i3", "principal", 3, "con_novedad", None, None)))
    chequeo("ronda: un 'sin_novedad' con registro se rechaza",
            _falla_sql(c, it, ("i3", "principal", 3, "sin_novedad", None, "r4")))
    chequeo("ronda: una novedad con un id distinto del de su registro se rechaza (5.4)",
            _falla_sql(c, it, ("i3", "principal", 3, "con_novedad", None, "r4")))
    chequeo("ronda: una novedad con su registro se guarda, con el id del registro",
            not _falla_sql(c, it, ("r4", "principal", 3, "con_novedad", None, "r4")))
    chequeo("ronda: un ítem de otro sitio que la ronda se rechaza (trigger)",
            _falla_sql(c, it, ("i4", "pad-07", 4, "sin_novedad", None, None), por="mismo sitio"))
    visto = "UPDATE ronda_items SET visto_por=?, visto_rol=?, visto_en='v' WHERE id=?"
    chequeo("ronda: el Administrador no marca visto", _falla_sql(c, visto, ("usr-adm-01", "administrador", "i1")))
    chequeo("ronda: una supervisora marca visto un ítem", not _falla_sql(c, visto, ("usr-sup-01", "supervisor_turno", "i1")))
    chequeo("ronda: marcarlo visto otra vez se rechaza",
            _falla_sql(c, visto, ("usr-hse-01", "analista_hse", "i1"), por="visto"))
    chequeo("ronda: una novedad no se marca vista (se revisa en la bandeja)",
            _falla_sql(c, visto, ("usr-hse-01", "analista_hse", "r4")))
    chequeo("ronda: un ítem no cambia de resultado",
            _falla_sql(c, "UPDATE ronda_items SET resultado='sin_novedad', motivo=NULL WHERE id='i2'", por="visto"))
    chequeo("ronda: un ítem no se borra", _falla_sql(c, "DELETE FROM ronda_items WHERE id='i1'", por="no se borra"))
    chequeo("ronda: la firma no sube después (5.7)",
            _falla_sql(c, "UPDATE rondas SET firma='sesion', usuario_id='usr-op-01' WHERE id='ro1'", por="primer pedido"))
    chequeo("ronda: el sitio no cambia después (5.7)",
            _falla_sql(c, "UPDATE rondas SET sitio='pad-07' WHERE id='ro1'", por="primer pedido"))
    chequeo("ronda: el cierre se anota sin tocar la firma",
            not _falla_sql(c, "UPDATE rondas SET cerrada_cliente='c', items_declarados=3, huella_cierre='h', "
                              "modificado_en='m2' WHERE id='ro1'"))


def _comprobar_integraciones(c):
    """ADR 0027: avisos (0010), integración de salida (0013) e importación de equipos (0026)."""
    # 0010 avisos
    chequeo("avisos: turnos y reglas de ejemplo cargados y rotulados (decisión 11)",
            c.execute("SELECT COUNT(*) FROM turnos WHERE rotulo='ejemplo'").fetchone()[0] == 3 and
            c.execute("SELECT COUNT(*) FROM reglas_aviso WHERE rotulo='ejemplo' AND silencio_horas=4 "
                      "AND tope_por_rol_turno=10").fetchone()[0] == 3 and
            c.execute("SELECT horas_escalon_1, horas_escalon_2, horas_escalon_3 FROM reglas_aviso "
                      "WHERE id='principal-capa-critica'").fetchone() == (0, 4, 24))
    chequeo("avisos: cada sitio tiene un desfase fijo en minutos, -180 de ejemplo (sin zoneinfo ni tzdata, regla 8)",
            c.execute("SELECT desfase_min FROM sitios WHERE id='principal'").fetchone() == (-180,) and
            _falla_sql(c, "UPDATE sitios SET desfase_min=900 WHERE id='principal'"))
    regla = ("INSERT INTO reglas_aviso (id, sitio, disparo, fuente, nivel, horas_escalon_1, horas_escalon_2, "
             "horas_escalon_3, actualizado) VALUES ('x1', 'pad-07', ?, ?, ?, ?, ?, ?, 'a')")
    chequeo("avisos: una regla sobre datos_ia se rechaza (regla 2)",
            _falla_sql(c, regla, ("capa_critica_vencida", "datos_ia", "critico", 0, 4, 24)))
    chequeo("avisos: una regla sobre lo pendiente se rechaza (no sale de la aplicación)",
            _falla_sql(c, regla, ("ficha_pendiente_urgente", "datos_final", "critico", 0, 4, 24)))
    chequeo("avisos: escalar la prioridad alta se rechaza (va al resumen por turno)",
            _falla_sql(c, regla, ("capa_critica_vencida", "datos_final", "alto", 0, 4, 24)))
    chequeo("avisos: un escalamiento sin las horas de un escalón se rechaza",
            _falla_sql(c, regla, ("capa_critica_vencida", "datos_final", "critico", 0, None, 24)))
    chequeo("avisos: escalones fuera de orden se rechazan",
            _falla_sql(c, regla, ("capa_critica_vencida", "datos_final", "critico", 4, 0, 24)))
    chequeo("avisos: la regla de otro sitio con los valores de ejemplo se guarda",
            not _falla_sql(c, regla, ("capa_critica_vencida", "datos_final", "critico", 0, 4, 24)))
    av = ("INSERT INTO avisos (id, regla_id, sitio, objeto_tipo, objeto_id, desde, escalon, destinatario, modo, salida, "
          "creado) VALUES (?, 'principal-capa-critica', 'principal', 'accion', 'a1', '2026-12-10T10:00:00+00:00', ?, ?, "
          "'real', ?, 'c')")
    chequeo("avisos: el escalón 1 va a la analista", not _falla_sql(c, av, ("av1", 1, "analista_hse", "solo_app")))
    chequeo("avisos: dos pasadas no crean el mismo escalón dos veces",
            _falla_sql(c, av, ("av1b", 1, "analista_hse", "solo_app"), por="UNIQUE"))
    chequeo("avisos: el escalón 2 no va a la analista", _falla_sql(c, av, ("av2", 2, "analista_hse", "solo_app")))
    chequeo("avisos: el jefe de sitio no tiene bandeja: sin destino queda 'sin_destino'",
            _falla_sql(c, av, ("av3", 3, "jefe_sitio", "solo_app")) and
            not _falla_sql(c, av, ("av3", 3, "jefe_sitio", "sin_destino")))
    visto = "UPDATE avisos SET visto_por=?, visto_rol=?, visto_en='v' WHERE id='av1'"
    chequeo("avisos: el Administrador no marca visto", _falla_sql(c, visto, ("usr-adm-01", "administrador")))
    chequeo("avisos: una analista marca visto", not _falla_sql(c, visto, ("usr-hse-01", "analista_hse")))
    chequeo("avisos: marcarlo visto otra vez se rechaza",
            _falla_sql(c, visto, ("usr-sup-01", "supervisor_turno"), por="solo se marca visto"))
    chequeo("avisos: un aviso no cambia de objeto",
            _falla_sql(c, "UPDATE avisos SET objeto_id='a9' WHERE id='av3'", por="solo se marca visto"))
    chequeo("avisos: un aviso no cambia su salida ni su turno (es la huella de lo que salió)",
            not _falla_sql(c, av, ("av4", 2, "supervisor_turno", "enviado")) and
            _falla_sql(c, "UPDATE avisos SET salida='solo_app' WHERE id='av4'", por="solo se marca visto") and
            _falla_sql(c, "UPDATE avisos SET turno_id='principal-06-14' WHERE id='av4'", por="solo se marca visto"))
    chequeo("avisos: un aviso no se borra", _falla_sql(c, "DELETE FROM avisos WHERE id='av3'", por="no se borra"))
    chequeo("avisos: el SQL no toca acciones ni observaciones (solo avisa, decisión 6)",
            not re.search(r"\b(acciones|observaciones)\b", _bloques_sql()[("subir", "avisos")]))
    # 0013 integracion_salida: destinos
    def destino(**k):
        d = dict(id="d1", nombre="CMMS de ejemplo", tipo="webhook", uso="eventos", url="https://cmms.ejemplo.test/obsex",
                 ref_secreto="OBSEX_DESTINO_CMMS_SECRETO", ref_url=None, para=None, escalon=None,
                 eventos='["observacion.aprobada", "accion.creada"]', incluye_texto=0, incluye_texto_pedido_por=None,
                 incluye_texto_aprobado_por=None, incluye_texto_en=None, aviso_t5=None, activo=0)
        d.update(k)
        return (f"INSERT INTO destinos ({', '.join(d)}, creado_por, creado_en, modificado_en) "
                f"VALUES ({', '.join('?' * len(d))}, 'usr-adm-01', 'c', 'm')", tuple(d.values()))
    teams = dict(tipo="teams", url=None, ref_secreto=None, ref_url="OBSEX_DESTINO_TEAMS_URL")
    chequeo("destino: un webhook sin https se rechaza", _falla_sql(c, *destino(url="http://cmms.ejemplo.test/obsex")))
    chequeo("destino: el secreto guardado en la base se rechaza (va en .env, por nombre)",
            _falla_sql(c, *destino(ref_secreto="whsec_ejemplo")))
    chequeo("destino: la URL de Teams guardada en la base se rechaza",
            _falla_sql(c, *destino(**dict(teams, ref_url="https://flujo.ejemplo.test/sig=x"))))
    chequeo("destino: Teams con el texto de la ficha se rechaza (decisión 9)",
            _falla_sql(c, *destino(**teams, incluye_texto=1, incluye_texto_pedido_por="usr-adm-01",
                                   incluye_texto_aprobado_por="usr-hse-01", incluye_texto_en="e")))
    chequeo("destino: incluir el texto lo aprueba otra persona (decisión 5)",
            _falla_sql(c, *destino(incluye_texto=1, incluye_texto_pedido_por="usr-adm-01",
                                   incluye_texto_aprobado_por="usr-adm-01", incluye_texto_en="e")))
    chequeo("destino: encenderlo sin el aviso T5 al día se rechaza", _falla_sql(c, *destino(activo=1)))
    chequeo("destino: un webhook de avisos se rechaza", _falla_sql(c, *destino(uso="avisos", escalon=1, eventos=None)))
    chequeo("destino: el jefe de sitio por correo necesita una dirección",
            _falla_sql(c, *destino(id="d3", nombre="Jefe de sitio", tipo="correo", uso="avisos", url=None,
                                   ref_secreto=None, escalon=3, eventos=None)))
    chequeo("destino: un webhook bien armado nace apagado y sin simulado",
            not _falla_sql(c, *destino()) and
            c.execute("SELECT activo, acepta_simulado FROM destinos WHERE id='d1'").fetchone() == (0, 0))
    chequeo("destino: con el aviso T5 al día se enciende",
            not _falla_sql(c, "UPDATE destinos SET aviso_t5='2026-12-10', activo=1 WHERE id='d1'"))
    # eventos
    ev = "INSERT INTO eventos (id, tipo, sitio, objeto_id, modo, cuerpo, creado) VALUES (?, ?, 'principal', 'r1:0', ?, ?, 'c')"
    cuerpo = '{"type": "observacion.aprobada", "data": {"id": "r1:0", "texto": null}}'
    chequeo("evento: algo pendiente no es un evento (decisión 1)",
            _falla_sql(c, ev, ("evt_0", "observacion.pendiente", "real", cuerpo)))
    chequeo("evento: peligro_inmediato no es un evento (ADR 0015)",
            _falla_sql(c, ev, ("evt_0", "observacion.peligro_inmediato", "real", cuerpo)))
    chequeo("evento: el cuerpo guardado no lleva texto ni relato",
            _falla_sql(c, ev, ("evt_0", "observacion.aprobada", "real", '{"data": {"texto": {"resumen": "x"}}}')) and
            _falla_sql(c, ev, ("evt_0", "observacion.aprobada", "real", '{"data": {"relato": "x"}}')))
    chequeo("evento: uno real y uno simulado se guardan",
            not _falla_sql(c, ev, ("evt_1", "observacion.aprobada", "real", cuerpo)) and
            not _falla_sql(c, ev, ("evt_2", "observacion.aprobada", "simulado", cuerpo)))
    chequeo("evento: no se cambia", _falla_sql(c, "UPDATE eventos SET modo='real' WHERE id='evt_2'", por="no se cambia"))
    # entregas
    en = ("INSERT INTO entregas (id, evento_id, aviso_id, destino_id, estado, proximo_intento, creada, modificado_en) "
          "VALUES (?, ?, ?, ?, ?, ?, 'c', 'm')")
    chequeo("entrega: lo simulado no sale a un destino que no lo acepta (regla 1)",
            _falla_sql(c, en, ("e2", "evt_2", None, "d1", "pendiente", "p"), por="regla 1"))
    chequeo("entrega: lo simulado hacia un destino que no existe se rechaza (las claves foráneas están apagadas)",
            _falla_sql(c, en, ("e2", "evt_2", None, "d9", "pendiente", "p")) and
            _falla_sql(c, en, ("e2", "evt_2", None, "d9", "bloqueada_simulado", None), por="existen"))
    chequeo("entrega: la de un evento o un aviso que no existe se rechaza",
            _falla_sql(c, en, ("e2", "evt_9", None, "d1", "bloqueada_simulado", None), por="existen") and
            _falla_sql(c, en, ("e2", None, "av9", "d1", "bloqueada_simulado", None), por="existen"))
    chequeo("entrega: queda bloqueada y no se libera",
            not _falla_sql(c, en, ("e2", "evt_2", None, "d1", "bloqueada_simulado", None)) and
            _falla_sql(c, "UPDATE entregas SET estado='pendiente', proximo_intento='p' WHERE id='e2'", por="no se libera"))
    chequeo("entrega: no cambia de destino",
            _falla_sql(c, "UPDATE entregas SET destino_id='d2' WHERE id='e2'", por="no cambia"))
    chequeo("entrega: lo real sale", not _falla_sql(c, en, ("e1", "evt_1", None, "d1", "pendiente", "p")))
    chequeo("entrega: el mismo evento no va dos veces al mismo destino",
            _falla_sql(c, en, ("e1b", "evt_1", None, "d1", "pendiente", "p"), por="UNIQUE"))
    chequeo("entrega: va con un evento o con un aviso, no con los dos",
            _falla_sql(c, en, ("e3", "evt_1", "av1", "d1", "pendiente", "p")))
    toma = "UPDATE entregas SET tomada_hasta=?, tomada_por=? WHERE id='e1' AND estado='pendiente'"
    chequeo("entrega: una toma lleva quién y hasta cuándo", _falla_sql(c, toma, ("t+120", None)))
    chequeo("entrega: se toma de a una fila", not _falla_sql(c, toma, ("t+120", "toma-a")))
    chequeo("entrega: la instancia que perdió la toma no anota",
            c.execute("UPDATE entregas SET intentos=intentos+1 WHERE id='e1' AND tomada_por='toma-b'").rowcount == 0)
    chequeo("entrega: entregada sin un 2xx se rechaza",
            _falla_sql(c, "UPDATE entregas SET estado='entregada', entregada_en='x', ultimo_status=500, tomada_hasta=NULL, "
                          "tomada_por=NULL WHERE id='e1'"))
    chequeo("entrega: cerrada no queda tomada",
            _falla_sql(c, "UPDATE entregas SET estado='entregada', entregada_en='x', ultimo_status=200 WHERE id='e1'"))
    it = ("INSERT INTO entrega_intentos (entrega_id, n, en, status, duracion_ms, error, hash_cuerpo) "
          "VALUES ('e1', ?, 'x', 500, 120, ?, ?)")
    h = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
    chequeo("entrega: un intento sin el hash del cuerpo se rechaza", _falla_sql(c, it, (1, "HTTP 500", None)))
    chequeo("entrega: un error largo (el cuerpo de la respuesta) se rechaza", _falla_sql(c, it, (1, "x" * 201, h)))
    chequeo("entrega: el registro guarda los metadatos del intento", not _falla_sql(c, it, (1, "HTTP 500", h)))
    chequeo("entrega: el registro solo agrega",
            _falla_sql(c, "UPDATE entrega_intentos SET status=200 WHERE entrega_id='e1'", por="solo agrega"))
    chequeo("entrega: lo que está en vuelo no se borra (ni la entrega, ni sus intentos, ni su evento)",
            _falla_sql(c, "DELETE FROM entrega_intentos WHERE entrega_id='e1'", por="no se borran") and
            _falla_sql(c, "DELETE FROM entregas WHERE id='e1'", por="no se borra") and
            _falla_sql(c, "DELETE FROM eventos WHERE id='evt_1'", por="no se borra"))
    chequeo("entrega: con un 2xx queda entregada y suelta la toma",
            not _falla_sql(c, "UPDATE entregas SET estado='entregada', entregada_en='x', ultimo_status=200, intentos=2, "
                              "tomada_hasta=NULL, tomada_por=NULL WHERE id='e1' AND tomada_por='toma-a'") and
            c.execute("SELECT estado FROM entregas WHERE id='e1'").fetchone() == ("entregada",))
    chequeo("entrega: lo simulado sale a un destino que lo acepta",
            not _falla_sql(c, *destino(id="d2", nombre="CMMS de prueba", acepta_simulado=1)) and
            not _falla_sql(c, en, ("e5", "evt_2", None, "d2", "pendiente", "p")))
    chequeo("entrega: se bloquea por simulado aunque ya haya tenido intentos",
            not _falla_sql(c, "UPDATE entregas SET intentos=1, ultimo_status=503 WHERE id='e5'") and
            not _falla_sql(c, "UPDATE entregas SET estado='bloqueada_simulado', proximo_intento=NULL WHERE id='e5'"))
    chequeo("entrega: cerrada, la purga de la retención (ADR 0028) la puede borrar",
            not _falla_sql(c, "DELETE FROM entrega_intentos WHERE entrega_id='e1'") and
            not _falla_sql(c, "DELETE FROM entregas WHERE id='e1'") and
            not _falla_sql(c, "DELETE FROM eventos WHERE id='evt_1'"))
    # 0026 importacion_equipos
    im = ("INSERT INTO importaciones (id, sitio, formato, archivo_sha256, filas, por, por_rol, creada_en) "
          "VALUES (?, 'pad-07', 'csv', ?, ?, 'usr-hse-01', ?, 'c')")
    chequeo("importación: la hace la analista o el Administrador, no un operario",
            _falla_sql(c, im, ("i0", h, 4, "operario")))
    chequeo("importación: más de 5000 filas se rechaza", _falla_sql(c, im, ("i0", h, 5001, "analista_hse")))
    chequeo("importación: una vista previa se guarda", not _falla_sql(c, im, ("i1", h, 4, "analista_hse")))
    fi = "INSERT INTO importacion_filas (importacion_id, linea, codigo, accion, datos, detalle) VALUES ('i1', ?, ?, ?, ?, ?)"
    chequeo("importación: un código que ya existe en otro sitio no se da de alta (trigger)",
            _falla_sql(c, fi, (2, "P-101", "crear", '{"nombre": "Bomba de ejemplo"}', None), por="otro sitio"))
    chequeo("importación: queda como conflicto, con su motivo",
            not _falla_sql(c, fi, (2, "P-101", "conflicto", None, "ya existe en el sitio principal")))
    chequeo("importación: una fila nunca da de baja", _falla_sql(c, fi, (3, "C-201", "baja", None, "baja")))
    chequeo("importación: una fila no trae estado ni sitio",
            _falla_sql(c, fi, (3, "C-201", "actualizar", '{"estado": "baja"}', None)) and
            _falla_sql(c, fi, (3, "C-201", "actualizar", '{"sitio": "principal"}', None)))
    chequeo("importación: un error lleva su motivo", _falla_sql(c, fi, (4, None, "error", None, None)))
    chequeo("importación: una fila nueva se guarda",
            not _falla_sql(c, fi, (3, "K-9", "crear", '{"nombre": "Compresor de ejemplo"}', None)))
    chequeo("importación: la vista previa no se edita",
            _falla_sql(c, "UPDATE importacion_filas SET accion='crear' WHERE linea=2", por="no se edita"))
    chequeo("importación: se aplica una sola vez",
            not _falla_sql(c, "UPDATE importaciones SET estado='aplicada', cerrada_en='x' WHERE id='i1'") and
            _falla_sql(c, "UPDATE importaciones SET estado='descartada' WHERE id='i1'", por="una sola vez"))


def comprobar_migraciones():
    print("Migraciones del ADR 0013, orden único de la Ola 2 (SQLite " + sqlite3.sqlite_version + ")")
    # el orden único de la Ola 2 (ADR 0013), sin las que escriben sus dueños o llegan después (0001, 0005, 0008, 0014, 0018,
    # 0019 y 0025); la 0010, la 0013 y la 0026 son del ADR 0027 (integraciones y avisos)
    orden = ["sitio", "sincronizacion", "usuarios_y_dispositivos", "versiones_ficha", "auditoria", "capa", "avisos",
             "traspasos", "activos_y_recurrencia", "integracion_salida",
             # capacidades de campo (ADR 0025): 0015 a 0017; 0018 la escribe seguridad-datos y 0019 llega con H36
             "estado_equipo", "positiva", "rondas",
             # IA proactiva (ADR 0020 a 0022): 0020 a 0024
             "busqueda_texto", "grupos", "sugerencias_capa", "patrones", "copiloto",
             # importación de equipos (ADR 0027): 0026
             "importacion_equipos"]
    bloques = _bloques_sql()
    for n in orden:
        chequeo(f"'{n}' tiene subir y bajar escritos", ("subir", n) in bloques and ("bajar", n) in bloques)
    with tempfile.TemporaryDirectory() as tmp:
        c = sqlite3.connect(str(Path(tmp) / "prueba.db"), isolation_level=None)
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript(_esquema_de_hoy())
        c.execute("INSERT INTO registros (id, recibido, estado, equipo) VALUES ('r1', '2026-12-10T10:00:00+00:00', 'listo', 'P-101')")
        c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen) "
                  "VALUES ('r1', 0, '{}', '{}', 'aprobada', 'ia')")
        c.execute("INSERT INTO equipos (codigo, nombre) VALUES ('P-101', 'Bomba de ejemplo')")
        antes = _foto(c)
        for n in orden:
            try:
                c.execute("BEGIN IMMEDIATE")
                for st in _sentencias(bloques[("subir", n)]):
                    c.execute(st)
                c.execute("COMMIT")
                chequeo(f"subir {n}", True)
            except sqlite3.DatabaseError as e:
                c.execute("ROLLBACK")
                chequeo(f"subir {n}", False, str(e))
                return
        # las filas de antes siguen y toman los valores por defecto
        chequeo("las filas de antes quedan en el sitio 'principal'",
                c.execute("SELECT sitio FROM registros WHERE id='r1'").fetchone()[0] == "principal")
        chequeo("un INSERT con las columnas de hoy sigue funcionando (solo agrega)",
                not _falla_sql(c, "INSERT INTO registros (id, creado_cliente, recibido, reportante, texto_tipeado, audio, "
                                  "audio_tipo, foto, foto_tipo, estado, equipo) VALUES ('r2','', '2026-12-10', '', 'hola', "
                                  "NULL, NULL, NULL, NULL, 'recibido', NULL)"))
        chequeo("los plazos de ejemplo están cargados y rotulados",
                c.execute("SELECT COUNT(*) FROM plazos_riesgo WHERE rotulo='ejemplo'").fetchone()[0] == 4)
        acc = ("INSERT INTO acciones (id, registro_id, idx, descripcion, responsable, nivel, plazo_horas, plazo_rotulo, "
               "vence_en, creada_por, creada_en, modificado_en) VALUES (?, 'r1', 0, 'Cambiar sello', 'mant', 'alto', 72, "
               "'ejemplo', '2026-12-13', 'hse', '2026-12-10', '2026-12-10')")
        chequeo("se crea una acción abierta", not _falla_sql(c, acc, ("a1",)))
        _comprobar_seguridad(c)
        chequeo("un estado de acción fuera de la lista se rechaza",
                _falla_sql(c, "UPDATE acciones SET estado='cerrada' WHERE id='a1'"))
        c.execute("UPDATE acciones SET estado='en_curso' WHERE id='a1'")
        chequeo("proponer el cierre sin evidencia 'despues' se rechaza (trigger)",
                _falla_sql(c, "UPDATE acciones SET estado='cierre_propuesto', cierre_propuesto_por='mant' WHERE id='a1'"))
        c.execute("INSERT INTO evidencias (id, accion_id, momento, origen, archivo, tipo, bytes, sha256, subida_por, subida_en) "
                  "VALUES ('e1', 'a1', 'despues', 'subida', 'e1.jpg', 'jpg', 10, 'x', 'mant', '2026-12-11')")
        chequeo("con evidencia 'despues' el cierre se propone",
                not _falla_sql(c, "UPDATE acciones SET estado='cierre_propuesto', cierre_propuesto_por='mant' WHERE id='a1'"))
        chequeo("quien propuso el cierre no puede verificarlo (CHECK)",
                _falla_sql(c, "UPDATE acciones SET estado='verificada', verificada_por='mant' WHERE id='a1'"))
        chequeo("otra persona sí puede verificarlo",
                not _falla_sql(c, "UPDATE acciones SET estado='verificada', verificada_por='hse' WHERE id='a1'"))
        chequeo("anular sin motivo se rechaza", not _falla_sql(c, acc, ("a2",)) and
                _falla_sql(c, "UPDATE acciones SET estado='anulada' WHERE id='a2'"))
        tr = ("INSERT INTO traspasos (id, turno_saliente, desde, hasta, estado, creado_por, creado_en, confirmado_por, "
              "confirmado_en, borrador_ia, borrador_modo) VALUES (?, 'A', 'd', 'h', ?, 'sup', 'c', ?, ?, ?, ?)")
        chequeo("un traspaso confirmado sin quién confirmó se rechaza",
                _falla_sql(c, tr, ("t1", "confirmado", None, None, None, None)))
        chequeo("un borrador de IA sin modo (real o simulado) se rechaza",
                _falla_sql(c, tr, ("t2", "borrador", None, None, "texto", None)))
        chequeo("un traspaso en borrador con modo se guarda",
                not _falla_sql(c, tr, ("t3", "borrador", None, None, "texto", "simulado")))
        chequeo("un estado de equipo fuera de la lista se rechaza",
                _falla_sql(c, "UPDATE equipos SET estado='roto' WHERE codigo='P-101'"))
        rec = ("INSERT INTO recurrencias (id, objeto_tipo, objeto, serie, ventana_desde, ventana_hasta, n, condiciones, umbral, "
               "umbral_rotulo, detectada_en) VALUES (?, ?, 'P-101', 'r1/0', 'd', '2026-12-10', ?, '[]', 3, 'ejemplo', 'x')")
        chequeo("la misma recurrencia no se registra dos veces (UNIQUE por sitio, serie y fin de ventana)",
                not _falla_sql(c, rec, ("rc1", "equipo", 3)) and _falla_sql(c, rec, ("rc2", "equipo", 3)))
        chequeo("una recurrencia bajo el umbral se rechaza",
                _falla_sql(c, rec.replace("'2026-12-10'", "'2026-12-11'"), ("rc3", "equipo", 2)))
        chequeo("un objeto que no es equipo ni lugar se rechaza",
                _falla_sql(c, rec.replace("'2026-12-10'", "'2026-12-12'"), ("rc4", "tipo_condicion", 3)))
        chequeo("una observación guarda su serie y quién la armó",
                not _falla_sql(c, "UPDATE observaciones SET serie='r1/0', serie_por='reglas' WHERE registro_id='r1'"))
        chequeo("la serie no la arma el 'sistema' sin decir cómo",
                _falla_sql(c, "UPDATE observaciones SET serie_por='sistema' WHERE registro_id='r1'"))
        chequeo("una subida no puede tener más bytes recibidos que el total",
                _falla_sql(c, "INSERT INTO subidas (dueno_id, tipo, total, recibidos, sha256, creado, actualizado) "
                              "VALUES ('r1', 'audio', 10, 11, 'x', 'c', 'a')"))
        _comprobar_ia_proactiva(c)
        _comprobar_campo(c)
        _comprobar_integraciones(c)
        # vuelta atrás: se borran primero las filas de prueba de las tablas viejas que no existían antes
        c.execute("DELETE FROM registros WHERE id IN ('r2', 'r3', 'r4')")
        c.execute("DELETE FROM observaciones WHERE registro_id='r3'")
        c.execute("DELETE FROM equipos WHERE codigo='K-7'")
        for n in reversed(orden):
            try:
                c.execute("BEGIN IMMEDIATE")
                for st in _sentencias(bloques[("bajar", n)]):
                    c.execute(st)
                c.execute("COMMIT")
                chequeo(f"bajar {n}", True)
            except sqlite3.DatabaseError as e:
                c.execute("ROLLBACK")
                chequeo(f"bajar {n}", False, str(e))
                return
        despues = _foto(c)
        chequeo("después de bajar todo, el esquema es el de antes", antes == despues)
        chequeo("y las filas de antes siguen", c.execute("SELECT COUNT(*) FROM observaciones").fetchone()[0] == 1)
        chequeo("no queda ninguna tabla ni trigger de la Ola 2",
                not c.execute("SELECT name FROM sqlite_master WHERE name IN ('sitios', 'usuarios', 'usuarios_sitios', "
                              "'dispositivos', 'versiones_ficha', 'auditoria', 'auditoria_sin_update', "
                              "'auditoria_sin_delete', 'auditoria_encadenada', 'versiones_ficha_sin_update', 'fichas_texto', "
                              "'grupos', 'grupo_miembros', 'sugerencias_capa', 'alertas_patron', 'resumenes_semanales', "
                              "'consultas_copiloto', 'estados_equipo', 'estados_equipo_sin_update', "
                              "'estados_equipo_sin_delete', 'estados_equipo_sitio', 'estados_equipo_vigente', "
                              "'acciones_sin_positiva', 'observaciones_positiva_sin_capa', 'rondas', 'ronda_items', "
                              "'ronda_items_mismo_sitio', 'ronda_items_solo_visto', 'ronda_items_sin_delete', "
                              "'rondas_firma_fija', 'turnos', 'reglas_aviso', 'avisos', 'avisos_solo_visto', "
                              "'avisos_sin_delete', 'vinculos_externos', 'destinos', 'eventos', 'entregas', "
                              "'entrega_intentos', 'eventos_sin_update', 'entregas_simulado_bloqueado', "
                              "'entregas_bloqueo_fijo', 'entrega_intentos_solo_agrega', 'importaciones', "
                              "'importacion_filas', 'importacion_filas_otro_sitio', 'importacion_filas_fijas', "
                              "'importaciones_una_vez', 'entregas_con_origen_y_destino', 'entregas_identidad_fija', "
                              "'eventos_borrar_sin_pendientes', 'entregas_borrar_cerrada', "
                              "'entrega_intentos_borrar_cerrada')").fetchall())
        c.close()


if __name__ == "__main__":
    comprobar_ejemplos()
    comprobar_maquina()
    comprobar_estado_y_qr()
    comprobar_migraciones()
    print(f"\nTotal: {bien} bien, {len(fallas)} con falla.")
    sys.exit(1 if fallas else 0)

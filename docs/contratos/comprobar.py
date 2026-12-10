"""Comprueba los contratos de docs/contratos/ con el validador del proyecto (app/validar.py), sin dependencias.

Uso, desde la raíz del repositorio:  python docs/contratos/comprobar.py

Qué hace:
1. Cada esquema usa solo palabras que entiende app/validar.py (si no, lo anota).
2. Cada ejemplo valido_*.json pasa el esquema y el chequeo de coherencia; cada invalido_*.json falla en alguno de los dos.
3. La máquina de estados de la cola (cola_transiciones.json): cada estado tiene una entrada y una salida hacia otro nodo,
   todos se alcanzan desde 'inicio' y desde todos se llega a 'fin'.
4. Las migraciones del ADR 0013: aplica los bloques '-- subir' sobre una base temporal con el esquema de hoy, prueba los CHECK
   y el trigger con filas ficticias, aplica los '-- bajar' al revés y verifica que el esquema quede igual.

No importa app.db ni app.config (no lee .env): el esquema de hoy se toma del texto de app/db.py.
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


def _coherencia_obs(o, ruta):
    errs = []
    for k, cm in o["campos"].items():
        errs += _coherencia_campo(f"{ruta}.campos.{k}", cm)
    errs += _coherencia_campo(f"{ruta}.peligro_inmediato", o["peligro_inmediato"])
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
    if sorted(x["faltantes"]) != sorted(k for k, v in campos.items() if v["estado"] == "faltante"):
        errs.append("$.faltantes no coincide con los campos 'faltante' de la ficha")
    if sorted(x["inferido"]) != sorted(k for k, v in campos.items() if v["estado"] == "deducido"):
        errs.append("$.inferido no coincide con los campos 'deducido' de la ficha")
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


COHERENCIA = {"ficha_v2": coherencia_ficha, "observacion_v1": coherencia_observacion_v1,
              "capa": coherencia_capa, "traspaso": coherencia_traspaso}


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


# ------------------------------------------------------------------ 4: migraciones del ADR 0013

def _esquema_de_hoy():
    arbol = ast.parse((RAIZ / "app" / "db.py").read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", None) == "ESQUEMA" for t in nodo.targets):
            return ast.literal_eval(nodo.value)
    raise RuntimeError("no encontré ESQUEMA en app/db.py")


def _bloques_sql():
    texto = (RAIZ / "docs" / "decisiones" / "0013-modelo-de-datos-extendido.md").read_text(encoding="utf-8")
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


def _falla_sql(c, sql, args=()):
    try:
        c.execute(sql, args)
        return False
    except sqlite3.DatabaseError:
        return True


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


def comprobar_migraciones():
    print("Migraciones del ADR 0013, orden único de la Ola 2 (SQLite " + sqlite3.sqlite_version + ")")
    # el orden único de la Ola 2 (ADR 0013), sin las migraciones que escriben sus dueños (0001, 0005, 0008, 0010, 0013 y 0014)
    orden = ["sitio", "sincronizacion", "usuarios_y_dispositivos", "versiones_ficha", "auditoria", "capa", "traspasos",
             "activos_y_recurrencia"]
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
        rec = ("INSERT INTO recurrencias (id, equipo, agrupacion, ventana_desde, ventana_hasta, n, observaciones, umbral, "
               "umbral_rotulo, detectada_en) VALUES (?, 'P-101', 'equipo', 'd', '2026-12-10', 3, '[]', 3, 'ejemplo', 'x')")
        chequeo("la misma recurrencia no se registra dos veces (UNIQUE)",
                not _falla_sql(c, rec, ("rc1",)) and _falla_sql(c, rec, ("rc2",)))
        chequeo("una subida no puede tener más bytes recibidos que el total",
                _falla_sql(c, "INSERT INTO subidas (dueno_id, tipo, total, recibidos, sha256, creado, actualizado) "
                              "VALUES ('r1', 'audio', 10, 11, 'x', 'c', 'a')"))
        # vuelta atrás: se borran primero las filas de prueba de las tablas viejas que no existían antes
        c.execute("DELETE FROM registros WHERE id='r2'")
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
                              "'auditoria_sin_delete', 'auditoria_encadenada', 'versiones_ficha_sin_update')").fetchall())
        c.close()


if __name__ == "__main__":
    comprobar_ejemplos()
    comprobar_maquina()
    comprobar_migraciones()
    print(f"\nTotal: {bien} bien, {len(fallas)} con falla.")
    sys.exit(1 if fallas else 0)

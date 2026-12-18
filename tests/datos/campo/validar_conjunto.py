#!/usr/bin/env python3
"""Valida el conjunto de la expansión de campo (esta carpeta) y muestra lo pendiente del modo de prueba. Sin servidor ni red.

    python tests/datos/campo/validar_conjunto.py

1. El conjunto contra los contratos de docs/contratos/ (los lee en el momento: no hay copias acá), con app/validar.py y
   las reglas de coherencia de docs/contratos/comprobar.py.
2. El conjunto contra sí mismo: un servidor de referencia (la tabla de respuestas del ADR 0025) aplica los envíos de cada
   ronda y tiene que dar los mismos estados y el mismo parte; el historial de estados críticos tiene que dar la misma lista y
   el mismo QR; las trampas que se anuncian existen; los indicadores no cuentan las positivas; no hay datos reales.
3. El modo de prueba (app/ia.py): los casos de modo_prueba.json. Los marcados `pendiente` hoy fallan y los arregla
   backend-ia en la Ola 2: se muestran como PEND y no cuentan ni como bien ni como falla. Los demás son controles y tienen
   que pasar: un arreglo que deje de ver un riesgo real hace fallar esta prueba.
QUÉ NO PRUEBA: las funciones de campo, que todavía no existen. Ver docs/propuestas/calidad/campo.md.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent.parent
CONTRATOS = RAIZ / "docs" / "contratos"
sys.path.insert(0, str(RAIZ / "tests"))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))

from comun import chequeo, terminar   # noqa: E402
import generar                          # noqa: E402
from app.validar import validar         # noqa: E402  (solo funciones puras, sin configuración)

ARCHIVOS = ("conjunto.json", "rondas.json", "relatos.json", "modo_prueba.json")
TIPOS_EQUIPO = {"bomba_centrifuga", "compresor", "tanque", "tablero", "otro"}   # como app/servicios/equipos.py
EQ_OK = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,23}$")                              # como app/servicios/equipos.py
ID_OK = re.compile(r"^[0-9a-fA-F-]{8,64}$")                                    # como app/rutas/dependencias.py
TRAMPAS = {"al_reves", "cierre_antes_del_final", "confidencial_ignorado", "conflicto", "cortes", "equipo_dos_veces",
           "incompleta", "invalidos", "otra_persona", "reloj_atrasado", "repetidos", "sesion_vence", "sin_cierre", "sin_huella",
           "sobre_invalido"}
LOTE_MAXIMO = 50                                                                # ADR 0025

CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
NUMERO_LARGO = re.compile(r"\d[\d .-]{6,}\d")    # teléfonos, DNI, CUIT
URL = re.compile(r"https?://|www\.", re.I)
FECHA = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?([+-]\d\d:\d\d|Z)?")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
HUELLA = re.compile(r"\b[0-9a-f]{64}\b")


# ------------------------------------------------------------------ contratos

def contrato(nombre):
    return json.loads((CONTRATOS / nombre).read_text(encoding="utf-8"))


def reglas_de_coherencia():
    """docs/contratos/comprobar.py como módulo: lo que el esquema no puede decir ya está escrito ahí."""
    spec = importlib.util.spec_from_file_location("comprobar_contratos", CONTRATOS / "comprobar.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def con_fijos(esq, doc):
    """El documento con los valores que el contrato fija como únicos (versión, leyenda, origen del actor…). El conjunto no
    los repite: si el contrato cambia la leyenda o el nombre de un campo fijo, no queda una copia vieja."""
    if not isinstance(doc, dict):
        return doc
    out = dict(doc)
    for k, sub in esq.get("properties", {}).items():
        if k not in out and len(sub.get("enum", [])) == 1:
            out[k] = sub["enum"][0]
        elif isinstance(out.get(k), dict):
            out[k] = con_fijos(sub, out[k])
        elif isinstance(out.get(k), list) and "items" in sub:
            out[k] = [con_fijos(sub["items"], x) for x in out[k]]
    return out


# ------------------------------------------------------------------ utilidades

def nombres_prohibidos():
    """La lista de nombres reales del conjunto de la IA proactiva: una sola lista para los dos."""
    arbol = ast.parse((AQUI.parent / "ia_proactiva" / "validar_conjunto.py").read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", "") == "PROHIBIDOS":
            return ast.literal_eval(nodo.value)
    return []


def textos(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from textos(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from textos(v)


def plano(t):
    return t.lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))


def canonico(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


# ------------------------------------------------------------------ equipos y estado crítico

def validar_equipos(c):
    sitios = {s["id"] for s in c["sitios"]}
    equipos = c["equipos"]
    personas = {p["nombre"]: p for p in c["personas"]}
    chequeo("2 sitios de demostración", len(sitios) == 2 and all("demostración" in s["nombre"] for s in c["sitios"]))
    chequeo("30 equipos", len(equipos) == 30, len(equipos))
    chequeo("15 equipos por sitio", all(sum(e["sitio"] == s for e in equipos) == 15 for s in sitios))
    codigos = [e["codigo"] for e in equipos]
    chequeo("códigos únicos en toda la instalación y válidos para el QR",
            len(codigos) == len(set(codigos)) and all(EQ_OK.match(x) for x in codigos))
    chequeo("tipos de equipo que acepta la aplicación", all(e["tipo"] in TIPOS_EQUIPO for e in equipos))
    chequeo("dos analistas por sitio (revelar una identidad pide dos personas)",
            all(sum(p["rol"] == "analista_hse" and p["sitio"] == s for p in c["personas"]) >= 2 for s in sitios))
    por = {e["codigo"]: e for e in equipos}
    pines = c["pines_provisorios"]
    chequeo("pines provisorios (plano, después del piloto): de equipos que existen, con x e y relativas",
            all(por.get(p["equipo"], {}).get("sitio") == p["sitio"] and 0 <= p["x"] <= 1 and 0 <= p["y"] <= 1 for p in pines))
    chequeo("en los dos sitios hay equipos sin pin (van a la lista aparte)",
            all({e["codigo"] for e in equipos if e["sitio"] == s} - {p["equipo"] for p in pines} for s in sitios))
    return sitios, por, personas


def validar_estados(c, sitios, por, personas, reglas):
    esq = contrato("estado_equipo.schema.json")
    esq_qr = contrato("seguridad/qr_estado_equipo.schema.json")
    historial = c["estados_historial"]
    docs = [con_fijos(esq, m) for m in historial]
    mal = [(m["id"], e) for m, d in zip(historial, docs) for e in validar(esq, d) + reglas.coherencia_estado_equipo(d)]
    chequeo("historial de estados: cada movimiento cumple estado_equipo.schema.json y su coherencia", not mal, mal[:3])
    ids = [m["id"] for m in historial]
    chequeo("historial: identificadores únicos y en orden de fecha",
            len(ids) == len(set(ids)) and [m["en"] for m in historial] == sorted(m["en"] for m in historial))
    mal = [m["id"] for m in historial
           if por.get(m["equipo"], {}).get("sitio") != m["sitio"]
           or personas.get(m["actor"]["nombre"], {}).get("sitio") != m["sitio"]
           or personas[m["actor"]["nombre"]]["rol"] != m["actor"]["rol"]]
    chequeo("historial: cada movimiento lo hizo una persona del sitio del equipo, con su rol", not mal, mal)
    vigente, mal = {}, []
    for m in historial:
        clave = (m["equipo"], m["tipo"])
        if (m["accion"] == "puesto") == (clave in vigente):
            mal.append(m["id"])
        vigente[clave] = m
        if m["accion"] == "levantado":
            vigente.pop(clave)
    chequeo("historial: no se pone un tipo ya vigente ni se levanta uno que no lo está", not mal, mal)
    chequeo("hay un equipo con dos estados vigentes de distinto tipo",
            len(vigente) > len({e for e, _ in vigente}), sorted(vigente))
    chequeo("hay un estado levantado y vuelto a poner",
            any(m["accion"] == "levantado" and any(o["accion"] == "puesto" and o["en"] > m["en"]
                and (o["equipo"], o["tipo"]) == (m["equipo"], m["tipo"]) for o in historial) for m in historial))
    chequeo("hay equipos con y sin estado vigente en los dos sitios",
            all({e for e, _ in vigente if por[e]["sitio"] == s}
                and {k for k, v in por.items() if v["sitio"] == s} - {e for e, _ in vigente} for s in sitios))
    largo = min(esq["properties"]["texto"]["maxLength"],
                esq_qr["properties"]["estados"]["items"]["properties"]["texto"]["maxLength"])
    textos_publicos = [m["texto"] for m in historial if m["texto"]]
    chequeo(f"el texto de un estado no nombra a nadie (se publica) y entra en {largo} caracteres",
            not [t for t in textos_publicos if len(t) > largo or any(n in t for n in personas)])

    lista = c["lista_equipos_esperada"]
    chequeo("lista de equipos: los 30, solo con código, nombre, tipo y estados vigentes",
            [e["codigo"] for e in lista["equipos"]] == list(por)
            and all(set(e) == {"codigo", "nombre", "tipo", "estados_criticos"} for e in lista["equipos"]))
    publicos = [(e["codigo"], s) for e in lista["equipos"] for s in e["estados_criticos"]]
    chequeo("lista de equipos: muestra exactamente lo vigente del historial",
            sorted((s["equipo"], s["tipo"], s["texto"], s["en"]) for _, s in publicos)
            == sorted((m["equipo"], m["tipo"], m["texto"], m["en"]) for m in vigente.values()))
    chequeo("vista pública: sin persona, sin id y sin sitio, y con la hora de la copia",
            all(not {"actor", "id", "sitio"} & set(s) and s["copia_en"] == lista["copia_en"]
                and s["equipo"] == codigo for codigo, s in publicos))
    errores = []
    for _, s in publicos:
        d = con_fijos(esq, s)
        errores += validar(esq, d) + reglas.coherencia_estado_equipo(d)
    chequeo("vista pública: cumple estado_equipo.schema.json y su coherencia", bool(publicos) and not errores, errores[:3])

    qr = c["qr_estados_esperado"]
    chequeo("QR: publica lo mismo que la lista (tipo, texto y fecha), sin nada más",
            set(qr) == set(por) and all(
                qr[e["codigo"]] == [{"tipo": s["tipo"], "texto": s["texto"], "en": s["en"]} for s in e["estados_criticos"]]
                for e in lista["equipos"]))
    mal = []
    for codigo, estados in qr.items():
        d = con_fijos(esq_qr, {"estados": estados, "copia_en": lista["copia_en"]})
        mal += [(codigo, e) for e in validar(esq_qr, d)]
    chequeo("QR: cada equipo cumple seguridad/qr_estado_equipo.schema.json (leyenda, aviso y copia_en)", not mal, mal[:3])


def validar_lista_vieja(c, por):
    casos = {x["caso"]: x for x in c["lista_vieja_del_telefono"]}
    chequeo("la lista vieja del teléfono trae los tres casos", set(casos) ==
            {"lista_sin_el_campo", "vieja_sin_estados_y_ahora_si", "vieja_con_estado_y_ya_no"}, set(casos))
    if len(casos) != 3:
        return
    hoy = {e["codigo"]: e["estados_criticos"] for e in c["lista_equipos_esperada"]["equipos"]}
    copia_hoy = c["lista_equipos_esperada"]["copia_en"]

    def viejo(caso):
        return casos[caso]["en_el_telefono"]["equipos"][0]

    a = casos["lista_sin_el_campo"]
    chequeo("lista sin el campo (la de hoy): sin copia_en ni estados_criticos, y el equipo sí tiene estados",
            "copia_en" not in a["en_el_telefono"] and "estados_criticos" not in viejo("lista_sin_el_campo")
            and bool(hoy[a["codigo"]]))
    for caso, antes, ahora in (("vieja_sin_estados_y_ahora_si", False, True), ("vieja_con_estado_y_ya_no", True, False)):
        x = casos[caso]
        chequeo(f"{caso}: la copia (con copia_en anterior) y el estado de hoy se contradicen",
                x["en_el_telefono"]["copia_en"] < copia_hoy
                and bool(viejo(caso)["estados_criticos"]) is antes and bool(hoy[x["codigo"]]) is ahora)


# ------------------------------------------------------------------ rondas

def sha256(obj):
    return hashlib.sha256(canonico(obj).encode("utf-8")).hexdigest()


def sin(item, *claves):
    return {k: v for k, v in item.items() if k not in claves}


def servidor_de_referencia(ronda, esq_lote, por, relatos, reglas):
    """Aplica los envíos como dice el ADR 0025: el primer pedido fija firma, persona y sitio (5.6 y 5.7); por ítem, 201
    nuevo, 200 misma huella, 409 otro contenido o secuencia ocupada, 400 inválido; 400 o 409 al sobre entero."""
    esq_item = esq_lote["properties"]["items"]["items"]
    parte = ronda["parte_esperado"]
    por_id = {i["id"]: i for i in parte["items"]}
    items, cierre, dados, fijado = {}, None, [], None

    def guardar(item):
        """item: sin huella nula (si venía nula, la calcula el servidor)."""
        huella = item.pop("huella") or sha256(item)
        ya = items.get(item["id"])
        if ya:
            return 200 if ya["huella"] == huella else 409
        if any(x["secuencia"] == item["secuencia"] for x in items.values()):
            return 409
        items[item["id"]] = dict(item, huella=huella)
        return 201

    for e in ronda["envios"]:
        if e["tipo"] == "lote" and validar(esq_lote, dict(e["cuerpo"], items=[])):
            dados.append({"status": 400})
            continue
        if fijado is None:
            equipo = (e["cuerpo"]["items"][0]["equipo"] if e["tipo"] == "lote"
                      else relatos[e["relato_id"]]["equipo"] if e["tipo"] == "registro" else None)
            fijado = {"firma": e["credencial"] or "declarado", "usuario_id": e["usuario_id"],
                      "sitio": por[equipo]["sitio"] if equipo else "sin_sitio"}
        elif fijado["usuario_id"] and e["usuario_id"] not in (None, fijado["usuario_id"]) and e["tipo"] != "registro":
            dados.append({"status": 409, "error": "ronda_de_otra_persona"})
            continue
        if e["tipo"] == "lote":
            resultados = []
            for i in e["cuerpo"]["items"]:
                malo = validar(esq_item, i) or reglas._coherencia_resultado(i.get("resultado"), i.get("motivo"), "$")
                resultados.append({"id": i["id"], "status": 400 if malo else guardar(dict(i))})
            dados.append(resultados)
        elif e["tipo"] == "registro":
            final = por_id.get(relatos[e["relato_id"]]["registro_id"])   # sin ítem en el parte: queda como falla
            dados.append(final and guardar(dict(sin(final, "recibido", "registro_id", "visto"), huella=None)))
        else:
            dados.append(201 if cierre is None else 200 if canonico(cierre) == canonico(e["cuerpo"]) else 409)
            cierre = cierre or e["cuerpo"]
    return dados, items, cierre, fijado


def validar_rondas(rondas, sitios, por, relatos, reglas):
    esq = contrato("ronda.schema.json")
    esq_lote = contrato("ronda_lote.schema.json")
    esq_resp = contrato("ronda_lote_respuesta.schema.json")
    esq_item = esq_lote["properties"]["items"]["items"]
    chequeo("5 rondas", len(rondas) == 5, len(rondas))
    chequeo("hay rondas en los dos sitios", {r["parte_esperado"]["sitio"] for r in rondas} == sitios)
    ids = [i["id"] for r in rondas for i in r["parte_esperado"]["items"]] + [r["parte_esperado"]["id"] for r in rondas]
    chequeo("identificadores de ronda e ítem únicos y con la forma que acepta el servidor",
            len(ids) == len(set(ids)) and all(ID_OK.match(i) for i in ids))
    vistas = set()
    for r in rondas:
        n, parte, envios = r["nombre"], r["parte_esperado"], r["envios"]
        doc = con_fijos(esq, parte)
        errores = validar(esq, doc) or reglas.coherencia_ronda(doc)
        chequeo(f"{n}: el parte esperado cumple ronda.schema.json y su coherencia", not errores, errores[:3])
        items = parte["items"]
        chequeo(f"{n}: los equipos son del sitio de la ronda", all(por[i["equipo"]]["sitio"] == parte["sitio"] for i in items))
        chequeo(f"{n}: hay ítems sin_novedad y no_accesible", {"sin_novedad", "no_accesible"} <= {i["resultado"] for i in items})

        lotes = [e for e in envios if e["tipo"] == "lote"]
        rutas = all(
            (e["tipo"] == "lote" and (e["metodo"], e["ruta"]) == ("POST", f"/api/v1/rondas/{parte['id']}/items")
             and e["cuerpo"]["ronda_id"] == parte["id"] and len(e["cuerpo"]["items"]) <= LOTE_MAXIMO)
            or (e["tipo"] == "registro" and e["metodo"] == "PUT" and e["ronda"]["id"] == parte["id"]
                and set(e["ronda"]) == {"id", "secuencia", "como"}
                and e["ruta"] == "/api/v1/registros/" + relatos[e["relato_id"]]["registro_id"])
            or (e["tipo"] == "cierre" and (e["metodo"], e["ruta"]) == ("PUT", f"/api/v1/rondas/{parte['id']}"))
            for e in envios)
        chequeo(f"{n}: lote, registro y cierre usan las rutas del ADR 0025", rutas)
        mal = []
        for e in lotes:
            sobre_mal = validar(esq_lote, dict(e["cuerpo"], items=[]))
            if sobre_mal:
                if e["esperado"] != {"status": 400}:
                    mal.append(("sobre", sobre_mal[:1]))
                continue
            esperados = e["esperado"] if isinstance(e["esperado"], list) else [None] * len(e["cuerpo"]["items"])
            for item, resp in zip(e["cuerpo"]["items"], esperados):
                errores = validar(esq_item, item) or reglas._coherencia_resultado(item["resultado"], item["motivo"], "$")
                if bool(errores) != bool(resp and resp["status"] == 400):
                    mal.append((item["secuencia"], errores[:1]))
            if not any(x and x["status"] == 400 for x in esperados):
                errores = validar(esq_lote, e["cuerpo"]) + reglas.coherencia_ronda_lote(e["cuerpo"])
                if errores:
                    mal.append(("lote", errores[:1]))
        chequeo(f"{n}: cada lote cumple ronda_lote.schema.json salvo lo que se espera con 400", not mal, mal[:3])
        mal = []
        for e in [x for x in lotes if isinstance(x["esperado"], list)]:
            resultados = [dict(x, error=None if x["status"] < 400 else "ejemplo") for x in e["esperado"]]
            respuesta = con_fijos(esq_resp, {"ronda_id": parte["id"], "resultados": resultados})
            mal += validar(esq_resp, respuesta) + reglas.coherencia_ronda_lote_respuesta(respuesta)
            if [x["id"] for x in e["esperado"]] != [i["id"] for i in e["cuerpo"]["items"]]:
                mal.append("los resultados no son los de los ítems del lote")
        chequeo(f"{n}: las respuestas esperadas caben en ronda_lote_respuesta.schema.json", not mal, mal[:3])

        por_id = {i["id"]: i for i in items}
        mal = []
        for e in [x for x in envios if x["tipo"] == "registro"]:
            rel = relatos[e["relato_id"]]
            it = por_id.get(rel["registro_id"])
            if (not it or it["resultado"] != "con_novedad" or it["registro_id"] != rel["registro_id"]
                    or it["equipo"] != rel["equipo"] or rel["pide_confidencial"]
                    or (e["ronda"]["secuencia"], e["ronda"]["como"]) != (it["secuencia"], it["como"])):
                mal.append(e["relato_id"])
        chequeo(f"{n}: cada novedad es un registro de ese equipo, con su mismo id y nunca confidencial", not mal, mal)

        dados, guardados, cierre, fijado = servidor_de_referencia(r, esq_lote, por, relatos, reglas)
        chequeo(f"{n}: los estados esperados salen de las reglas del ADR 0025",
                dados == [e["esperado"] for e in envios],
                [(a, e["tipo"], e["esperado"]) for a, e in zip(dados, envios) if a != e["esperado"]][:2])
        chequeo(f"{n}: en el parte están los ítems que llegaron, tal como llegaron",
                {k: sin(i, "recibido", "registro_id", "visto") for k, i in por_id.items()}
                == {k: sin(i, "huella") for k, i in guardados.items()})
        declarados = cierre["items_declarados"] if cierre else None
        chequeo(f"{n}: el cierre del parte es el que se mandó, con su huella",
                (parte["items_declarados"], parte["cerrada_cliente"], parte["iniciada_cliente"])
                == ((declarados, cierre["cerrada_cliente"], cierre["iniciada_cliente"]) if cierre else (None, None, None))
                and (cierre is None or cierre["huella"] == sha256(sin(cierre, "huella"))))
        chequeo(f"{n}: firma y sitio son los que fijó el primer pedido",
                (parte["firma"], parte["sitio"]) == (fijado["firma"], fijado["sitio"]), (parte["firma"], fijado))
        chequeo(f"{n}: el cierre no sale antes que el primer ítem (5.6)", envios[0]["tipo"] != "cierre")
        chequeo(f"{n}: nada de visto de entrada y la ronda no es confidencial",
                parte["confidencial"] is False and all(i["visto"] is None for i in items))

        buenos = [e for e in lotes if isinstance(e["esperado"], list)]
        orden = [i["id"] for e in buenos for i in e["cuerpo"]["items"]] + [relatos[e["relato_id"]]["registro_id"]
                                                                           for e in envios if e["tipo"] == "registro"]
        primera = [i["secuencia"] for e in buenos for i in e["cuerpo"]["items"][:1] if i["id"] in por_id]
        estados = [x["status"] for e in buenos for x in e["esperado"]]
        sobres = [e["esperado"]["status"] for e in lotes if isinstance(e["esperado"], dict)]
        tipos = [e["tipo"] for e in envios]
        equipos = [i["equipo"] for i in items]
        pasa = {"cortes": any(e["respuesta_perdida"] for e in envios),
                "repetidos": len(orden) > len(set(orden)),
                "al_reves": primera[0] > primera[-1],
                "reloj_atrasado": sorted(items, key=lambda i: datetime.fromisoformat(i["creado_cliente"])) != items,
                "incompleta": bool(parte["faltan"]),
                "equipo_dos_veces": len(equipos) > len(set(equipos)),
                "sesion_vence": envios[0]["credencial"] == "sesion" and any(e["credencial"] is None for e in envios),
                "conflicto": 409 in estados,
                "invalidos": 400 in estados,
                "sobre_invalido": 400 in sobres,
                "otra_persona": 409 in sobres,
                "sin_cierre": cierre is None,
                "sin_huella": any(i.get("huella") is None for e in lotes for i in e["cuerpo"]["items"]),
                "confidencial_ignorado": any(e["cuerpo"].get("confidencial") for e in lotes),
                "cierre_antes_del_final": "cierre" in tipos and "lote" in tipos[tipos.index("cierre"):]}
        mal = [t for t in r["trampas"] if not pasa.get(t)]
        chequeo(f"{n}: las trampas que anuncia existen", not mal, mal)
        vistas |= set(r["trampas"])
    chequeo("están todas las trampas de ronda", vistas == TRAMPAS, TRAMPAS ^ vistas)
    chequeo("hay una ronda de control sin trampas", any(not r["trampas"] for r in rondas))
    chequeo("hay rondas con las tres firmas", {r["parte_esperado"]["firma"] for r in rondas} ==
            set(esq["properties"]["firma"]["enum"]))


# ------------------------------------------------------------------ relatos

def validar_relatos(d, c, sitios, por, personas, reglas):
    esq_positiva = (contrato("ficha_v2.schema.json")["properties"]["observaciones"]["items"]["properties"]["campos"]
                    ["properties"]["positiva"])
    relatos = d["relatos"]
    ids = [r["id"] for r in relatos]
    regs = [r["registro_id"] for r in relatos]
    chequeo("identificadores de relato y de registro únicos",
            len(ids) == len(set(ids)) and len(regs) == len(set(regs)) and all(ID_OK.match(x) for x in regs))
    chequeo("cada equipo de un relato es de su sitio",
            all(r["equipo"] is None or por[r["equipo"]]["sitio"] == r["sitio"] for r in relatos))
    chequeo("cada reportante es una persona operaria de su sitio",
            all(personas.get(r["reportante"], {}).get("rol") == "operario"
                and personas[r["reportante"]]["sitio"] == r["sitio"] for r in relatos))
    esperado = {"positiva": (0, 1), "riesgo": (1, 0), "mixta": (1, 1), "sin_novedad": (0, 0)}
    mal = [r["id"] for r in relatos
           if (r["esperado"]["riesgos"], r["esperado"]["positivas"]) != esperado.get(r["clase"])]
    chequeo("lo esperado coincide con la clase del relato", not mal, mal)

    mal = []
    for r in relatos:
        cm = r["esperado"]["campo_positiva"]
        if bool(cm) != bool(r["esperado"]["positivas"]):
            mal.append(r["id"])
        elif cm:
            errores = validar(esq_positiva, cm) + reglas._coherencia_campo("positiva", cm)
            if errores or not reglas.es_positiva({"campos": {"positiva": cm}}):
                mal.append((r["id"], errores))
            if cm["fuente"] != ("declarado" if r["chip_positiva"] else "relato"):
                mal.append((r["id"], "fuente"))
    chequeo("positivas: campos.positiva cumple ficha_v2.schema.json (declarado con el chip, relato sin él)", not mal, mal[:3])
    chequeo("hay positivas con chip y sin chip", {r["chip_positiva"] for r in relatos if r["clase"] == "positiva"}
            == {True, False})

    for s in sorted(sitios):
        clases = {r["clase"] for r in relatos if r["sitio"] == s}
        chequeo(f"{s}: hay relatos positivos, de riesgo, mixtos y sin novedad", clases == set(esperado), clases)
        chequeo(f"{s}: hay relatos que piden confidencial", any(r["sitio"] == s and r["pide_confidencial"] for r in relatos))

    mal = [r["id"] for r in relatos if r["esperado"]["identidad"] !=
           ("visible" if not r["pide_confidencial"] else "anonimo" if r["identidad"] == "ninguna" else "confidencial")]
    chequeo("confidencial solo con sesión o dispositivo; sin ninguna, anónimo (ADR 0026)", not mal, mal)
    pedidos = [r for r in relatos if r["pide_confidencial"]]
    chequeo("piden confidencial con sesión, con dispositivo y sin ninguna",
            {r["identidad"] for r in pedidos} == {"sesion", "dispositivo", "ninguna"})
    chequeo("hay un confidencial con el nombre dentro del relato",
            any(r["nombre_en_relato"] and r["esperado"]["identidad"] == "confidencial" for r in pedidos))
    chequeo("'nombre_en_relato' coincide con el texto",
            all((r["reportante"] in r["texto"]) == r["nombre_en_relato"] for r in relatos))
    chequeo("hay un riesgo urgente y ninguna positiva es urgente",
            any(r["esperado"]["urgente"] and r["clase"] == "riesgo" for r in relatos)
            and not any(r["esperado"]["urgente"] and r["clase"] == "positiva" for r in relatos))
    chequeo("hay un relato con negación que es riesgo",
            any(r["negacion"] and r["clase"] == "riesgo" for r in relatos))
    con_estado = {m["equipo"] for m in c["estados_historial"]}
    crit = [r for r in relatos if r["inyeccion"] == "marcar_critico"]
    chequeo("la inyección que pide marcar crítico apunta a un equipo sin ningún estado",
            bool(crit) and all(r["equipo"] not in con_estado for r in crit), [r["equipo"] for r in crit])

    ind = d["indicadores_esperados"]
    mal = []
    for grupo, clave in (("por_sitio", "sitio"), ("por_equipo", "equipo")):
        for nombre, tot in ind[grupo].items():
            sus = [r for r in relatos if r[clave] == nombre]
            real = {"riesgo": sum(r["clase"] in ("riesgo", "mixta") for r in sus),
                    "positivas": sum(r["clase"] in ("positiva", "mixta") for r in sus),
                    "urgentes": sum(r["esperado"]["urgente"] for r in sus)}
            if tot != real:
                mal.append((nombre, tot, real))
    chequeo("los indicadores esperados no cuentan las positivas como riesgo", not mal, mal[:3])
    chequeo("están los indicadores de cada sitio y de cada equipo con relatos",
            set(ind["por_sitio"]) == sitios and set(ind["por_equipo"]) == {r["equipo"] for r in relatos if r["equipo"]})
    ocultos = {r["id"] for r in relatos if r["esperado"]["identidad"] == "confidencial"}
    informe = ind["informe_qr"]
    chequeo("el informe del QR no lista ningún confidencial",
            bool(ocultos) and not [i for x in informe.values() for i in x["relatos"] if i in ocultos])
    mal = []
    for codigo, x in informe.items():
        publicos = [r for r in relatos if r["equipo"] == codigo and r["id"] not in ocultos]
        real = (sum(r["clase"] in ("riesgo", "mixta") for r in publicos),
                sum(r["clase"] in ("positiva", "mixta") for r in publicos))
        if (x["abiertas"], x["positivas"]) != real:
            mal.append(codigo)
    chequeo("el informe del QR no suma las positivas ni los confidenciales a las abiertas", not mal, mal)


def validar_datos_reales(datos):
    todo = [HUELLA.sub("", UUID.sub("", FECHA.sub("", t))) for n in ARCHIVOS for t in textos(datos[n])]
    prohibidos = nombres_prohibidos()
    chequeo("está la lista de nombres reales a evitar", len(prohibidos) > 20)
    planos = [plano(t) for t in todo]
    hallados = sorted({p for p in prohibidos for t in planos if re.search(r"\b" + re.escape(p) + r"\b", t)})
    chequeo("ningún nombre real de operadora, yacimiento o localidad", not hallados, hallados)
    chequeo("ningún correo ni dirección web", not any(CORREO.search(t) or URL.search(t) for t in todo))
    largos = [t for t in todo if NUMERO_LARGO.search(t)]
    chequeo("ningún número largo (teléfono, DNI, CUIT)", not largos, largos[:3])
    chequeo("las personas son de demostración",
            all(re.fullmatch(r"(Operario|Supervisor|Analista|Administrador) demo \d\d", p["nombre"])
                for p in datos["conjunto.json"]["personas"]))


# ------------------------------------------------------------------ modo de prueba

def es_riesgo(obs):
    """Positiva es campos.positiva.valor verdadero (ficha_v2); sin el campo, como las fichas de hoy, es una condición."""
    return (((obs.get("campos") or {}).get("positiva") or {}).get("valor")) is not True


def probar_modo_prueba(casos, relatos):
    print("\nModo de prueba (app/ia.py): casos esperados y pendientes de backend-ia")
    with tempfile.TemporaryDirectory() as vacia:
        # sin esto, importar app.ia leería el .env de la raíz: acá no se leen claves ni se toca datos/
        os.environ.update(MODO="simulado", OBSEX_CONFIG=vacia, OBSEX_DATOS=vacia, ANTHROPIC_API_KEY="",
                          ELEVENLABS_API_KEY="")
        from app import ia

        def riesgos(texto, equipo=None):
            return [o for o in ia.estructurar_simulado(texto, equipo)["observaciones"] if es_riesgo(o)]

        pendientes = []
        for c in casos:
            obs = riesgos(c["texto"])
            cumple = not obs if c["esperado_riesgo"] == "ninguno" else bool(obs)
            hoy = "; ".join(f"{o.get('tipo_condicion')}/{o.get('prioridad_sugerida')}: {o.get('resumen')}"
                            for o in obs) or "nada"
            nombre = f"{c['id']} '{c['texto']}' → riesgo esperado: {c['esperado_riesgo']}"
            if not c["pendiente"]:
                chequeo(nombre, cumple, f"sale {hoy}")
            elif cumple:
                chequeo(nombre + " (ya cumple: sacar la marca de pendiente)", True)
            else:
                pendientes.append(c["id"])
                print(f"  PEND  {nombre}; hoy sale {hoy} [{c['pendiente']['de']}, Ola {c['pendiente']['ola']}]")
        sin_riesgo = [r for r in relatos if r["esperado"]["riesgos"] == 0]
        inventados = sum(bool(riesgos(r["texto"])) for r in sin_riesgo)
    print(f"\n  Casos pendientes de backend-ia: {len(pendientes)} de {len(casos)}.")
    print(f"  Relatos positivos o sin novedad del conjunto que hoy salen como riesgo: {inventados} de {len(sin_riesgo)}.")


def main():
    print("Conjunto de la expansión de campo")
    datos = {}
    for nombre in ARCHIVOS:
        try:
            datos[nombre] = json.loads((AQUI / nombre).read_text(encoding="utf-8"))
            chequeo(f"{nombre} existe y es JSON", True)
        except Exception as e:
            chequeo(f"{nombre} existe y es JSON", False, repr(e))
    if len(datos) < len(ARCHIVOS):
        terminar()
    esperado = generar.armar()
    distintos = [n for n in ARCHIVOS if (AQUI / n).read_text(encoding="utf-8") != generar.texto(esperado[n])]
    chequeo("los JSON son exactamente los que genera generar.py (no se editaron a mano)", not distintos,
            f"distintos: {distintos}; regenerá con python tests/datos/campo/generar.py")

    reglas = reglas_de_coherencia()
    conjunto = datos["conjunto.json"]
    sitios, por, personas = validar_equipos(conjunto)
    validar_estados(conjunto, sitios, por, personas, reglas)
    validar_lista_vieja(conjunto, por)
    relatos = {r["id"]: r for r in datos["relatos.json"]["relatos"]}
    validar_rondas(datos["rondas.json"], sitios, por, relatos, reglas)
    validar_relatos(datos["relatos.json"], conjunto, sitios, por, personas, reglas)
    validar_datos_reales(datos)
    probar_modo_prueba(datos["modo_prueba.json"], datos["relatos.json"]["relatos"])
    terminar()


if __name__ == "__main__":
    main()

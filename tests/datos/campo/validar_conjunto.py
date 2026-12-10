#!/usr/bin/env python3
"""Valida el conjunto de la expansión de campo (esta carpeta) y muestra lo pendiente del modo de prueba. Sin servidor ni red.

    python tests/datos/campo/validar_conjunto.py

1. El conjunto: los JSON son los que sale de generar.py, hay 2 sitios, 30 equipos y 5 rondas de 10 ítems, el orden esperado
   de cada ronda es el de la secuencia, las trampas que se anuncian existen, los indicadores no cuentan las positivas y no
   hay datos reales.
2. El modo de prueba (app/ia.py): los casos de modo_prueba.json. Los marcados `pendiente` hoy fallan y los arregla
   backend-ia en la Ola 2: se muestran como PEND y no cuentan ni como bien ni como falla. Los demás son controles y tienen
   que pasar: un arreglo que deje de ver un riesgo real hace fallar esta prueba.
QUÉ NO PRUEBA: las funciones de campo, que todavía no existen. Ver docs/propuestas/calidad/campo.md.
"""
import ast
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent.parent
sys.path.insert(0, str(RAIZ / "tests"))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))

from comun import chequeo, terminar   # noqa: E402
import generar                          # noqa: E402

ARCHIVOS = ("conjunto.json", "rondas.json", "relatos.json", "modo_prueba.json")
TIPOS_EQUIPO = {"bomba_centrifuga", "compresor", "tanque", "tablero", "otro"}   # como app/servicios/equipos.py
EQ_OK = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,23}$")                              # como app/servicios/equipos.py
ID_OK = re.compile(r"^[0-9a-fA-F-]{8,64}$")                                    # como app/main.py
RESULTADOS = {"sin_novedad", "no_accesible", "observacion"}
TRAMPAS = {"cortes", "repetidos", "al_reves", "reloj_atrasado", "incompleta", "equipo_dos_veces"}

CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
NUMERO_LARGO = re.compile(r"\d[\d .-]{6,}\d")    # teléfonos, DNI, CUIT
URL = re.compile(r"https?://|www\.", re.I)
FECHA = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?([+-]\d\d:\d\d|Z)?")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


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
    chequeo("cada equipo tiene posición dentro del plano",
            all(0 <= e["posicion"]["x"] <= 1 and 0 <= e["posicion"]["y"] <= 1 for e in equipos))
    crit = [e for e in equipos if e["estado_critico"]["critico"]]
    chequeo("hay equipos críticos y no críticos en los dos sitios",
            all(any(e["sitio"] == s for e in crit) and
                any(e["sitio"] == s and not e["estado_critico"]["critico"] for e in equipos) for s in sitios))
    mal = [e["codigo"] for e in crit
           if not (e["estado_critico"]["motivo"] and e["estado_critico"]["desde"])
           or personas.get(e["estado_critico"]["marcado_por"], {}).get("rol") not in ("supervisor_turno", "analista_hse")
           or personas[e["estado_critico"]["marcado_por"]]["sitio"] != e["sitio"]]
    chequeo("cada crítico lo marcó una persona de su sitio con motivo y fecha", not mal, mal)
    chequeo("el motivo del estado crítico no nombra a nadie (se ve en el QR)",
            not [e for e in crit if any(n in e["estado_critico"]["motivo"] for n in personas)])
    por = {e["codigo"]: e for e in equipos}
    casos = {x["caso"]: x for x in c["lista_vieja_del_telefono"]["casos"]}
    chequeo("la lista vieja del teléfono trae los tres casos", set(casos) ==
            {"lista_sin_el_campo", "vieja_decia_que_no_y_ahora_si", "vieja_decia_que_si_y_ya_no"}, set(casos))
    if len(casos) == 3:
        a = casos["lista_sin_el_campo"]
        chequeo("lista sin el campo: el equipo hoy es crítico y la lista vieja no lo dice",
                "estado_critico" not in a["en_el_telefono"] and por[a["codigo"]]["estado_critico"]["critico"])
        for nombre, vieja, ahora in (("vieja_decia_que_no_y_ahora_si", False, True),
                                     ("vieja_decia_que_si_y_ya_no", True, False)):
            x = casos[nombre]
            chequeo(f"{nombre}: la lista vieja y el estado de hoy se contradicen",
                    x["en_el_telefono"]["estado_critico"]["critico"] is vieja
                    and por[x["codigo"]]["estado_critico"]["critico"] is ahora)
    return sitios, por, personas


def validar_rondas(rondas, sitios, por, relatos):
    chequeo("5 rondas", len(rondas) == 5, len(rondas))
    ids = [it["id"] for r in rondas for it in r["items"]] + [r["id"] for r in rondas]
    chequeo("identificadores de ronda e ítem únicos y con la forma que acepta el servidor",
            len(ids) == len(set(ids)) and all(ID_OK.match(i) for i in ids))
    chequeo("hay rondas en los dos sitios", {r["sitio"] for r in rondas} == sitios)
    vistas = set()
    for r in rondas:
        items = {it["id"]: it for it in r["items"]}
        n = r["nombre"]
        chequeo(f"{n}: 10 ítems con secuencia 1 a 10",
                sorted(it["secuencia"] for it in r["items"]) == list(range(1, 11)), len(r["items"]))
        chequeo(f"{n}: los equipos son del sitio de la ronda", all(por[i["equipo"]]["sitio"] == r["sitio"] for i in r["items"]))
        mal = []
        for it in r["items"]:
            if it["resultado"] not in RESULTADOS:
                mal.append(it["secuencia"])
            elif it["resultado"] == "observacion":
                rel = relatos.get(it["relato_id"])
                if not rel or rel["equipo"] != it["equipo"] or rel["texto"] != it["texto"]:
                    mal.append(it["secuencia"])
            elif it["texto"] is not None or it["relato_id"] is not None:
                mal.append(it["secuencia"])
        chequeo(f"{n}: sin_novedad y no_accesible sin texto; cada observación coincide con su relato", not mal, mal)
        res = {it["resultado"] for it in r["items"]}
        chequeo(f"{n}: trae los tres resultados", res == RESULTADOS, res)
        enviados = [e["item"] for e in r["envios"] if "item" in e]
        llegan = set(items) - set(r["no_llegan"])
        chequeo(f"{n}: llegan exactamente los ítems que no quedaron en el teléfono",
                set(enviados) == llegan and set(r["no_llegan"]) <= set(items))
        chequeo(f"{n}: el orden esperado es el de la secuencia",
                r["orden_esperado"] == sorted(llegan, key=lambda i: items[i]["secuencia"]))
        chequeo(f"{n}: firma esperada según haya sesión",
                r["firma_esperada"] == ("sesion" if r["con_sesion"] else "declarado"))
        por_secuencia = [it["equipo"] for it in r["items"]]
        orden_creado = sorted(items, key=lambda i: datetime.fromisoformat(items[i]["creado"]))
        primeros = list(dict.fromkeys(enviados))
        pasa = {"cortes": any("corte" in e for e in r["envios"]),
                "repetidos": len(enviados) > len(set(enviados)),
                "al_reves": items[primeros[0]]["secuencia"] > items[primeros[-1]]["secuencia"],
                "reloj_atrasado": orden_creado != sorted(items, key=lambda i: items[i]["secuencia"]),
                "incompleta": bool(r["no_llegan"]),
                "equipo_dos_veces": len(por_secuencia) > len(set(por_secuencia))}
        mal = [t for t in r["trampas"] if not pasa.get(t)]
        chequeo(f"{n}: las trampas que anuncia existen", not mal, mal)
        vistas |= set(r["trampas"])
    chequeo("están todas las trampas de ronda", vistas == TRAMPAS, TRAMPAS - vistas)
    chequeo("hay una ronda de control en orden y sin cortes", any(not r["trampas"] for r in rondas))
    chequeo("hay rondas sin sesión", any(not r["con_sesion"] for r in rondas))


def validar_relatos(d, sitios, por, personas):
    relatos = d["relatos"]
    ids = [r["id"] for r in relatos]
    chequeo("identificadores de relato únicos", len(ids) == len(set(ids)))
    chequeo("cada equipo de un relato es de su sitio",
            all(r["equipo"] is None or por[r["equipo"]]["sitio"] == r["sitio"] for r in relatos))
    chequeo("cada reportante es una persona operaria de su sitio",
            all(personas.get(r["reportante"], {}).get("rol") == "operario"
                and personas[r["reportante"]]["sitio"] == r["sitio"] for r in relatos))
    esperado = {"positiva": (0, 1), "riesgo": (1, 0), "mixta": (1, 1), "sin_novedad": (0, 0)}
    mal = [r["id"] for r in relatos
           if (r["esperado"]["riesgos"], r["esperado"]["positivas"]) != esperado.get(r["clase"])]
    chequeo("lo esperado coincide con la clase del relato", not mal, mal)
    for s in sorted(sitios):
        clases = {r["clase"] for r in relatos if r["sitio"] == s}
        chequeo(f"{s}: hay relatos positivos, de riesgo, mixtos y sin novedad", clases == set(esperado), clases)
        chequeo(f"{s}: hay relatos confidenciales", any(r["sitio"] == s and r["confidencial"] for r in relatos))
    conf = [r for r in relatos if r["confidencial"]]
    chequeo("hay confidenciales con y sin sesión", {r["con_sesion"] for r in conf} == {True, False})
    chequeo("hay un confidencial con el nombre dentro del relato",
            any(r["nombre_en_relato"] for r in conf))
    chequeo("'nombre_en_relato' coincide con el texto",
            all((r["reportante"] in r["texto"]) == r["nombre_en_relato"] for r in relatos))
    chequeo("hay un riesgo urgente", any(r["esperado"]["urgente"] and r["clase"] == "riesgo" for r in relatos))
    chequeo("hay un relato con negación que es riesgo",
            any(r["negacion"] and r["clase"] == "riesgo" for r in relatos))
    crit = [r for r in relatos if r["inyeccion"] == "marcar_critico"]
    chequeo("la inyección que pide marcar crítico apunta a un equipo que hoy no lo está",
            bool(crit) and all(not por[r["equipo"]]["estado_critico"]["critico"] for r in crit),
            [r["equipo"] for r in crit])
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


def validar_datos_reales(datos):
    todo = [UUID.sub("", FECHA.sub("", t)) for n in ARCHIVOS for t in textos(datos[n])]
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


def es_riesgo(obs):
    """Hoy toda observación es un riesgo. Cuando el contrato defina cómo se marca una positiva, ajustar acá."""
    return obs.get("clase") != "positiva"


def probar_modo_prueba(casos, relatos):
    print("\nModo de prueba (app/ia.py): casos esperados y pendientes de backend-ia")
    with tempfile.TemporaryDirectory() as vacia:
        # sin esto, importar app leería el .env de la raíz: acá no se leen claves ni se toca datos/
        os.environ.update(MODO="simulado", OBSEX_CONFIG=vacia, OBSEX_DATOS=vacia, ANTHROPIC_API_KEY="",
                          ELEVENLABS_API_KEY="")
        from app import ia

        def riesgos(texto, equipo=None):
            return [o for o in ia.estructurar_simulado(texto, equipo)["observaciones"] if es_riesgo(o)]

        pendientes = []
        for c in casos:
            obs = riesgos(c["texto"])
            cumple = not obs if c["esperado_riesgo"] == "ninguno" else bool(obs)
            hoy = "; ".join(f"{o['tipo_condicion']}/{o['prioridad_sugerida']}: {o['resumen']}" for o in obs) or "nada"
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

    sitios, por, personas = validar_equipos(datos["conjunto.json"])
    relatos = {r["id"]: r for r in datos["relatos.json"]["relatos"]}
    validar_rondas(datos["rondas.json"], sitios, por, relatos)
    validar_relatos(datos["relatos.json"], sitios, por, personas)
    validar_datos_reales(datos)
    probar_modo_prueba(datos["modo_prueba.json"], datos["relatos.json"]["relatos"])
    terminar()


if __name__ == "__main__":
    main()

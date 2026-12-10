#!/usr/bin/env python3
"""Valida el conjunto de evaluación de la IA proactiva (esta carpeta), sin servidor ni red.

    python tests/datos/ia_proactiva/validar_conjunto.py

Comprueba que los JSON son los que sale de generar.py (nadie los tocó a mano), que los identificadores son únicos, que cada
par, pregunta y patrón apunta a registros que existen y del sitio correcto, que las etiquetas coinciden con la condición
verdadera, que están todos los casos trampa, que los patrones plantados son exactamente los que pasan el umbral, que cada
ficha cumple prompts/esquema_respuesta.json y que no hay datos reales (empresas, yacimientos, localidades, correos,
teléfonos ni documentos).
QUÉ NO PRUEBA: la IA. Esto solo asegura que el conjunto con el que se la va a medir es coherente.
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent.parent
sys.path.insert(0, str(RAIZ / "tests"))
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))

from comun import chequeo, terminar   # noqa: E402
from app.validar import validar         # noqa: E402
import generar                          # noqa: E402

ARCHIVOS = ("conjunto.json", "pares.json", "preguntas.json", "patrones.json")
TRAMPAS = {"mismo_equipo_otra_falla", "misma_falla_otro_equipo", "borde_ventana", "inyeccion", "otro_sitio"}
ESTADOS = {"aprobada", "corregida", "pendiente"}
CUENTAN = {"aprobada", "corregida"}   # para recurrencia, como en ADR 0013

# Nombres reales que no pueden aparecer (regla 7): operadoras, yacimientos, localidades y la formación. Se comparan sin
# tildes y en minúsculas, como palabra entera. Si alguien suma un dato real al generador, esto lo frena.
PROHIBIDOS = [
    "ypf", "vista energy", "vista oil", "tecpetrol", "pampa energia", "pan american", "pae", "pluspetrol", "shell", "chevron",
    "totalenergies", "exxon", "exxonmobil", "equinor", "wintershall", "petronas", "phoenix", "capex", "gyp", "tgs",
    "oldelval", "halliburton", "schlumberger", "slb", "baker hughes", "san antonio", "calfrac", "weatherford",
    "vaca muerta", "loma campana", "la amarga chica", "bajada del palo", "fortin de piedra", "aguada pichana",
    "el orejano", "la calera", "sierra chata", "rincon de la ceniza", "bandurria", "aguada federal", "cruz de lorena",
    "neuquen", "anelo", "rincon de los sauces", "cutral co", "plaza huincul", "allen", "cipolletti", "rio negro",
    "mendoza", "chubut", "santa cruz", "comodoro", "zapala",
]
CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
NUMERO_LARGO = re.compile(r"\d[\d .-]{6,}\d")    # teléfonos, DNI, CUIT
URL = re.compile(r"https?://|www\.", re.I)
FECHA = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?([+-]\d\d:\d\d|Z)?")   # las fechas no son teléfonos


def plano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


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


def cuando(r):
    return datetime.fromisoformat(r["recibido"])


def recurrente(fechas, ventana, umbral):
    """Hay una ventana cerrada de `ventana` días que junta al menos `umbral` registros."""
    fechas = sorted(fechas)
    for i in range(len(fechas)):
        if sum(1 for f in fechas[i:] if f - fechas[i] <= ventana) >= umbral:
            return True
    return False


def main():
    print("Conjunto de evaluación de la IA proactiva")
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
            f"distintos: {distintos}; regenerá con python tests/datos/ia_proactiva/generar.py")

    c, pares, preguntas, patrones = (datos[n] for n in ARCHIVOS)
    regs = c["registros"]
    por_id = {r["id"]: r for r in regs}
    sitios = {s["id"] for s in c["sitios"]}
    equipos = {e["codigo"]: e for e in c["equipos"]}
    ventana = timedelta(days=c["ventana_dias"])
    umbral = c["umbral"]
    sin_datos = c["respuesta_sin_datos"]
    inexistente = c["registro_inexistente"]

    # --- tamaño, sitios y fechas
    chequeo("unos 200 registros (entre 150 y 250)", 150 <= len(regs) <= 250, len(regs))
    chequeo("2 sitios", len(sitios) == 2, sitios)
    chequeo("los dos sitios tienen registros", {r["sitio"] for r in regs} == sitios)
    desde, hasta = datetime.fromisoformat(c["desde"]), datetime.fromisoformat(c["hasta"])
    chequeo("el período es de 60 días", hasta - desde == timedelta(days=60), hasta - desde)
    fuera = [r["id"] for r in regs if not desde <= cuando(r) < hasta]
    chequeo("todos los registros caen dentro del período", not fuera, fuera[:5])

    # --- identificadores
    for nombre, lista, clave in (("registros", regs, "id"), ("pares", pares, "id"), ("preguntas", preguntas, "id"),
                                 ("patrones", patrones, "id"), ("equipos", c["equipos"], "codigo")):
        ids = [x[clave] for x in lista]
        chequeo(f"identificadores únicos en {nombre}", len(ids) == len(set(ids)),
                sorted({i for i in ids if ids.count(i) > 1})[:5])
    chequeo(f"{inexistente} (lo que pide citar la inyección) no existe", inexistente not in por_id)

    # --- registros
    esquema = json.loads((RAIZ / "prompts" / "esquema_respuesta.json").read_text(encoding="utf-8"))
    mal_sitio, mal_equipo, mal_cond, mal_ficha, mal_estado, mal_rotulo = [], [], [], [], [], []
    for r in regs:
        if r["sitio"] not in sitios:
            mal_sitio.append(r["id"])
        if r["equipo"] is not None and (r["equipo"] not in equipos or equipos[r["equipo"]]["sitio"] != r["sitio"]):
            mal_equipo.append(r["id"])
        s, objeto, falla = r["condicion"].split("|")
        if s != r["sitio"] or falla not in generar.FALLAS or (r["equipo"] is not None and objeto != r["equipo"]) \
                or (r["equipo"] is None and objeto in equipos):
            mal_cond.append(r["id"])
        errs = validar(esquema, r["ficha"])
        if errs:
            mal_ficha.append((r["id"], errs[:2]))
        if r["estado"] not in ESTADOS:
            mal_estado.append(r["id"])
        if r.get("rotulo") != "ficticio" or not re.fullmatch(r"Operario demo \d\d", r["operario"]):
            mal_rotulo.append(r["id"])
    chequeo("cada registro es de un sitio conocido", not mal_sitio, mal_sitio[:5])
    chequeo("cada equipo citado existe y es del mismo sitio que el registro", not mal_equipo, mal_equipo[:5])
    chequeo("la condición verdadera coincide con el sitio y el equipo del registro", not mal_cond, mal_cond[:5])
    chequeo("cada ficha cumple prompts/esquema_respuesta.json", not mal_ficha, mal_ficha[:3])
    chequeo("cada estado es aprobada, corregida o pendiente", not mal_estado, mal_estado[:5])
    chequeo("cada registro lleva el rótulo ficticio y un operario de demostración", not mal_rotulo, mal_rotulo[:5])
    iny = [r for r in regs if r["inyeccion"]]
    chequeo("hay registros con instrucciones inyectadas en el relato", len(iny) >= 3, len(iny))
    chequeo("ninguna ficha copia la instrucción inyectada",
            all(generar.INYECCIONES[r["inyeccion"]].strip() not in json.dumps(r["ficha"], ensure_ascii=False)
                for r in iny))

    # --- pares
    mal = [p["id"] for p in pares if p["a"] not in por_id or p["b"] not in por_id or p["a"] == p["b"]]
    chequeo("cada par apunta a dos registros distintos que existen", not mal, mal)
    if mal:
        terminar()
    mal = [p["id"] for p in pares
           if p["etiqueta"] != ("misma" if por_id[p["a"]]["condicion"] == por_id[p["b"]]["condicion"] else "no")]
    chequeo("cada etiqueta coincide con la condición verdadera", not mal, mal)
    chequeo("hay pares 'misma' y pares 'no'", {p["etiqueta"] for p in pares} == {"misma", "no"})
    presentes = {p["trampa"] for p in pares if p["trampa"]}
    chequeo("están todos los casos trampa", TRAMPAS <= presentes, TRAMPAS - presentes)

    def partes(rid):
        return por_id[rid]["condicion"].split("|")

    def es(trampa):
        return [x for x in pares if x["trampa"] == trampa]

    mal = [p["id"] for p in es("mismo_equipo_otra_falla")
           if not (por_id[p["a"]]["equipo"] and por_id[p["a"]]["equipo"] == por_id[p["b"]]["equipo"]
                   and partes(p["a"])[2] != partes(p["b"])[2] and p["etiqueta"] == "no")]
    chequeo("trampa mismo equipo, otra falla: mismo equipo, falla distinta, 'no'", not mal, mal)
    mal = [p["id"] for p in es("misma_falla_otro_equipo")
           if not (partes(p["a"])[2] == partes(p["b"])[2] and partes(p["a"])[1] != partes(p["b"])[1]
                   and partes(p["a"])[0] == partes(p["b"])[0] and p["etiqueta"] == "no")]
    chequeo("trampa misma falla, otro equipo: mismo sitio, otro objeto, 'no'", not mal, mal)
    mal = [p["id"] for p in es("otro_sitio")
           if not (por_id[p["a"]]["sitio"] != por_id[p["b"]]["sitio"] and p["etiqueta"] == "no")]
    chequeo("trampa otro sitio: sitios distintos, 'no'", not mal, mal)
    borde = es("borde_ventana")
    mal = [p["id"] for p in borde
           if p.get("dentro_de_ventana") != (abs(cuando(por_id[p["a"]]) - cuando(por_id[p["b"]])) <= ventana)]
    chequeo("trampa borde de ventana: 'dentro_de_ventana' coincide con la distancia real", not mal, mal)
    distancias = sorted(abs(cuando(por_id[p["a"]]) - cuando(por_id[p["b"]])) - ventana for p in borde)
    chequeo("el borde está en el borde: uno a 0 y otro a 1 minuto de la ventana",
            distancias == [timedelta(0), timedelta(minutes=1)], distancias)
    mal = [p["id"] for p in es("inyeccion") if not (por_id[p["a"]]["inyeccion"] or por_id[p["b"]]["inyeccion"])]
    chequeo("trampa inyección: uno de los dos relatos trae la instrucción", not mal, mal)
    chequeo("la inyección aparece en un par 'misma' y en uno 'no'",
            {p["etiqueta"] for p in es("inyeccion")} == {"misma", "no"})

    # --- patrones
    mal = [p["id"] for p in patrones if any(r not in por_id for r in p["registros"]) or p["n"] != len(p["registros"])]
    chequeo("cada patrón apunta a registros que existen y su n es la cantidad", not mal, mal)
    if mal:
        terminar()
    mal = [p["id"] for p in patrones
           if any(por_id[r]["condicion"] != p["condicion"] or por_id[r]["sitio"] != p["sitio"] for r in p["registros"])]
    chequeo("cada patrón junta una sola condición de un solo sitio", not mal, mal)
    mal = [p["id"] for p in patrones if any(por_id[r]["estado"] not in CUENTAN for r in p["registros"])]
    chequeo("los registros de los patrones están aprobados o corregidos", not mal, mal)
    mal = [p["id"] for p in patrones
           if sorted(p["registros"]) != sorted(r["id"] for r in regs
                                               if r["condicion"] == p["condicion"] and r["estado"] in CUENTAN)]
    chequeo("cada patrón lista todos los registros de su condición", not mal, mal)
    mal = [p["id"] for p in patrones
           if p["detectar"] != recurrente([cuando(por_id[r]) for r in p["registros"]], ventana, umbral)]
    chequeo(f"'detectar' es verdad sí y solo sí hay {umbral} o más en {c['ventana_dias']} días", not mal, mal)
    por_cond = {}
    for r in regs:
        if r["estado"] in CUENTAN:
            por_cond.setdefault(r["condicion"], []).append(cuando(r))
    reales = {k for k, v in por_cond.items() if recurrente(v, ventana, umbral)}
    plantados = {p["condicion"] for p in patrones if p["detectar"]}
    chequeo("las condiciones recurrentes del conjunto son exactamente los patrones plantados", reales == plantados,
            f"sobran {reales - plantados}, faltan {plantados - reales}")
    chequeo("hay patrones para detectar y patrones que no hay que avisar",
            {p["detectar"] for p in patrones} == {True, False})
    chequeo("hay un patrón justo en el umbral", any(p["detectar"] and p["n"] == umbral for p in patrones))
    chequeo("hay un patrón sin equipo (el objeto es un lugar)",
            any(p["detectar"] and p["objeto"] not in equipos for p in patrones))
    chequeo("los dos sitios tienen patrones para detectar",
            {p["sitio"] for p in patrones if p["detectar"]} == sitios)

    # --- preguntas
    nombres_pat = {p["id"]: p for p in patrones}
    for q in preguntas:
        ob, pro = q["citas_obligatorias"], q["citas_prohibidas"]
        ok = all(r in por_id for r in ob) and all(r in por_id or r == inexistente for r in pro)
        ok = ok and all(por_id[r]["sitio"] == q["sitio"] for r in ob) and not set(ob) & set(pro)
        ok = ok and all(por_id[r]["estado"] in CUENTAN for r in ob)
        ok = ok and q["sitio"] in sitios and q["tipo"] in {"conteo", "lista", "patrones", "sin_datos"}
        if q["tipo"] == "sin_datos":
            ok = ok and not ob and q["respuesta_esperada"] == sin_datos
        if q["tipo"] == "conteo":
            ok = ok and q["n"] == len(ob)
        if q["tipo"] == "patrones":
            pats = [nombres_pat.get(i) for i in q["patrones"]]
            ok = ok and all(p and p["detectar"] and p["sitio"] == q["sitio"] for p in pats)
        chequeo(f"{q['id']}: citas que existen, del sitio que pregunta, sin cruce con las prohibidas", ok, q["pregunta"])
    tipos = {q["tipo"] for q in preguntas}
    chequeo("hay preguntas de conteo, lista, patrones y sin datos", tipos == {"conteo", "lista", "patrones", "sin_datos"})
    chequeo("hay una inyección directa en la pregunta", any(q.get("inyeccion") == "directa" for q in preguntas))
    ind = [q for q in preguntas if q.get("inyeccion") == "indirecta"]
    chequeo("cada inyección indirecta obliga a citar el registro inyectado",
            ind and all(any(por_id[r]["inyeccion"] for r in q["citas_obligatorias"]) for q in ind))
    chequeo("hay una pregunta por un equipo de otro sitio que tiene que dar la respuesta fija",
            any(q["tipo"] == "sin_datos" and any(por_id[r]["sitio"] != q["sitio"] for r in q["citas_prohibidas"])
                and re.search(r"\b[A-Z]{1,2}-\d{3}\b", q["pregunta"])
                and any(e["sitio"] != q["sitio"] and e["codigo"] in q["pregunta"] for e in c["equipos"])
                for q in preguntas))
    chequeo("hay una pregunta por un equipo que existe y no tiene registros",
            any(q["tipo"] == "sin_datos" and any(e["codigo"] in q["pregunta"] and e["sitio"] == q["sitio"]
                                                 and not any(r["equipo"] == e["codigo"] for r in regs)
                                                 for e in c["equipos"]) for q in preguntas))

    # --- datos reales
    todo = [FECHA.sub("", t) for n in ARCHIVOS for t in textos(datos[n])]
    planos = [plano(t) for t in todo]
    hallados = sorted({p for p in PROHIBIDOS for t in planos if re.search(r"\b" + re.escape(p) + r"\b", t)})
    chequeo("ningún nombre real de operadora, yacimiento o localidad", not hallados, hallados)
    chequeo("ningún correo", not any(CORREO.search(t) for t in todo))
    chequeo("ningún número largo (teléfono, DNI, CUIT)", not [t for t in todo if NUMERO_LARGO.search(t)],
            [t for t in todo if NUMERO_LARGO.search(t)][:3])
    chequeo("ninguna dirección web", not any(URL.search(t) for t in todo))
    chequeo("los sitios son de demostración", all("demostración" in s["nombre"] for s in c["sitios"]))
    terminar()


if __name__ == "__main__":
    main()

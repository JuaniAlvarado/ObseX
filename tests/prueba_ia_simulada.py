#!/usr/bin/env python3
"""Prueba del modo de prueba de app/ia.py sin servidor: el resumen de la ficha se corta por palabra,
no pasa de 90 caracteres, no agrega contenido y la ficha sigue saliendo como "simulado". No llama a ningún servicio.

  python tests/prueba_ia_simulada.py
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["MODO"] = "simulado"
from app import ia  # noqa: E402
from app.validar import validar  # noqa: E402

LARGO = json.loads((Path(__file__).resolve().parent.parent / "prompts" / "esquema_respuesta.json").read_text(encoding="utf-8")
                   )["properties"]["observaciones"]["items"]["properties"]["resumen"]["maxLength"]
ok = fallos = 0


def chequeo(nombre, cond, detalle=""):
    global ok, fallos
    if cond:
        ok += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


def palabras(t):
    return t.replace("…", "").split()


def sin_inventar(resumen, fuente):
    """Cada palabra del resumen sale, en orden, de la fuente; solo la última puede estar recortada."""
    ps, fs = palabras(resumen), fuente.split()
    if len(ps) > len(fs):
        return False
    if ps[:-1] != fs[:len(ps) - 1]:
        return False
    return not ps or fs[len(ps) - 1].startswith(ps[-1])


def ficha(relato, equipo=None):
    salida, intentos, error, modo = ia.estructurar(relato, equipo=equipo)
    return salida, error, modo


print("Largo máximo del resumen según el esquema:", LARGO)

# ---------------------------------------------------------------- cortar_por_palabra, directo
corto = "Revisar: cable pelado en el tablero"
chequeo("un texto corto queda igual, sin puntos suspensivos", ia.cortar_por_palabra(corto, LARGO) == corto)
justo = "a" * (LARGO - 10) + " " + "b" * 9
chequeo("un texto de largo justo queda igual", ia.cortar_por_palabra(justo, LARGO) == justo, len(justo))
largo = ("Revisar: el operador está trabajando al lado de la bomba sin la guarda puesta y el piso está "
         "resbaloso en toda la zona del manifold")
r = ia.cortar_por_palabra(largo, LARGO)
chequeo("un texto largo no pasa del máximo", len(r) <= LARGO, (len(r), r))
chequeo("un texto largo termina en '…'", r.endswith("…"), r)
chequeo("un texto largo no parte palabras", sin_inventar(r, largo) and largo.split()[len(palabras(r)) - 1] == palabras(r)[-1], r)
chequeo("no deja coma ni espacio antes del '…'", not r[:-1].endswith((" ", ",", ";", ":")), r)
coma = "x" * 70 + " palabra, otra cosa que no entra en la línea"
rc = ia.cortar_por_palabra(coma, 80)
chequeo("si el corte cae después de una coma, la saca", rc == "x" * 70 + " palabra…", rc)
borde = "y" * 89 + " z"
rb = ia.cortar_por_palabra(borde, LARGO)
chequeo("si el corte cae justo antes de un espacio, conserva la palabra entera", rb == "y" * 89 + "…" and len(rb) == LARGO, rb)
enorme = "Revisar: " + "manifoldcontaminadoconhidrocarburos" * 4 + " algo más"
re_ = ia.cortar_por_palabra(enorme, LARGO)
chequeo("una palabra que sola no entra se corta igual, con '…', sin pasarse", len(re_) == LARGO and re_.endswith("…"), (len(re_), re_))
chequeo("la palabra enorme no queda reducida a 'Revisar:'", re_.startswith("Revisar: manifold"), re_)
chequeo("vacío o None da texto vacío", ia.cortar_por_palabra("", LARGO) == "" and ia.cortar_por_palabra(None, LARGO) == "")
chequeo("saltos de línea y espacios de más quedan en una sola línea",
        ia.cortar_por_palabra("  Revisar:\n cable \r\n pelado  ", LARGO) == "Revisar: cable pelado")

chequeo("primera oración: corta en el punto final", ia.primera_oracion("Hay un derrame. Está seco.") == "Hay un derrame")
chequeo("primera oración: no parte números ni códigos con punto",
        ia.primera_oracion("Hay 2.5 metros de zanja abierta en la P-101.A. Nada más.") == "Hay 2.5 metros de zanja abierta en la P-101.A")
chequeo("primera oración: salta las vacías del principio", ia.primera_oracion(". ... Cable pelado.") == "Cable pelado")

# ---------------------------------------------------------------- fichas completas en modo de prueba
casos = {
    "corto": "Cable pelado en el tablero del obrador.",
    "largo": ("Hay un operador trabajando al lado de la bomba de transferencia sin la guarda del acople puesta "
              "y el piso alrededor está resbaloso por una pérdida de aceite. Lo vi recién."),
    "palabra larga": "Revisar " + "contaminacionhidrocarburos" * 5 + " en la pileta de ensayo.",
    "sin punto final": "el piso está resbaloso en toda la zona del manifold y hay gente pasando todo el tiempo por ahí sin darse cuenta",
}
for nombre, relato in casos.items():
    salida, error, modo = ficha(relato)
    obs = (salida or {}).get("observaciones") or [{}]
    res = obs[0].get("resumen", "")
    chequeo(f"[{nombre}] sale ficha en modo simulado", salida and not error and modo == "simulado", (error, modo))
    chequeo(f"[{nombre}] el resumen no pasa de {LARGO} caracteres", 0 < len(res) <= LARGO, (len(res), res))
    chequeo(f"[{nombre}] el resumen cumple el esquema", not validar(ia._prompt_y_esquema()[1], salida), validar(ia._prompt_y_esquema()[1], salida))
    fuente = "Revisar: " + ia.primera_oracion(relato)
    chequeo(f"[{nombre}] el resumen no inventa: sale del relato", sin_inventar(res, fuente), res)
    if len(fuente) > LARGO:
        chequeo(f"[{nombre}] cortado, termina en '…'", res.endswith("…"), res)
    else:
        chequeo(f"[{nombre}] sin cortar, queda la oración entera", res == fuente, res)
    chequeo(f"[{nombre}] sigue rotulado como regla simulada", "(Regla simulada)" in obs[0].get("motivo_prioridad", ""), obs[0].get("motivo_prioridad"))

salida, error, modo = ficha(casos["largo"])
res = salida["observaciones"][0]["resumen"]
chequeo("el caso de la auditoría ya no termina en 'lad' ni en 'e'", not res.rstrip("…").endswith((" lad", " e")), res)

for vacio in ("", "   ", "\n"):
    salida, error, modo = ficha(vacio)
    chequeo(f"relato vacío {vacio!r}: sin observaciones y sin error", salida == {"transcripcion_limpia": "", "observaciones": []} and not error and modo == "simulado", (salida, error))

# ---------------------------------------------------------------- pase a mano
m = ia.observacion_manual("x " * 10 + "contaminacionhidrocarburos" * 3 + " y el resto del relato", "error de prueba")
chequeo("completar a mano: el resumen no pasa del máximo y no parte palabras salvo la que no entra",
        len(m["resumen"]) <= LARGO and m["resumen"].startswith("Completar a mano: x x"), m["resumen"])
m = ia.observacion_manual("Cable pelado en el tablero.", "error de prueba")
chequeo("completar a mano: un relato corto queda entero", m["resumen"] == "Completar a mano: Cable pelado en el tablero.", m["resumen"])
m = ia.observacion_manual("", "error de prueba")
chequeo("completar a mano: sin texto lo dice", m["resumen"] == "Completar a mano: sin texto", m["resumen"])

print(f"\n{ok} chequeos bien, {fallos} con falla")
sys.exit(1 if fallos else 0)

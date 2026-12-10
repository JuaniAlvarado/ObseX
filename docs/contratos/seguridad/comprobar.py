#!/usr/bin/env python3
"""Comprueba los contratos de seguridad (ADR 0016 a 0018) con app/validar.py. Solo biblioteca estándar.

    python docs/contratos/seguridad/comprobar.py

1. matriz_permisos.json y los ejemplos *.valido.json validan contra su esquema; los *.invalido.json no.
2. La cadena de auditoría de ejemplo verifica bien y las dos alteradas fallan en la fila esperada.
3. Cada ruta de app.routes (importando app.main en modo de prueba, con datos en una carpeta temporal) tiene su fila en la
   matriz, y cada fila "existe" está en app.routes. Las filas "prevista" pueden faltar.
4. Reglas que el esquema no puede expresar (semántica): toda acción la usa alguna ruta o está prevista; lo de la IA
   (ADR 0020 a 0023) nunca tiene más alcance que observacion.ver para ese rol, y una ruta de la IA no lleva acciones de escritura.
   Expansión de campo (ADR 0026): ronda.ver, plano.ver e identidad.revelar tampoco superan observacion.ver, y los eventos
   cumplen reglas que el esquema no ve (estado de equipo solo por una persona con sesión, revelación entre dos personas y
   nunca por el Administrador, ronda nunca confidencial, confidencial solo con actor custodiado).
   Los ejemplos *.semantica-invalido.json validan contra el esquema y fallan acá. Los qr-*.json validan contra
   qr_estado_equipo.schema.json (lo que publica el QR del estado crítico, sin nombres).
Sale con 0 si todo está bien.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))

from app.validar import validar  # noqa: E402
import verificar_auditoria as va  # noqa: E402

ok = fallos = 0


def chequeo(nombre, cond, detalle=""):
    global ok, fallos
    if cond:
        ok += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


def cargar(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


ORDEN = {"no": 0, "por_id": 1, "propio": 2, "sitio": 3, "todos": 4, "solo_local": 0}
IA = ("copiloto.preguntar", "grupo.ver", "grupo.vincular", "grupo.desvincular", "patron.ver", "patron.revisar",
      "capa.sugerir")
IA_LECTURA = ("copiloto.preguntar", "grupo.ver", "patron.ver", "capa.sugerir")
LECTURA = {"estado.ver", "registro.ver_estado", "equipo.listar", "equipo.informe", "bandeja.ver", "observacion.ver",
           "evidencia.ver", "acceso.estado", "auditoria.ver", "auditoria.verificar", "api.documentacion", "estaticos.ver",
           "grupo.ver", "patron.ver", "capa.sugerir", "copiloto.preguntar", "pc.estado", "ronda.ver", "plano.ver", "equipo_estado.historial"}
DERIVADAS = ("ronda.ver", "plano.ver", "plano.ubicar", "equipo_estado.historial", "identidad.revelar")  # ADR 0026: no leen más que observacion.ver
CON_SESION = ("supervisor_turno", "analista_hse")


def semantica(m):
    """Errores que el esquema no puede ver. Lista vacía si la matriz (o el evento) cumple."""
    if "roles" not in m:
        return semantica_evento(m)
    errs = []
    for rol, perm in m["roles"].items():
        for acc in DERIVADAS:
            if acc in perm and ORDEN[perm[acc]] > ORDEN[perm["observacion.ver"]]:
                errs.append(f"{rol}.{acc}={perm[acc]} supera observacion.ver={perm['observacion.ver']} (ADR 0026)")
    for rol, perm in m["roles"].items():
        for acc in IA:
            if acc in perm and ORDEN[perm[acc]] > ORDEN[perm["observacion.ver"]]:
                errs.append(f"{rol}.{acc}={perm[acc]} supera observacion.ver={perm['observacion.ver']} (ADR 0023)")
    for r in m["rutas"]:
        if set(r["acciones"]) & set(IA_LECTURA):
            escritura = sorted(set(r["acciones"]) - LECTURA)
            if escritura:
                errs.append(f"{r['metodo']} {r['ruta']}: la IA no escribe, y la ruta suma {escritura}")
    if m["roles"]["anonimo"]["registro.crear"] != "todos":
        errs.append("regla 4: registro.crear tiene que ser 'todos' sin sesión")
    if m["roles"]["administrador"]["observacion.aprobar"] != "no":
        errs.append("el Administrador no aprueba")
    return errs


def semantica_evento(ev):
    """Reglas de los eventos del ADR 0026 que el esquema no puede expresar."""
    errs, tipo, actor, datos = [], ev.get("tipo", ""), ev.get("actor", {}), ev.get("datos", {})
    if tipo.startswith("equipo_estado.") and not (actor.get("tipo") == "usuario" and actor.get("rol") in CON_SESION):
        errs.append(f"{tipo}: lo pone o lo levanta una persona con sesión (Supervisor o Analista), no {actor.get('tipo')}")
    if tipo.startswith("identidad.revelac") or tipo == "identidad.revelada":
        if actor.get("rol") == "administrador" or actor.get("tipo") != "usuario":
            errs.append(f"{tipo}: el Administrador (y nadie sin sesión) no revela identidades")
        if tipo != "identidad.revelacion_pedida" and (not datos.get("solicitante") or datos.get("solicitante") == actor.get("id")):
            errs.append(f"{tipo}: la decide otra persona, distinta de quien la pidió")
    if tipo in ("observacion.positiva_cambiada", "plano.observacion_ubicada", "ronda.item_visto") and actor.get("tipo") != "usuario":
        errs.append(f"{tipo}: lo hace una persona con sesión, nunca {actor.get('tipo')} (regla 2)")
    if tipo == "ronda.registrada" and datos.get("confidencial"):
        errs.append("ronda.registrada: una ronda nunca es confidencial")
    if tipo == "ronda.registrada" and actor.get("tipo") in ("anonimo", None) and datos.get("firma") != "declarado":
        errs.append("ronda.registrada sin sesión: la firma es 'declarado' (regla 4)")
    if datos.get("confidencial") and tipo != "ronda.registrada" and (actor.get("tipo") != "custodiado" or actor.get("rol")):
        errs.append(f"{tipo} confidencial: el actor es 'custodiado' (seudónimo), nunca el usuario ni el dispositivo")
    return errs


ESQ = {"matriz": cargar(AQUI / "matriz_permisos.schema.json"), "evento": cargar(AQUI / "evento_auditoria.schema.json"),
       "qr": cargar(AQUI / "qr_estado_equipo.schema.json")}

print("Esquemas y ejemplos")
matriz = cargar(AQUI / "matriz_permisos.json")
chequeo("matriz_permisos.json valida", not validar(ESQ["matriz"], matriz), validar(ESQ["matriz"], matriz)[:3])
for p in sorted((AQUI / "ejemplos").glob("*.json")):
    esq = ESQ["matriz"] if p.name.startswith("matriz-") else ESQ["qr"] if p.name.startswith("qr-") else ESQ["evento"]
    errs = validar(esq, cargar(p))
    if p.name.endswith(".semantica-invalido.json"):
        sem = semantica(cargar(p))
        chequeo(f"{p.name} valida el esquema pero falla la semántica ({sem[0] if sem else 'sin error'})", not errs and bool(sem), errs[:2])
    elif p.name.endswith(".valido.json"):
        sem = [] if p.name.startswith("qr-") else semantica(cargar(p))
        chequeo(f"{p.name} valida", not errs and not sem, (errs + sem)[:3])
    else:
        chequeo(f"{p.name} no valida ({errs[0] if errs else 'sin error'})", bool(errs))

print("Cadena de auditoría")
v = va._validador()
r = va.verificar(va.leer_jsonl(AQUI / "ejemplos" / "cadena-valida.jsonl"), validar=v)
chequeo("la cadena de ejemplo verifica bien", r["ok"] and r["filas"] == 5, r)
cabeza = (r.get("cabeza") or {}).get("hash")
r = va.verificar(va.leer_jsonl(AQUI / "ejemplos" / "cadena-valida.jsonl"), anclas=[(5, cabeza), (2, "0" * 64)], validar=v)
chequeo("un ancla que no coincide la marca como reescrita", not r["ok"] and r["motivo"] == "ancla" and r["primera_rota"] == 2, r)
r = va.verificar(va.leer_jsonl(AQUI / "ejemplos" / "cadena-contenido-alterado.jsonl"), validar=v)
chequeo("una fila editada: primera rota la 4, por contenido", not r["ok"] and r["primera_rota"] == 4 and r["motivo"] == "contenido", r)
r = va.verificar(va.leer_jsonl(AQUI / "ejemplos" / "cadena-fila-borrada.jsonl"), validar=v)
chequeo("una fila borrada: primera rota la 3, por hueco", not r["ok"] and r["primera_rota"] == 3 and r["motivo"] == "hueco", r)

print("Cobertura de rutas")
os.environ.setdefault("MODO", "simulado")
os.environ["OBSEX_DATOS"] = tempfile.mkdtemp(prefix="obsex-contratos-")
for k in ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "PIN_REVISOR", "USUARIOS", "URL_PUBLICA"):
    os.environ[k] = ""   # vacías: app/config.py no las pisa con el .env (no se lee ninguna clave)
from app.main import app  # noqa: E402

try:
    # Desde FastAPI 0.166, app.include_router (app/rutas, ADR 0009) deja en app.routes un nodo por router en vez de copiar
    # sus rutas: iter_route_contexts las abre, con la dirección que atienden.
    from fastapi.routing import iter_route_contexts  # noqa: E402
    efectivas = [(c.path, c.original_route) for c in iter_route_contexts(app.routes)]
except ImportError:   # FastAPI anterior: include_router copiaba las rutas a app.routes
    efectivas = [(getattr(r, "path", None), r) for r in app.routes]

en_app = set()
for camino, ruta in efectivas:
    metodos = sorted((getattr(ruta, "methods", None) or {"GET"}) - {"HEAD"})
    camino = camino or getattr(ruta, "path", "") or "/"
    for m in metodos:
        en_app.add((m, camino))
en_matriz = {(f["metodo"], f["ruta"]): f for f in matriz["rutas"]}
faltan = sorted(en_app - set(en_matriz))
chequeo(f"las {len(en_app)} rutas de app.routes tienen fila en la matriz", not faltan, faltan)
sobran = sorted(k for k, f in en_matriz.items() if f["estado"] == "existe" and k not in en_app)
chequeo("ninguna fila 'existe' falta en app.routes", not sobran, sobran)
previstas_ya = sorted(k for k, f in en_matriz.items() if f["estado"] == "prevista" and k in en_app)
if previstas_ya:
    print("   (ya están en el código y conviene pasarlas a 'existe':", previstas_ya, ")")
usadas = {a for f in matriz["rutas"] for a in f["acciones"]} | {"usuarios.gestionar", "dispositivos.gestionar"}
sin_ruta = sorted(set(next(iter(matriz["roles"].values()))) - usadas)
chequeo("toda acción de la matriz la usa alguna ruta (actual o prevista)", not sin_ruta, sin_ruta)
for rol, acc in (("anonimo", "registro.crear"), ("anonimo", "registro.responder")):
    chequeo(f"regla 4: {rol} puede {acc}", matriz["roles"][rol][acc] in ("todos", "por_id"))
for nombre, m in (("matriz_permisos.json", matriz), ("variante B", cargar(AQUI / "ejemplos" / "matriz-variante-b.valido.json"))):
    sem = semantica(m)
    chequeo(f"{nombre}: lo de la IA y lo de campo no superan lo que cada rol ya lee; la IA no escribe (ADR 0023 y 0026)",
            not sem, sem)
for rol in ("anonimo", "operario", "administrador"):
    chequeo(f"regla 4: {rol} puede ronda.registrar sin sesión (ADR 0026)", matriz["roles"][rol]["ronda.registrar"] == "todos")
chequeo("el Administrador no revela identidades ni pone estados de equipo (ADR 0026)",
        all(matriz["roles"]["administrador"][a] == "no" for a in ("identidad.revelar", "equipo_estado.poner",
                                                                     "equipo_estado.levantar")))
chequeo("el Administrador no aprueba ni descarta", matriz["roles"]["administrador"]["observacion.aprobar"] == "no"
        and matriz["roles"]["administrador"]["observacion.descartar"] == "no")

print(f"\n{ok} chequeos bien, {fallos} con falla")
sys.exit(1 if fallos else 0)

"""ObseX: registro de condiciones observadas en campo (HSE).

Una sola aplicación: sirve la página del celular, la del revisor, la de equipos y la API, con SQLite.
Arranque:  python iniciar.py      (o: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000)
"""
import csv
import hmac
import io
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import ipaddress
import traceback
from contextlib import asynccontextmanager
from urllib.parse import urlparse, urlsplit

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import acceso, config, db, ia
from . import pc as pc_app
from .validar import validar



def _leer_version():
    """La versión sale del archivo VERSION de la raíz: es la misma que usan el lanzador y las Releases."""
    try:
        return (config.RAIZ / "VERSION").read_text(encoding="utf-8").strip() or "desconocida"
    except OSError:
        return "desconocida"


VERSION = _leer_version()
ESTATICOS = config.RAIZ / "static"
ID_OK = re.compile(r"^[0-9a-fA-F-]{8,64}$")
EQ_OK = re.compile(r"^[A-Z0-9][A-Z0-9_-]{0,23}$")
TIPOS_EQUIPO = ("bomba_centrifuga", "compresor", "tanque", "tablero", "otro")
MAX_AUDIO = 25 * 1024 * 1024
MAX_FOTO = 8 * 1024 * 1024
RANGO = {"alta": 0, "media": 1, "baja": 2}
EXT_AUDIO = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/mpeg": "mp3",
             "audio/wav": "wav", "audio/x-m4a": "m4a", "audio/aac": "aac", "video/webm": "webm", "video/mp4": "m4a"}

db.iniciar()


@asynccontextmanager
async def _ciclo(_app):
    """Al arrancar retoma lo que quedó a medio procesar (corte de luz, cierre de la ventana)."""
    pendientes = pendientes_al_arrancar()
    if pendientes:
        threading.Thread(target=retomar, args=(pendientes,), name="obsex-retomar", daemon=True).start()
    yield


app = FastAPI(title="ObseX", version=VERSION, lifespan=_ciclo)

# Permite que una interfaz servida desde otra dirección (por ejemplo, la hecha en v0 y publicada en Vercel)
# llame a esta API. Para la demostración se acepta cualquier origen; para un piloto, poner la lista en
# ORIGENES_PERMITIDOS (separados por coma).
_origenes = [o.strip() for o in config.clave("ORIGENES_PERMITIDOS").split(",") if o.strip()] or ["*"]
app.add_middleware(CORSMiddleware, allow_origins=_origenes, allow_methods=["*"], allow_headers=["*"])


_LOCALES_HOST = ("localhost", "127.0.0.1", "::1")
DOMINIO_TUNEL_RAPIDO = ".trycloudflare.com"


def _host_permitido(host):
    """Hosts que se aceptan: esta computadora, cualquier IP escrita como número (la de la red local con --red),
    el túnel rápido de cloudflared (*.trycloudflare.com, que reenvía el Host público) y el de URL_PUBLICA.
    Un nombre ajeno se rechaza: es lo que usa un ataque de DNS rebinding contra 127.0.0.1."""
    if not host:
        return True                       # HTTP/1.0 sin Host: no lo manda un navegador, no sirve para rebinding
    try:
        nombre = (urlsplit("//" + host).hostname or "").rstrip(".").lower()
    except ValueError:
        return False
    if not nombre:
        return False
    if nombre in _LOCALES_HOST or nombre.endswith(".localhost"):
        return True
    try:
        ipaddress.ip_address(nombre)
        return True
    except ValueError:
        pass
    if nombre.endswith(DOMINIO_TUNEL_RAPIDO):
        return True
    publica = (urlsplit(config.url_publica()).hostname or "").lower() if config.url_publica() else ""
    return bool(publica) and nombre == publica


@app.middleware("http")
async def validar_host(request: Request, call_next):
    if not _host_permitido(request.headers.get("host", "")):
        return JSONResponse({"detail": "Host no permitido"}, status_code=400)
    return await call_next(request)


@app.middleware("http")
async def sin_cache(request: Request, call_next):
    resp = await call_next(request)
    if not request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


# ------------------------------------------------------------------ utilidades

_LOCALES = ("127.0.0.1", "::1", "localhost")


def _es_local(request: Request):
    """True si el pedido viene de esta misma computadora: no de la red, no por el túnel
    (que agrega sus cabeceras) y no desde una página de otro sitio abierta en el navegador."""
    cli = request.client.host if request.client else ""
    if cli not in _LOCALES:
        return False
    h = request.headers
    if h.get("cf-connecting-ip") or h.get("x-forwarded-for") or h.get("forwarded") or h.get("x-real-ip"):
        return False
    origen = h.get("origin")
    if origen and (urlparse(origen).hostname or "") not in _LOCALES:
        return False
    return True


def _token(request: Request):
    aut = request.headers.get("authorization") or ""
    if aut.lower().startswith("bearer "):
        return aut[7:].strip()
    return request.cookies.get("obsex_sesion") or ""


def _sesion(request: Request):
    """La sesión iniciada (correo, nombre, rol) o None."""
    return acceso.sesion(_token(request))


COOKIE_PIN = "obsex_pin"


def _comprobar_pin(request: Request, pin, aceptar_pase=True):
    """PIN del revisor: solo en la cabecera X-Pin (nunca en la dirección) o con el pase de la cookie.
    Cinco PIN equivocados seguidos bloquean ese origen 30 segundos: el sexto ya no se compara."""
    origen = "pin:" + _origen(request)
    espera = acceso.bloqueado(origen)
    if espera:
        raise HTTPException(429, f"Demasiados intentos. Probá de nuevo en {espera} segundos.")
    if aceptar_pase and acceso.pase_ok(request.cookies.get(COOKIE_PIN), pin):
        return
    dado = request.headers.get("x-pin") or ""
    if dado and hmac.compare_digest(dado.encode("utf-8"), pin.encode("utf-8")):
        acceso.olvidar_fallos(origen)
        return
    if dado:                              # sin PIN no cuenta como intento: la página lo pide antes de mandarlo
        acceso.registrar_fallo(origen)
    raise HTTPException(401, "PIN incorrecto")


def exigir_pin(request: Request):
    """Todo lo del revisor. Con el inicio de sesión configurado hace falta una sesión de revisor.
    Sin configurar, vale lo anterior: abre directo desde esta computadora y pide PIN desde afuera."""
    if acceso.configurado():
        s = _sesion(request)
        if s and s["rol"] == "revisor":
            return
        raise HTTPException(401, "Hace falta iniciar sesión como revisor")
    pin = config.clave("PIN_REVISOR")
    if not pin or _es_local(request):
        return
    _comprobar_pin(request, pin)


def _tipo_base(tipo):
    return (tipo or "").split(";")[0].strip().lower()


# Fotos que se aceptan, por sus primeros bytes. El nombre y el tipo guardados salen de esta tabla, nunca del cliente.
EXT_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
NOSNIFF = {"X-Content-Type-Options": "nosniff"}


def _ruta_datos(carpeta, nombre):
    """Ruta de un archivo guardado; falla si el nombre se sale de la carpeta (segunda barrera)."""
    base = (config.datos_dir() / carpeta).resolve()
    ruta = (base / nombre).resolve()
    if ruta.parent != base:
        raise HTTPException(400, "Nombre de archivo inválido")
    return ruta


def _guardar_archivo(carpeta, nombre, datos):
    _ruta_datos(carpeta, nombre).write_bytes(datos)
    return nombre


def _tipo_audio(tipo_cliente):
    """Tipo del audio dentro de la lista fija; lo que no se conoce queda como audio/webm (igual que la extensión)."""
    tipo = _tipo_base(tipo_cliente)
    return tipo if tipo in EXT_AUDIO else "audio/webm"


def _fila(c, rid):
    return c.execute("SELECT * FROM registros WHERE id=?", (rid,)).fetchone()


def _obs_de(c, rid):
    return c.execute("SELECT * FROM observaciones WHERE registro_id=? ORDER BY idx", (rid,)).fetchall()


def _equipo(c, codigo):
    """Devuelve el equipo como dict, o None si el código no está cargado."""
    if not codigo:
        return None
    f = c.execute("SELECT * FROM equipos WHERE codigo=?", (codigo,)).fetchone()
    return {"codigo": f["codigo"], "nombre": f["nombre"], "tipo": f["tipo"], "ubicacion": f["ubicacion"]} if f else None


def _codigo_equipo(texto):
    cod = (texto or "").strip().upper()
    return cod if EQ_OK.match(cod) else None


def _insertar_obs(c, rid, idx, obs, origen):
    c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen) VALUES (?,?,?,?,?,?)",
              (rid, idx, db.jd(obs), db.jd(obs), "pendiente", origen))


def _reemplazar_obs(c, rid, observaciones, origen):
    """Cambia las observaciones que nadie revisó por las nuevas. Lo que ya aprobó, corrigió o descartó una persona
    no se borra (regla 2); las nuevas van a continuación."""
    c.execute("DELETE FROM observaciones WHERE registro_id=? AND estado='pendiente'", (rid,))
    base = c.execute("SELECT COALESCE(MAX(idx) + 1, 0) FROM observaciones WHERE registro_id=?", (rid,)).fetchone()[0]
    for i, o in enumerate(observaciones):
        _insertar_obs(c, rid, base + i, o, origen)


# ------------------------------------------------------------------ procesamiento

def _relato_de(row):
    """Texto del relato: lo tipeado y/o lo transcripto del audio."""
    partes = []
    if row["texto_tipeado"]:
        partes.append(row["texto_tipeado"].strip())
    if row["transcripcion"]:
        partes.append(row["transcripcion"].strip())
    return "\n".join(p for p in partes if p)


def _cargar_foto(row):
    if not row["foto"]:
        return None
    ruta = config.datos_dir() / "fotos" / row["foto"]
    if not ruta.exists():
        return None
    return (row["foto_tipo"] or "image/jpeg", ruta.read_bytes())


def _transcribir_archivo(carpeta, nombre, tipo):
    """Devuelve (texto, modo_stt, error)."""
    if config.modo_transcripcion() != "real":
        return "", "simulado", ("Sin clave de transcripción (ELEVENLABS_API_KEY): no se puede pasar el audio a texto. "
                                "Escribí el relato o cargá la clave.")
    ruta = config.datos_dir() / carpeta / nombre
    try:
        texto = ia.transcribir(ruta.read_bytes(), nombre, tipo)
    except ia.ErrorIA as e:
        return "", "real", str(e)
    if not texto:
        return "", "real", "La transcripción vino vacía (no se escuchó nada)."
    return texto, "real", None


def _con_previo(estado, error, intentos, previo):
    """Historia de un reintento (previo = {"error", "intentos"} de la vez anterior), para escribirla en el mismo UPDATE
    que el estado final: nunca se ve 'listo' o 'a_mano' sin los intentos sumados ni la nota."""
    if not previo:
        return error, intentos
    intentos = (intentos or 0) + (previo.get("intentos") or 0)
    if estado == "listo":
        nota = "Ordenada al reintentar. Antes había fallado: " + (previo.get("error") or "sin detalle")
        error = f"{error} · {nota}" if error else nota
    return error, intentos


def procesar(rid, previo=None):
    """Corre en segundo plano: transcribe, estructura y deja las observaciones listas para revisar.
    previo: lo de la vez anterior cuando es un reintento (se suma en la misma escritura del estado final)."""
    t0 = time.time()
    with db.conexion() as c:
        row = _fila(c, rid)
        if not row:
            return
        c.execute("UPDATE registros SET estado='procesando' WHERE id=?", (rid,))
        equipo = _equipo(c, row["equipo"])
    error_stt, modo_stt = None, "sin_audio"
    transcripcion = row["transcripcion"] or ""
    if row["audio"] and not transcripcion:
        transcripcion, modo_stt, error_stt = _transcribir_archivo("audios", row["audio"], row["audio_tipo"])
    with db.conexion() as c:
        c.execute("UPDATE registros SET transcripcion=?, modo_stt=? WHERE id=?", (transcripcion, modo_stt, rid))
        row = _fila(c, rid)
    relato = _relato_de(row)
    if not relato:
        _dejar_a_mano(rid, "", error_stt or "No hay texto para procesar.", t0, "simulado", equipo=equipo, previo=previo)
        return
    salida, intentos, error, modo = ia.estructurar(relato, _cargar_foto(row), equipo)
    if salida is None:
        _dejar_a_mano(rid, relato, error, t0, modo, intentos, equipo, previo=previo)
        return
    error_final, intentos = _con_previo("listo", error_stt, intentos, previo)
    with db.conexion() as c:
        _reemplazar_obs(c, rid, salida["observaciones"], "ia")
        c.execute("UPDATE registros SET estado='listo', modo=?, error=?, intentos_ia=?, ms_total=?, "
                  "transcripcion_limpia=? WHERE id=?",
                  (modo, error_final, intentos, int((time.time() - t0) * 1000), salida.get("transcripcion_limpia"), rid))


def _dejar_a_mano(rid, relato, error, t0, modo, intentos=0, equipo=None, previo=None):
    obs = ia.observacion_manual(relato, error, equipo)
    error, intentos = _con_previo("a_mano", error, intentos, previo)
    with db.conexion() as c:
        _reemplazar_obs(c, rid, [obs], "manual")
        c.execute("UPDATE registros SET estado='a_mano', modo=?, error=?, intentos_ia=?, ms_total=? WHERE id=?",
                  (modo, error, intentos, int((time.time() - t0) * 1000), rid))


def reintentar_proceso(rid, error_previo, intentos_previos):
    """Segundo plano del botón Reintentar: vuelve a procesar el relato y el audio guardados.
    Conserva lo anterior: los intentos se suman y, si esta vez sale, queda escrito por qué había fallado,
    en la misma escritura que el estado final (sin un segundo paso que alguien pueda leer a medias)."""
    procesar_seguro(rid, previo={"error": error_previo, "intentos": intentos_previos})


def reprocesar_con_respuesta(rid):
    """Incorpora la respuesta de la persona a la repregunta y vuelve a estructurar."""
    t0 = time.time()
    with db.conexion() as c:
        row = _fila(c, rid)
        obs = _obs_de(c, rid)
        equipo = _equipo(c, row["equipo"])
    respuesta = (row["respuesta_texto"] or "").strip()
    error_resp = None
    if row["respuesta_audio"]:
        texto, _, err = _transcribir_archivo("audios", row["respuesta_audio"], row["respuesta_tipo"])
        if texto:
            respuesta = (respuesta + "\n" + texto).strip()
        error_resp = err
    with db.conexion() as c:
        c.execute("UPDATE registros SET respuesta_transcripcion=? WHERE id=?", (respuesta, rid))
    preguntas = []
    for o in obs:
        p = json.loads(o["datos_ia"]).get("repregunta")
        if p and p not in preguntas:
            preguntas.append(p)
    if not respuesta:
        with db.conexion() as c:
            c.execute("UPDATE registros SET estado='listo', error=? WHERE id=?",
                      (error_resp or "La respuesta vino vacía.", rid))
        return
    relato = (_relato_de(row) + "\n\nPregunta que se le hizo a la persona: " + " ".join(preguntas)
              + "\nRespuesta de la persona: " + respuesta)
    salida, intentos, error, modo = ia.estructurar(relato, _cargar_foto(row), equipo)
    with db.conexion() as c:
        if salida is None:
            c.execute("UPDATE registros SET estado='listo', error=? WHERE id=?",
                      ("No se pudo incorporar la respuesta (el revisor la ve aparte): " + (error or ""), rid))
            return
        _reemplazar_obs(c, rid, salida["observaciones"], "ia")
        c.execute("UPDATE registros SET estado='listo', modo=?, error=NULL, intentos_ia=intentos_ia+?, "
                  "ms_total=COALESCE(ms_total,0)+?, transcripcion_limpia=? WHERE id=?",
                  (modo, intentos, int((time.time() - t0) * 1000), salida.get("transcripcion_limpia"), rid))


def _avisar_falla(rid, e):
    print(f"ObseX: falla al procesar el registro {rid}:", file=sys.stderr)
    traceback.print_exception(type(e), e, e.__traceback__, file=sys.stderr)


def procesar_seguro(rid, previo=None):
    """Guardián de `procesar`: pase lo que pase, el registro no queda en 'procesando'. Si algo falla fuera de lo previsto,
    queda "a mano" con el motivo y el revisor puede usar Reintentar."""
    t0 = time.time()
    try:
        procesar(rid, previo)
    except Exception as e:
        _avisar_falla(rid, e)
        motivo = f"Falla interna al procesar ({type(e).__name__}: {e}). Se puede reintentar."
        try:
            with db.conexion() as c:
                row = _fila(c, rid)
                equipo = _equipo(c, row["equipo"])
            _dejar_a_mano(rid, _relato_de(row), motivo, t0, row["modo"] or config.modo_estructura(), equipo=equipo,
                          previo=previo)
        except Exception as e2:   # último recurso: al menos que no quede colgado
            _avisar_falla(rid, e2)
            with db.conexion() as c:
                c.execute("UPDATE registros SET estado='a_mano', error=? WHERE id=? AND estado IN ('recibido','procesando')",
                          (motivo, rid))


def reprocesar_seguro(rid):
    """Guardián de `reprocesar_con_respuesta`. No borra observaciones: si falla, el registro vuelve a 'listo' con
    las que tenía y el aviso; la respuesta de la persona queda guardada y el revisor la ve aparte."""
    try:
        reprocesar_con_respuesta(rid)
    except Exception as e:
        _avisar_falla(rid, e)
        with db.conexion() as c:
            c.execute("UPDATE registros SET estado='listo', error=? WHERE id=? AND estado IN ('recibido','procesando')",
                      (f"No se pudo incorporar la respuesta (falla interna: {type(e).__name__}: {e}). "
                       "El revisor la ve aparte.", rid))


def pendientes_al_arrancar():
    """Registros que quedaron en 'recibido' o 'procesando' cuando se apagó el servidor: (id, respondido)."""
    with db.conexion() as c:
        filas = c.execute("SELECT id, respondido FROM registros WHERE estado IN ('recibido','procesando') "
                          "ORDER BY recibido").fetchall()
    return [(f["id"], bool(f["respondido"])) for f in filas]


def retomar(pendientes):
    """Los vuelve a procesar de a uno por vez, para no saturar los servicios con muchos pendientes.
    Con respuesta a la repregunta (respondido=1) va al reproceso con la respuesta; si no, al proceso completo."""
    for rid, respondido in pendientes:
        if respondido:
            reprocesar_seguro(rid)
        else:
            procesar_seguro(rid)


# ------------------------------------------------------------------ API pública (celular)

@app.get("/api/estado")
def estado(request: Request):
    with db.conexion() as c:
        def n(sql, *a):
            return c.execute(sql, a).fetchone()[0]
        out = {
            "ok": True, "version": VERSION,
            "modo_estructura": config.modo_estructura(),
            "modo_transcripcion": config.modo_transcripcion(),
            "modelo": config.modelo_anthropic() if config.modo_estructura() == "real" else None,
            "stt_modelo": config.modelo_stt() if config.modo_transcripcion() == "real" else None,
            "requiere_pin": (not acceso.configurado()) and bool(config.clave("PIN_REVISOR")) and not _es_local(request),
            "requiere_sesion": acceso.configurado(),
            "url_publica": config.url_publica() or None,
            "procesando": n("SELECT COUNT(*) FROM registros WHERE estado IN ('recibido','procesando')"),
            "pendientes": n("SELECT COUNT(*) FROM observaciones WHERE estado='pendiente'"),
            "aprobadas": n("SELECT COUNT(*) FROM observaciones WHERE estado IN ('aprobada','corregida')"),
            "registros": n("SELECT COUNT(*) FROM registros"),
            "equipos": n("SELECT COUNT(*) FROM equipos"),
        }
    return out


@app.post("/api/registros")
async def crear_registro(request: Request, bg: BackgroundTasks, id: str = Form(...), creado: str = Form(""),
                         reportante: str = Form(""), texto: str = Form(""), equipo: str = Form(""),
                         audio: UploadFile | None = File(None), foto: UploadFile | None = File(None)):
    if not ID_OK.match(id):
        raise HTTPException(400, "id inválido")
    quien = _sesion(request)
    if quien:
        reportante = quien["nombre"]          # con sesión, el registro queda a nombre de quien la inició
    audio_datos = await audio.read() if audio is not None else b""
    foto_datos = await foto.read() if foto is not None else b""
    texto = (texto or "").strip()[:4000]
    if not audio_datos and not texto:
        raise HTTPException(400, "Falta el audio o el texto")
    if len(audio_datos) > MAX_AUDIO:
        raise HTTPException(413, "Archivo demasiado grande")
    with db.conexion() as c:
        existente = _fila(c, id)
    if existente:
        return {"id": id, "estado": existente["estado"], "duplicado": True}
    a_nombre = a_tipo = f_nombre = f_tipo = None
    foto_descartada = False
    if audio_datos:
        a_tipo = _tipo_audio(audio.content_type)
        a_nombre = f"{id}.{EXT_AUDIO[a_tipo]}"
        _guardar_archivo("audios", a_nombre, audio_datos)
    if foto_datos:
        # El tipo sale de los bytes, no del Content-Type del cliente. Si no es JPG, PNG ni WebP, o pasa de 8 MB, el
        # registro entra igual sin la foto (regla 4: un 4xx haría que el celular lo descarte entero).
        f_tipo = _tipo_foto(foto_datos[:16]) if len(foto_datos) <= MAX_FOTO else None
        if f_tipo:
            f_nombre = f"{id}.{EXT_FOTO[f_tipo]}"
            _guardar_archivo("fotos", f_nombre, foto_datos)
        else:
            foto_descartada = True
    try:
        with db.conexion() as c:
            c.execute("INSERT INTO registros (id, creado_cliente, recibido, reportante, texto_tipeado, audio, audio_tipo, "
                      "foto, foto_tipo, estado, equipo) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                      (id, creado[:40], db.ahora(), reportante.strip()[:60], texto or None,
                       a_nombre, a_tipo, f_nombre, f_tipo, "recibido", _codigo_equipo(equipo)))
    except sqlite3.IntegrityError:
        return {"id": id, "estado": "recibido", "duplicado": True}
    bg.add_task(procesar_seguro, id)
    resp = {"id": id, "estado": "recibido", "duplicado": False}
    if foto_descartada:
        resp["foto_descartada"] = True
    return JSONResponse(resp, status_code=201)


def _vista_registro(c, row):
    items, preguntas = [], []
    revisado = False
    for o in _obs_de(c, row["id"]):
        ia_d = json.loads(o["datos_ia"])
        fin = json.loads(o["datos_final"])
        if o["estado"] != "pendiente":
            revisado = True
        if ia_d.get("repregunta") and ia_d["repregunta"] not in preguntas:
            preguntas.append(ia_d["repregunta"])
        items.append({
            "idx": o["idx"], "resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"],
            "urgente": bool(fin["urgente_ahora"]), "motivo": fin["motivo_prioridad"],
            "faltantes": fin["faltantes"], "lugar": fin["lugar"], "estado_revision": o["estado"],
            "origen": o["origen"], "resuelta": bool(o["resuelta_en"]),
        })
    return {
        "id": row["id"], "estado": row["estado"], "modo": row["modo"], "error": row["error"], "equipo": row["equipo"],
        "transcripcion": row["transcripcion"], "transcripcion_limpia": row["transcripcion_limpia"],
        "observaciones": items, "preguntas": preguntas, "respondido": bool(row["respondido"]),
        "puede_responder": row["estado"] == "listo" and not row["respondido"] and not revisado and bool(preguntas),
    }


@app.get("/api/registros/{rid}")
def ver_registro(rid: str):
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    with db.conexion() as c:
        row = _fila(c, rid)
        if not row:
            raise HTTPException(404, "No existe")
        return _vista_registro(c, row)


@app.post("/api/registros/{rid}/respuesta")
async def responder(rid: str, bg: BackgroundTasks, resp_id: str = Form(""), texto: str = Form(""),
                    audio: UploadFile | None = File(None)):
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    audio_datos = await audio.read() if audio is not None else b""
    texto = (texto or "").strip()[:2000]
    if not audio_datos and not texto:
        raise HTTPException(400, "Falta el audio o el texto")
    if len(audio_datos) > MAX_AUDIO:
        raise HTTPException(413, "Archivo demasiado grande")
    with db.conexion() as c:
        row = _fila(c, rid)
        if not row:
            raise HTTPException(404, "No existe el registro")
        if row["respondido"]:
            return {"id": rid, "duplicado": True}
        vista = _vista_registro(c, row)
        if not vista["puede_responder"]:
            raise HTTPException(409, "Este registro ya no admite respuesta")
    # Se reserva con un solo UPDATE condicionado: de dos respuestas simultáneas, una sola lanza el reproceso.
    with db.conexion() as c:
        cur = c.execute("UPDATE registros SET respondido=1, estado='procesando' WHERE id=? AND respondido=0 AND estado='listo'",
                        (rid,))
        if cur.rowcount == 0:
            return {"id": rid, "duplicado": True}
    nombre = tipo = None
    if audio_datos:
        tipo = _tipo_audio(audio.content_type)
        nombre = f"{rid}-respuesta.{EXT_AUDIO[tipo]}"
        _guardar_archivo("audios", nombre, audio_datos)
    with db.conexion() as c:
        c.execute("UPDATE registros SET respuesta_texto=?, respuesta_audio=?, respuesta_tipo=? WHERE id=?",
                  (texto or None, nombre, tipo, rid))
    bg.add_task(reprocesar_seguro, rid)
    return JSONResponse({"id": rid, "duplicado": False}, status_code=201)


# ------------------------------------------------------------------ inicio de sesión

def _origen(request: Request):
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")


def _respuesta_sesion(request: Request, token, usuario):
    resp = JSONResponse({"ok": True, "token": token, "email": usuario["email"], "nombre": usuario["nombre"], "rol": usuario["rol"]})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie("obsex_sesion", token, max_age=acceso.DURACION_S, httponly=True, samesite="lax", secure=seguro, path="/")
    return resp


@app.get("/api/acceso/estado")
def acceso_estado(request: Request):
    s = _sesion(request)
    local = _es_local(request)
    out = {"configurado": acceso.configurado(), "puede_configurar": local and not acceso.configurado(),
           "sesion": {"email": s["email"], "nombre": s["nombre"], "rol": s["rol"]} if s else None}
    if local:   # la lista de correos habilitados solo se muestra en la propia computadora
        out["usuarios"] = list(acceso.usuarios().values())
    return out


@app.post("/api/acceso/definir")
async def acceso_definir(request: Request):
    """Primera vez: define la contraseña de acceso. Solo desde la propia computadora."""
    _solo_local(request)
    if acceso.configurado():
        s = _sesion(request)
        if not s or s["rol"] != "revisor":
            raise HTTPException(401, "Para cambiar la contraseña hay que iniciar sesión como revisor")
    cuerpo = await request.json()
    clave = str(cuerpo.get("clave") or "")
    if len(clave) < 6:
        raise HTTPException(400, "La contraseña tiene que tener al menos 6 caracteres")
    acceso.definir(clave)
    revisores = [u for u in acceso.usuarios().values() if u["rol"] == "revisor"] or list(acceso.usuarios().values())
    if not revisores:
        raise HTTPException(500, "No hay correos habilitados (USUARIOS en el archivo .env)")
    return _respuesta_sesion(request, acceso.abrir_sesion(revisores[0]), revisores[0])


@app.post("/api/acceso/entrar")
async def acceso_entrar(request: Request):
    if not acceso.configurado():
        raise HTTPException(409, "El inicio de sesión todavía no está configurado en esta instalación")
    origen = _origen(request)
    espera = acceso.bloqueado(origen)
    if espera:
        raise HTTPException(429, f"Demasiados intentos. Probá de nuevo en {espera} segundos.")
    cuerpo = await request.json()
    token, usuario = acceso.entrar(str(cuerpo.get("email") or ""), str(cuerpo.get("clave") or ""), origen)
    if not token:
        raise HTTPException(401, "Correo o contraseña incorrectos")
    return _respuesta_sesion(request, token, usuario)


@app.post("/api/acceso/pin")
def acceso_pin(request: Request):
    """Cambia el PIN (cabecera X-Pin) por un pase de 2 horas en una cookie, para abrir audio, foto y CSV
    sin poner el PIN en la dirección."""
    if acceso.configurado():
        raise HTTPException(409, "Esta instalación usa inicio de sesión, no PIN")
    pin = config.clave("PIN_REVISOR")
    if not pin or _es_local(request):
        return {"ok": True, "pase": False}
    _comprobar_pin(request, pin, aceptar_pase=False)
    resp = JSONResponse({"ok": True, "pase": True, "dura_s": acceso.DURACION_PASE_S})
    seguro = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie(COOKIE_PIN, acceso.abrir_pase(pin), max_age=acceso.DURACION_PASE_S, httponly=True,
                    samesite="strict", secure=seguro, path="/api/")
    return resp


@app.post("/api/acceso/salir")
def acceso_salir(request: Request):
    acceso.salir(_token(request))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie("obsex_sesion", path="/")
    return resp


# ------------------------------------------------------------------ equipos y QR

@app.get("/api/equipos")
def listar_equipos():
    with db.conexion() as c:
        filas = c.execute("SELECT * FROM equipos ORDER BY codigo").fetchall()
    return {"equipos": [{"codigo": f["codigo"], "nombre": f["nombre"], "tipo": f["tipo"], "ubicacion": f["ubicacion"]} for f in filas]}


@app.post("/api/equipos")
async def guardar_equipo(request: Request):
    """Alta o corrección de un equipo (con PIN si está configurado)."""
    exigir_pin(request)
    cuerpo = await request.json()
    codigo = _codigo_equipo(cuerpo.get("codigo"))
    nombre = str(cuerpo.get("nombre") or "").strip()[:90]
    tipo = cuerpo.get("tipo") if cuerpo.get("tipo") in TIPOS_EQUIPO else "otro"
    ubicacion = str(cuerpo.get("ubicacion") or "").strip()[:90]
    if not codigo:
        raise HTTPException(400, "Código inválido: letras, números, guion o guion bajo, hasta 24 caracteres")
    if not nombre:
        raise HTTPException(400, "Falta el nombre")
    with db.conexion() as c:
        c.execute("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, creado) VALUES (?,?,?,?,?) "
                  "ON CONFLICT(codigo) DO UPDATE SET nombre=excluded.nombre, tipo=excluded.tipo, ubicacion=excluded.ubicacion",
                  (codigo, nombre, tipo, ubicacion, db.ahora()))
    return {"ok": True, "codigo": codigo}


@app.get("/api/equipos/{codigo}/informe")
def informe_equipo(codigo: str):
    """Lo que ve quien escanea el QR: las condiciones registradas en ese equipo. Sin nombres de personas."""
    codigo = (codigo or "").strip().upper()
    with db.conexion() as c:
        eq = _equipo(c, codigo)
        filas = c.execute("SELECT r.recibido, o.* FROM observaciones o JOIN registros r ON r.id=o.registro_id "
                          "WHERE r.equipo=? ORDER BY r.recibido DESC, o.idx", (codigo,)).fetchall()
    if not eq and not filas:
        raise HTTPException(404, "Equipo no encontrado")
    items = []
    tot = {"total": 0, "en_revision": 0, "abiertas": 0, "resueltas": 0, "urgentes_abiertas": 0}
    for f in filas:
        if f["estado"] == "descartada":
            continue
        fin = json.loads(f["datos_final"])
        est = "resuelta" if f["resuelta_en"] else ("en_revision" if f["estado"] == "pendiente" else "revisada")
        tot["total"] += 1
        tot["en_revision"] += est == "en_revision"
        tot["resueltas"] += est == "resuelta"
        tot["abiertas"] += est != "resuelta"
        tot["urgentes_abiertas"] += bool(fin["urgente_ahora"]) and est != "resuelta"
        items.append({"resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"], "urgente": bool(fin["urgente_ahora"]),
                      "estado": est, "recibido": f["recibido"], "resuelta_en": f["resuelta_en"]})
    return {"equipo": eq or {"codigo": codigo, "nombre": None, "tipo": None, "ubicacion": None}, "registrado": bool(eq),
            "items": items, "totales": tot}


# ------------------------------------------------------------------ API del revisor

def _item_bandeja(f):
    fin = json.loads(f["o_final"])
    return {
        "registro_id": f["id"], "idx": f["o_idx"], "resumen": fin["resumen"], "prioridad": fin["prioridad_sugerida"],
        "urgente": bool(fin["urgente_ahora"]), "lugar": fin["lugar"], "tipo": fin["tipo_condicion"],
        "estado": f["o_estado"], "origen": f["o_origen"], "recibido": f["recibido"], "modo": f["modo"],
        "reportante": f["reportante"], "tiene_foto": bool(f["foto"]), "tiene_audio": bool(f["audio"]),
        "faltantes": fin["faltantes"], "respondido": bool(f["respondido"]), "equipo": f["equipo"],
        "equipo_nombre": f["e_nombre"], "resuelta": bool(f["o_resuelta"]),
        "registro_estado": f["estado"], "puede_reintentar": _puede_reintentar(f["estado"], f["o_origen"], f["o_estado"]),
    }


def _puede_reintentar(estado_registro, origen, estado_obs):
    """Solo lo que quedó 'a mano' por una falla del servicio y nadie revisó todavía."""
    return estado_registro == "a_mano" and origen == "manual" and estado_obs == "pendiente"


@app.get("/api/bandeja")
def bandeja(request: Request, filtro: str = "pendientes"):
    exigir_pin(request)
    with db.conexion() as c:
        filas = c.execute(
            "SELECT r.*, o.idx AS o_idx, o.datos_final AS o_final, o.estado AS o_estado, o.origen AS o_origen, "
            "o.resuelta_en AS o_resuelta, e.nombre AS e_nombre FROM observaciones o "
            "JOIN registros r ON r.id=o.registro_id LEFT JOIN equipos e ON e.codigo=r.equipo").fetchall()
        procesando = c.execute("SELECT COUNT(*) FROM registros WHERE estado IN ('recibido','procesando')").fetchone()[0]
        # Registros que todavía no tienen ninguna observación y no terminaron: no salen en el JOIN de arriba,
        # así que van aparte para que nada quede invisible (un "olor a gas" sin ordenar se tiene que ver).
        sueltos = c.execute(
            "SELECT r.id, r.estado, r.recibido, r.reportante, r.equipo, r.modo, r.error, r.texto_tipeado, r.transcripcion, "
            "r.foto, r.audio, e.nombre AS e_nombre FROM registros r LEFT JOIN equipos e ON e.codigo=r.equipo "
            "WHERE r.estado != 'listo' AND NOT EXISTS (SELECT 1 FROM observaciones o WHERE o.registro_id=r.id) "
            "ORDER BY r.recibido").fetchall()
    sin_ordenar = [] if filtro == "aprobadas" else [{
        "registro_id": f["id"], "estado": f["estado"], "recibido": f["recibido"], "reportante": f["reportante"],
        "equipo": f["equipo"], "equipo_nombre": f["e_nombre"], "modo": f["modo"], "error": f["error"],
        "relato": ia.cortar_por_palabra(" ".join(x for x in (f["texto_tipeado"], f["transcripcion"]) if x), 140),
        "tiene_foto": bool(f["foto"]), "tiene_audio": bool(f["audio"]),
    } for f in sueltos]
    items = []
    for f in filas:
        it = _item_bandeja(f)
        if filtro == "pendientes" and it["estado"] != "pendiente":
            continue
        if filtro == "aprobadas" and it["estado"] not in ("aprobada", "corregida"):
            continue
        items.append(it)
    items.sort(key=lambda x: (not x["urgente"], RANGO.get(x["prioridad"], 1), x["recibido"]))
    return {"items": items, "procesando": procesando, "sin_ordenar": sin_ordenar}


@app.get("/api/observaciones/{rid}/{idx}")
def detalle(request: Request, rid: str, idx: int):
    exigir_pin(request)
    with db.conexion() as c:
        row = _fila(c, rid)
        o = c.execute("SELECT * FROM observaciones WHERE registro_id=? AND idx=?", (rid, idx)).fetchone()
        if not row or not o:
            raise HTTPException(404, "No existe")
        total = c.execute("SELECT COUNT(*) FROM observaciones WHERE registro_id=?", (rid,)).fetchone()[0]
        eq = _equipo(c, row["equipo"])
    return {
        "registro_id": rid, "idx": idx, "estado": o["estado"], "origen": o["origen"], "revisado_en": o["revisado_en"],
        "revisor": o["revisor"], "resuelta_en": o["resuelta_en"],
        "datos_ia": json.loads(o["datos_ia"]), "datos_final": json.loads(o["datos_final"]),
        "recibido": row["recibido"], "creado_cliente": row["creado_cliente"], "reportante": row["reportante"],
        "texto_tipeado": row["texto_tipeado"], "transcripcion": row["transcripcion"],
        "transcripcion_limpia": row["transcripcion_limpia"], "respuesta": row["respuesta_transcripcion"] or row["respuesta_texto"],
        "modo": row["modo"], "modo_stt": row["modo_stt"], "error": row["error"], "intentos_ia": row["intentos_ia"],
        "ms_total": row["ms_total"], "tiene_audio": bool(row["audio"]), "tiene_foto": bool(row["foto"]),
        "observaciones_en_registro": total, "registro_estado": row["estado"],
        "puede_reintentar": _puede_reintentar(row["estado"], o["origen"], o["estado"]),
        "equipo": (dict(eq, registrado=True) if eq else
                   ({"codigo": row["equipo"], "nombre": None, "ubicacion": None, "registrado": False} if row["equipo"] else None)),
    }


@app.put("/api/observaciones/{rid}/{idx}")
async def revisar(request: Request, rid: str, idx: int):
    exigir_pin(request)
    cuerpo = await request.json()
    accion = cuerpo.get("accion")
    if accion not in ("aprobar", "descartar", "resolver", "reabrir"):
        raise HTTPException(400, "accion inválida")
    _, esquema = ia._prompt_y_esquema()
    esq_obs = esquema["properties"]["observaciones"]["items"]
    with db.conexion() as c:
        o = c.execute("SELECT * FROM observaciones WHERE registro_id=? AND idx=?", (rid, idx)).fetchone()
        if not o:
            raise HTTPException(404, "No existe")
        if accion in ("resolver", "reabrir"):
            if o["estado"] not in ("aprobada", "corregida"):
                raise HTTPException(409, "Primero hay que aprobarla")
            c.execute("UPDATE observaciones SET resuelta_en=? WHERE registro_id=? AND idx=?",
                      (db.ahora() if accion == "resolver" else None, rid, idx))
            return {"ok": True, "estado": o["estado"], "resuelta": accion == "resolver"}
        final = json.loads(o["datos_final"])
        if accion == "aprobar":
            if "datos" in cuerpo:
                errs = validar(esq_obs, cuerpo["datos"])
                if errs:
                    raise HTTPException(422, "; ".join(errs[:5]))
                final = cuerpo["datos"]
            estado = "aprobada" if final == json.loads(o["datos_ia"]) else "corregida"
        else:
            estado = "descartada"
        # Quién revisó: con sesión, el correo de la sesión (el cuerpo no cuenta). Sin sesión, el nombre que escribió
        # la persona, rotulado como declarado: nadie lo comprobó.
        quien = _sesion(request)
        if quien:
            firma = quien["email"]
        else:
            nombre = str(cuerpo.get("revisor") or "").strip()[:40]
            firma = f"{nombre} (nombre declarado)" if nombre else ""
        # El control va en el mismo UPDATE: si el registro se está procesando, esta ficha puede estar por cambiar.
        cur = c.execute("UPDATE observaciones SET datos_final=?, estado=?, revisado_en=?, revisor=? WHERE registro_id=? AND idx=? "
                        "AND NOT EXISTS (SELECT 1 FROM registros WHERE id=? AND estado IN ('recibido','procesando'))",
                        (db.jd(final), estado, db.ahora(), firma, rid, idx, rid))
        if cur.rowcount == 0:
            raise HTTPException(409, "El registro se está volviendo a ordenar. Esperá a que termine y abrilo de nuevo.")
    return {"ok": True, "estado": estado}


@app.post("/api/registros/{rid}/reintentar")
def reintentar(request: Request, rid: str, bg: BackgroundTasks):
    """Botón Reintentar del revisor: vuelve a ordenar un registro que quedó 'a mano' por una falla del servicio.
    Idempotente: si ya se está procesando o ya quedó listo, no lanza otro proceso. Si una persona ya revisó
    la observación, no la pisa (regla 2) y responde 409."""
    exigir_pin(request)
    if not ID_OK.match(rid):
        raise HTTPException(400, "id inválido")
    with db.conexion() as c:
        row = _fila(c, rid)
        if not row:
            raise HTTPException(404, "No existe")
        if row["estado"] != "a_mano":
            return {"id": rid, "estado": row["estado"], "duplicado": True}
        # El cambio de estado y el control de "nadie la revisó" van en el mismo UPDATE: dos clics lanzan un solo proceso.
        cur = c.execute("UPDATE registros SET estado='procesando' WHERE id=? AND estado='a_mano' AND NOT EXISTS "
                        "(SELECT 1 FROM observaciones WHERE registro_id=? AND (estado!='pendiente' OR origen!='manual'))",
                        (rid, rid))
        if cur.rowcount == 0:
            actual = _fila(c, rid)
            if actual["estado"] == "a_mano":
                raise HTTPException(409, "Una persona ya revisó este registro: no se vuelve a ordenar")
            return {"id": rid, "estado": actual["estado"], "duplicado": True}
    bg.add_task(reintentar_proceso, rid, row["error"], row["intentos_ia"])
    return JSONResponse({"id": rid, "estado": "procesando", "duplicado": False}, status_code=202)


@app.get("/api/registros/{rid}/audio")
def ver_audio(request: Request, rid: str):
    exigir_pin(request)
    with db.conexion() as c:
        row = _fila(c, rid)
    if not row or not row["audio"]:
        raise HTTPException(404, "Sin audio")
    ruta = _ruta_datos("audios", row["audio"])
    if not ruta.is_file():
        raise HTTPException(404, "Sin audio")
    # Los registros guardados hasta 2.4.1 tienen el tipo que mandaba el cliente: se sirve solo uno de la lista fija.
    return FileResponse(ruta, media_type=_tipo_audio(row["audio_tipo"]), headers=NOSNIFF)


@app.get("/api/registros/{rid}/foto")
def ver_foto(request: Request, rid: str):
    exigir_pin(request)
    with db.conexion() as c:
        row = _fila(c, rid)
    if not row or not row["foto"]:
        raise HTTPException(404, "Sin foto")
    ruta = _ruta_datos("fotos", row["foto"])
    if not ruta.is_file():
        raise HTTPException(404, "Sin foto")
    # El tipo se vuelve a decidir por los bytes: los guardados hasta 2.4.1 pueden tener cualquier cosa guardada.
    with open(ruta, "rb") as f:
        tipo = _tipo_foto(f.read(16))
    if not tipo:
        raise HTTPException(404, "Sin foto")
    return FileResponse(ruta, media_type=tipo, headers=NOSNIFF)


COLUMNAS = ["registro_id", "n", "recibido", "reportante", "equipo_codigo", "equipo_nombre", "estado_revision",
            "corregida_por_revisor", "resuelta_en", "resumen", "tipo_condicion", "lugar", "tarea_en_curso", "descripcion",
            "potencial_dano", "exposicion_personas", "control_afectado", "accion_inmediata", "casi_accidente_o_evento",
            "urgente_ahora", "prioridad_final", "prioridad_sugerida_ia", "motivo_prioridad", "faltantes", "inferido",
            "modo_ia", "revisado_en"]


_INICIO_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _celda(v):
    """Una celda de texto que una planilla tomaría como fórmula lleva un apóstrofo adelante."""
    if isinstance(v, str) and v.startswith(_INICIO_FORMULA):
        return "'" + v
    return v


@app.get("/api/export.csv")
def exportar(request: Request, filtro: str = "aprobadas"):
    exigir_pin(request)
    with db.conexion() as c:
        filas = c.execute("SELECT r.recibido, r.reportante, r.modo, r.equipo, e.nombre AS e_nombre, o.* FROM observaciones o "
                          "JOIN registros r ON r.id=o.registro_id LEFT JOIN equipos e ON e.codigo=r.equipo "
                          "ORDER BY r.recibido, o.idx").fetchall()
    sal = io.StringIO()
    w = csv.writer(sal, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    w.writerow(COLUMNAS)
    for f in filas:
        if filtro == "aprobadas" and f["estado"] not in ("aprobada", "corregida"):
            continue
        fin, orig = json.loads(f["datos_final"]), json.loads(f["datos_ia"])
        w.writerow(_celda(v) for v in [f["registro_id"], f["idx"] + 1, f["recibido"], f["reportante"], f["equipo"] or "", f["e_nombre"] or "",
                    f["estado"], "sí" if f["estado"] == "corregida" else "no", f["resuelta_en"] or "", fin["resumen"],
                    fin["tipo_condicion"], fin["lugar"] or "", fin["tarea_en_curso"] or "", fin["descripcion"],
                    fin["potencial_dano"] or "", fin["exposicion_personas"], fin["control_afectado"] or "",
                    fin["accion_inmediata"] or "", "sí" if fin["casi_accidente_o_evento"] else "no",
                    "sí" if fin["urgente_ahora"] else "no", fin["prioridad_sugerida"], orig["prioridad_sugerida"],
                    fin["motivo_prioridad"], ", ".join(fin["faltantes"]), ", ".join(fin["inferido"]), f["modo"],
                    f["revisado_en"] or ""])
    cuerpo = "﻿" + sal.getvalue()
    return Response(cuerpo, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="observaciones.csv"'})


# ------------------------------------------------------------------ aplicación de PC (solo desde esta computadora)

def _solo_local(request: Request):
    if not _es_local(request):
        raise HTTPException(403, "Solo desde esta computadora")


@app.get("/api/pc/estado")
def pc_estado(request: Request):
    _solo_local(request)
    e = pc_app.ESTADO
    return {
        "version": VERSION, "gestionado": e["gestionado"], "puerto": e.get("puerto"), "tunel": e["tunel"],
        "url_publica": config.url_publica() or None,
        "pin": config.clave("PIN_REVISOR") or None, "pin_generado": bool(e.get("pin_generado")),
        "carpeta": str(config.RAIZ), "archivo_claves": str(config.RAIZ / ".env"),
        "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion(),
        "modelo": config.modelo_anthropic(), "stt_modelo": config.modelo_stt(),
    }


@app.post("/api/pc/abrir-claves")
def pc_abrir_claves(request: Request):
    """Abre el archivo .env en el editor de texto de esta computadora, para pegar las claves."""
    _solo_local(request)
    ruta = config.RAIZ / ".env"
    if not ruta.exists() and (config.RAIZ / ".env.example").exists():
        shutil.copyfile(config.RAIZ / ".env.example", ruta)
    try:
        if sys.platform == "win32":
            subprocess.Popen(["notepad.exe", str(ruta)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-t", str(ruta)])
        else:
            subprocess.Popen(["xdg-open", str(ruta)])
    except OSError as e:
        raise HTTPException(500, f"No se pudo abrir el editor: {e}. El archivo es {ruta}")
    return {"ok": True, "archivo": str(ruta)}


@app.post("/api/pc/apagar")
def pc_apagar(request: Request):
    """Apaga la aplicación de PC (servidor, túnel y ventana)."""
    _solo_local(request)
    ev = pc_app.ESTADO.get("apagar")
    if ev is None:
        raise HTTPException(409, "Este servidor no se abrió como aplicación de PC: cerralo desde su consola.")
    ev.set()
    return {"ok": True}


@app.post("/api/pc/recargar-claves")
def pc_recargar_claves(request: Request):
    """Vuelve a leer las claves del .env sin reiniciar (reiniciar cambiaría la dirección del túnel)."""
    _solo_local(request)
    config.cargar_env(pisar=True)
    return {"ok": True, "modo_estructura": config.modo_estructura(), "modo_transcripcion": config.modo_transcripcion()}


# ------------------------------------------------------------------ foto de fondo

MAX_PORTADA = 6 * 1024 * 1024


def _tipo_foto(cab: bytes):
    if cab.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if cab.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if cab[:4] == b"RIFF" and cab[8:12] == b"WEBP":
        return "image/webp"
    return None


def _portada():
    """La foto de fondo: la elegida desde la aplicación (carpeta datos) o, si no, static/portada.jpg."""
    for ruta in (config.datos_dir() / "portada.img", ESTATICOS / "portada.jpg"):
        if ruta.is_file():
            with open(ruta, "rb") as f:
                tipo = _tipo_foto(f.read(16))
            if tipo:
                return ruta, tipo
    return None, None


@app.get("/portada.jpg")
def portada():
    ruta, tipo = _portada()
    if not ruta:
        raise HTTPException(404, "Sin foto de fondo: se usa el dibujo")
    return FileResponse(ruta, media_type=tipo, headers={"Cache-Control": "no-cache"})


@app.post("/api/pc/portada")
async def pc_portada(request: Request):
    """Cambia la foto de fondo. Solo desde esta computadora (con sesión de revisor si el ingreso está activado)."""
    _solo_local(request)
    exigir_pin(request)
    datos = await request.body()
    if not datos or len(datos) > MAX_PORTADA:
        raise HTTPException(413, "La imagen tiene que pesar menos de 6 MB")
    if not _tipo_foto(datos[:16]):
        raise HTTPException(415, "Tiene que ser una imagen JPG, PNG o WebP")
    destino = config.datos_dir() / "portada.img"
    tmp = destino.with_name("portada.tmp")
    tmp.write_bytes(datos)
    tmp.replace(destino)
    return {"ok": True, "bytes": len(datos)}


@app.delete("/api/pc/portada")
def pc_portada_quitar(request: Request):
    """Vuelve al dibujo propio."""
    _solo_local(request)
    exigir_pin(request)
    (config.datos_dir() / "portada.img").unlink(missing_ok=True)
    return {"ok": True}


# ------------------------------------------------------------------ páginas

@app.get("/revisor")
def revisor_redir():
    return RedirectResponse("/revisor.html")


@app.get("/e/{codigo}")
def pagina_equipo(codigo: str):
    """Destino de los QR: la misma pantalla del celular, que lee el código de la dirección."""
    return FileResponse(ESTATICOS / "index.html", media_type="text/html")


app.mount("/", StaticFiles(directory=str(ESTATICOS), html=True), name="static")

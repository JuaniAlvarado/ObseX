"""Transcripción (ElevenLabs) y estructuración (Claude). Solo biblioteca estándar.

Reglas:
- Nada de esto se inventa: si falla una llamada, se dice y el registro pasa a "revisar a mano".
- El modo simulado existe para probar sin claves y se marca en cada registro; no se hace pasar por real.
"""
import base64
import http.client
import json
import re
import time
import urllib.error
import urllib.request
import uuid

from . import config
from .validar import validar


class ErrorIA(Exception):
    pass


def _pedir_json(req, servicio, espera):
    """Hace el pedido y devuelve el objeto JSON de la respuesta. Toda falla sale como ErrorIA con el motivo,
    para que el registro pase a "a mano" y nunca quede colgado: HTTP con error, sin conexión, tiempo agotado,
    conexión cortada, respuesta que no es JSON o JSON que no es un objeto."""
    try:
        with urllib.request.urlopen(req, timeout=espera) as r:
            crudo = r.read()
    except urllib.error.HTTPError as e:
        try:
            cuerpo = e.read().decode("utf-8", "replace")[:300]
        except (OSError, http.client.HTTPException):
            cuerpo = ""
        raise ErrorIA(f"{servicio}: HTTP {e.code} {cuerpo}") from e
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise ErrorIA(f"{servicio}: no respondió en {espera:g} s (tiempo agotado)") from e
        raise ErrorIA(f"{servicio}: no se pudo conectar ({e.reason})") from e
    except TimeoutError as e:
        raise ErrorIA(f"{servicio}: no respondió en {espera:g} s (tiempo agotado)") from e
    except (OSError, http.client.HTTPException) as e:
        raise ErrorIA(f"{servicio}: se cortó la conexión ({type(e).__name__}: {e})") from e
    try:
        dato = json.loads(crudo.decode("utf-8"))
    except ValueError as e:   # incluye UnicodeDecodeError
        raise ErrorIA(f"{servicio}: la respuesta no es JSON (empieza con {crudo[:60]!r})") from e
    if not isinstance(dato, dict):
        raise ErrorIA(f"{servicio}: respuesta inesperada (se esperaba un objeto JSON y llegó {type(dato).__name__})")
    return dato


def esquema():
    """Esquema de la respuesta (prompts/esquema_respuesta.json): la fuente de verdad de los campos de la ficha.
    Se lee en cada llamada, como las instrucciones: un cambio en el archivo vale sin reiniciar el servidor."""
    return json.loads((config.RAIZ / "prompts" / "esquema_respuesta.json").read_text(encoding="utf-8"))


def _prompt_y_esquema():
    sistema = (config.RAIZ / "prompts" / "sistema_estructurar.md").read_text(encoding="utf-8")
    return sistema, esquema()


# ---------------------------------------------------------------- transcripción

def _multipart(campos, archivo):
    """archivo = (campo, nombre, bytes, tipo_mime)."""
    borde = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))
    campo, nombre, datos, tipo = archivo
    partes.append(
        (f'--{borde}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nombre}"\r\n'
         f"Content-Type: {tipo}\r\n\r\n").encode("utf-8") + datos + b"\r\n"
    )
    partes.append(f"--{borde}--\r\n".encode("utf-8"))
    return b"".join(partes), f"multipart/form-data; boundary={borde}"


def _stt_una_vez(datos, nombre, tipo, modelo):
    url = config.clave("ELEVENLABS_STT_URL") or "https://api.elevenlabs.io/v1/speech-to-text"
    campos = {
        "model_id": modelo,
        "language_code": config.idioma_stt(),
        "tag_audio_events": "false",
        "diarize": "false",
        "timestamps_granularity": "none",
    }
    cuerpo, ctype = _multipart(campos, ("file", nombre, datos, tipo or "application/octet-stream"))
    req = urllib.request.Request(
        url, data=cuerpo, method="POST",
        headers={"xi-api-key": config.clave("ELEVENLABS_API_KEY"), "Content-Type": ctype},
    )
    return _pedir_json(req, "Transcripción", config.espera_s("ELEVENLABS_TIMEOUT_S"))


def transcribir(datos, nombre, tipo):
    """Audio -> texto. Con 422 prueba una vez con scribe_v2. Devuelve el texto (puede ser vacío)."""
    modelo = config.modelo_stt()
    try:
        resp = _stt_una_vez(datos, nombre, tipo, modelo)
    except ErrorIA as e:
        if "HTTP 422" in str(e) and modelo != "scribe_v2":
            resp = _stt_una_vez(datos, nombre, tipo, "scribe_v2")
        else:
            raise
    texto = resp.get("text")
    return texto.strip() if isinstance(texto, str) else ""


# ---------------------------------------------------------------- estructuración (Claude)

HERRAMIENTA = "registrar_observaciones"
# Modelos que no aceptan que se les obligue a usar la herramienta (los que razonan siempre antes de
# contestar). Se descubre con el primer pedido y se recuerda mientras la aplicación esté abierta.
_SIN_FORZAR = set()
_SOLO_HERRAMIENTA = ("\n\nRespondé únicamente llamando a la herramienta " + HERRAMIENTA
                     + ", una sola vez. No escribas texto fuera de la herramienta.")


def _pedir_claude(url, cuerpo):
    req = urllib.request.Request(
        url, data=json.dumps(cuerpo).encode("utf-8"), method="POST",
        headers={"x-api-key": config.clave("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01",
                 "Content-Type": "application/json"},
    )
    return _pedir_json(req, "Modelo", config.espera_s("ANTHROPIC_TIMEOUT_S"))


def _json_del_texto(texto):
    """Si el modelo contestó con texto en vez de usar la herramienta, busca el objeto JSON adentro."""
    texto = (texto or "").strip()
    a, b = texto.find("{"), texto.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        dato = json.loads(texto[a:b + 1])
    except ValueError:
        return None
    return dato if isinstance(dato, dict) and "observaciones" in dato else None


def _llamar_claude(sistema, relato, esquema, imagen=None):
    url = config.clave("ANTHROPIC_URL") or "https://api.anthropic.com/v1/messages"
    modelo = config.modelo_anthropic()
    contenido = []
    if imagen:
        contenido.append({"type": "image", "source": {"type": "base64", "media_type": imagen[0], "data": imagen[1]}})
    contenido.append({"type": "text", "text": relato})
    esq = {k: v for k, v in esquema.items() if k != "$schema"}
    cuerpo = {
        "model": modelo,
        "max_tokens": 2500,
        "system": sistema,
        "messages": [{"role": "user", "content": contenido}],
        "tools": [{
            "name": HERRAMIENTA,
            "description": "Registra las observaciones de campo ya estructuradas.",
            "input_schema": esq,
        }],
    }

    def sin_forzar():
        # la herramienta queda disponible y la instrucción pide usarla; más lugar porque el modelo razona antes
        cuerpo.pop("tool_choice", None)
        cuerpo["system"] = sistema + _SOLO_HERRAMIENTA
        cuerpo["max_tokens"] = 8000

    if modelo in _SIN_FORZAR:
        sin_forzar()
        resp = _pedir_claude(url, cuerpo)
    else:
        cuerpo["tool_choice"] = {"type": "tool", "name": HERRAMIENTA}
        try:
            resp = _pedir_claude(url, cuerpo)
        except ErrorIA as e:
            if "HTTP 400" not in str(e) or "tool_choice" not in str(e):
                raise
            _SIN_FORZAR.add(modelo)
            sin_forzar()
            resp = _pedir_claude(url, cuerpo)
    textos = []
    bloques = resp.get("content")
    for bloque in bloques if isinstance(bloques, list) else []:
        if not isinstance(bloque, dict):
            continue
        if bloque.get("type") == "tool_use" and isinstance(bloque.get("input"), dict):
            return bloque["input"]
        if bloque.get("type") == "text":
            textos.append(bloque.get("text") or "")
    dato = _json_del_texto("\n".join(textos))
    if dato is not None:
        return dato
    if resp.get("stop_reason") == "max_tokens":
        raise ErrorIA("Modelo: la respuesta quedó cortada antes de terminar")
    raise ErrorIA("Modelo: la respuesta no trae el resultado de la herramienta")


_PALABRAS = [
    # (regex, tipo, potencial_dano)
    (r"gas|olor|fuego|incendio|humo|chispa", "gas_o_incendio", "intoxicación, incendio o explosión"),
    (r"el[eé]ctric|cable|tablero|pelado|energ[ií]a", "electrico", "descarga eléctrica"),
    (r"izaje|gr[uú]a|carga suspendida|eslinga", "izaje", "caída de carga"),
    (r"p[eé]rdida|derrame|fuga|aceite|goteo|mancha", "derrame_o_fuga", "contaminación o resbalón"),
    (r"guarda|protecci[oó]n|acople|rotativ|motor|bomba|correa|cinta", "equipo_rotativo_o_maquinaria", "atrapamiento"),
    (r"casco|guantes|anteojos|epp|arn[eé]s|sin protecci[oó]n personal", "epp", "lesión por falta de protección personal"),
    (r"cartel|se[nñ]al|cinta de peligro|cartel[eé]r", "senalizacion", None),
    (r"barro|camino|ruta|veh[ií]culo|camioneta|tr[aá]nsito", "transito_y_vial", "choque o vuelco"),
    (r"qu[ií]mic|bid[oó]n|residuo|bolsas", "quimicos_y_residuos", None),
    (r"orden|limpieza|desorden|obstruy", "orden_y_limpieza", None),
]


def texto_equipo(equipo):
    """Cómo se escribe el equipo en el campo 'lugar'."""
    partes = [equipo.get("codigo"), equipo.get("nombre"), equipo.get("ubicacion")]
    return ", ".join(p for p in partes if p)


def _limpio(v, largo=90):
    return re.sub(r"[\[\]\r\n]+", " ", str(v or "")).strip()[:largo]


def cortar_por_palabra(texto, largo=90):
    """Deja el texto en una línea de hasta `largo` caracteres sin partir palabras.
    Si hay que cortar, termina en '…' (cuenta dentro del largo) para que se vea que sigue.
    No agrega contenido: solo quita lo que sobra. Una palabra que sola no entra se corta igual, con '…'."""
    texto = re.sub(r"\s+", " ", str(texto or "")).strip()
    if len(texto) <= largo:
        return texto
    if largo < 2:
        return texto[:largo]
    corte = texto[:largo - 1]
    if texto[largo - 1] != " ":
        espacio = corte.rfind(" ")
        if espacio >= largo // 2:  # si no hay un espacio razonable, la palabra es demasiado larga: corte duro
            corte = corte[:espacio]
    corte = corte.rstrip(" ,;:-–—(")
    return corte + "…"


def primera_oracion(texto):
    """Primera oración no vacía. Corta en . ! ? seguidos de espacio o del final, así '2.5 m' o 'P-101.A' no se parten."""
    for parte in re.split(r"[.!?]+(?:\s|$)", str(texto or "").strip()):
        if parte.strip():
            return parte.strip()
    return ""


def bloque_equipo(equipo):
    """Encabezado que recibe el modelo cuando el registro viene de un QR de equipo."""
    if not equipo:
        return ""
    if equipo.get("clase") == "vehiculo":
        modelo = " ".join(_limpio(equipo.get(k), 40) for k in ("marca", "modelo") if equipo.get(k))
        return (f"[Vehículo identificado por QR: patente {_limpio(equipo.get('codigo'), 24)}; "
                f"descripción: {_limpio(equipo.get('nombre'))}; modelo: {modelo or 'sin dato'}; "
                f"base: {_limpio(equipo.get('ubicacion')) or 'sin dato'}]\n\n")
    return (f"[Equipo identificado por QR: código {_limpio(equipo.get('codigo'), 24)}; "
            f"nombre: {_limpio(equipo.get('nombre'))}; ubicación: {_limpio(equipo.get('ubicacion')) or 'sin dato'}]\n\n")


def estructurar_simulado(relato, equipo=None):
    """Reglas simples por palabras clave. SOLO para probar la aplicación sin claves."""
    t = relato.lower()
    if not t.strip() or re.fullmatch(r"(?:\W*(?:todo bien|sin novedad|prueba|hola|nada para reportar))+\W*", t):
        return {"transcripcion_limpia": relato.strip(), "observaciones": []}
    tipo, dano = "otra", None
    for rx, tp, dn in _PALABRAS:
        if re.search(rx, t):
            tipo, dano = tp, dn
            break
    urgente = bool(re.search(r"olor a gas|fuego|incendio|herido|lesionad|chispa|carga suspendida", t))
    personas = bool(re.search(r"operador|gente|persona|t[eé]cnico|trabaj", t))
    falta_control = bool(re.search(r"sin (la )?(guarda|protecci[oó]n|cartel)|no tiene|falta|pelado", t))
    if urgente or (personas and falta_control):
        prioridad = "alta"
    elif tipo in ("senalizacion", "orden_y_limpieza"):
        prioridad = "baja"
    else:
        prioridad = "media"
    m = re.search(r"\b(?:en|junto a|cerca de|detr[aá]s de)\s+(?:el|la|los|las)\s+([\w\s]{3,40}?)(?:[,.]|$| y | que | hay )", t)
    lugar = m.group(0).strip() if m else None
    if equipo:
        lugar = texto_equipo(equipo)
    faltantes = [] if lugar else ["lugar"]
    motivo = ("Hay personas cerca y falta un control. " if prioridad == "alta" else
              "Puede causar un daño si no se corrige en el turno. " if prioridad == "media" else
              "Es un tema de orden o señalización. ") + "(Regla simulada)"
    if urgente:
        motivo = "Avisar ya. " + motivo
    resumen = cortar_por_palabra("Revisar: " + primera_oracion(relato), 90)
    obs = {
        "resumen": resumen,
        "tipo_condicion": tipo,
        "lugar": lugar,
        "tarea_en_curso": None,
        "descripcion": relato.strip()[:300],
        "potencial_dano": dano,
        "exposicion_personas": "si" if personas else "no_se",
        "control_afectado": None,
        "accion_inmediata": None,
        "casi_accidente_o_evento": bool(re.search(r"casi|se cay[oó]|ocurri[oó]", t)),
        "urgente_ahora": urgente,
        "prioridad_sugerida": prioridad,
        "motivo_prioridad": motivo,
        "faltantes": faltantes,
        "repregunta": None if lugar else "¿En qué lugar está?",
        "inferido": ["exposicion_personas"] if personas else [],
    }
    return {"transcripcion_limpia": relato.strip(), "observaciones": [obs]}


def _normalizar(salida, equipo=None):
    """Reglas del prompt hechas cumplir en código:
    - urgente => el motivo empieza con 'Avisar ya'.
    - si el registro viene de un QR y el modelo dejó el lugar vacío, el lugar es el equipo del QR
      (es un dato leído, no inventado) y deja de figurar como faltante."""
    for o in salida.get("observaciones", []):
        if o.get("urgente_ahora") and not str(o.get("motivo_prioridad", "")).lower().startswith("avisar ya"):
            o["motivo_prioridad"] = "Avisar ya. " + str(o.get("motivo_prioridad", ""))
        if equipo:
            if not o.get("lugar"):
                o["lugar"] = texto_equipo(equipo)
            o["faltantes"] = [f for f in o.get("faltantes", []) if f not in ("lugar", "equipo")]
            o["inferido"] = [f for f in o.get("inferido", []) if f != "lugar"]
    return salida


def estructurar(relato, foto=None, equipo=None):
    """relato: texto. foto: (tipo_mime, bytes) o None. equipo: dict (codigo, nombre, ubicacion) o None.
    Devuelve (salida|None, intentos, error|None, modo). Un reintento si falla el modelo o el esquema."""
    sistema, esquema = _prompt_y_esquema()
    modo = config.modo_estructura()
    imagen = None
    if foto and modo == "real":
        tipo, datos = foto
        if tipo in ("image/jpeg", "image/png", "image/webp", "image/gif") and len(datos) <= 4_500_000:
            imagen = (tipo, base64.b64encode(datos).decode("ascii"))
    base = bloque_equipo(equipo) + relato
    mensaje = base
    ultimo = ""
    for intento in (1, 2):
        try:
            salida = _llamar_claude(sistema, mensaje, esquema, imagen) if modo == "real" else estructurar_simulado(relato, equipo)
        except ErrorIA as e:
            ultimo = str(e)
            time.sleep(1.5 if intento == 1 else 0)
            mensaje = base
            continue
        errs = validar(esquema, salida)
        if not errs:
            return _normalizar(salida, equipo), intento, None, modo
        ultimo = "La salida no cumple el esquema: " + "; ".join(errs[:4])
        mensaje = (base + "\n\n[Aviso del sistema] La salida anterior no cumplió el esquema ("
                   + "; ".join(errs[:4]) + "). Devolvela corregida.")
    return None, 2, ultimo, modo


def observacion_manual(relato, motivo_error, equipo=None):
    """Estructura vacía para que el revisor complete a mano cuando la IA no pudo."""
    texto = (relato or "").strip()
    return {
        "resumen": cortar_por_palabra("Completar a mano: " + (texto or "sin texto"), 90),
        "tipo_condicion": "otra",
        "lugar": texto_equipo(equipo) if equipo else None,
        "tarea_en_curso": None,
        "descripcion": texto[:500] or "Sin texto. Escuchar el audio.",
        "potencial_dano": None,
        "exposicion_personas": "no_se",
        "control_afectado": None,
        "accion_inmediata": None,
        "casi_accidente_o_evento": False,
        "urgente_ahora": False,
        "prioridad_sugerida": "media",
        "motivo_prioridad": "Sin sugerencia de la IA: " + (motivo_error or "no se pudo procesar")[:160],
        "faltantes": ["todo"],
        "repregunta": None,
        "inferido": [],
    }

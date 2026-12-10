"""Inicio de sesión: correos habilitados y una contraseña de acceso.

- Los correos habilitados salen de USUARIOS en el .env (correo|Nombre|rol, separados por coma).
  Roles: operador (registra desde el celular) y revisor (abre la bandeja).
- La contraseña se define la primera vez desde la propia computadora y se guarda con sal y PBKDF2
  en datos/acceso.json. Nunca se guarda ni se muestra en texto.
- Las sesiones viven en memoria: duran 12 horas o hasta que se cierre ObseX.
- Cinco intentos fallidos seguidos bloquean el ingreso desde ese origen durante 30 segundos. Lo mismo vale para el PIN
  del revisor (cuando no hay contraseña definida), con su propia cuenta de fallos.
- Un PIN correcto da un pase de 2 horas en una cookie (`obsex_pin`): así el audio, la foto y el CSV se abren sin poner
  el PIN en la dirección. El pase vive en memoria y deja de valer si cambia el PIN.

Alcance, para no prometer de más: la sesión protege las pantallas y todo lo del revisor (bandeja, audios,
fotos, exportación, alta de equipos). Enviar un registro no exige sesión en esta versión (así la cola sin
señal y la interfaz hecha en v0 siguen andando); si hay sesión, el registro queda a nombre de esa persona.
"""
import hashlib
import hmac
import json
import secrets
import time

from . import config

DURACION_S = 12 * 3600
ITERACIONES = 200_000
MAX_FALLOS, BLOQUEO_S = 5, 30
DURACION_PASE_S = 2 * 3600
USUARIOS_DEMO = "martin@obsex.demo|Martín|operador, hse@obsex.demo|Responsable de HSE|revisor"

_sesiones = {}   # token -> {email, nombre, rol, vence}
_fallos = {}     # origen -> [momentos de los intentos fallidos]
_pases = {}      # token -> {vence, huella del PIN}


def usuarios():
    crudo = config.clave("USUARIOS") or USUARIOS_DEMO
    out = {}
    for parte in crudo.split(","):
        campos = [c.strip() for c in parte.split("|")]
        if not campos or "@" not in campos[0]:
            continue
        correo = campos[0].lower()
        out[correo] = {
            "email": correo,
            "nombre": (campos[1] if len(campos) > 1 and campos[1] else correo.split("@")[0])[:60],
            "rol": campos[2] if len(campos) > 2 and campos[2] in ("operador", "revisor") else "operador",
        }
    return out


def _archivo():
    return config.datos_dir() / "acceso.json"


def configurado():
    return _archivo().exists()


def _hash(clave, sal, iteraciones):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), bytes.fromhex(sal), iteraciones).hex()


def definir(clave):
    sal = secrets.token_hex(16)
    _archivo().write_text(json.dumps({"sal": sal, "iteraciones": ITERACIONES, "hash": _hash(clave, sal, ITERACIONES)}), encoding="utf-8")
    _sesiones.clear()


def _clave_ok(clave):
    try:
        d = json.loads(_archivo().read_text(encoding="utf-8"))
        return hmac.compare_digest(_hash(clave, d["sal"], int(d["iteraciones"])), d["hash"])
    except (OSError, ValueError, KeyError):
        return False


def bloqueado(origen):
    """Segundos que faltan para poder volver a intentar (0 si no está bloqueado)."""
    ahora = time.time()
    recientes = [t for t in _fallos.get(origen, []) if ahora - t < BLOQUEO_S]
    _fallos[origen] = recientes
    return int(BLOQUEO_S - (ahora - recientes[0])) + 1 if len(recientes) >= MAX_FALLOS else 0


def registrar_fallo(origen):
    _fallos.setdefault(origen, []).append(time.time())


def olvidar_fallos(origen):
    _fallos.pop(origen, None)


def _huella(pin):
    return hashlib.sha256(("obsex-pin:" + pin).encode("utf-8")).hexdigest()


def abrir_pase(pin):
    """Pase de corta duración para quien dio bien el PIN. No contiene el PIN."""
    ahora = time.time()
    for t in [t for t, d in _pases.items() if d["vence"] < ahora]:
        _pases.pop(t, None)
    token = secrets.token_urlsafe(32)
    _pases[token] = {"vence": ahora + DURACION_PASE_S, "huella": _huella(pin)}
    return token


def pase_ok(token, pin):
    d = _pases.get(token or "")
    if not d or not pin:
        return False
    if d["vence"] < time.time():
        _pases.pop(token, None)
        return False
    return hmac.compare_digest(d["huella"], _huella(pin))


def abrir_sesion(usuario):
    token = secrets.token_urlsafe(32)
    _sesiones[token] = dict(usuario, vence=time.time() + DURACION_S)
    return token


def entrar(correo, clave, origen):
    """Devuelve (token, usuario) o (None, None). El mensaje de error es el mismo para correo o contraseña mal."""
    u = usuarios().get((correo or "").strip().lower())
    if u and clave and _clave_ok(clave):
        olvidar_fallos(origen)
        return abrir_sesion(u), u
    registrar_fallo(origen)
    return None, None


def sesion(token):
    s = _sesiones.get(token or "")
    if not s:
        return None
    if s["vence"] < time.time():
        _sesiones.pop(token, None)
        return None
    return s


def salir(token):
    _sesiones.pop(token or "", None)

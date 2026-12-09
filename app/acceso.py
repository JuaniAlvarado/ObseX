"""Inicio de sesión: correos habilitados y una contraseña de acceso.

- Los correos habilitados salen de USUARIOS en el .env (correo|Nombre|rol, separados por coma).
  Roles: operador (registra desde el celular) y revisor (abre la bandeja).
- La contraseña se define la primera vez desde la propia computadora y se guarda con sal y PBKDF2
  en datos/acceso.json. Nunca se guarda ni se muestra en texto.
- Las sesiones viven en memoria: duran 12 horas o hasta que se cierre ObseX.
- Cinco intentos fallidos seguidos bloquean el ingreso desde ese origen durante 30 segundos.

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
USUARIOS_DEMO = "martin@obsex.demo|Martín|operador, hse@obsex.demo|Responsable de HSE|revisor"

_sesiones = {}   # token -> {email, nombre, rol, vence}
_fallos = {}     # origen -> [momentos de los intentos fallidos]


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


def abrir_sesion(usuario):
    token = secrets.token_urlsafe(32)
    _sesiones[token] = dict(usuario, vence=time.time() + DURACION_S)
    return token


def entrar(correo, clave, origen):
    """Devuelve (token, usuario) o (None, None). El mensaje de error es el mismo para correo o contraseña mal."""
    u = usuarios().get((correo or "").strip().lower())
    if u and clave and _clave_ok(clave):
        _fallos.pop(origen, None)
        return abrir_sesion(u), u
    _fallos.setdefault(origen, []).append(time.time())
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

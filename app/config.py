"""Configuración: variables de entorno (archivo .env) y carpetas de datos.

Dónde está cada cosa (sin variables, todo en la carpeta del programa, como siempre):
- OBSEX_CONFIG: carpeta del archivo .env (por defecto, la raíz del proyecto).
- OBSEX_DATOS: carpeta de la base, los audios, las fotos y el registro obsex.log (por defecto, datos/ en la raíz).
Un instalador o un servicio las fija para dejar el programa de solo lectura, por ejemplo %ProgramData%\\ObseX en Windows o
/etc/obsex y /var/lib/obsex en Linux.
"""
import os
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ESTATICOS = RAIZ / "static"          # las páginas: vienen con el programa, no son datos


def _leer_version():
    """La versión sale del archivo VERSION de la raíz: es la misma que usan el lanzador y las Releases."""
    try:
        return (RAIZ / "VERSION").read_text(encoding="utf-8").strip() or "desconocida"
    except OSError:
        return "desconocida"


VERSION = _leer_version()


def carpeta_config():
    """Carpeta del .env: OBSEX_CONFIG o la raíz del proyecto."""
    return Path(os.environ.get("OBSEX_CONFIG") or RAIZ)


def ruta_env():
    return carpeta_config() / ".env"


def asegurar_env():
    """Si no hay .env, lo crea copiando .env.example (que viene con el programa). Devuelve la ruta del .env."""
    ruta = ruta_env()
    ejemplo = RAIZ / ".env.example"
    if not ruta.exists() and ejemplo.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ejemplo, ruta)
    return ruta


RECARGABLES = ("ANTHROPIC_API_KEY", "ANTHROPIC_MODEL", "ELEVENLABS_API_KEY", "ELEVENLABS_STT_MODEL",
               "ELEVENLABS_STT_LANG", "MODO", "ANTHROPIC_TIMEOUT_S", "ELEVENLABS_TIMEOUT_S")


def cargar_env(pisar=False):
    """Lee el .env de carpeta_config() (líneas CLAVE=valor). Por defecto no pisa variables que ya estén definidas.
    Con pisar=True vuelve a leer las claves y los modelos (para cargarlas sin reiniciar)."""
    ruta = ruta_env()
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if pisar and k in RECARGABLES:
            os.environ[k] = v
        else:
            os.environ.setdefault(k, v)


cargar_env()


def clave(nombre):
    return (os.environ.get(nombre) or "").strip()


def carpeta_datos():
    """Carpeta de datos sin crearla: OBSEX_DATOS o datos/ en la raíz del proyecto."""
    return Path(os.environ.get("OBSEX_DATOS") or (RAIZ / "datos"))


def datos_dir():
    d = carpeta_datos()
    (d / "audios").mkdir(parents=True, exist_ok=True)
    (d / "fotos").mkdir(parents=True, exist_ok=True)
    return d


def ruta_registro():
    """Registro de la aplicación de PC cuando no hay consola (abierta desde ObseX.exe o como servicio)."""
    return datos_dir() / "obsex.log"


def modo_estructura():
    """'real' si hay clave de Anthropic y no se forzó MODO=simulado; si no, 'simulado'."""
    if clave("MODO").lower() == "simulado":
        return "simulado"
    return "real" if clave("ANTHROPIC_API_KEY") else "simulado"


def modo_transcripcion():
    if clave("MODO").lower() == "simulado":
        return "simulado"
    return "real" if clave("ELEVENLABS_API_KEY") else "simulado"


def modelo_anthropic():
    return clave("ANTHROPIC_MODEL") or "claude-sonnet-5-5"


def modelo_stt():
    return clave("ELEVENLABS_STT_MODEL") or "scribe_v3"


def idioma_stt():
    return clave("ELEVENLABS_STT_LANG") or "spa"


def espera_s(nombre, defecto=90):
    """Segundos de espera de una llamada externa (ANTHROPIC_TIMEOUT_S, ELEVENLABS_TIMEOUT_S).
    Sin valor o con un valor que no es un número entre 1 y 600, vale el de siempre (90 s)."""
    try:
        v = float(clave(nombre))
    except ValueError:
        return defecto
    return v if 1 <= v <= 600 else defecto


def url_publica():
    """Dirección https con la que se abre la aplicación desde afuera (la del túnel). Opcional: la usan los QR."""
    return clave("URL_PUBLICA").rstrip("/")

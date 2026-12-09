"""Configuración: variables de entorno (archivo .env) y carpetas de datos."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def cargar_env():
    """Lee RAIZ/.env (líneas CLAVE=valor). No pisa variables que ya estén definidas."""
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


cargar_env()


def clave(nombre):
    return (os.environ.get(nombre) or "").strip()


def datos_dir():
    d = Path(os.environ.get("OBSEX_DATOS") or (RAIZ / "datos"))
    (d / "audios").mkdir(parents=True, exist_ok=True)
    (d / "fotos").mkdir(parents=True, exist_ok=True)
    return d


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


def url_publica():
    """Dirección https con la que se abre la aplicación desde afuera (la del túnel). Opcional: la usan los QR."""
    return clave("URL_PUBLICA").rstrip("/")

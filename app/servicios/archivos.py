"""Archivos en la carpeta de datos: audios, fotos y la foto de fondo.

El nombre y el tipo de lo que se guarda y se sirve salen de listas fijas y de los primeros bytes del archivo, nunca de lo que
manda el cliente; y ningún nombre se puede salir de su carpeta (correcciones S1 y S2 de seguridad).
"""
from .. import config
from ..bd import registros as bd_registros
from ..bd.conexion import conexion
from .errores import Rechazo

EXT_AUDIO = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/mpeg": "mp3",
             "audio/wav": "wav", "audio/x-m4a": "m4a", "audio/aac": "aac", "video/webm": "webm", "video/mp4": "m4a"}
# Fotos que se aceptan, por sus primeros bytes. El nombre y el tipo guardados salen de esta tabla, nunca del cliente.
EXT_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_PORTADA = 6 * 1024 * 1024


def tipo_base(tipo):
    return (tipo or "").split(";")[0].strip().lower()


def tipo_audio(tipo_cliente):
    """Tipo del audio dentro de la lista fija; lo que no se conoce queda como audio/webm (igual que la extensión)."""
    tipo = tipo_base(tipo_cliente)
    return tipo if tipo in EXT_AUDIO else "audio/webm"


def tipo_foto(cab: bytes):
    """Tipo de una foto por sus primeros bytes (JPG, PNG o WebP), o None si no es ninguna de esas."""
    if cab.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if cab.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if cab[:4] == b"RIFF" and cab[8:12] == b"WEBP":
        return "image/webp"
    return None


def ruta_datos(carpeta, nombre):
    """Ruta de un archivo guardado; falla si el nombre se sale de la carpeta (segunda barrera)."""
    base = (config.datos_dir() / carpeta).resolve()
    ruta = (base / nombre).resolve()
    if ruta.parent != base:
        raise Rechazo(400, "Nombre de archivo inválido")
    return ruta


def guardar(carpeta, nombre, datos):
    ruta_datos(carpeta, nombre).write_bytes(datos)
    return nombre


def cargar_foto(row):
    """(tipo, bytes) de la foto de un registro, para mandarla al modelo; None si no tiene o ya no está."""
    if not row["foto"]:
        return None
    ruta = config.datos_dir() / "fotos" / row["foto"]
    if not ruta.exists():
        return None
    return (row["foto_tipo"] or "image/jpeg", ruta.read_bytes())


def portada():
    """La foto de fondo: la elegida desde la aplicación (carpeta datos) o, si no, static/portada.jpg. (ruta, tipo) o (None, None)."""
    for ruta in (config.datos_dir() / "portada.img", config.ESTATICOS / "portada.jpg"):
        if ruta.is_file():
            with open(ruta, "rb") as f:
                tipo = tipo_foto(f.read(16))
            if tipo:
                return ruta, tipo
    return None, None


def guardar_portada(datos):
    """Cambia la foto de fondo (se escribe aparte y se reemplaza de una vez). Devuelve los bytes guardados."""
    if not datos or len(datos) > MAX_PORTADA:
        raise Rechazo(413, "La imagen tiene que pesar menos de 6 MB")
    if not tipo_foto(datos[:16]):
        raise Rechazo(415, "Tiene que ser una imagen JPG, PNG o WebP")
    destino = config.datos_dir() / "portada.img"
    tmp = destino.with_name("portada.tmp")
    tmp.write_bytes(datos)
    tmp.replace(destino)
    return len(datos)


def quitar_portada():
    """Vuelve al dibujo propio."""
    (config.datos_dir() / "portada.img").unlink(missing_ok=True)


def audio_del_registro(rid):
    """(ruta, tipo) del audio de un registro, para servirlo al revisor. Los registros guardados hasta 2.4.1 tienen el tipo
    que mandaba el cliente: se sirve solo uno de la lista fija."""
    with conexion() as c:
        row = bd_registros.uno(c, rid)
    if not row or not row["audio"]:
        raise Rechazo(404, "Sin audio")
    ruta = ruta_datos("audios", row["audio"])
    if not ruta.is_file():
        raise Rechazo(404, "Sin audio")
    return ruta, tipo_audio(row["audio_tipo"])


def foto_del_registro(rid):
    """(ruta, tipo) de la foto de un registro, para servirla al revisor. El tipo se vuelve a decidir por los bytes: los
    guardados hasta 2.4.1 pueden tener cualquier cosa."""
    with conexion() as c:
        row = bd_registros.uno(c, rid)
    if not row or not row["foto"]:
        raise Rechazo(404, "Sin foto")
    ruta = ruta_datos("fotos", row["foto"])
    if not ruta.is_file():
        raise Rechazo(404, "Sin foto")
    with open(ruta, "rb") as f:
        tipo = tipo_foto(f.read(16))
    if not tipo:
        raise Rechazo(404, "Sin foto")
    return ruta, tipo

"""Firma de webhooks de referencia, formato Standard Webhooks. Solo biblioteca estándar.

Se firma con HMAC-SHA256 el texto "webhook-id.webhook-timestamp.cuerpo" (el cuerpo en bytes, tal cual viaja). La clave es el
secreto sin el prefijo `whsec_`, decodificado de base64. El encabezado `webhook-signature` es `v1,<base64>`; con un secreto
en rotación lleva varias firmas separadas por espacios y alcanza con que coincida una.

Es la vara con la que se mide al servidor: **no** importa nada de `app/`, para que un error del que firma no se repita acá.
"""
import base64
import hashlib
import hmac
import time

PREFIJO = "whsec_"
TOLERANCIA_S = 300      # 5 minutos hacia atrás y hacia adelante; el valor del producto está por fijar

FALTA = "falta_encabezado"
MARCA = "marca_invalida"
VIEJO = "fuera_de_tolerancia"
FIRMA = "firma_invalida"


def secreto_de(texto):
    """Un secreto ficticio y legible, armado al vuelo: así no queda en el repositorio nada con forma de clave."""
    return PREFIJO + base64.b64encode(texto.encode("utf-8")).decode("ascii")


def digesto(secreto, webhook_id, marca, cuerpo):
    clave = base64.b64decode(secreto.removeprefix(PREFIJO), validate=True)
    return hmac.new(clave, f"{webhook_id}.{marca}.".encode("utf-8") + cuerpo, hashlib.sha256).digest()


def firma(secreto, webhook_id, marca, cuerpo):
    return "v1," + base64.b64encode(digesto(secreto, webhook_id, marca, cuerpo)).decode("ascii")


def encabezados(secretos, webhook_id, marca, cuerpo):
    """Los tres encabezados de un envío. `secretos`: uno, o varios mientras dura una rotación."""
    return {"webhook-id": webhook_id, "webhook-timestamp": str(marca),
            "webhook-signature": " ".join(firma(s, webhook_id, marca, cuerpo) for s in secretos)}


def verificar(secretos, cabeceras, cuerpo, ahora=None, tolerancia=TOLERANCIA_S):
    """Devuelve None si el pedido vale, o el motivo del rechazo. `secretos`: los que el receptor acepta hoy."""
    h = {k.lower(): v for k, v in cabeceras.items()}
    webhook_id, marca, firmas = (h.get(k, "").strip() for k in ("webhook-id", "webhook-timestamp", "webhook-signature"))
    if not (webhook_id and marca and firmas):
        return FALTA
    if not (marca.isascii() and marca.isdigit()):
        return MARCA
    if abs((time.time() if ahora is None else ahora) - int(marca)) > tolerancia:
        return VIEJO
    recibidas = [f for f in firmas.split() if f.startswith("v1,")]      # otras versiones se ignoran
    for secreto in secretos:
        esperada = firma(secreto, webhook_id, marca, cuerpo).encode("ascii")
        if any(hmac.compare_digest(esperada, f.encode("utf-8")) for f in recibidas):
            return None
    return FIRMA

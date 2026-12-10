"""Prueba de las herramientas con las que se van a probar los webhooks: el verificador de referencia contra sus vectores
y el receptor falso. No toca `app/` ni sale de 127.0.0.1.

    python tests/falsos/probar_webhook.py
"""
import json
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))
import firma_webhook as fw  # noqa: E402
from comun import chequeo, terminar  # noqa: E402
from webhook import Receptor, leer_guion  # noqa: E402

V = json.loads((AQUI / "vectores_webhook.json").read_text(encoding="utf-8"))
S = {k: fw.secreto_de(t) for k, t in V["secretos"].items()}
CUERPO = V["cuerpo"].encode("utf-8")


def vectores():
    print("Vectores de firma")
    for nombre, hexa in V["hmac_sha256_hex"].items():
        calculado = fw.digesto(S[nombre], V["webhook_id"], V["marca"], CUERPO).hex()
        chequeo(f"el HMAC del secreto {nombre} es el del vector", calculado == hexa, calculado)
    chequeo("la tolerancia de los vectores es la del verificador", V["tolerancia_s"] == fw.TOLERANCIA_S)
    for c in V["casos"]:
        h = fw.encabezados([S[n] for n in c["firmas"]], V["webhook_id"], V["marca"], CUERPO)
        h.update(c.get("encabezados", {}))
        if "anteponer" in c:
            h["webhook-signature"] = c["anteponer"] + " " + h["webhook-signature"]
        if "cambiar_version" in c:
            h["webhook-signature"] = h["webhook-signature"].replace("v1,", c["cambiar_version"])
        cuerpo = CUERPO
        if "reemplazar" in c:
            viejo, nuevo = (x.encode("utf-8") for x in c["reemplazar"])
            assert viejo in CUERPO, c["id"]
            cuerpo = CUERPO.replace(viejo, nuevo)
        r = fw.verificar([S[n] for n in c["acepta"]], h, cuerpo, ahora=V["marca"] + c["desfase"])
        chequeo(f"{c['id']}: {c['resultado'] or 'vale'}", r == c["resultado"], r)


class _SinSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


# sin proxy: todo es 127.0.0.1
ABRIR = urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinSeguir())


def mandar(url, webhook_id="msg_prueba", secreto=None, cuerpo=CUERPO, marca=V["marca"], espera=5):
    cabeceras = fw.encabezados([secreto or S["actual"]], webhook_id, marca, cuerpo)
    pedido = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json", **cabeceras})
    try:
        with ABRIR.open(pedido, timeout=espera) as r:
            return r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    except Exception as e:
        return type(e).__name__, None


def receptor():
    print("Receptor falso")
    reloj = lambda: V["marca"] + 1      # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        registro = Path(d) / "entregas.jsonl"
        guion = leer_guion("500, 410, 429, 204, redireccion:http://127.0.0.1:1/adentro, corte, timeout, ok")
        with Receptor([S["actual"]], guion, demora=1.5, ahora=reloj, registro=registro) as r:
            chequeo("escucha solo en 127.0.0.1", r.url.startswith("http://127.0.0.1:"), r.url)
            chequeo("contesta 500, 410, 429 y 204 en el orden del guion",
                    [mandar(r.url)[0] for _ in range(4)] == [500, 410, 429, 204])
            estado, destino = mandar(r.url, "msg_dos")
            chequeo("contesta una redirección con su destino", estado == 307 and destino == "http://127.0.0.1:1/adentro",
                    (estado, destino))
            estado, _ = mandar(r.url, "msg_tres")
            chequeo("corta la conexión sin contestar", not isinstance(estado, int), estado)
            estado, _ = mandar(r.url, "msg_cuatro", espera=0.3)
            chequeo("tarda más de lo que el que envía espera", not isinstance(estado, int), estado)
            chequeo("y después repite el último paso del guion", mandar(r.url, "msg_cinco")[0] == 200)
            antes = r.entregas[-1]["respuesta"]
            chequeo("la firma ajena recibe 401", mandar(r.url, "msg_seis", secreto=S["ajeno"])[0] == 401 and antes == "ok")
            chequeo("la firma vieja recibe 401", mandar(r.url, "msg_siete", marca=V["marca"] - 600)[0] == 401)
            chequeo("registra cada entrega, también las rechazadas", len(r.entregas) == 10, len(r.entregas))
            chequeo("con el motivo del rechazo",
                    [e["rechazo"] for e in r.entregas[-2:]] == [fw.FIRMA, fw.VIEJO], [e["rechazo"] for e in r.entregas[-2:]])
            chequeo("y el cuerpo y el webhook-id tal como llegaron",
                    r.entregas[0]["cuerpo"] == V["cuerpo"] and r.entregas[0]["webhook_id"] == "msg_prueba")
            chequeo("lo que no llegó a 2xx no cuenta como aceptado",
                    r.aceptados() == {"msg_prueba", "msg_cinco"}, r.aceptados())
            mandar(r.url, "msg_cinco")
            chequeo("un webhook-id ya aceptado queda marcado como repetido", r.entregas[-1]["repetido"] is True
                    and r.entregas[-3]["repetido"] is False)
        chequeo("deja el registro en el archivo, una línea por entrega",
                len(registro.read_text(encoding="utf-8").splitlines()) == len(r.entregas))
    with Receptor([S["actual"], S["nuevo"]], ahora=reloj) as r:
        chequeo("en una rotación acepta cualquiera de los dos secretos",
                [mandar(r.url, "msg_a")[0], mandar(r.url, "msg_b", secreto=S["nuevo"])[0]] == [200, 200])


def espera_pedida():
    with Receptor([S["actual"]], leer_guion("429:120,503:30"), ahora=lambda: V["marca"]) as r:
        pedidas = []
        for n in ("msg_a", "msg_b"):
            pedido = urllib.request.Request(r.url, data=CUERPO, headers=fw.encabezados([S["actual"]], n, V["marca"], CUERPO))
            try:
                ABRIR.open(pedido, timeout=5)
            except urllib.error.HTTPError as e:
                pedidas.append((e.code, e.headers.get("Retry-After")))
        chequeo("puede pedir que se espere (Retry-After) con 429 y 503", pedidas == [(429, "120"), (503, "30")], pedidas)
        chequeo("y eso no cuenta como aceptado", r.aceptados() == set(), r.aceptados())


if __name__ == "__main__":
    vectores()
    receptor()
    espera_pedida()
    terminar()

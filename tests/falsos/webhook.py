"""Receptor de webhooks falso (el CMMS o ERP del cliente), solo en 127.0.0.1. Solo biblioteca estándar.

Dentro de una prueba:

    with Receptor([secreto], guion=[500, 500, "ok"]) as r:
        ...  # hacer que la aplicación mande a r.url
        r.entregas            # una por pedido que llegó

Como proceso aparte (para probar una instancia ya levantada):

    python tests/falsos/webhook.py --puerto 9000 --secreto-texto prueba --guion 500,ok --registro entregas.jsonl

Qué contesta lo decide el guion, un paso por pedido; cuando se termina, repite el último:

    "ok"                200
    un número           ese código (204, 400, 410, 429, 500, 503…)
    "429:120"           ese código con `Retry-After: 120`
    "timeout"           tarda `demora` segundos antes de contestar 200: el que envía tiene que cortar antes
    "corte"             cierra la conexión sin contestar
    "redireccion:URL"   307 con Location a esa dirección (el que envía no tiene que seguirla)

Un pedido con la firma mal, vieja o incompleta recibe 401 sin mirar el guion y sin gastar un paso. Como un receptor real,
anota los `webhook-id` que ya aceptó: si uno vuelve, lo marca `repetido` (no habría que procesarlo dos veces).
"""
import argparse
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import firma_webhook  # noqa: E402

TOPE_CUERPO = 1_000_000


class _Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass    # el que envía corta antes de tiempo (timeout): es lo que se prueba, no un error del receptor


class Receptor:
    def __init__(self, secretos, guion=("ok",), demora=3.0, tolerancia=firma_webhook.TOLERANCIA_S, ahora=None,
                 puerto=0, registro=None):
        """`ahora`: función que devuelve la hora del receptor (para adelantar el reloj). `registro`: archivo JSONL."""
        self.secretos, self.guion, self.demora, self.tolerancia = list(secretos), list(guion) or ["ok"], demora, tolerancia
        self.ahora = ahora or time.time
        self.registro = Path(registro) if registro else None
        self.entregas = []
        self._paso = 0
        self._aceptados = set()
        self._candado = threading.Lock()
        self._servidor = _Servidor(("127.0.0.1", puerto), self._manejador())
        self.url = f"http://127.0.0.1:{self._servidor.server_address[1]}/obsex"
        self._hilo = threading.Thread(target=self._servidor.serve_forever, daemon=True)

    def __enter__(self):
        self._hilo.start()
        return self

    def __exit__(self, *_):
        self._servidor.shutdown()
        self._servidor.server_close()

    def aceptados(self):
        """Los webhook-id que se contestaron con 2xx: lo que el sistema del cliente habría procesado."""
        return set(self._aceptados)

    def _anotar(self, metodo, ruta, cabeceras, cuerpo):
        """Decide la respuesta y deja la entrega registrada. Devuelve (paso del guion, entrega)."""
        with self._candado:
            motivo = firma_webhook.verificar(self.secretos, cabeceras, cuerpo, self.ahora(), self.tolerancia)
            webhook_id = cabeceras.get("webhook-id", "")
            if motivo:
                paso = 401
            else:
                paso = self.guion[min(self._paso, len(self.guion) - 1)]
                self._paso += 1
            codigo = codigo_de(paso)
            entrega = {"n": len(self.entregas) + 1, "recibida": self.ahora(), "metodo": metodo, "ruta": ruta,
                       "cabeceras": cabeceras, "cuerpo": cuerpo.decode("utf-8", errors="replace"), "webhook_id": webhook_id,
                       "rechazo": motivo, "repetido": not motivo and webhook_id in self._aceptados,
                       "respuesta": paso}
            if codigo and 200 <= codigo < 300:
                self._aceptados.add(webhook_id)
            self.entregas.append(entrega)
            if self.registro:
                with self.registro.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(entrega, ensure_ascii=False) + "\n")
        return paso, entrega

    def _manejador(self):
        receptor = self

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def _atender(self):
                largo = min(int(self.headers.get("content-length") or 0), TOPE_CUERPO)
                cuerpo = self.rfile.read(largo) if largo else b""
                cabeceras = {k.lower(): v for k, v in self.headers.items()}
                paso, _ = receptor._anotar(self.command, self.path, cabeceras, cuerpo)
                if paso == "corte":
                    self.close_connection = True
                    return
                codigo, extra = codigo_de(paso), {}
                if paso == "timeout":
                    time.sleep(receptor.demora)
                    codigo = 200
                elif str(paso).startswith("redireccion:"):
                    codigo, extra = 307, {"Location": paso.split(":", 1)[1]}
                elif ":" in str(paso):
                    extra = {"Retry-After": paso.split(":", 1)[1]}
                self.send_response(codigo)
                for nombre, valor in extra.items():
                    self.send_header(nombre, valor)
                self.send_header("Content-Length", "0")
                self.end_headers()

            do_POST = do_GET = do_PUT = _atender      # GET: por si el que envía sigue una redirección convirtiéndola

        return Manejador


def codigo_de(paso):
    """El código HTTP de un paso del guion; None si el paso no contesta un código por sí mismo (timeout, corte, redirección)."""
    if paso == "ok":
        return 200
    base = str(paso).split(":", 1)[0]
    return int(base) if base.isdigit() else None


def leer_guion(texto):
    return [int(p) if p.isdigit() else p for p in (x.strip() for x in texto.split(",")) if p]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--puerto", type=int, default=9000)
    ap.add_argument("--secreto", action="append", default=[], help="whsec_…; se puede repetir (rotación)")
    ap.add_argument("--secreto-texto", action="append", default=[], help="texto ficticio con el que armar un secreto")
    ap.add_argument("--guion", default="ok")
    ap.add_argument("--demora", type=float, default=30.0)
    ap.add_argument("--registro", help="archivo JSONL donde anotar cada entrega")
    a = ap.parse_args()
    secretos = a.secreto + [firma_webhook.secreto_de(t) for t in a.secreto_texto]
    if not secretos:
        ap.error("falta --secreto o --secreto-texto")
    with Receptor(secretos, leer_guion(a.guion), a.demora, puerto=a.puerto, registro=a.registro) as r:
        print(f"Receptor falso en {r.url} (Ctrl+C para cortar)", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n{len(r.entregas)} entregas, {len(r.aceptados())} aceptadas")


if __name__ == "__main__":
    main()

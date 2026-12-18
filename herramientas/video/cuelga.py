"""Servidor que recibe y no contesta. La instancia del celular lo usa como dirección de los servicios durante la toma,
así el registro queda en "Se está ordenando…" y no se hace ninguna llamada real ni simulada.

    python herramientas/video/cuelga.py 8310
"""
import sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length") or 0)); time.sleep(600)
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()

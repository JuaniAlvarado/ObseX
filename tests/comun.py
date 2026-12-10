"""Lo que se repite entre las pruebas: chequeo con su contador, esperas por sondeo, el resumen final, el multipart,
el cliente HTTP de la API y el arranque de una instancia propia de la aplicación.

Las pruebas se corren como `python tests/prueba_x.py`, así que importan este archivo como `comun`; el orquestador
(`python -m tests`) también lo importa, para leer el mismo formato de resumen y verificar sus instancias. Solo biblioteca
estándar.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

_cuenta = {"ok": 0, "fallos": 0}

# El orquestador busca esta línea en la salida de cada prueba: si cambia el formato, cambia acá y en ningún otro lado.
RESUMEN = re.compile(r"(\d+) chequeos bien, (\d+) con falla")


def resumen(ok, fallos):
    return f"{ok} chequeos bien, {fallos} con falla"


def chequeo(nombre, cond, detalle=""):
    if cond:
        _cuenta["ok"] += 1
        print("  ok   ", nombre, flush=True)
    else:
        _cuenta["fallos"] += 1
        print("  FALLA", nombre, detalle, flush=True)
    return bool(cond)


def cuenta():
    return _cuenta["ok"], _cuenta["fallos"]


def terminar():
    """Imprime el resumen que lee el orquestador y sale con 1 si hubo alguna falla."""
    ok, fallos = cuenta()
    print("\n" + resumen(ok, fallos), flush=True)
    sys.exit(1 if fallos else 0)


def esperar(f, seg=15, paso=0.3):
    """Sondea f() hasta que devuelva algo verdadero o pasen `seg` segundos. Devuelve ese valor, o None.
    Las excepciones de f() cuentan como "todavía no" (por ejemplo, un elemento que aún no está en la página)."""
    t0 = time.time()
    while True:
        try:
            v = f()
            if v:
                return v
        except Exception:
            pass
        if time.time() - t0 >= seg:
            return None
        time.sleep(paso)


def esperador(seg, paso=0.3):
    """Un `esperar` con otro plazo por defecto, para no repetir el bucle en cada prueba."""
    def _esperar(f, seg=seg, paso=paso):
        return esperar(f, seg, paso)
    return _esperar


def multipart(campos, archivos=()):
    """Cuerpo multipart/form-data. `archivos`: (campo, nombre, bytes, tipo). Devuelve (cuerpo, Content-Type)."""
    borde = uuid.uuid4().hex
    partes = [f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in campos.items()]
    for campo, nombre, datos, tipo in archivos:
        partes.append((f'--{borde}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nombre}"\r\n'
                       f"Content-Type: {tipo}\r\n\r\n").encode() + datos + b"\r\n")
    partes.append(f"--{borde}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={borde}"


class Cliente:
    """Cliente mínimo de la API de ObseX (lo usan prueba_api, prueba_llamadas_externas y scripts/capturas.py)."""

    def __init__(self, base, pin=""):
        self.base, self.pin = base.rstrip("/"), pin

    def pedir(self, metodo, ruta, cuerpo=None, ctype=None):
        h = {"X-Pin": self.pin} if self.pin else {}
        if ctype:
            h["Content-Type"] = ctype
        req = urllib.request.Request(self.base + ruta, data=cuerpo, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                datos = r.read()
                return r.status, datos, r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def json(self, metodo, ruta, cuerpo=None, ctype=None):
        s, d, _ = self.pedir(metodo, ruta, cuerpo, ctype)
        try:
            return s, json.loads(d.decode("utf-8"))
        except ValueError:
            return s, d

    def alta(self, texto="", audio=None, foto=None, rid=None, reportante="Prueba", equipo=""):
        rid = rid or str(uuid.uuid4())
        arch = []
        if audio:
            arch.append(("audio", "audio.webm", audio, "audio/webm"))
        if foto:
            arch.append(("foto", "foto.jpg", foto, "image/jpeg"))
        cuerpo, ct = multipart({"id": rid, "creado": "2026-12-09T12:00:00Z", "reportante": reportante, "texto": texto, "equipo": equipo}, arch)
        s, j = self.json("POST", "/api/registros", cuerpo, ct)
        return rid, s, j

    def alta_archivos(self, archivos, texto="Prueba de archivos subidos."):
        rid = str(uuid.uuid4())
        cuerpo, ct = multipart({"id": rid, "creado": "2026-12-09T12:00:00Z", "reportante": "Prueba", "texto": texto}, archivos)
        s, j = self.json("POST", "/api/registros", cuerpo, ct)
        return rid, s, j

    def esperar(self, rid, estados=("listo", "a_mano"), seg=90):
        def listo():
            s, j = self.json("GET", "/api/registros/" + rid)
            return j if s == 200 and j["estado"] in estados else None
        return esperar(listo, seg, 0.7)


# --- Instancias propias de la aplicación ------------------------------------------------------------------------------

def puerto_del_sistema():
    """Un puerto libre que elige el sistema (bind al 0). Queda libre al volver: quien lo use tiene que verificar que lo
    tomó (ver `arrancar_app`). No pisa los rangos que reparten los orquestadores (8100, 8600...)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _borrar(archivo, segundos=10):
    t0 = time.time()
    while True:
        try:
            archivo.unlink(missing_ok=True)
            return
        except PermissionError:      # en Windows el servidor puede tenerlo abierto un instante después de servirlo
            if time.time() - t0 > segundos:
                raise RuntimeError(f"no pude borrar la huella {archivo}: la instancia la sigue teniendo abierta")
            time.sleep(0.2)


def es_la_instancia(base, datos):
    """True si el servidor que contesta en `base` usa la carpeta de datos `datos`, o sea, si es la instancia que arrancamos.

    Deja una huella única como foto de fondo (`portada.img`, que el servidor sirve en /portada.jpg leyendo su carpeta de
    datos), la pide por HTTP y la borra: otro servidor que esté en el puerto no la puede devolver. No toca la aplicación."""
    huella = b"\x89PNG\r\n\x1a\n" + b"obsex-huella-" + os.urandom(16).hex().encode()
    archivo = Path(datos) / "portada.img"
    archivo.write_bytes(huella)
    try:
        with urllib.request.urlopen(base + "/portada.jpg", timeout=5) as r:
            devuelto = r.read()
    except Exception:
        devuelto = None
    finally:
        _borrar(archivo)
    return devuelto == huella


def apagar_app(proc):
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def arrancar_app(env, datos, puerto=None, intentos=3, seg=40):
    """Arranca `uvicorn app.main:app` con `env` (que define OBSEX_DATOS=datos) y devuelve (proceso, Cliente).

    Sin `puerto`, usa uno que elige el sistema; si otro proceso lo toma antes (la instancia termina o contesta otro
    servidor), prueba con otro, hasta `intentos` veces. Con `puerto` (por ejemplo, para reiniciar en el mismo), no cambia.
    Espera por sondeo a que responda /api/estado y verifica con `es_la_instancia` que sea la nuestra."""
    ultimo = ""
    for _ in range(1 if puerto else intentos):
        p = puerto or puerto_del_sistema()
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(p),
                                 "--log-level", "warning"], cwd=str(RAIZ), env=env)
        c = Cliente(f"http://127.0.0.1:{p}")
        arriba = esperar(lambda: proc.poll() is not None or c.json("GET", "/api/estado")[0] == 200, seg, 0.3)
        if arriba and proc.poll() is None and es_la_instancia(c.base, datos):
            return proc, c
        ultimo = (f"la instancia terminó (código {proc.returncode})" if proc.poll() is not None
                  else "en el puerto contesta otro servidor" if arriba else f"no respondió en {seg} s")
        apagar_app(proc)
    raise RuntimeError(f"no pude arrancar la aplicación en el puerto {p}: {ultimo}")

"""Lo que se repite entre las pruebas: chequeo con su contador, esperas por sondeo, el resumen final y el multipart.

Las pruebas se corren como `python tests/prueba_x.py`, así que importan este archivo como `comun`; el orquestador
(`python -m tests`) lo importa como `tests.comun` para leer el mismo formato de resumen. Solo biblioteca estándar.
"""
import re
import sys
import time
import uuid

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

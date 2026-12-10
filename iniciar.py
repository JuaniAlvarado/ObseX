#!/usr/bin/env python3
"""Arranca ObseX.   python iniciar.py [--puerto 8000] [--red | --host DIRECCION] [--limpiar]

Por defecto escucha solo en esta computadora (127.0.0.1).
--red      acepta conexiones de la red local (0.0.0.0). Sin PIN_REVISOR ni inicio de sesión, la bandeja queda abierta
           para cualquiera en esa red: definí uno de los dos antes.
--host     escucha solo en esa dirección (por ejemplo, la que usa un proxy inverso). No se combina con --red.
--limpiar  borra lo guardado en la carpeta de datos (registros, audios y fotos) antes de arrancar.

El .env se lee de OBSEX_CONFIG y los datos van a OBSEX_DATOS; sin esas variables, la raíz del proyecto y datos/.
"""
import argparse
import shutil
import socket
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
from app import config  # noqa: E402


def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=8000)
    donde = ap.add_mutually_exclusive_group()
    donde.add_argument("--red", action="store_true", help="acepta conexiones de la red local (por defecto, solo esta computadora)")
    donde.add_argument("--host", help="escucha solo en esta dirección (por ejemplo detrás de un proxy inverso)")
    ap.add_argument("--limpiar", action="store_true", help="borra lo guardado antes de arrancar")
    a = ap.parse_args()
    if a.limpiar:
        d = config.datos_dir()
        shutil.rmtree(d, ignore_errors=True)
        print("Se borró", d)
    try:
        import uvicorn
    except ImportError:
        sys.exit("Falta instalar: pip install -r requirements.txt")
    e, t = config.modo_estructura(), config.modo_transcripcion()
    print("\n  ObseX")
    print("  IA que ordena el relato :", f"REAL ({config.modelo_anthropic()})" if e == "real" else "SIMULADA (falta ANTHROPIC_API_KEY o MODO=simulado)")
    print("  Voz a texto             :", f"REAL ({config.modelo_stt()})" if t == "real" else "SIN CLAVE (falta ELEVENLABS_API_KEY): solo anda escribiendo el relato")
    print("  PIN del revisor         :", "sí" if config.clave("PIN_REVISOR") else "no (panel abierto)")
    host = a.host or ("0.0.0.0" if a.red else "127.0.0.1")
    if a.host:
        print(f"\n  Escucha solo en      : http://{a.host}:{a.puerto}   (--host)\n")
    else:
        print(f"\n  En esta computadora : http://localhost:{a.puerto}   (revisor: /revisor.html · equipos y QR: /equipos.html)")
        if a.red:
            print(f"  En la misma red     : http://{ip_local()}:{a.puerto}   (el celular necesita https para grabar: ver docs/GUIA.md)\n")
        else:
            print("  En la misma red     : cerrado (solo esta computadora). Para abrirlo: --red\n")
    uvicorn.run("app.main:app", host=host, port=a.puerto, log_level="warning")


if __name__ == "__main__":
    main()

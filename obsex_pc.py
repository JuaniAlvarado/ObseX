#!/usr/bin/env python3
"""ObseX para la PC.

Arranca el servidor, abre el túnel https para el celular (si está cloudflared) y muestra el panel
en una ventana propia, sin barra de navegador. Al cerrar esa ventana se apaga todo.

  python obsex_pc.py [--puerto 8000] [--sin-tunel] [--red] [--limpiar]

  --sin-tunel   no abre el túnel (el celular no va a poder grabar: necesita https)
  --red         acepta conexiones de la red local (Windows puede pedir permiso del firewall)
  --limpiar     borra lo guardado antes de arrancar

En Windows se abre con doble clic en ObseX.exe (trae su propio Python en la carpeta runtime)
o, si se prefiere ver el registro en una consola, con "Abrir ObseX.bat".
"""
import argparse
import os
import queue
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from app import acceso, config, pc  # noqa: E402

# Sin .env (primera vez), se crea desde .env.example en la carpeta de configuración (OBSEX_CONFIG o la del programa)
if not config.ruta_env().exists():
    config.asegurar_env()
    config.cargar_env()

# Abierto desde ObseX.exe no hay consola: lo que se imprime va a obsex.log, en la carpeta de datos
SIN_CONSOLA = sys.stdout is None or sys.stderr is None
if SIN_CONSOLA:
    _registro = open(config.ruta_registro(), "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = _registro
    print(f"\n==== ObseX abierto {time.strftime('%Y-%m-%d %H:%M:%S')} ====")
_SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0) if (sys.platform == "win32" and SIN_CONSOLA) else 0

URL_TUNEL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def puerto_libre(desde):
    for p in range(desde, desde + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    sys.exit(f"No hay un puerto libre entre {desde} y {desde + 19}.")


def comando(exe):
    """Los dobles de prueba en Python (OBSEX_CLOUDFLARED / OBSEX_NAVEGADOR terminados en .py) se corren con este mismo
    Python, así funcionan también en Windows. Los ejecutables reales se llaman tal cual."""
    return [sys.executable, exe] if exe.lower().endswith(".py") else [exe]


def buscar_navegador():
    """Chrome primero, después Edge. Devuelve la ruta del ejecutable o None."""
    forzado = os.environ.get("OBSEX_NAVEGADOR")
    if forzado and Path(forzado).exists():
        return forzado
    cand = []
    if sys.platform == "win32":
        bases = [os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")]
        cand += [Path(b) / "Google" / "Chrome" / "Application" / "chrome.exe" for b in bases if b]
        cand += [Path(b) / "Microsoft" / "Edge" / "Application" / "msedge.exe" for b in bases if b]
    elif sys.platform == "darwin":
        cand += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                 Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    else:
        for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
            w = shutil.which(n)
            if w:
                cand.append(Path(w))
    for c in cand:
        if c.exists():
            return str(c)
    return None


def buscar_cloudflared():
    forzado = os.environ.get("OBSEX_CLOUDFLARED")
    if forzado and Path(forzado).exists():
        return forzado
    for n in ("cloudflared.exe", "cloudflared-windows-amd64.exe", "cloudflared"):
        if (RAIZ / n).is_file():
            return str(RAIZ / n)
    w = shutil.which("cloudflared")
    if w:
        return w
    if sys.platform == "win32":
        for base, resto in ((os.environ.get("PROGRAMFILES(X86)"), "cloudflared/cloudflared.exe"),
                            (os.environ.get("PROGRAMFILES"), "cloudflared/cloudflared.exe"),
                            (os.environ.get("LOCALAPPDATA"), "Microsoft/WinGet/Links/cloudflared.exe")):
            if base and (Path(base) / resto).is_file():
                return str(Path(base) / resto)
    return None


def correr_tunel(exe, puerto, parar):
    """Abre un túnel rápido de Cloudflare y publica su dirección. Si no conecta, prueba con http2."""
    for protocolo in (None, "http2"):
        if parar.is_set():
            return
        cmd = comando(exe) + ["tunnel", "--no-autoupdate"] + (["--protocol", protocolo] if protocolo else []) + ["--url", f"http://127.0.0.1:{puerto}"]
        pc.ESTADO["tunel"] = {"estado": "iniciando", "detalle": "Abriendo el túnel" + (" (segundo intento, por http2)" if protocolo else "") + "…"}
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True,
                                    encoding="utf-8", errors="replace", creationflags=_SIN_VENTANA)
        except OSError as e:
            pc.ESTADO["tunel"] = {"estado": "error", "detalle": f"No se pudo ejecutar cloudflared: {e}"}
            return
        pc.ESTADO["_proceso_tunel"] = proc
        lineas = queue.Queue()

        def leer():
            for linea in proc.stderr:
                lineas.put(linea.rstrip())
            lineas.put(None)

        threading.Thread(target=leer, daemon=True).start()
        ultimas, url, t0 = [], None, time.time()
        while not parar.is_set():
            try:
                linea = lineas.get(timeout=0.5)
            except queue.Empty:
                if url is None and time.time() - t0 > 30:
                    break            # no dio dirección a tiempo: se prueba el otro protocolo
                continue
            if linea is None:
                break                # cloudflared terminó
            ultimas = (ultimas + [linea])[-6:]
            if url is None:
                m = URL_TUNEL.search(linea)
                if m:
                    url = m.group(0)
                    os.environ["URL_PUBLICA"] = url
                    pc.ESTADO["tunel"] = {"estado": "activo", "detalle": url}
                    print(f"\n  Dirección para el celular: {url}\n", flush=True)
        if proc.poll() is None:
            proc.terminate()
        if parar.is_set():
            return
        os.environ.pop("URL_PUBLICA", None)
        pc.ESTADO["tunel"] = {"estado": "error", "detalle": ("El túnel se cortó. " if url else "El túnel no dio una dirección. ") + " | ".join(ultimas[-2:])}
        if url:
            return                   # estuvo activo y se cayó: no se reabre solo, porque cambiaría la dirección sin aviso


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--puerto", type=int, default=8000)
    ap.add_argument("--sin-tunel", action="store_true")
    ap.add_argument("--red", action="store_true")
    ap.add_argument("--limpiar", action="store_true")
    a = ap.parse_args()

    if a.limpiar:
        shutil.rmtree(config.datos_dir(), ignore_errors=True)
        print("Se borró lo guardado.")
    try:
        import uvicorn
    except ImportError:
        sys.exit("Falta instalar las dependencias: pip install -r requirements.txt")

    # Con el túnel abierto la aplicación queda a la vista de internet: el panel del revisor pide PIN desde afuera.
    if not config.clave("PIN_REVISOR") and not acceso.configurado():
        os.environ["PIN_REVISOR"] = str(secrets.randbelow(900000) + 100000)
        pc.ESTADO["pin_generado"] = True

    puerto = puerto_libre(a.puerto)
    from app.main import app  # se importa después de fijar las variables

    servidor = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0" if a.red else "127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    t0 = time.time()
    while not servidor.started and hilo.is_alive() and time.time() - t0 < 20:
        time.sleep(0.1)
    if not servidor.started:
        sys.exit("El servidor no arrancó. Mirá el error de arriba.")
    apagar = threading.Event()
    pc.ESTADO.update(gestionado=True, puerto=puerto, apagar=apagar)

    e, t = config.modo_estructura(), config.modo_transcripcion()
    print("\n  ObseX")
    print("  IA que ordena el relato :", f"REAL ({config.modelo_anthropic()})" if e == "real" else "SIMULADA (falta ANTHROPIC_API_KEY en .env)")
    print("  Voz a texto             :", f"REAL ({config.modelo_stt()})" if t == "real" else "SIN CLAVE (falta ELEVENLABS_API_KEY en .env)")
    print(f"  En esta computadora     : http://127.0.0.1:{puerto}")

    parar = threading.Event()
    if a.sin_tunel:
        pc.ESTADO["tunel"] = {"estado": "no_instalado", "detalle": "Túnel desactivado al arrancar."}
    else:
        exe = buscar_cloudflared()
        if exe:
            threading.Thread(target=correr_tunel, args=(exe, puerto, parar), daemon=True).start()
        else:
            pc.ESTADO["tunel"] = {"estado": "no_instalado", "detalle": "No está instalado cloudflared."}
            print("  Celular                 : falta cloudflared (ver la pestaña Celular de la aplicación)")

    url = f"http://127.0.0.1:{puerto}/pc.html"
    nav = buscar_navegador()
    print("\n  Para apagar ObseX, cerrá la ventana de la aplicación o usá el botón Apagar.\n", flush=True)
    proc = None
    try:
        if nav:
            perfil = config.datos_dir() / "ventana_app"
            proc = subprocess.Popen(comando(nav) + [f"--app={url}", f"--user-data-dir={perfil}", "--window-size=1320,880",
                                     "--no-first-run", "--no-default-browser-check"])
            t0 = time.time()
            while proc.poll() is None and not apagar.is_set():
                time.sleep(0.3)
            if not apagar.is_set() and time.time() - t0 < 4:
                # el navegador delegó la ventana en otro proceso: no sabemos cuándo se cierra
                print("  La ventana quedó a cargo de otro proceso. Para apagar ObseX, usá el botón Apagar.", flush=True)
                apagar.wait()
        else:
            webbrowser.open(url)
            print("  No encontré Chrome ni Edge: abrí el panel en el navegador. Para apagar ObseX, usá el botón Apagar.", flush=True)
            apagar.wait()
    except KeyboardInterrupt:
        pass
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
        parar.set()
        proc_t = pc.ESTADO.get("_proceso_tunel")
        if proc_t is not None and proc_t.poll() is None:
            proc_t.terminate()
        servidor.should_exit = True
        hilo.join(timeout=5)
        print("  ObseX se apagó.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(1)

"""Lo que comparten los chequeos estáticos de herramientas/ci/: raíz del repositorio, salida y archivos versionados.

Solo biblioteca estándar (regla 8). Cada chequeo se corre solo, desde cualquier carpeta:

    python herramientas/ci/<chequeo>.py [--raiz CARPETA]

--raiz sirve para correrlo sobre otra copia del árbol (así se prueba que falla con un error plantado).
Sale con 0 si está bien y con 1 si encontró algo; los avisos que no frenan salen como "aviso".
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]

# En Windows la consola puede no ser UTF-8: que un acento no tire el chequeo.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

EN_GITHUB = os.environ.get("GITHUB_ACTIONS") == "true"


def argumentos(descripcion, extra=None):
    ap = argparse.ArgumentParser(description=descripcion)
    ap.add_argument("--raiz", type=Path, default=RAIZ_REPO, help="carpeta del repositorio a revisar (por defecto, este)")
    if extra:
        extra(ap)
    a = ap.parse_args()
    a.raiz = a.raiz.resolve()
    return a


def git(raiz, *args, ok_si_falla=False):
    """Corre git en la raíz y devuelve la salida como texto, o None si falla y ok_si_falla."""
    r = subprocess.run(["git", "-C", str(raiz), *args], capture_output=True)
    if r.returncode != 0:
        if ok_si_falla:
            return None
        sys.exit(f"git {' '.join(args)} falló: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def versionados(raiz):
    """Archivos versionados (rutas con /), o todos los de la carpeta si no es un repositorio de git."""
    salida = git(raiz, "ls-files", "-z", ok_si_falla=True)
    if salida is not None:
        return [p for p in salida.split("\0") if p]
    excluir = {".git", "__pycache__", ".venv", "venv", "datos", "node_modules", "runtime"}
    # Sin git no se sabe qué está versionado: nunca se abren .env ni datos/ (regla 6), aunque estén en la carpeta.
    return sorted(p.relative_to(raiz).as_posix() for p in raiz.rglob("*")
                  if p.is_file() and not excluir.intersection(p.relative_to(raiz).parts)
                  and not (p.name.startswith(".env") and p.name != ".env.example"))


def es_binario(datos):
    return b"\0" in datos[:8192]


def leer_texto(ruta):
    """Texto del archivo con fin de línea \\n, o None si es binario."""
    datos = Path(ruta).read_bytes()
    if es_binario(datos):
        return None
    return datos.decode("utf-8", "replace").replace("\r\n", "\n")


class Informe:
    """Junta fallas y avisos y termina con el código que corresponde."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.fallas = []
        self.avisos = []

    def falla(self, texto, archivo=None, linea=None):
        self.fallas.append((texto, archivo, linea))

    def aviso(self, texto, archivo=None, linea=None):
        self.avisos.append((texto, archivo, linea))

    @staticmethod
    def _lugar(archivo, linea):
        return f"{archivo}:{linea}: " if archivo and linea else (f"{archivo}: " if archivo else "")

    def terminar(self, resumen_bien):
        for texto, archivo, linea in self.avisos:
            print(f"  aviso  {self._lugar(archivo, linea)}{texto}")
            if EN_GITHUB:
                print(f"::warning{self._anotacion(archivo, linea)}::{texto}")
        for texto, archivo, linea in self.fallas:
            print(f"  FALLA  {self._lugar(archivo, linea)}{texto}")
            if EN_GITHUB:
                print(f"::error{self._anotacion(archivo, linea)}::{texto}")
        if self.fallas:
            print(f"{self.nombre}: {len(self.fallas)} con falla.")
            sys.exit(1)
        print(f"{self.nombre}: bien. {resumen_bien}")
        sys.exit(0)

    @staticmethod
    def _anotacion(archivo, linea):
        if not archivo:
            return ""
        return f" file={archivo}" + (f",line={linea}" if linea else "")

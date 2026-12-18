#!/usr/bin/env python3
"""Regla 12 de CLAUDE.md: el service worker sabe de cada archivo de static/ y su versión sube cuando cambia lo que guarda.

1. Cada archivo de static/ figura en la lista BASE de static/sw.js o en EXCLUIDOS (abajo, con motivo y fecha).
   Un archivo nuevo o renombrado que no está en ninguna de las dos falla: hay que decidir si va a la cáscara sin conexión.
2. Cada entrada de BASE existe en static/ (un renombrado sin actualizar la lista rompe la instalación del service worker).
3. Si cambió un archivo de BASE respecto de la rama base (--base, por defecto main) y obsex-vN no subió, avisa.
   Con --estricto ese aviso falla. Si la rama base no está disponible (clon superficial), lo dice y no lo revisa.
"""
import re

from comun import Informe, argumentos, git

# Archivos de static/ que hoy no están en la lista del service worker. Revisado el 10/12/2026.
# El service worker es "red primero" y guarda lo que pasa por la red, así que estos se guardan igual la primera vez que
# se abren con conexión; lo que no garantiza es que estén sin haberlos abierto. La decisión es de frontend-campo.
EXCLUIDOS = {
    "static/sw.js": "es el propio service worker: no se guarda a sí mismo",
    "static/fonts/OFL.txt": "licencia de la fuente, no la pide ninguna pantalla",
    "static/icons/obsex.ico": "ícono de ObseX.exe y del acceso directo de Windows, no lo pide ninguna pantalla",
    "static/revisor.html": "bandeja del revisor: se usa en la PC, con conexión (10/12/2026, a confirmar por frontend-campo)",
    "static/revisor.js": "bandeja del revisor: se usa en la PC, con conexión (10/12/2026, a confirmar por frontend-campo)",
    "static/equipos.html": "equipos y QR: se usa en la PC, con conexión (10/12/2026, a confirmar por frontend-campo)",
    "static/equipos.js": "equipos y QR: se usa en la PC, con conexión (10/12/2026, a confirmar por frontend-campo)",
    "static/flota.html": "flota: se usa en la PC, con conexión, como equipos (18/12/2026)",
    "static/informe.html": "informes para imprimir: se usan en la PC, con conexión (18/12/2026)",
    "static/informe.js": "informes para imprimir: se usan en la PC, con conexión (18/12/2026)",
    "static/pc.html": "ventana de la aplicación de PC, siempre local (10/12/2026, confirmado por plataforma-entrega, su dueño)",
    "static/pc.js": "ventana de la aplicación de PC, siempre local (10/12/2026, confirmado por plataforma-entrega, su dueño)",
    "static/vendor/qrcode.js": "lo usan equipos y la PC, con conexión (10/12/2026, a confirmar por frontend-campo)",
    "static/icons/icon-512.png": "ícono grande del manifiesto; el celular lo pide al instalar, con conexión "
                                 "(10/12/2026, a confirmar por frontend-campo)",
}

LISTA = re.compile(r"const\s+BASE\s*=\s*\[(.*?)\]", re.S)
NOMBRE = re.compile(r"const\s+NOMBRE\s*=\s*['\"]obsex-v(\d+)['\"]")


def leer_sw(texto):
    lista, nombre = LISTA.search(texto), NOMBRE.search(texto)
    entradas = re.findall(r"['\"]([^'\"]+)['\"]", lista.group(1)) if lista else None
    return entradas, (int(nombre.group(1)) if nombre else None)


def a_archivo(entrada):
    return "static/index.html" if entrada == "/" else "static/" + entrada.lstrip("/")


def main():
    def extra(ap):
        ap.add_argument("--base", default=None, help="rama o commit contra el que se compara obsex-vN (por defecto main u origin/main)")
        ap.add_argument("--estricto", action="store_true", help="que no subir obsex-vN sea una falla y no un aviso")
    a = argumentos(__doc__, extra)
    inf = Informe("regla_12")
    sw = a.raiz / "static" / "sw.js"
    if not sw.exists():
        inf.falla("no existe static/sw.js", "static/sw.js")
        inf.terminar("")
    entradas, version = leer_sw(sw.read_text(encoding="utf-8"))
    if entradas is None:
        inf.falla("no encontré la lista 'const BASE = [...]'", "static/sw.js")
    if version is None:
        inf.falla("no encontré 'const NOMBRE = \"obsex-vN\"'", "static/sw.js")
    if entradas is None or version is None:
        inf.terminar("")

    en_lista = {a_archivo(e) for e in entradas}
    for e in entradas:
        if not (a.raiz / a_archivo(e)).is_file():
            inf.falla(f"la lista del service worker nombra '{e}' y no existe {a_archivo(e)}", "static/sw.js")
    archivos = sorted(p.relative_to(a.raiz).as_posix() for p in (a.raiz / "static").rglob("*")
                      if p.is_file() and "__pycache__" not in p.parts)
    for f in archivos:
        if f not in en_lista and f not in EXCLUIDOS:
            inf.falla(f"no está en la lista de static/sw.js ni en EXCLUIDOS de herramientas/ci/regla_12.py: "
                      "sumalo a la lista (y subí obsex-vN) o excluilo con su motivo", f)
    for f in sorted(set(EXCLUIDOS) - set(archivos)):
        inf.aviso(f"figura en EXCLUIDOS y ya no existe: sacalo de herramientas/ci/regla_12.py", f)
    for f in sorted(en_lista & set(EXCLUIDOS)):
        inf.aviso("está en la lista del service worker y también en EXCLUIDOS: sacalo de EXCLUIDOS", f)

    # 3. ¿subió obsex-vN?
    candidatas = [a.base] if a.base else ["main", "origin/main"]
    base = next((c for c in candidatas if git(a.raiz, "rev-parse", "--verify", "--quiet", c + "^{commit}", ok_si_falla=True)), None)
    if base is None:
        inf.aviso(f"no encontré la rama base ({' ni '.join(candidatas)}): no se revisa si subió obsex-vN")
    else:
        sw_base = git(a.raiz, "show", f"{base}:static/sw.js", ok_si_falla=True)
        version_base = leer_sw(sw_base)[1] if sw_base else None
        cambiados = [f for f in (git(a.raiz, "diff", "--name-only", base, "--", *sorted(en_lista)) or "").splitlines() if f]
        if version_base is None:
            print(f"  {base} no tiene static/sw.js con obsex-vN: no hay contra qué comparar")
        elif cambiados and version <= version_base:
            texto = (f"cambiaron {len(cambiados)} archivo(s) de la lista respecto de {base} ({', '.join(cambiados)}) "
                     f"y NOMBRE sigue en obsex-v{version}: subilo a obsex-v{version_base + 1} para que los celulares "
                     "descarten la cáscara vieja")
            (inf.falla if a.estricto else inf.aviso)(texto, "static/sw.js")
        else:
            print(f"  obsex-v{version} (en {base}: obsex-v{version_base}); archivos de la lista cambiados: {len(cambiados)}")
    inf.terminar(f"{len(entradas)} entradas en la lista, {len(archivos)} archivos en static/, {len(EXCLUIDOS)} excluidos con motivo.")


if __name__ == "__main__":
    main()

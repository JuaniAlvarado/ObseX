#!/usr/bin/env python3
"""Prueba de dónde quedan la configuración, los datos y el registro (H20a), sin servidor.

    python tests/prueba_config.py

Cada caso corre en un proceso nuevo, en modo de prueba, sin escribir bytecode, con las claves vaciadas:
- con OBSEX_CONFIG y OBSEX_DATOS en carpetas temporales: el .env se lee de OBSEX_CONFIG, la base y el registro (obsex.log)
  quedan en OBSEX_DATOS, obsex_pc.py crea ahí el .env la primera vez, y en la raíz del proyecto no aparece ningún archivo;
- sin esas variables: el .env y datos/ siguen en la raíz del proyecto (solo se miran las rutas: no se lee ni se crea nada).
QUÉ NO PRUEBA: un servicio de Windows o Linux real, ni carpetas sin permiso de escritura.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ok = fallos = 0


def chequeo(n, c, d=""):
    global ok, fallos
    if c:
        ok += 1
        print("  ok   ", n)
    else:
        fallos += 1
        print("  FALLA", n, d)


def entorno(**extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("OBSEX_")}
    for k in ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "PIN_REVISOR", "USUARIOS", "PRUEBA_CONFIG_ORIGEN"):
        env.pop(k, None)
    env.update(MODO="simulado", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **extra)
    return env


def correr(codigo, env):
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=env, capture_output=True, text=True, encoding="utf-8",
                       timeout=60)
    if r.returncode != 0:
        print(r.stderr[-1500:])
    return r


def foto_raiz():
    """Archivos de la raíz del proyecto (sin .git ni __pycache__), con su tamaño y fecha."""
    res = {}
    for d, carpetas, archivos in os.walk(RAIZ):
        carpetas[:] = [c for c in carpetas if c not in (".git", "__pycache__", ".venv", "node_modules")]
        if Path(d) == RAIZ / ".claude":
            carpetas[:] = [c for c in carpetas if c != "worktrees"]   # copias de trabajo de otros agentes: cambian solas
        for a in archivos:
            p = Path(d) / a
            try:
                st = p.stat()
            except OSError:
                continue
            res[p.relative_to(RAIZ).as_posix()] = (st.st_size, st.st_mtime_ns)
    return res


LEER = """
import json
from app import config
from app.bd import esquema
esquema.iniciar()
print(json.dumps({"env": str(config.ruta_env()), "datos": str(config.datos_dir()), "registro": str(config.ruta_registro()),
                  "origen": config.clave("PRUEBA_CONFIG_ORIGEN")}))
"""

# obsex_pc.py sin consola (como desde ObseX.exe): con --help no arranca nada y lo que imprime va al registro.
SIN_CONSOLA = """
import runpy, sys
sys.stdout = sys.stderr = None
sys.argv = ["obsex_pc.py", "--help"]
try:
    runpy.run_path("obsex_pc.py", run_name="__main__")
except SystemExit:
    pass
"""

print("Con OBSEX_CONFIG y OBSEX_DATOS")
with tempfile.TemporaryDirectory(prefix="obsex-config-") as cfg, tempfile.TemporaryDirectory(prefix="obsex-datos-") as dat:
    cfg, dat = Path(cfg), Path(dat)
    (cfg / ".env").write_text("# .env de prueba\nPRUEBA_CONFIG_ORIGEN=desde-obsex-config\n", encoding="utf-8")
    antes = foto_raiz()
    r = correr(LEER, entorno(OBSEX_CONFIG=str(cfg), OBSEX_DATOS=str(dat)))
    d = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
    chequeo("el .env se lee de OBSEX_CONFIG", d.get("env") == str(cfg / ".env") and d.get("origen") == "desde-obsex-config", d)
    chequeo("la base queda en OBSEX_DATOS", (dat / "obsex.db").is_file() and d.get("datos") == str(dat), d.get("datos"))
    chequeo("el registro va a la carpeta de datos", d.get("registro") == str(dat / "obsex.log"), d.get("registro"))

    # obsex_pc.py sin .env ni consola: crea el .env en OBSEX_CONFIG y escribe el registro en OBSEX_DATOS
    (cfg / ".env").unlink()
    r = correr(SIN_CONSOLA, entorno(OBSEX_CONFIG=str(cfg), OBSEX_DATOS=str(dat)))
    chequeo("obsex_pc.py crea el .env de la primera vez en OBSEX_CONFIG", (cfg / ".env").is_file() and
            (cfg / ".env").read_bytes() == (RAIZ / ".env.example").read_bytes(), r.stderr[-300:])
    registro = dat / "obsex.log"
    texto = registro.read_text(encoding="utf-8") if registro.is_file() else ""
    chequeo("sin consola, lo que imprime obsex_pc.py queda en OBSEX_DATOS/obsex.log",
            "ObseX abierto" in texto and "--sin-tunel" in texto, texto[-300:])
    despues = foto_raiz()
    nuevos = sorted(set(despues) - set(antes))
    cambiados = sorted(k for k in set(antes) & set(despues) if antes[k] != despues[k])
    chequeo("en la raíz del proyecto no aparece ni cambia ningún archivo", not nuevos and not cambiados,
            f"nuevos: {nuevos[:5]} cambiados: {cambiados[:5]}")

print("Sin variables (como hoy)")
SOLO_RUTAS = """
import json
from app import config
print(json.dumps({"env": str(config.ruta_env()), "datos": str(config.carpeta_datos()), "config": str(config.carpeta_config())}))
"""
r = correr(SOLO_RUTAS, entorno())
d = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
chequeo("el .env sigue en la raíz del proyecto", d.get("env") == str(RAIZ / ".env"), d.get("env"))
chequeo("los datos siguen en datos/ de la raíz", d.get("datos") == str(RAIZ / "datos"), d.get("datos"))

print(f"\n{ok} chequeos bien, {fallos} con falla")
sys.exit(1 if fallos else 0)

#!/usr/bin/env python3
"""Prueba de las migraciones numeradas de SQLite (ADR 0010), sin servidor y sin servicios externos.

  python tests/prueba_migraciones.py

Cada caso trabaja en una carpeta temporal con datos ficticios (regla 7). No se guarda ningún .db en el repositorio:
la base 2.4.1 se arma con una copia del esquema CONGELADA acá adentro (no se importa: el código va a cambiar).
"""
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import types
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ["MODO"] = "simulado"
os.environ["OBSEX_DATOS"] = tempfile.mkdtemp(prefix="obsex_mig_cfg_")   # que importar app/ no toque datos/ reales
from app.bd import esquema  # noqa: E402
from app.bd.migraciones import MIGRACIONES, m0001_esquema_2_4_1 as m0001  # noqa: E402

ULTIMA = MIGRACIONES[-1].NUMERO   # la versión en la que queda una base al día

ok = fallos = 0
CARPETAS = [os.environ["OBSEX_DATOS"]]


def chequeo(nombre, cond, detalle=""):
    global ok, fallos
    if cond:
        ok += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


# ---------------------------------------------------------------- esquema 2.4.1, congelado (app/db.py:9-51 de 2.4.1)
ESQUEMA_2_4_1 = """
CREATE TABLE IF NOT EXISTS registros (
  id TEXT PRIMARY KEY, creado_cliente TEXT, recibido TEXT NOT NULL, reportante TEXT, texto_tipeado TEXT,
  audio TEXT, audio_tipo TEXT, foto TEXT, foto_tipo TEXT, transcripcion TEXT, transcripcion_limpia TEXT,
  estado TEXT NOT NULL, modo TEXT, modo_stt TEXT, error TEXT, intentos_ia INTEGER DEFAULT 0, ms_total INTEGER,
  respondido INTEGER DEFAULT 0, respuesta_texto TEXT, respuesta_audio TEXT, respuesta_tipo TEXT,
  respuesta_transcripcion TEXT, equipo TEXT
);
CREATE TABLE IF NOT EXISTS observaciones (
  registro_id TEXT NOT NULL, idx INTEGER NOT NULL, datos_ia TEXT NOT NULL, datos_final TEXT NOT NULL,
  estado TEXT NOT NULL, origen TEXT NOT NULL, revisado_en TEXT, revisor TEXT, resuelta_en TEXT,
  PRIMARY KEY (registro_id, idx)
);
CREATE TABLE IF NOT EXISTS equipos (
  codigo TEXT PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT, ubicacion TEXT, creado TEXT
);
"""
# Antes de 2.4: sin registros.equipo ni observaciones.resuelta_en.
ESQUEMA_VIEJO = (ESQUEMA_2_4_1.replace(", equipo TEXT\n", "\n").replace(" resuelta_en TEXT,\n", "\n"))
assert "equipo TEXT" not in ESQUEMA_VIEJO and "resuelta_en" not in ESQUEMA_VIEJO


def carpeta():
    d = tempfile.mkdtemp(prefix="obsex_mig_")
    CARPETAS.append(d)
    return Path(d)


def base_ficticia(esquema_sql, con_columnas_nuevas=True):
    """Base como la dejaría una versión anterior (user_version = 0), con filas ficticias en las tres tablas."""
    d = carpeta()
    ruta = d / "obsex.db"
    c = sqlite3.connect(str(ruta))
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(esquema_sql)
    if con_columnas_nuevas:
        c.execute("INSERT INTO registros (id, recibido, reportante, texto_tipeado, estado, equipo) VALUES (?,?,?,?,?,?)",
                  ("0f0f0f0f-0000-4000-8000-000000000001", "2026-12-09T12:00:00+00:00", "Operador de prueba",
                   "Pérdida de aceite en la bomba P-101.", "listo", "P-101"))
        c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen, resuelta_en) "
                  "VALUES (?,?,?,?,?,?,?)", ("0f0f0f0f-0000-4000-8000-000000000001", 0, '{"resumen": "ia"}',
                                             '{"resumen": "final"}', "aprobada", "ia", "2026-12-09T13:00:00+00:00"))
    else:
        c.execute("INSERT INTO registros (id, recibido, reportante, texto_tipeado, estado) VALUES (?,?,?,?,?)",
                  ("0f0f0f0f-0000-4000-8000-000000000002", "2026-11-01T09:00:00+00:00", "Operador de prueba",
                   "Cable pelado en el tablero.", "listo"))
        c.execute("INSERT INTO observaciones (registro_id, idx, datos_ia, datos_final, estado, origen) VALUES (?,?,?,?,?,?)",
                  ("0f0f0f0f-0000-4000-8000-000000000002", 0, '{"resumen": "ia"}', '{"resumen": "ia"}', "pendiente", "ia"))
    c.execute("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, creado) VALUES (?,?,?,?,?)",
              ("ZZ-900", "Equipo ficticio ZZ-900", "otro", "Banco de pruebas", "2026-11-01T09:00:00+00:00"))
    c.commit()
    c.close()
    return ruta


def filas(ruta, tabla, columnas="*"):
    c = sqlite3.connect(str(ruta))
    try:
        return c.execute(f"SELECT {columnas} FROM {tabla} ORDER BY 1, 2").fetchall()
    finally:
        c.close()


def leer(ruta, sql):
    c = sqlite3.connect(str(ruta))
    try:
        return c.execute(sql).fetchall()
    finally:
        c.close()


def uv(ruta):
    return leer(ruta, "PRAGMA user_version")[0][0]


def foto_esquema(c):
    """Lo que tiene que volver igual después de bajar(): objetos de la base y columnas de cada tabla."""
    objetos = c.execute("SELECT type, name, tbl_name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY 1, 2").fetchall()
    columnas = {n: c.execute(f"PRAGMA table_info({n})").fetchall() for t, n, _ in objetos if t == "table"}
    return [tuple(o) for o in objetos], {k: [tuple(x) for x in v] for k, v in columnas.items()}


COLS_2_4_1 = "id, recibido, reportante, texto_tipeado, estado, equipo"

# ---------------------------------------------------------------- 1. base 2.4.1
print("1. Base 2.4.1 (user_version 0, con datos)")
ruta = base_ficticia(ESQUEMA_2_4_1)
COLS_EQ = "codigo, nombre, tipo, ubicacion, creado"
antes_r, antes_o, antes_e = filas(ruta, "registros", COLS_2_4_1), filas(ruta, "observaciones"), filas(ruta, "equipos", COLS_EQ)
r = esquema.iniciar(ruta)
chequeo(f"queda con user_version = {ULTIMA}", uv(ruta) == ULTIMA, uv(ruta))
chequeo("no pierde ni cambia filas de registros y observaciones",
        filas(ruta, "registros", COLS_2_4_1) == antes_r and filas(ruta, "observaciones") == antes_o)
chequeo("no carga los equipos de ejemplo si ya había equipos", filas(ruta, "equipos", COLS_EQ) == antes_e, filas(ruta, "equipos"))
mig = leer(ruta, "SELECT numero, nombre, sha256, copia, solo_agrega FROM migraciones")
chequeo("una fila por migración en 'migraciones', con número, nombre, hash, copia y solo_agrega",
        len(mig) == ULTIMA and mig[0][0] == 1 and mig[0][1] == "esquema_2_4_1" and len(mig[0][2]) == 64 and mig[0][3] and mig[0][4] == 1, mig)
copia = ruta.parent / (r["copia"] or "no-hay")
chequeo("la copia previa existe en datos/copias/", bool(r["copia"]) and r["copia"].startswith("copias/") and copia.is_file(), r)
if copia.is_file():
    chequeo("la copia pasa integrity_check", leer(copia, "PRAGMA integrity_check")[0][0] == "ok")
    chequeo("la copia tiene las filas originales y user_version = 0",
            filas(copia, "registros", COLS_2_4_1) == antes_r and filas(copia, "observaciones") == antes_o and uv(copia) == 0)
    chequeo("la copia es de antes: no tiene la tabla 'migraciones'",
            not leer(copia, "SELECT 1 FROM sqlite_master WHERE name='migraciones'"))
chequeo("el nombre de la copia dice de qué versión a qué versión", re.search(rf"-v0-a-v{ULTIMA}(-\d+)?\.db$", r["copia"] or "") is not None, r["copia"])

# ---------------------------------------------------------------- 2. base anterior a 2.4
print("2. Base anterior a 2.4 (sin 'equipo' ni 'resuelta_en')")
ruta = base_ficticia(ESQUEMA_VIEJO, con_columnas_nuevas=False)
antes = filas(ruta, "registros", "id, recibido, reportante, texto_tipeado, estado")
esquema.iniciar(ruta)
chequeo("agrega registros.equipo y observaciones.resuelta_en",
        "equipo" in [x[1] for x in leer(ruta, "PRAGMA table_info(registros)")]
        and "resuelta_en" in [x[1] for x in leer(ruta, "PRAGMA table_info(observaciones)")])
chequeo("las columnas nuevas quedan en NULL y no se pierden filas",
        filas(ruta, "registros", "id, recibido, reportante, texto_tipeado, estado") == antes
        and leer(ruta, "SELECT equipo FROM registros") == [(None,)] and leer(ruta, "SELECT resuelta_en FROM observaciones") == [(None,)])
chequeo(f"user_version = {ULTIMA}", uv(ruta) == ULTIMA)

# ---------------------------------------------------------------- 3. base vacía
print("3. Base vacía")
ruta = carpeta() / "obsex.db"
r = esquema.iniciar(ruta)
tablas = {x[0] for x in leer(ruta, "SELECT name FROM sqlite_master WHERE type='table'")}
chequeo("crea las cuatro tablas", {"registros", "observaciones", "equipos", "migraciones"} <= tablas, tablas)
chequeo(f"user_version = {ULTIMA}", uv(ruta) == ULTIMA)
chequeo("carga los cinco equipos y los tres vehículos de ejemplo",
        leer(ruta, "SELECT COALESCE(clase, 'equipo'), COUNT(*) FROM equipos GROUP BY 1 ORDER BY 1") == [("equipo", 5), ("vehiculo", 3)])
chequeo("no hace copia (no había nada que copiar)", r["copia"] == "" and not (ruta.parent / "copias").exists(), r)
chequeo("las filas de 'migraciones' quedan con copia vacía", leer(ruta, "SELECT DISTINCT copia FROM migraciones") == [("",)])

# ---------------------------------------------------------------- 4. segundo arranque
print("4. Segundo arranque")
mig_antes = leer(ruta, "SELECT * FROM migraciones")
r2 = esquema.iniciar(ruta)
chequeo("no aplica nada, no copia y no escribe ninguna fila", r2["aplicadas"] == [] and r2["copia"] == "" and r2["escrituras"] == 0, r2)
chequeo("user_version y 'migraciones' quedan igual", uv(ruta) == ULTIMA and leer(ruta, "SELECT * FROM migraciones") == mig_antes)
chequeo("sigue sin carpeta de copias", not (ruta.parent / "copias").exists())

# ---------------------------------------------------------------- 5. migración que falla
print("5. Migración que falla a propósito")


def _falla_subir(c):
    c.execute("ALTER TABLE registros ADD COLUMN columna_de_prueba TEXT")
    c.execute("CREATE TABLE tabla_de_prueba (x TEXT)")
    raise RuntimeError("falla de prueba")


falla = types.SimpleNamespace(NUMERO=ULTIMA + 1, NOMBRE="falla_de_prueba", SOLO_AGREGA=True, subir=_falla_subir)
ruta = base_ficticia(ESQUEMA_2_4_1)
esquema.iniciar(ruta)
c = esquema.abrir(ruta)
foto_antes, mig_antes = foto_esquema(c), c.execute("SELECT * FROM migraciones").fetchall()
error = None
try:
    esquema.aplicar(c, [*MIGRACIONES, falla])
except esquema.ErrorMigracion as e:
    error = str(e)
chequeo("levanta ErrorMigracion con el número y el nombre", bool(error) and f"{ULTIMA + 1:04d}" in error and "falla_de_prueba" in error, error)
chequeo("la base queda con el esquema anterior (sin la columna ni la tabla)", foto_esquema(c) == foto_antes)
chequeo(f"user_version sigue en {ULTIMA}", esquema.version(c) == ULTIMA)
chequeo("sin fila nueva en 'migraciones'", c.execute("SELECT * FROM migraciones").fetchall() == mig_antes)
chequeo("no queda una transacción abierta", not c.in_transaction)
c.close()
error = None
try:
    esquema.iniciar(ruta, migraciones=[*MIGRACIONES, falla])
except esquema.ErrorMigracion as e:
    error = str(e)
copias = list((ruta.parent / "copias").glob(f"*-v{ULTIMA}-a-v{ULTIMA + 1}*.db"))
chequeo("por iniciar(): también falla, y la copia previa quedó hecha", bool(error) and len(copias) == 1 and uv(ruta) == ULTIMA, (error, copias))

# ---------------------------------------------------------------- 6. bajar()


def _agrega_subir(c):
    c.execute("CREATE TABLE tabla_nueva (id INTEGER PRIMARY KEY, texto TEXT)")
    c.execute("ALTER TABLE registros ADD COLUMN columna_nueva TEXT")


def _agrega_bajar(c):
    c.execute("ALTER TABLE registros DROP COLUMN columna_nueva")
    c.execute("DROP TABLE tabla_nueva")


print("6. bajar()")
agrega = types.SimpleNamespace(NUMERO=ULTIMA + 1, NOMBRE="agrega_de_prueba", SOLO_AGREGA=True, subir=_agrega_subir, bajar=_agrega_bajar)
ruta = base_ficticia(ESQUEMA_2_4_1)
esquema.iniciar(ruta)
c = esquema.abrir(ruta)
foto_antes = foto_esquema(c)
datos_antes = c.execute(f"SELECT {COLS_2_4_1} FROM registros").fetchall()
esquema.aplicar(c, [*MIGRACIONES, agrega])
chequeo("aplicar la migración de prueba la sube una versión", esquema.version(c) == ULTIMA + 1 and foto_esquema(c) != foto_antes)
esquema.bajar(c, ULTIMA, [*MIGRACIONES, agrega])
chequeo("bajar() devuelve el esquema anterior (sqlite_master y columnas)", foto_esquema(c) == foto_antes)
chequeo("user_version vuelve atrás y se borra su fila de 'migraciones'",
        esquema.version(c) == ULTIMA and [x[0] for x in c.execute("SELECT numero FROM migraciones")] == list(range(1, ULTIMA + 1)))
chequeo("los datos siguen", c.execute(f"SELECT {COLS_2_4_1} FROM registros").fetchall() == datos_antes)
error = None
try:
    esquema.bajar(c, 0, [*MIGRACIONES, agrega])
except esquema.ErrorMigracion as e:
    error = str(e)
chequeo("la 0001 no se baja (es el punto de partida)", bool(error) and esquema.version(c) == 1, error)
c.close()

# ---------------------------------------------------------------- 7. base más nueva
print("7. Base migrada por una versión más nueva de ObseX")


def base_nueva(solo_agrega_de_la_3):
    ruta = base_ficticia(ESQUEMA_2_4_1)
    esquema.iniciar(ruta)
    c = sqlite3.connect(str(ruta))
    c.execute("INSERT INTO migraciones VALUES (?, 'futura_a', '2027-01-01T00:00:00+00:00', 'x', '', 1)", (ULTIMA + 1,))
    c.execute("INSERT INTO migraciones VALUES (?, 'futura_b', '2027-01-01T00:00:00+00:00', 'x', '', ?)", (ULTIMA + 2, solo_agrega_de_la_3))
    c.execute(f"PRAGMA user_version = {ULTIMA + 2}")
    c.commit()
    c.close()
    return ruta


ruta = base_nueva(0)
foto_antes = foto_esquema(esquema.abrir(ruta))
mig_antes = leer(ruta, "SELECT * FROM migraciones")
error = None
try:
    esquema.iniciar(ruta)
except esquema.ErrorMigracion as e:
    error = str(e)
chequeo("con una migración desconocida que no solo agrega, no arranca y lo explica",
        bool(error) and f"versión {ULTIMA + 2}" in error and f"conoce hasta la {ULTIMA}" in error and "futura_b" in error, error)
chequeo("y no toca la base", uv(ruta) == ULTIMA + 2 and leer(ruta, "SELECT * FROM migraciones") == mig_antes
        and foto_esquema(esquema.abrir(ruta)) == foto_antes and not list((ruta.parent / "copias").glob(f"*-v{ULTIMA + 2}-*")))
ruta = base_nueva(1)
try:
    r = esquema.iniciar(ruta)
    arranca = r["hasta"] == ULTIMA + 2 and r["aplicadas"] == []
except esquema.ErrorMigracion as e:
    arranca = str(e)
chequeo("si todas las desconocidas solo agregan, arranca sin cambiar nada", arranca is True, arranca)

# ---------------------------------------------------------------- 8. lista de migraciones
print("8. Lista de migraciones")
numeros = [m.NUMERO for m in MIGRACIONES]
chequeo("números consecutivos desde 1", numeros == list(range(1, len(MIGRACIONES) + 1)), numeros)
nombres_ok = all(Path(m.__file__).stem == f"m{m.NUMERO:04d}_{m.NOMBRE}" for m in MIGRACIONES)
chequeo("cada número y nombre coinciden con el nombre del archivo", nombres_ok, [Path(m.__file__).stem for m in MIGRACIONES])
archivos = sorted(p.stem for p in (RAIZ / "app" / "bd" / "migraciones").glob("m[0-9][0-9][0-9][0-9]_*.py"))
chequeo("todo archivo de migración está en la lista", archivos == [Path(m.__file__).stem for m in MIGRACIONES], archivos)
chequeo("toda migración SOLO_AGREGA (salvo la 0001, punto de partida) tiene bajar()",
        all(callable(getattr(m, "bajar", None)) for m in MIGRACIONES if m.SOLO_AGREGA and m.NUMERO > 1))
texto = "\n".join(Path(m.__file__).read_text(encoding="utf-8") for m in MIGRACIONES)
chequeo("ninguna migración usa executescript ni hace COMMIT por su cuenta",
        "executescript" not in texto and not re.search(r"\bCOMMIT\b|\.commit\(", texto))

# ---------------------------------------------------------------- 9. hash
print("9. Hash de la migración")
lf = Path(m0001.__file__).read_bytes().replace(b"\r\n", b"\n")
crlf = lf.replace(b"\n", b"\r\n")
chequeo("el sha256 es el mismo con finales de línea LF o CRLF", esquema.sha256_texto(lf) == esquema.sha256_texto(crlf))
ruta = carpeta() / "obsex.db"
esquema.iniciar(ruta)
chequeo("el hash guardado es el del archivo con LF", leer(ruta, "SELECT sha256 FROM migraciones WHERE numero=1") == [(esquema.sha256_texto(lf),)])

# ---------------------------------------------------------------- 9b. flota (0002)
print("9b. Flota (0002)")
from app.bd.migraciones import m0002_flota as m0002  # noqa: E402
ruta = base_ficticia(ESQUEMA_2_4_1)
esquema.iniciar(ruta)
cols = {x[1] for x in leer(ruta, "PRAGMA table_info(equipos)")}
chequeo("suma a equipos las columnas de la flota", {n for n, _ in m0002.COLUMNAS} <= cols, cols)
chequeo("el equipo que ya estaba queda como equipo (clase NULL) y en servicio",
        leer(ruta, "SELECT clase, fuera_servicio FROM equipos WHERE codigo='ZZ-900'") == [(None, None)])
c = esquema.abrir(ruta)
esquema.bajar(c, 1)
chequeo("bajar la 0002 deja la tabla equipos como en 2.4.1",
        [x[1] for x in c.execute("PRAGMA table_info(equipos)")] == ["codigo", "nombre", "tipo", "ubicacion", "creado"])
c.close()

# ---------------------------------------------------------------- 10. lo que usa app/main.py
print("10. Lo que usa app/main.py")


def sentencias(sql):
    sin_comentarios = re.sub(r"--[^\n]*", "", sql)
    return [re.sub(r"\s+", " ", s).strip() for s in sin_comentarios.split(";") if s.strip()]


chequeo("la 0001 crea las mismas tablas que el esquema 2.4.1 congelado en esta prueba (una instalación nueva queda igual)",
        sentencias(ESQUEMA_2_4_1) == [s for t in m0001.TABLAS for s in sentencias(t)])
r = esquema.iniciar()
chequeo("esquema.iniciar() sin ruta, como lo llama app/main.py, migra la base de OBSEX_DATOS",
        r["hasta"] == ULTIMA and (Path(os.environ["OBSEX_DATOS"]) / "obsex.db").is_file(), r)

for d in CARPETAS:
    shutil.rmtree(d, ignore_errors=True)
print(f"\n{ok} chequeos bien, {fallos} con falla")
sys.exit(1 if fallos else 0)

"""SQLite: un archivo, sin servidor aparte. Una conexión por operación."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

ESQUEMA = """
CREATE TABLE IF NOT EXISTS registros (
  id TEXT PRIMARY KEY,
  creado_cliente TEXT,
  recibido TEXT NOT NULL,
  reportante TEXT,
  texto_tipeado TEXT,
  audio TEXT, audio_tipo TEXT,
  foto TEXT, foto_tipo TEXT,
  transcripcion TEXT,
  transcripcion_limpia TEXT,
  estado TEXT NOT NULL,          -- recibido | procesando | listo | a_mano
  modo TEXT,                     -- real | simulado (de la estructuración)
  modo_stt TEXT,                 -- real | simulado | sin_audio
  error TEXT,
  intentos_ia INTEGER DEFAULT 0,
  ms_total INTEGER,
  respondido INTEGER DEFAULT 0,
  respuesta_texto TEXT,
  respuesta_audio TEXT, respuesta_tipo TEXT,
  respuesta_transcripcion TEXT,
  equipo TEXT                    -- código del equipo leído del QR (o elegido en la lista), si hubo
);
CREATE TABLE IF NOT EXISTS observaciones (
  registro_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  datos_ia TEXT NOT NULL,
  datos_final TEXT NOT NULL,
  estado TEXT NOT NULL,          -- pendiente | aprobada | corregida | descartada
  origen TEXT NOT NULL,          -- ia | manual
  revisado_en TEXT,
  revisor TEXT,
  resuelta_en TEXT,              -- cuándo el revisor la marcó como resuelta (NULL = abierta)
  PRIMARY KEY (registro_id, idx)
);
CREATE TABLE IF NOT EXISTS equipos (
  codigo TEXT PRIMARY KEY,       -- lo que lleva el QR, en mayúsculas (P-101)
  nombre TEXT NOT NULL,
  tipo TEXT,                     -- bomba_centrifuga | compresor | tanque | tablero | otro
  ubicacion TEXT,
  creado TEXT
);
"""

# Equipos inventados para la demostración. No corresponden a ninguna instalación real.
EQUIPOS_DEMO = [
    ("P-101", "Bomba centrífuga de transferencia P-101", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("P-102", "Bomba centrífuga de reserva P-102", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("C-201", "Compresor de aire C-201", "compresor", "Planta de demostración, playa de servicios"),
    ("TK-301", "Tanque de agua de proceso TK-301", "tanque", "Planta de demostración, playa de tanques"),
    ("TE-401", "Tablero eléctrico TE-401", "tablero", "Planta de demostración, sala eléctrica"),
]


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def conexion():
    c = sqlite3.connect(str(config.datos_dir() / "obsex.db"), timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def _columnas(c, tabla):
    return {f["name"] for f in c.execute(f"PRAGMA table_info({tabla})").fetchall()}


def iniciar():
    with conexion() as c:
        c.executescript(ESQUEMA)
        # bases creadas con una versión anterior: se agregan las columnas nuevas sin perder nada
        if "equipo" not in _columnas(c, "registros"):
            c.execute("ALTER TABLE registros ADD COLUMN equipo TEXT")
        if "resuelta_en" not in _columnas(c, "observaciones"):
            c.execute("ALTER TABLE observaciones ADD COLUMN resuelta_en TEXT")
        if c.execute("SELECT COUNT(*) FROM equipos").fetchone()[0] == 0:
            c.executemany("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, creado) VALUES (?,?,?,?,?)",
                          [(*e, ahora()) for e in EQUIPOS_DEMO])


def jl(texto):
    return json.loads(texto) if texto else None


def jd(obj):
    return json.dumps(obj, ensure_ascii=False)

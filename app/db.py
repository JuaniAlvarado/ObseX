"""Compatibilidad mientras se parte app/main.py (ADR 0009): lo de la base vive ahora en `app/bd/`.

Este archivo se borra en el paso de ADR 0009 que cambia `app/main.py` para llamar a `bd.esquema.iniciar()` y a
`bd.conexion` directamente. Hasta entonces, `db.conexion`, `db.ahora`, `db.jd`, `db.jl` y `db.iniciar()` siguen andando igual.
"""
from .bd import esquema as _esquema
from .bd.conexion import ahora, conexion, jd, jl  # noqa: F401
from .bd.equipos import EQUIPOS_DEMO  # noqa: F401

# Copia del esquema de 2.4.1 SOLO para `docs/contratos/comprobar.py`, que lo lee de este archivo como texto (sin importarlo).
# La fuente es la migración 0001 (`app/bd/migraciones/m0001_esquema_2_4_1.py`); `tests/prueba_migraciones.py` comprueba
# que digan lo mismo. Se borra con este archivo, cuando comprobar.py pase a leer la migración.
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


def iniciar():
    """Deja la base al día con las migraciones numeradas (ADR 0010)."""
    return _esquema.iniciar()

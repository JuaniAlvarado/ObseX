"""0001: lleva cualquier base anterior (todas llegan con user_version = 0) al esquema de 2.4.1.

En una base vacía crea todo; en una 2.4.1 no cambia nada salvo user_version y la tabla `migraciones`; en una más vieja
agrega las columnas `registros.equipo` y `observaciones.resuelta_en`. Es el punto de partida: no tiene `bajar()`.
Congelada: no se edita después de fusionada (ADR 0010)."""

NUMERO = 1
NOMBRE = "esquema_2_4_1"
SOLO_AGREGA = True   # solo crea tablas y columnas que admiten NULL: 2.4.1 puede seguir abriendo la base

TABLAS = (
    """CREATE TABLE IF NOT EXISTS registros (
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
)""",
    """CREATE TABLE IF NOT EXISTS observaciones (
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
)""",
    """CREATE TABLE IF NOT EXISTS equipos (
  codigo TEXT PRIMARY KEY,       -- lo que lleva el QR, en mayúsculas (P-101)
  nombre TEXT NOT NULL,
  tipo TEXT,                     -- bomba_centrifuga | compresor | tanque | tablero | otro
  ubicacion TEXT,
  creado TEXT
)""",
)

MIGRACIONES = """CREATE TABLE IF NOT EXISTS migraciones (
  numero INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  aplicada_en TEXT NOT NULL,     -- UTC
  sha256 TEXT NOT NULL,          -- del archivo de la migración, con finales de línea LF
  copia TEXT,                    -- copia hecha antes de migrar, relativa a la carpeta de datos ('' si no hubo)
  solo_agrega INTEGER NOT NULL   -- 1: una versión anterior de ObseX puede seguir abriendo la base
)"""


def _columnas(c, tabla):
    return {f[1] for f in c.execute(f"PRAGMA table_info({tabla})").fetchall()}


def subir(c):
    for sql in TABLAS:
        c.execute(sql)
    # bases creadas con una versión anterior a 2.4: se agregan las columnas sin perder nada
    if "equipo" not in _columnas(c, "registros"):
        c.execute("ALTER TABLE registros ADD COLUMN equipo TEXT")
    if "resuelta_en" not in _columnas(c, "observaciones"):
        c.execute("ALTER TABLE observaciones ADD COLUMN resuelta_en TEXT")
    c.execute(MIGRACIONES)

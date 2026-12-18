"""Conexión a SQLite: un archivo, sin servidor aparte, una conexión por operación (antes en app/db.py)."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from .. import config


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ruta_base():
    return config.datos_dir() / "obsex.db"


@contextmanager
def conexion():
    c = sqlite3.connect(str(ruta_base()), timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def jl(texto):
    return json.loads(texto) if texto else None


def jd(obj):
    return json.dumps(obj, ensure_ascii=False)

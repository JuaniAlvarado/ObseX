"""Tabla de equipos y vehículos (los activos que se identifican por QR): consultas y activos de ejemplo.

Un vehículo es una fila con clase 'vehiculo' y la patente como código (migración 0002). Cada función recibe la conexión `c`.
"""

# Equipos inventados para la demostración (regla 7). No corresponden a ninguna instalación real.
EQUIPOS_DEMO = [
    ("P-101", "Bomba centrífuga de transferencia P-101", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("P-102", "Bomba centrífuga de reserva P-102", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("C-201", "Compresor de aire C-201", "compresor", "Planta de demostración, playa de servicios"),
    ("TK-301", "Tanque de agua de proceso TK-301", "tanque", "Planta de demostración, playa de tanques"),
    ("TE-401", "Tablero eléctrico TE-401", "tablero", "Planta de demostración, sala eléctrica"),
]

# Vehículos inventados (regla 7): patentes con la serie ZZ, que no está emitida, y modelos genéricos sin marca real.
# (patente, nombre, tipo, base, modelo, año, km)
VEHICULOS_DEMO = [
    ("ZZ901AA", "Camioneta 4x4 doble cabina (interno 12)", "camioneta", "Base de demostración", "Camioneta 4x4 doble cabina", 2022, 84200),
    ("ZZ902AA", "Camión con hidrogrúa (interno 21)", "camion", "Base de demostración", "Camión con hidrogrúa", 2019, 231500),
    ("ZZ903AA", "Utilitario de mantenimiento (interno 30)", "utilitario", "Base de demostración", "Furgón utilitario", 2023, 15800),
]

CAMPOS = ("codigo", "nombre", "tipo", "ubicacion", "clase", "marca", "modelo", "anio", "km", "responsable",
          "revision_vence", "seguro_vence", "service_vence", "fuera_servicio")


def _como_dict(f):
    claves = f.keys()
    d = {k: (f[k] if k in claves else None) for k in CAMPOS}
    d["clase"] = d["clase"] or "equipo"
    d["fuera_servicio"] = bool(d["fuera_servicio"])
    return d


def uno(c, codigo):
    """El activo como dict, o None si el código no está cargado."""
    if not codigo:
        return None
    f = c.execute("SELECT * FROM equipos WHERE codigo=?", (codigo,)).fetchone()
    return _como_dict(f) if f else None


def listar(c, clase=None):
    filas = [_como_dict(f) for f in c.execute("SELECT * FROM equipos ORDER BY codigo").fetchall()]
    return [f for f in filas if f["clase"] == clase] if clase else filas


def contar(c):
    return c.execute("SELECT COUNT(*) FROM equipos").fetchone()[0]


def guardar(c, datos, creado):
    """Alta o corrección: si el código ya existe, cambia todo menos la fecha de alta. `datos` trae las claves de CAMPOS."""
    cols = [k for k in CAMPOS]
    valores = [datos.get(k) for k in cols]
    valores[cols.index("fuera_servicio")] = 1 if datos.get("fuera_servicio") else 0
    c.execute(f"INSERT INTO equipos ({', '.join(cols)}, creado) VALUES ({', '.join('?' * len(cols))}, ?) "
              f"ON CONFLICT(codigo) DO UPDATE SET {', '.join(f'{k}=excluded.{k}' for k in cols if k != 'codigo')}",
              (*valores, creado))


def borrar(c, codigo):
    """Da de baja el activo. Los registros que lo nombran quedan como estaban (con el código)."""
    return c.execute("DELETE FROM equipos WHERE codigo=?", (codigo,)).rowcount

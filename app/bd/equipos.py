"""Tabla de equipos (los que se identifican por QR): consultas y equipos de ejemplo. Cada función recibe la conexión `c`."""

# Equipos inventados para la demostración (regla 7). No corresponden a ninguna instalación real.
EQUIPOS_DEMO = [
    ("P-101", "Bomba centrífuga de transferencia P-101", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("P-102", "Bomba centrífuga de reserva P-102", "bomba_centrifuga", "Planta de demostración, sala de bombas"),
    ("C-201", "Compresor de aire C-201", "compresor", "Planta de demostración, playa de servicios"),
    ("TK-301", "Tanque de agua de proceso TK-301", "tanque", "Planta de demostración, playa de tanques"),
    ("TE-401", "Tablero eléctrico TE-401", "tablero", "Planta de demostración, sala eléctrica"),
]


def _como_dict(f):
    return {"codigo": f["codigo"], "nombre": f["nombre"], "tipo": f["tipo"], "ubicacion": f["ubicacion"]}


def uno(c, codigo):
    """El equipo como dict, o None si el código no está cargado."""
    if not codigo:
        return None
    f = c.execute("SELECT * FROM equipos WHERE codigo=?", (codigo,)).fetchone()
    return _como_dict(f) if f else None


def listar(c):
    return [_como_dict(f) for f in c.execute("SELECT * FROM equipos ORDER BY codigo").fetchall()]


def contar(c):
    return c.execute("SELECT COUNT(*) FROM equipos").fetchone()[0]


def guardar(c, codigo, nombre, tipo, ubicacion, creado):
    """Alta o corrección: si el código ya existe, cambian el nombre, el tipo y la ubicación (la fecha de alta queda)."""
    c.execute("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, creado) VALUES (?,?,?,?,?) "
              "ON CONFLICT(codigo) DO UPDATE SET nombre=excluded.nombre, tipo=excluded.tipo, ubicacion=excluded.ubicacion",
              (codigo, nombre, tipo, ubicacion, creado))

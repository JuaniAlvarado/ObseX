"""0002: la flota. Suma a `equipos` lo que hace falta para gestionar vehículos (y saber si un equipo está fuera de servicio).

Un vehículo es una fila más de `equipos` con clase 'vehiculo' y la patente como código: así reusa el QR, el informe
público y el vínculo con cada registro (`registros.equipo`). Las filas que ya existían quedan como equipos (clase NULL).
Solo agrega columnas que admiten NULL: una versión anterior de ObseX puede seguir abriendo la base.
Congelada: no se edita después de fusionada (ADR 0010)."""

NUMERO = 2
NOMBRE = "flota"
SOLO_AGREGA = True

COLUMNAS = (
    ("clase", "TEXT"),            # equipo | vehiculo (NULL = equipo)
    ("marca", "TEXT"),
    ("modelo", "TEXT"),
    ("anio", "INTEGER"),
    ("km", "INTEGER"),            # odómetro u horómetro, la última lectura cargada
    ("responsable", "TEXT"),      # a cargo del vehículo o del equipo; no sale en el informe público
    ("revision_vence", "TEXT"),   # VTV o RTO, AAAA-MM-DD
    ("seguro_vence", "TEXT"),     # AAAA-MM-DD
    ("service_vence", "TEXT"),    # AAAA-MM-DD
    ("fuera_servicio", "INTEGER"),  # 1 = no se usa hasta repararlo (lo decide una persona)
)


def _columnas(c):
    return {f[1] for f in c.execute("PRAGMA table_info(equipos)").fetchall()}


def subir(c):
    existentes = _columnas(c)
    for nombre, tipo in COLUMNAS:
        if nombre not in existentes:
            c.execute(f"ALTER TABLE equipos ADD COLUMN {nombre} {tipo}")


def bajar(c):
    existentes = _columnas(c)
    for nombre, _ in reversed(COLUMNAS):
        if nombre in existentes:
            c.execute(f"ALTER TABLE equipos DROP COLUMN {nombre}")

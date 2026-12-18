"""Lista explícita y ordenada de migraciones (ADR 0010). El número lo da el orden de fusión: si dos ramas crean la misma,
la que se fusiona segunda la renumera. Una migración ya fusionada no se edita: se escribe otra."""
from . import m0001_esquema_2_4_1, m0002_flota

MIGRACIONES = [
    m0001_esquema_2_4_1,
    m0002_flota,
]

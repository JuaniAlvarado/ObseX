"""Migraciones numeradas de SQLite (ADR 0010). Reemplaza al viejo `db.iniciar()`.

- `PRAGMA user_version` es el número de la última migración aplicada; la tabla `migraciones` es el registro.
- Antes de migrar una base con datos se hace una copia con `Connection.backup()` en `datos/copias/` y se comprueba con
  `PRAGMA integrity_check`. Si la copia falla, no se migra.
- Cada migración corre en su propia transacción (`BEGIN IMMEDIATE` explícito, sin `executescript`): se aplica entera o no se
  aplica, y `user_version` se escribe dentro de la misma transacción.
- `bajar()` es para pruebas y desarrollo, solo para migraciones `SOLO_AGREGA`; en producción nunca corre sola.
"""
import hashlib
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from .conexion import ahora, ruta_base
from .equipos import EQUIPOS_DEMO, VEHICULOS_DEMO
from .migraciones import MIGRACIONES


class ErrorMigracion(Exception):
    pass


def abrir(ruta):
    """Conexión en modo autocommit: las transacciones las abre y cierra este módulo, no Python."""
    c = sqlite3.connect(str(ruta), timeout=15, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


def version(c):
    return c.execute("PRAGMA user_version").fetchone()[0]


def sha256_texto(datos: bytes):
    """Hash del texto de una migración con los finales de línea pasados a LF: en Windows el checkout los convierte a CRLF
    y la misma migración tiene que dar el mismo hash en cada computadora."""
    return hashlib.sha256(datos.replace(b"\r\n", b"\n")).hexdigest()


def sha256_de(migracion):
    archivo = getattr(migracion, "__file__", None)
    return sha256_texto(Path(archivo).read_bytes()) if archivo else ""


def _hay_tablas(c):
    return c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0] > 0


def _hay_tabla(c, nombre):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nombre,)).fetchone() is not None


def copiar(c, carpeta_datos, desde, hasta):
    """Copia de la base antes de migrar. Devuelve el nombre relativo a la carpeta de datos. Si la copia no pasa
    `integrity_check`, levanta ErrorMigracion y no se migra."""
    carpeta = Path(carpeta_datos) / "copias"
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"obsex-{datetime.now():%Y%m%d-%H%M%S}-v{desde}-a-v{hasta}.db"
    destino = carpeta / nombre
    n = 1
    while destino.exists():   # dos arranques en el mismo segundo
        n += 1
        destino = carpeta / nombre.replace(".db", f"-{n}.db")
    try:
        d = sqlite3.connect(str(destino))
        try:
            c.backup(d)
            estado = d.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            d.close()
    except sqlite3.Error as e:
        raise ErrorMigracion(f"No se pudo hacer la copia previa ({destino}): {e}. No se migró la base.") from e
    if estado != "ok":
        raise ErrorMigracion(f"La copia previa ({destino}) no pasó integrity_check ({estado}). No se migró la base.")
    return str(destino.relative_to(Path(carpeta_datos))).replace("\\", "/")


def aplicar(c, migraciones, copia=""):
    """Aplica en orden las migraciones cuyo número es mayor que `user_version`. Cada una en su transacción; ante un error,
    ROLLBACK y ErrorMigracion con el número y el nombre: la base queda en la versión anterior, intacta."""
    aplicadas = []
    for m in migraciones:
        if version(c) >= m.NUMERO:
            continue
        c.execute("BEGIN IMMEDIATE")
        try:
            v = version(c)                       # por si otro proceso ya la aplicó mientras esperábamos el bloqueo
            if v >= m.NUMERO:
                c.execute("ROLLBACK")
                continue
            if v != m.NUMERO - 1:
                raise ErrorMigracion(f"la base está en la versión {v} y falta la migración {v + 1}")
            m.subir(c)
            c.execute("INSERT INTO migraciones (numero, nombre, aplicada_en, sha256, copia, solo_agrega) VALUES (?,?,?,?,?,?)",
                      (m.NUMERO, m.NOMBRE, ahora(), sha256_de(m), copia or "", 1 if m.SOLO_AGREGA else 0))
            c.execute(f"PRAGMA user_version = {int(m.NUMERO)}")
            c.execute("COMMIT")
        except BaseException as e:
            if c.in_transaction:
                c.execute("ROLLBACK")
            if isinstance(e, ErrorMigracion) and str(e).startswith("Falló la migración"):
                raise
            raise ErrorMigracion(f"Falló la migración {m.NUMERO:04d} ({m.NOMBRE}): {e}. La base quedó como estaba.") from e
        aplicadas.append(m.NUMERO)
    return aplicadas


def bajar(c, hasta, migraciones=MIGRACIONES):
    """Deshace, de la última hacia atrás, las migraciones con número mayor que `hasta`. Solo para pruebas y desarrollo:
    cada una tiene que ser SOLO_AGREGA y tener `bajar()`. Cada paso en su transacción."""
    por_numero = {m.NUMERO: m for m in migraciones}
    while version(c) > hasta:
        v = version(c)
        m = por_numero.get(v)
        if m is None or not m.SOLO_AGREGA or not callable(getattr(m, "bajar", None)):
            raise ErrorMigracion(f"La migración {v} no se puede bajar (no es SOLO_AGREGA o no tiene bajar()).")
        c.execute("BEGIN IMMEDIATE")
        try:
            m.bajar(c)
            c.execute("DELETE FROM migraciones WHERE numero=?", (v,))
            c.execute(f"PRAGMA user_version = {int(v) - 1}")
            c.execute("COMMIT")
        except BaseException as e:
            if c.in_transaction:
                c.execute("ROLLBACK")
            raise ErrorMigracion(f"Falló bajar la migración {v:04d} ({m.NOMBRE}): {e}. La base quedó como estaba.") from e


def _base_mas_nueva(c, v, ultima):
    """La base la migró una versión más nueva de ObseX. Se abre solo si todas las migraciones que no conocemos solo agregan."""
    if not _hay_tabla(c, "migraciones"):
        raise ErrorMigracion(f"La base está en la versión {v} y esta versión de ObseX conoce hasta la {ultima}. "
                             "No se abre para no dañarla: instalá la versión de ObseX que la creó.")
    desconocidas = c.execute("SELECT numero, nombre, solo_agrega FROM migraciones WHERE numero > ? ORDER BY numero",
                             (ultima,)).fetchall()
    numeros = {f["numero"] for f in desconocidas}
    faltan = set(range(ultima + 1, v + 1)) - numeros
    no_seguras = [f"{f['numero']:04d} {f['nombre']}" for f in desconocidas if not f["solo_agrega"]]
    if faltan or no_seguras:
        detalle = ", ".join(no_seguras) or "sin registro de " + ", ".join(str(n) for n in sorted(faltan))
        raise ErrorMigracion(f"La base está en la versión {v} y esta versión de ObseX conoce hasta la {ultima}; "
                             f"hay cambios que esta versión no sabe leer ({detalle}). "
                             "No se abre para no dañarla: instalá la versión de ObseX que la creó.")
    print(f"ObseX: la base está en la versión {v} (esta versión conoce hasta la {ultima}); las migraciones nuevas solo "
          "agregan, así que se abre igual.", file=sys.stderr)


def _avisar_hashes(c, migraciones):
    if not _hay_tabla(c, "migraciones"):
        return
    guardados = {f["numero"]: f["sha256"] for f in c.execute("SELECT numero, sha256 FROM migraciones").fetchall()}
    for m in migraciones:
        if m.NUMERO in guardados and guardados[m.NUMERO] and sha256_de(m) and guardados[m.NUMERO] != sha256_de(m):
            print(f"ObseX: aviso: la migración {m.NUMERO:04d} ({m.NOMBRE}) cambió después de aplicarse "
                  "(no se vuelve a correr).", file=sys.stderr)


def _cargar_demo(c):
    """Los equipos y vehículos de ejemplo no son una migración: se cargan después de migrar, solo si la tabla está vacía."""
    if c.execute("SELECT COUNT(*) FROM equipos").fetchone()[0]:
        return 0
    c.execute("BEGIN IMMEDIATE")
    try:
        if c.execute("SELECT COUNT(*) FROM equipos").fetchone()[0] == 0:
            c.executemany("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, creado) VALUES (?,?,?,?,?)",
                          [(*e, ahora()) for e in EQUIPOS_DEMO])
            if "clase" in {f[1] for f in c.execute("PRAGMA table_info(equipos)").fetchall()}:
                c.executemany("INSERT INTO equipos (codigo, nombre, tipo, ubicacion, modelo, anio, km, clase, fuera_servicio, creado) "
                              "VALUES (?,?,?,?,?,?,?,'vehiculo',0,?)", [(*v, ahora()) for v in VEHICULOS_DEMO])
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    return len(EQUIPOS_DEMO) + len(VEHICULOS_DEMO)


def iniciar(ruta=None, migraciones=MIGRACIONES, cargar_demo=True):
    """Deja la base al día. Devuelve un resumen: desde, hasta, copia, aplicadas y escrituras (filas cambiadas)."""
    ruta = Path(ruta) if ruta else ruta_base()
    ultima = migraciones[-1].NUMERO
    c = abrir(ruta)
    try:
        desde = version(c)
        copia = ""
        aplicadas = []
        if desde > ultima:
            _base_mas_nueva(c, desde, ultima)
        elif desde < ultima:
            if _hay_tablas(c):
                copia = copiar(c, ruta.parent, desde, ultima)
            aplicadas = aplicar(c, migraciones, copia)
        else:
            _avisar_hashes(c, migraciones)
        # Los ejemplos van solo en una base que arranca de cero (versión 0). Desde que existe la baja de activos, la tabla
        # puede quedar vacía a propósito: si se cargaran "cuando está vacía", volverían a aparecer en cada arranque.
        if cargar_demo and desde == 0:
            _cargar_demo(c)
        return {"desde": desde, "hasta": version(c), "copia": copia, "aplicadas": aplicadas, "escrituras": c.total_changes}
    finally:
        c.close()

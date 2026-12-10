# 0010. Migraciones numeradas en SQLite, con copia previa

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004)
- **Origen:** hito H4 de `docs/propuestas/enterprise/roadmap.md` (líneas 99-108) y decisión técnica 1 del mismo documento
  ("migraciones propias con `user_version`"); `docs/propuestas/arquitectura.md`, punto 6 del diagnóstico y paso 5 del plan
- **Relacionado:** ADR 0001 (sin dependencias nuevas), ADR 0003 (sin señal primero), ADR 0009 (estructura de `app/bd/`)

## Contexto

- Hoy la base se prepara en `app/db.py:83-93`, al importar `app/main.py` (línea 39): `executescript` con `CREATE TABLE IF NOT
  EXISTS` (líneas 9-51), dos `ALTER TABLE … ADD COLUMN` si falta la columna (`equipo` y `resuelta_en`, líneas 87-90) y, si la
  tabla `equipos` está vacía, los cinco equipos de ejemplo (`EQUIPOS_DEMO`, líneas 54-60 y 91-93). No hay número de versión de
  esquema: `grep user_version` en `app/` y `tests/` no encuentra nada, así que **toda base existente tiene `user_version = 0`**.
- Las conexiones usan el modo por defecto de `sqlite3` (`app/db.py:69`, `isolation_level=''`): Python abre la transacción solo
  antes de un `INSERT`, `UPDATE` o `DELETE`, no antes de un `CREATE` o `ALTER`, y `executescript` hace `COMMIT` antes de
  empezar. Por eso, con el código de hoy, un `ALTER` que falla a mitad de camino puede dejar la base con la mitad de los cambios.
- La base está en modo WAL (`app/db.py:71`). Audios y fotos son archivos aparte en `datos/audios/` y `datos/fotos/`: la base
  solo tiene texto y es chica.
- Lo que viene necesita tablas nuevas y cambios de datos: H6 (`usuarios`, `sesiones`, `dispositivos`, migraciones 0002 y 0003),
  H7 (`versiones_ficha` con carga inicial desde `datos_ia` y `datos_final`, y `auditoria`, 0004 y 0005), H11 CAPA y H14.
  El patrón "si falta la columna, agregarla" no alcanza para cargas de datos ni para tablas con triggers.
- Restricciones: sin dependencias (regla 8, decisión 8 confirmada por el dueño); Python 3.10 o más (`CLAUDE.md`); un proceso
  por instalación (ADR 0005); el paquete de Windows lleva su propio Python.

**Verificado en esta sesión** (Python 3.14.6 con SQLite 3.50.4 del entorno del proyecto, en una carpeta temporal, sin tocar
código ni `datos/`): con `isolation_level=None` y `BEGIN IMMEDIATE`, un `ROLLBACK` deshace un `ALTER TABLE ADD COLUMN` y el
`PRAGMA user_version` escrito dentro de la transacción; `Connection.backup()` de una base en WAL copia las filas y el
`user_version`, y la copia pasa `PRAGMA integrity_check`; `ALTER TABLE DROP COLUMN` funciona. **No verificado:** las mismas
pruebas con Python 3.10 y con el `runtime/` del paquete de Windows (`DROP COLUMN` necesita SQLite 3.35 o más).

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Propias con `user_version` (recomendada)** | Un archivo Python por migración, una lista ordenada, `PRAGMA user_version` como número aplicado, tabla `migraciones` como registro, copia con `backup()` antes de migrar. | Unas 120 líneas más la prueba (estimación, sin medir). | Código propio para algo delicado: un error puede dañar la base. Lo mitigan la copia previa y la prueba con una base 2.4.1. | Ninguna. |
| **B. Alembic con SQLAlchemy** | La herramienta estándar de migraciones en Python. | Aprender y adoptar un ORM o, al menos, su motor. | Rompe la regla 8 (dos paquetes y los suyos); SQLite y Alembic necesitan el modo "batch" para casi todo cambio de tabla. | `alembic`, `sqlalchemy` (**excepción a la regla 8**, que el dueño descartó para este plan). |
| **C. Seguir con "si falta, agregar"** | Sumar más `if` en `iniciar()`. | Cero hoy. | No sirve para cargas de datos (H7) ni deja saber en qué versión está una base; cada `if` corre en cada arranque para siempre. | Ninguna. |

## Recomendación

**A.** El detalle:

### Formato de los archivos

```
app/bd/
├── esquema.py                    iniciar(), aplicar(c, migraciones), bajar(c, hasta), lista MIGRACIONES
└── migraciones/
    ├── __init__.py               MIGRACIONES = [m0001_esquema_2_4_1, …]   (lista explícita, en orden)
    └── m0001_esquema_2_4_1.py
```

Cada migración es un módulo con:

```python
NUMERO = 1                    # igual al número del nombre del archivo
NOMBRE = "esquema_2_4_1"
SOLO_AGREGA = True            # solo crea tablas, índices o columnas que admiten NULL o tienen DEFAULT

def subir(c):                 # recibe una conexión dentro de una transacción abierta; no hace COMMIT ni executescript
    ...

def bajar(c):                 # solo si SOLO_AGREGA; deja el esquema como estaba antes de subir()
    ...
```

- **Lista explícita y no búsqueda de archivos:** el orden queda a la vista en una revisión y no depende de cómo empaquete
  el `.zip`. Una prueba verifica que los números vayan de 1 en 1, sin huecos, y que coincidan con el nombre del archivo.
- **Python y no `.sql`:** la 0001 necesita lógica (agregar una columna solo si falta) y las de H7 cargan datos.
- **Sin `executescript`:** hace `COMMIT` por su cuenta y rompería la transacción. Cada sentencia va con `c.execute`.
- **El número lo da el orden de fusión.** Si dos ramas crean la 0002, la que se fusiona segunda la renumera antes de entrar.
  Una migración ya fusionada en `main` no se edita: se escribe otra.

### La migración 0001

Lleva **cualquier** base anterior al esquema de 2.4.1, porque todas llegan con `user_version = 0` y no se sabe de qué versión
son: `CREATE TABLE IF NOT EXISTS` de las tres tablas tal como están en `app/db.py:9-51` y los dos `ADD COLUMN` condicionales
de `app/db.py:87-90`. En una base vacía crea todo; en una 2.4.1 no cambia nada salvo `user_version`; en una más vieja agrega
las columnas. No tiene `bajar()` (es el punto de partida).

Los equipos de ejemplo **no** son una migración: `iniciar()` los sigue cargando después de migrar, solo si la tabla está
vacía, como hoy (`app/db.py:91-93`). Así el comportamiento no cambia y la regla 7 (datos ficticios) sigue en un solo lugar.

### Cómo corre `iniciar()`

1. Abre una conexión con `isolation_level=None` (Python no abre transacciones solo; las abre el código).
2. Lee `PRAGMA user_version`. Si es igual al último número de la lista, sigue (caso de todos los días: cero escrituras).
3. Si es **mayor** que el último conocido, la base la migró una versión más nueva de ObseX. Mira en la tabla `migraciones`
   las que no conoce: si **todas** son `solo_agrega = 1`, arranca y deja un aviso en el registro (es la garantía 3 de abajo);
   si alguna no lo es, **no arranca** y deja en el registro qué versión de base encontró y cuál conoce. Los celulares no
   pierden nada mientras tanto: guardan y reintentan (ADR 0003).
4. Si hay migraciones pendientes y la base ya tenía tablas, hace la **copia**: `Connection.backup()` a
   `datos/copias/obsex-AAAAMMDD-HHMMSS-v{desde}-a-v{hasta}.db`, y `PRAGMA integrity_check` sobre la copia. Si la copia falla o
   no da `ok`, **no migra y no arranca**. En una base recién creada no hay nada que copiar.
5. Por cada migración pendiente, en orden: `BEGIN IMMEDIATE`; vuelve a leer `user_version` (por si otro proceso ya la aplicó);
   `subir(c)`; inserta la fila en `migraciones`; `PRAGMA user_version = N`; `COMMIT`. Ante cualquier error, `ROLLBACK` y el
   error sale hacia arriba con el número y el nombre de la migración: la base queda en `N-1`, intacta.
6. Carga los equipos de ejemplo si la tabla está vacía.

La tabla `migraciones(numero, nombre, aplicada_en, sha256, copia, solo_agrega)` la crea la propia 0001. Suma una columna a
las cinco de la hoja de ruta, `solo_agrega`, para que una versión anterior sepa si puede abrir la base (punto 3):

- `aplicada_en`: fecha en UTC, con `bd.conexion.ahora()`.
- `sha256`: del texto del archivo de la migración **con los finales de línea pasados a `\n`** antes de calcularlo. Este
  repositorio convierte LF a CRLF al hacer checkout en Windows: sin normalizar, la misma migración daría otro hash en cada PC.
  Si al arrancar un hash no coincide con el del archivo, se deja un aviso en el registro; no se frena (la migración ya está
  aplicada y no se vuelve a correr).
- `copia`: nombre del archivo de copia relativo a la carpeta de datos, o vacío si no hubo copia.

### Qué quiere decir "reversible" en la práctica

Tres garantías distintas, de la más fuerte a la más débil:

1. **Atómica.** Cada migración se aplica entera o no se aplica: base y `user_version` quedan como estaban. Es la única
   garantía automática.
2. **La copia previa es la vuelta atrás de verdad.** Si después de migrar algo anda mal, se cierra ObseX, se reemplaza
   `datos/obsex.db` por la copia y se vuelve a instalar la versión anterior. Se pierde lo que entró después de migrar; por eso
   las migraciones que no son `SOLO_AGREGA` necesitan la aprobación de una persona y una línea en el CHANGELOG que lo diga.
   Restaurar es a mano en H4; automatizarlo y probarlo una vez por versión es parte de H8 ("copias con prueba de restauración").
3. **Compatibilidad hacia atrás de las que solo agregan.** Una migración `SOLO_AGREGA` deja una base que la versión anterior
   del programa puede seguir usando: 2.4.1 no mira `user_version`, usa `CREATE TABLE IF NOT EXISTS` y escribe solo en sus
   columnas. Por eso una columna nueva **nunca** es `NOT NULL` sin `DEFAULT` (un `INSERT` viejo fallaría). Esto permite volver
   a la versión anterior **sin restaurar** y sin perder lo cargado, mientras todas las migraciones intermedias solo agreguen
   (punto 3 de `iniciar()`). Si alguna intermedia no es `SOLO_AGREGA`, la versión anterior no arranca y la vuelta atrás es
   restaurar la copia.

`bajar()` **no** es una vuelta atrás para producción: es para las pruebas y para desarrollo, y existe solo en las migraciones
`SOLO_AGREGA` (borra lo que la migración creó). En producción nunca corre sola. Necesita SQLite 3.35 o más para `DROP COLUMN`;
si el SQLite del paquete es más viejo, `bajar()` de una columna falla con un mensaje claro en vez de reconstruir la tabla.

## Consecuencias

- **A favor:** cada base sabe en qué versión está; las migraciones de H6, H7 y siguientes tienen un lugar y una forma; una falla
  a mitad de una migración deja la base como estaba; siempre hay una copia anterior al cambio; sin dependencias nuevas.
- **En contra:** código propio que hay que mantener; la primera vez que arranque la versión con este código sobre una base 2.4.1
  va a crear una copia y la tabla `migraciones` (es nuevo y visible en la carpeta de datos: documentarlo en `docs/GUIA.md`,
  sección 6, y en `docs/ESTADO.md`). Las copias se acumulan en `datos/copias/`: son chicas, pero la retención es de H8.
- **Pendiente:** sacar `iniciar()` del momento de importar `app/main.py` (hoy línea 39) a un `lifespan` de FastAPI, con su
  prueba, fuera de H4; restauración asistida y probada (H8); decidir cuántas copias se guardan (H8).

## Qué la haría cambiar

- Pasar a PostgreSQL (plan 3.2): las migraciones se reescriben con la herramienta que se elija en ese ADR.
- Que una migración de datos tarde minutos sobre una base real: hacerla por partes y fuera del arranque.
- Que el SQLite del `runtime/` de Windows sea anterior a 3.35: `bajar()` de columnas no se ofrece, o se reconstruye la tabla.

## Dónde se ve en el código

- Hoy: `app/db.py:9-51` (esquema), `app/db.py:67-76` (conexión y WAL), `app/db.py:79-93` (columnas que faltan y equipos de
  ejemplo), `app/main.py:39` (se llama al importar).
- Después de H4: `app/bd/esquema.py`, `app/bd/migraciones/`.

## Cómo se verifica

`tests/prueba_migraciones.py`, sin servidor, con `unittest` o la función `chequeo` de las demás pruebas, en una carpeta
temporal y con datos ficticios (regla 7). La escribe arquitectura o backend-ia en el paso 2 de ADR 0009 y la revisa
calidad-pruebas (dueño de `tests/`); se suma a `python -m tests`.

1. **Base 2.4.1:** la prueba crea la base con una copia **congelada dentro de la prueba** del `ESQUEMA` de `app/db.py:9-51`
   (no lo importa: el código va a cambiar), con algunas filas en las tres tablas. Después de `iniciar()`: `user_version = 1`,
   mismas filas con los mismos valores, una fila en `migraciones` y el archivo de copia existe, pasa `integrity_check` y tiene
   las filas originales con `user_version = 0`. No se guarda ningún `.db` en el repositorio.
2. **Base anterior a 2.4** (sin `equipo` ni `resuelta_en`): queda con las dos columnas en NULL y sin perder filas.
3. **Base vacía:** crea todo, `user_version = 1`, cinco equipos de ejemplo, sin copia.
4. **Segundo arranque:** no hace copia, no escribe, `user_version` sigue igual.
5. **Migración que falla:** se le pasa a `aplicar()` una lista con una migración de prueba que agrega una columna y después
   levanta una excepción. La base queda con el esquema anterior, el mismo `user_version` y sin fila nueva en `migraciones`.
6. **`bajar()`:** con una migración de prueba `SOLO_AGREGA` (una tabla y una columna), `aplicar` y después `bajar` dejan el
   esquema igual al de antes (se compara la salida de `sqlite_master` y `PRAGMA table_info`).
7. **Base más nueva:** con `user_version` mayor que el último conocido y una migración desconocida con `solo_agrega = 0`,
   `iniciar()` falla con el mensaje esperado y no toca la base; si todas las desconocidas tienen `solo_agrega = 1`, arranca.
8. **Lista de migraciones:** números consecutivos desde 1, iguales al nombre del archivo; toda migración con `SOLO_AGREGA` tiene `bajar()`.
9. **Hash:** el `sha256` guardado no cambia si el archivo tiene finales de línea CRLF o LF.

Y, como en todo paso de ADR 0009, `python -m tests` entero en verde: las pruebas de API e interfaz arrancan siempre con una
carpeta de datos vacía, así que también prueban el camino de la base nueva.

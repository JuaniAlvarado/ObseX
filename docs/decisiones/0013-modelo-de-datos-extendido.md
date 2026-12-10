# 0013. Modelo de datos extendido: sitio, sincronización, CAPA, traspaso y recurrencia

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004)
- **Origen:** Ola 1 del plan enterprise (pedido del director, 10/12/2026); hitos H5, H11, H13 y H14 de
  `docs/propuestas/enterprise/roadmap.md`; decisiones confirmadas 1 (CAPA acotado) y 7 (plazos de ejemplo)
- **Relacionado:** ADR 0010 (forma de las migraciones), ADR 0012 (subidas y aclaraciones), ADR 0014 (aclaraciones de un toque),
  contratos `docs/contratos/capa.schema.json` y `docs/contratos/traspaso.schema.json`. **La auditoría no está acá:** la diseña
  seguridad-datos (H7, `docs/contratos/seguridad/`); las tablas de este ADR no escriben en ella por su cuenta, lo hacen los
  servicios con la función que defina ese diseño.

## Contexto

- El esquema de hoy son tres tablas, `registros`, `observaciones` y `equipos` (`app/db.py:9-51`), más dos columnas que se
  agregan si faltan (`app/db.py:87-90`). No hay número de versión de esquema.
- ADR 0010 (Propuesta) define cómo se escribe una migración: un módulo con `NUMERO`, `NOMBRE`, `SOLO_AGREGA`, `subir(c)` y
  `bajar(c)`, sin `executescript`, dentro de una transacción. Este ADR da el contenido de cada una en SQL; en la Ola 2 cada
  bloque se pasa a un módulo con un `c.execute` por sentencia.
- Lo que hay que guardar y hoy no tiene lugar:
  - **Sitio:** una instalación sirve a un sitio; más adelante, a varios. La columna tiene que existir antes de que haya datos de
    dos sitios, aunque el aislamiento (filtrar por sitio en cada consulta y en cada permiso) se active después.
  - **Sincronización (ADR 0012):** el estado de cada subida reanudable y cada aclaración con su propio id.
  - **CAPA acotado (H11):** acciones que nacen de una observación, con plazo de ejemplo rotulado, y cierre con evidencia
    "antes" y "después".
  - **Traspaso de turno (H13):** la lista de lo abierto que se entrega, el borrador opcional de la IA y la confirmación.
  - **Recurrencia por equipo QR (H14):** el maestro ampliado de equipos y el registro de cuándo se detectó una recurrencia,
    para no avisar dos veces.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Tablas propias, todas `SOLO_AGREGA` (recomendada)** | Tablas nuevas y columnas con `DEFAULT` o que admiten NULL; reglas con `CHECK` y un trigger | Cinco migraciones chicas | `CHECK` y triggers no protegen contra quien edita el archivo (lo mismo que dice H7) | Ninguna |
| **B. Una columna JSON por registro** | CAPA, traspaso y recurrencia dentro de `registros` como JSON | Menos tablas | Consultas por estado y vencimiento imposibles de indexar; el traspaso cruza registros | Ninguna |
| **C. Esperar a PostgreSQL (3.2)** | Diseñar recién con la base nueva | Cero hoy | Frena H11, H13 y H14 | `psycopg` (**excepción**, descartada para este plan) |

## Recomendación

**A.** Cinco migraciones, todas `SOLO_AGREGA` (ADR 0010, garantía 3: la versión anterior del programa sigue abriendo la base).

**Números:** los da el orden de fusión (ADR 0010). El roadmap tenía reservados 0007 para H11, 0009 para H13 y 0010 para H14;
`sitio` y `sincronizacion` no tenían número. Lo único que importa es el orden relativo de esta tabla: `sitio` va antes que
cualquier migración que cree una tabla con columna `sitio`.

| Orden | Nombre | Hito | Crea | Solo agrega |
|---|---|---|---|---|
| 1 | `sitio` | Ola 2 (antes de H11) | `sitios`; `registros.sitio`, `equipos.sitio` | sí |
| 2 | `sincronizacion` | H5 (lado servidor) y H15 | `subidas`, `aclaraciones`; `registros.huella`, `version_app`, `adjuntos_esperados`, `plazo_adjuntos`, `chips`, `hora_declarada` | sí |
| 3 | `capa` | H11 | `plazos_riesgo`, `acciones`, `evidencias`; trigger de cierre | sí |
| 4 | `traspasos` | H13 | `traspasos`, `traspaso_items` | sí |
| 5 | `activos_y_recurrencia` | H14 | columnas del maestro en `equipos`; `parametros`, `recurrencias` | sí |

Las cinco se probaron en esta sesión (ver "Cómo se verifica"): `subir` sobre el esquema de hoy y después `bajar` deja el
esquema igual al de antes.

**Claves foráneas:** se declaran porque documentan la relación, pero SQLite solo las hace cumplir con `PRAGMA foreign_keys=ON`
en cada conexión, y hoy no está (`app/db.py:67-76`). Encenderlo es una decisión de H4 con su prueba; mientras tanto, los
servicios verifican que la observación exista antes de insertar.

### Migración 1: `sitio`

El valor por defecto `'principal'` hace que todo lo de hoy quede en un sitio sin tocar ninguna fila. `observaciones` no lleva
columna: hereda el sitio de su registro. **El aislamiento no se activa acá:** ninguna consulta filtra por sitio todavía.

```sql
-- subir sitio
CREATE TABLE sitios (
  id TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  creado TEXT NOT NULL
);
INSERT INTO sitios (id, nombre, creado) VALUES ('principal', 'Sitio principal', '2026-12-10T00:00:00+00:00');
ALTER TABLE registros ADD COLUMN sitio TEXT NOT NULL DEFAULT 'principal';
ALTER TABLE equipos ADD COLUMN sitio TEXT NOT NULL DEFAULT 'principal';
CREATE INDEX registros_sitio_recibido ON registros (sitio, recibido);
```

```sql
-- bajar sitio
DROP INDEX registros_sitio_recibido;
ALTER TABLE equipos DROP COLUMN sitio;
ALTER TABLE registros DROP COLUMN sitio;
DROP TABLE sitios;
```

(En el módulo, la fecha del `INSERT` sale de `ahora()`; acá va fija para que el bloque se pueda probar tal cual.)

Límite que queda escrito: `equipos.codigo` es clave primaria global. Con varios sitios, dos plantas no pueden tener un
`P-101` cada una. Cambiar la clave a `(sitio, codigo)` obliga a reconstruir la tabla (no es `SOLO_AGREGA`): va con el
aislamiento, en su propio ADR.

### Migración 2: `sincronizacion`

Para ADR 0012 y para H15. Las columnas `respondido` y `respuesta_*` de `registros` se quedan: las respuestas de antes se
siguen leyendo de ahí y las nuevas van a `aclaraciones` (no se copian datos, por eso es `SOLO_AGREGA`).

```sql
-- subir sincronizacion
CREATE TABLE subidas (
  dueno_id TEXT NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('audio', 'foto')),
  total INTEGER NOT NULL CHECK (total >= 0),
  recibidos INTEGER NOT NULL DEFAULT 0 CHECK (recibidos >= 0 AND recibidos <= total),
  sha256 TEXT NOT NULL,
  mime TEXT,
  completo INTEGER NOT NULL DEFAULT 0 CHECK (completo IN (0, 1)),
  creado TEXT NOT NULL,
  actualizado TEXT NOT NULL,
  PRIMARY KEY (dueno_id, tipo)
);
CREATE TABLE aclaraciones (
  id TEXT PRIMARY KEY,
  registro_id TEXT NOT NULL REFERENCES registros (id),
  pregunta_id TEXT,
  pregunta TEXT,
  opcion TEXT,
  texto TEXT,
  audio TEXT,
  audio_tipo TEXT,
  transcripcion TEXT,
  huella TEXT,
  creado_cliente TEXT,
  recibido TEXT NOT NULL,
  aplicada INTEGER NOT NULL DEFAULT 0 CHECK (aplicada IN (0, 1)),
  motivo_no_aplicada TEXT,
  sitio TEXT NOT NULL DEFAULT 'principal'
);
CREATE INDEX aclaraciones_registro ON aclaraciones (registro_id);
ALTER TABLE registros ADD COLUMN huella TEXT;
ALTER TABLE registros ADD COLUMN version_app TEXT;
ALTER TABLE registros ADD COLUMN adjuntos_esperados TEXT;
ALTER TABLE registros ADD COLUMN plazo_adjuntos TEXT;
ALTER TABLE registros ADD COLUMN chips TEXT;
ALTER TABLE registros ADD COLUMN hora_declarada TEXT;
```

```sql
-- bajar sincronizacion
ALTER TABLE registros DROP COLUMN hora_declarada;
ALTER TABLE registros DROP COLUMN chips;
ALTER TABLE registros DROP COLUMN plazo_adjuntos;
ALTER TABLE registros DROP COLUMN adjuntos_esperados;
ALTER TABLE registros DROP COLUMN version_app;
ALTER TABLE registros DROP COLUMN huella;
DROP INDEX aclaraciones_registro;
DROP TABLE aclaraciones;
DROP TABLE subidas;
```

- `adjuntos_esperados` y `chips` son JSON (como `datos_ia` hoy). `hora_declarada` es la que eligió el operador en la captura
  (H15), en ISO 8601; no es la hora de captura (`creado_cliente`) ni la de recepción (`recibido`).
- `subidas.dueno_id` es el id de un registro o de una aclaración (ADR 0012, sección 1).

### Migración 3: `capa`

CAPA acotado (decisión confirmada 1): una acción **siempre** nace de una observación, que tiene que estar aprobada o corregida
(lo verifica el servicio: crear sobre una pendiente da 409, H11). Los plazos son de ejemplo (decisión confirmada 7): la tabla
trae el rótulo y la acción **copia** plazo y rótulo al crearse, para que cambiar la tabla no cambie acciones ya creadas.

```sql
-- subir capa
CREATE TABLE plazos_riesgo (
  nivel TEXT PRIMARY KEY CHECK (nivel IN ('critico', 'alto', 'medio', 'bajo')),
  horas INTEGER NOT NULL CHECK (horas > 0),
  rotulo TEXT NOT NULL DEFAULT 'ejemplo',
  actualizado TEXT NOT NULL,
  actualizado_por TEXT
);
INSERT INTO plazos_riesgo (nivel, horas, rotulo, actualizado) VALUES
  ('critico', 24, 'ejemplo', '2026-12-10T00:00:00+00:00'),
  ('alto', 72, 'ejemplo', '2026-12-10T00:00:00+00:00'),
  ('medio', 336, 'ejemplo', '2026-12-10T00:00:00+00:00'),
  ('bajo', 720, 'ejemplo', '2026-12-10T00:00:00+00:00');
CREATE TABLE acciones (
  id TEXT PRIMARY KEY,
  registro_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  sitio TEXT NOT NULL DEFAULT 'principal',
  descripcion TEXT NOT NULL,
  responsable TEXT NOT NULL,
  nivel TEXT NOT NULL CHECK (nivel IN ('critico', 'alto', 'medio', 'bajo')),
  plazo_horas INTEGER NOT NULL CHECK (plazo_horas > 0),
  plazo_rotulo TEXT NOT NULL,
  vence_en TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'abierta'
    CHECK (estado IN ('abierta', 'en_curso', 'cierre_propuesto', 'verificada', 'rechazada', 'anulada')),
  creada_por TEXT NOT NULL,
  creada_en TEXT NOT NULL,
  cierre_propuesto_por TEXT,
  cierre_propuesto_en TEXT,
  cierre_nota TEXT,
  verificada_por TEXT,
  verificada_en TEXT,
  motivo TEXT,
  modificado_en TEXT NOT NULL,
  FOREIGN KEY (registro_id, idx) REFERENCES observaciones (registro_id, idx),
  CHECK (verificada_por IS NULL OR cierre_propuesto_por IS NULL OR verificada_por <> cierre_propuesto_por),
  CHECK (estado <> 'verificada' OR verificada_por IS NOT NULL),
  CHECK (estado NOT IN ('rechazada', 'anulada') OR motivo IS NOT NULL)
);
CREATE INDEX acciones_observacion ON acciones (registro_id, idx);
CREATE INDEX acciones_estado_vence ON acciones (sitio, estado, vence_en);
CREATE TABLE evidencias (
  id TEXT PRIMARY KEY,
  accion_id TEXT NOT NULL REFERENCES acciones (id),
  momento TEXT NOT NULL CHECK (momento IN ('antes', 'despues')),
  origen TEXT NOT NULL CHECK (origen IN ('subida', 'foto_del_registro')),
  archivo TEXT NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('jpg', 'png', 'webp')),
  bytes INTEGER NOT NULL CHECK (bytes > 0),
  sha256 TEXT NOT NULL,
  subida_por TEXT NOT NULL,
  subida_en TEXT NOT NULL,
  nota TEXT
);
CREATE INDEX evidencias_accion ON evidencias (accion_id, momento);
CREATE TRIGGER acciones_cierre_con_evidencia
BEFORE UPDATE OF estado ON acciones
WHEN NEW.estado = 'cierre_propuesto'
  AND NOT EXISTS (SELECT 1 FROM evidencias WHERE accion_id = NEW.id AND momento = 'despues')
BEGIN
  SELECT RAISE(ABORT, 'cierre sin evidencia despues');
END;
```

```sql
-- bajar capa
DROP TRIGGER acciones_cierre_con_evidencia;
DROP INDEX evidencias_accion;
DROP TABLE evidencias;
DROP INDEX acciones_estado_vence;
DROP INDEX acciones_observacion;
DROP TABLE acciones;
DROP TABLE plazos_riesgo;
```

- **Transiciones** (las hace cumplir `app/servicios/acciones.py`, con 409 ante una no permitida, como H7):
  `abierta → en_curso | anulada`; `en_curso → cierre_propuesto | anulada`; `cierre_propuesto → verificada | rechazada`;
  `rechazada → en_curso`. `verificada` y `anulada` son finales. Nada pasa a `verificada` sin un pedido de una persona (regla 2);
  el reloj solo marca vencidas para H12, no cambia el estado.
- **"Antes y después":** "antes" puede ser la foto del registro (`origen = 'foto_del_registro'`, sin copiar el archivo) o una
  subida; "después" es siempre una subida. El tipo sale de los bytes y se guarda el `sha256` (lo mismo que S1 hizo con la
  foto del registro). El trigger impide proponer el cierre sin al menos una evidencia "después"; el servicio además contesta
  422 con un mensaje claro (H11).
- Quien propuso el cierre no puede verificarlo (`CHECK`). Que el Administrador no verifique (decisión confirmada 5) es una
  regla de permisos de H6, no de la tabla.
- Lo que pasó con cada acción (quién, cuándo, de qué estado a cuál) va a la auditoría de seguridad-datos.

### Migración 4: `traspasos`

La lista es **determinística**: la arma el servidor con lo aprobado sin resolver y las acciones abiertas del sitio (H13). El
borrador de la IA es opcional, queda rotulado con modo y modelo (regla 1), solo puede citar ids que estén en `traspaso_items`
(un id inventado se descarta) y sin confirmar sigue `borrador` (regla 2).

```sql
-- subir traspasos
CREATE TABLE traspasos (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL DEFAULT 'principal',
  turno_saliente TEXT NOT NULL,
  turno_entrante TEXT,
  desde TEXT NOT NULL,
  hasta TEXT NOT NULL,
  estado TEXT NOT NULL DEFAULT 'borrador' CHECK (estado IN ('borrador', 'confirmado', 'anulado')),
  creado_por TEXT NOT NULL,
  creado_en TEXT NOT NULL,
  borrador_ia TEXT,
  borrador_modo TEXT CHECK (borrador_modo IS NULL OR borrador_modo IN ('real', 'simulado')),
  borrador_modelo TEXT,
  texto_final TEXT,
  confirmado_por TEXT,
  confirmado_en TEXT,
  recibido_por TEXT,
  recibido_en TEXT,
  CHECK (estado <> 'confirmado' OR (confirmado_por IS NOT NULL AND confirmado_en IS NOT NULL)),
  CHECK (borrador_ia IS NULL OR borrador_modo IS NOT NULL)
);
CREATE INDEX traspasos_sitio_creado ON traspasos (sitio, creado_en);
CREATE TABLE traspaso_items (
  traspaso_id TEXT NOT NULL REFERENCES traspasos (id),
  registro_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  accion_id TEXT REFERENCES acciones (id),
  orden INTEGER NOT NULL,
  nota TEXT,
  PRIMARY KEY (traspaso_id, registro_id, idx),
  FOREIGN KEY (registro_id, idx) REFERENCES observaciones (registro_id, idx)
);
```

```sql
-- bajar traspasos
DROP TABLE traspaso_items;
DROP INDEX traspasos_sitio_creado;
DROP TABLE traspasos;
```

### Migración 5: `activos_y_recurrencia`

El maestro ampliado de H14 y lo necesario para la recurrencia. **La recurrencia se calcula al leer** (fichas aprobadas o
corregidas del mismo equipo en la ventana, separando las simuladas, regla 1); la tabla `recurrencias` solo guarda cuándo se
**detectó** una que pasó el umbral, para que el aviso salga una vez y una persona la revise. Ventana y umbral son de ejemplo,
como los plazos.

```sql
-- subir activos_y_recurrencia
ALTER TABLE equipos ADD COLUMN estado TEXT NOT NULL DEFAULT 'activo'
  CHECK (estado IN ('activo', 'fuera_servicio', 'baja'));
ALTER TABLE equipos ADD COLUMN codigo_externo TEXT;
ALTER TABLE equipos ADD COLUMN sistema_externo TEXT;
ALTER TABLE equipos ADD COLUMN tipo_objeto TEXT CHECK (tipo_objeto IS NULL OR tipo_objeto IN ('equipo', 'ubicacion_tecnica'));
ALTER TABLE equipos ADD COLUMN padre TEXT;
ALTER TABLE equipos ADD COLUMN clase_iso14224 TEXT;
CREATE INDEX registros_equipo_recibido ON registros (equipo, recibido);
CREATE TABLE parametros (
  clave TEXT PRIMARY KEY,
  valor TEXT NOT NULL,
  rotulo TEXT NOT NULL DEFAULT 'ejemplo',
  actualizado TEXT NOT NULL,
  actualizado_por TEXT
);
INSERT INTO parametros (clave, valor, rotulo, actualizado) VALUES
  ('recurrencia.ventana_dias', '30', 'ejemplo', '2026-12-10T00:00:00+00:00'),
  ('recurrencia.umbral', '3', 'ejemplo', '2026-12-10T00:00:00+00:00');
CREATE TABLE recurrencias (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL DEFAULT 'principal',
  equipo TEXT NOT NULL,
  agrupacion TEXT NOT NULL,
  ventana_desde TEXT NOT NULL,
  ventana_hasta TEXT NOT NULL,
  n INTEGER NOT NULL CHECK (n > 0),
  n_simuladas INTEGER NOT NULL DEFAULT 0,
  observaciones TEXT NOT NULL,
  umbral INTEGER NOT NULL,
  umbral_rotulo TEXT NOT NULL,
  detectada_en TEXT NOT NULL,
  revisada_por TEXT,
  revisada_en TEXT,
  accion_id TEXT REFERENCES acciones (id),
  UNIQUE (sitio, equipo, agrupacion, ventana_hasta)
);
```

```sql
-- bajar activos_y_recurrencia
DROP TABLE recurrencias;
DROP TABLE parametros;
DROP INDEX registros_equipo_recibido;
ALTER TABLE equipos DROP COLUMN clase_iso14224;
ALTER TABLE equipos DROP COLUMN padre;
ALTER TABLE equipos DROP COLUMN tipo_objeto;
ALTER TABLE equipos DROP COLUMN sistema_externo;
ALTER TABLE equipos DROP COLUMN codigo_externo;
ALTER TABLE equipos DROP COLUMN estado;
```

- `agrupacion` es `equipo` (todo lo del equipo) o el `tipo_condicion` de la ficha; `observaciones` es la lista JSON de ids
  `"{registro_id}:{idx}"` que se contaron. `n` cuenta solo las reales; `n_simuladas` se informa aparte.
- La `UNIQUE` hace que correr la detección dos veces no cree dos filas (idempotente, como H12).
- Un equipo en `baja` sigue aceptando registros por QR (regla 4, "hecho cuando" de H14).

## Consecuencias

- **A favor:** todo lo nuevo tiene lugar sin tocar filas existentes; la versión anterior sigue abriendo la base; el sitio
  existe antes de que haya datos de dos plantas; las reglas que más importan (quien cierra no verifica, cierre con evidencia,
  confirmado con persona) están también en la base, no solo en el código.
- **En contra:** las migraciones tienen `DROP COLUMN` en `bajar` (SQLite 3.35 o más, ADR 0010); los `CHECK` y el trigger se
  saltean editando el archivo; `equipos.codigo` sigue siendo global.
- **Pendiente:** encender `foreign_keys` (H4); aislamiento por sitio y clave `(sitio, codigo)` (ADR propio); que la auditoría de
  seguridad-datos cubra acciones, evidencias, traspasos y recurrencias.

## Qué la haría cambiar

- Pasar a PostgreSQL (3.2): mismas tablas, otra herramienta de migración.
- Que el cliente quiera CAPA fuera de una observación: es la suite EHS que la decisión confirmada 1 descartó.
- Que la recurrencia calculada al leer sea lenta con la base real del piloto: guardar el conteo por día.

## Dónde se ve en el código

- Hoy: `app/db.py:9-51` (esquema), `app/db.py:79-93` (columnas que faltan).
- Con la Ola 2: `app/bd/migraciones/m000N_sitio.py` y siguientes (ADR 0010); servicios `app/servicios/acciones.py`,
  `traspasos.py`, `recurrencia.py` y `subidas.py` (ADR 0009).

## Cómo se verifica

- **Ya, en esta propuesta:** `python docs/contratos/comprobar.py` toma los bloques `-- subir` y `-- bajar` de este archivo, crea
  una base temporal con el esquema de hoy (`app.db.ESQUEMA`), aplica las cinco migraciones en orden dentro de transacciones,
  prueba los `CHECK` y el trigger con filas ficticias, aplica los `bajar` en orden inverso y verifica que `sqlite_master` y
  `PRAGMA table_info` queden como antes.
- **En la Ola 2:** `tests/prueba_migraciones.py` (ADR 0010) con estos mismos casos sobre los módulos reales; `prueba_api.py`
  con los "hecho cuando" de H11, H13 y H14.

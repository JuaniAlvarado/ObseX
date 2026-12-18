# 0013. Modelo de datos extendido: sitio, usuarios, auditoría, sincronización, CAPA, traspaso y recurrencia

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004)
- **Origen:** Ola 1 del plan enterprise (pedido del director, 10/12/2026); hitos H5, H11, H13 y H14 de
  `docs/propuestas/enterprise/roadmap.md`; decisiones confirmadas 1 (CAPA acotado) y 7 (plazos de ejemplo)
- **Relacionado:** ADR 0010 (forma de las migraciones), ADR 0012 (subidas y aclaraciones), ADR 0014 (aclaraciones de un toque),
  ADR 0016 (roles, permisos y sitios) y ADR 0017 (auditoría), ambos de seguridad-datos; contratos `docs/contratos/capa.schema.json`,
  `docs/contratos/traspaso.schema.json` y `docs/contratos/seguridad/evento_auditoria.schema.json`
- **Conciliación (10/12/2026):** la primera versión de este ADR dejaba la auditoría afuera. Ahora suma las tablas que piden los
  ADR 0016 y 0017 (`usuarios`, `usuarios_sitios`, `dispositivos`, `versiones_ficha`, `auditoria`), fija el orden único de las
  migraciones de la Ola 2 y resuelve los choques en la sección "Choques con los ADR 0016 y 0017". **Qué** se audita y **cómo**
  se calcula la cadena sigue siendo de seguridad-datos (ADR 0017); acá están la tabla y sus triggers.
- **Cambio del cierre de la IA proactiva (10/12/2026; aprobado por el dueño el 10/12/2026):** la recurrencia de H14 deja de
  contar "fichas del mismo equipo" y cuenta **condiciones de la misma clave** (sitio, objeto y falla en 30 días), con la misma
  definición que el ADR 0020; cambia la migración 0012 (`observaciones.serie`, `recurrencias` por serie). Ver "Recurrencia: una
  sola definición" en la sección de 0012. La aprobación es la decisión 8 del pedido "Ola 1 · Expansión de campo", que
  transmitió el director. El resto de este ADR sigue como fue aceptado.
- **Capacidades de campo (10/12/2026, Propuesta en el [ADR 0025](0025-capacidades-de-campo.md)):** la tabla del orden único
  reserva 0015 a 0019 para el estado crítico de equipo, las observaciones positivas, la ronda, la identidad por sitio y los
  planos, y corre las de la IA proactiva (ADR 0020 a 0022, en Propuesta) a 0020-0024, para que las de campo no dependan de
  ellas. Las migraciones 0001 a 0014 no cambian. La alineación del mismo día suma la 0025 (`uso_ia`, ADR 0024).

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
  - **Usuarios, sitios y dispositivos (H6, ADR 0016):** personas con rol, activas o no, con sus sitios; credencial de dispositivo.
  - **Versiones de la ficha y auditoría (H7, ADR 0017):** el texto completo de cada versión de la ficha y la cadena de eventos de
    solo agregado, con triggers que abortan `UPDATE` y `DELETE`.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Tablas propias, todas `SOLO_AGREGA` (recomendada)** | Tablas nuevas y columnas con `DEFAULT` o que admiten NULL; reglas con `CHECK` y un trigger | Ocho migraciones chicas escritas acá, cinco que escriben sus dueños y la 0001 del ADR 0010 | `CHECK` y triggers no protegen contra quien edita el archivo (lo mismo que dice H7) | Ninguna |
| **B. Una columna JSON por registro** | CAPA, traspaso y recurrencia dentro de `registros` como JSON | Menos tablas | Consultas por estado y vencimiento imposibles de indexar; el traspaso cruza registros | Ninguna |
| **C. Esperar a PostgreSQL (3.2)** | Diseñar recién con la base nueva | Cero hoy | Frena H11, H13 y H14 | `psycopg` (**excepción**, descartada para este plan) |

## Recomendación

**A.** Catorce migraciones en la Ola 2 (ocho escritas en este ADR), todas `SOLO_AGREGA` (ADR 0010, garantía 3: la versión anterior del programa sigue abriendo la base).

### Orden único de las migraciones de la Ola 2

Este orden **reemplaza** los números que reservaba el roadmap (H6 0002-0003, H7 0004-0005, H9 0006, H11 0007, H12 0008,
H13 0009, H14 0010, H21 0011-0012). Sigue el orden de los hitos en el roadmap y respeta las dependencias de la última columna.

| N.º | Nombre | Hito | Escribe el SQL | Crea | Depende de |
|---|---|---|---|---|---|
| 0001 | `esquema_2_4_1` | H4 | arquitectura (ADR 0010) | las tres tablas de hoy y la tabla `migraciones` | — |
| 0002 | `sitio` | Ola 2 | arquitectura (acá) | `sitios` (con `principal` y `sin_sitio`); `registros.sitio`, `equipos.sitio` | 0001 |
| 0003 | `sincronizacion` | H5 (servidor) y H15 | arquitectura (acá) | `subidas`, `aclaraciones`; columnas de captura en `registros` | 0002 |
| 0004 | `usuarios_y_dispositivos` | H6 | arquitectura (acá), revisa seguridad-datos | `usuarios`, `usuarios_sitios`, `dispositivos`; firma del registro y rol del revisor | 0002 |
| 0005 | `sesiones_y_credenciales` | H6 | **seguridad-datos** | `sesiones`, `intentos_fallidos`, `codigos_alta`, `uso_diario` (roadmap, H6) | 0004 |
| 0006 | `versiones_ficha` | H7 | arquitectura (acá), revisa seguridad-datos | `versiones_ficha` con carga inicial; trigger contra `UPDATE` | 0001 |
| 0007 | `auditoria` | H7 | arquitectura (acá), revisa seguridad-datos | `auditoria` y sus tres triggers | 0002 |
| 0008 | `trabajos_ia` | H9 | **backend-ia** | `trabajos_ia`, `registros.stt_keyterms` (roadmap, H9) | 0001 |
| 0009 | `capa` | H11 | arquitectura (acá) | `plazos_riesgo`, `acciones`, `evidencias`; trigger de cierre | 0002, 0004 |
| 0010 | `avisos` | H12 | arquitectura ([ADR 0027](0027-integraciones-y-avisos.md)) | `turnos`, `reglas_aviso`, `avisos` y `sitios.desfase_min`: el escalamiento que solo avisa (antes `escalamientos`) | 0002, 0004, 0009 |
| 0011 | `traspasos` | H13 | arquitectura (acá) | `traspasos`, `traspaso_items` | 0009 |
| 0012 | `activos_y_recurrencia` | H14 | arquitectura (acá) | columnas del maestro en `equipos`; `parametros`, `recurrencias` | 0009 |
| 0013 | `integracion_salida` | H21 | arquitectura ([ADR 0027](0027-integraciones-y-avisos.md)) | `destinos`, `eventos` (el outbox, antes `envios`), `entregas`, `entrega_intentos`, `vinculos_externos`, `observaciones.modificado_en` | 0002, 0004, 0007, 0010 |
| 0014 | `claves_integracion` | H21 | **seguridad-datos** | claves por integración con hash, alcance y revocación (roadmap, H21) | 0004 |
| 0015 | `estado_equipo` | H32 | arquitectura ([ADR 0025](0025-capacidades-de-campo.md)) | `estados_equipo`: historial de solo agregado | 0002, 0004; convive con `equipos.estado` (0012) sin usarlo |
| 0016 | `positiva` | H33 | arquitectura ([ADR 0025](0025-capacidades-de-campo.md)) | `observaciones.positiva`, `positiva_por`; triggers contra CAPA | 0009, 0012 (H14); el campo de la ficha v2 (H10) |
| 0017 | `rondas` | H34 | arquitectura ([ADR 0025](0025-capacidades-de-campo.md)) | `rondas`, `ronda_items` (con `secuencia`), `registros.ronda_id` | 0002, 0004; la cola v2 del celular (H5) |
| 0018 | `identidad_por_sitio` | H35 | **seguridad-datos** (reservada en el [ADR 0025](0025-capacidades-de-campo.md)) | política por sitio, custodia y revelación por dos personas | 0004, 0007, 0017; H6, H7 y el abogado |
| 0019 | `planos` | H36 | arquitectura, al llegar a H36 (reservada en el [ADR 0025](0025-capacidades-de-campo.md)) | `planos`, `pines`, ubicación de la observación sobre el plano | 0002, 0012 (H14: ubicación técnica con `padre`) |
| 0020 | `busqueda_texto` | H28 | arquitectura ([ADR 0020](0020-agrupacion-de-reportes.md)) | `fichas_texto` (FTS5) | 0002 |
| 0021 | `grupos` | H28 | arquitectura ([ADR 0020](0020-agrupacion-de-reportes.md)) | `grupos`, `grupo_miembros` (con su sitio), `acciones.grupo_id` | 0009 |
| 0022 | `sugerencias_capa` | H29 | arquitectura ([ADR 0022](0022-patrones-y-sugerencia-de-capa.md)) | `sugerencias_capa`; columnas de CAPA | 0021 |
| 0023 | `patrones` | H30 | arquitectura ([ADR 0022](0022-patrones-y-sugerencia-de-capa.md)) | `alertas_patron`, `resumenes_semanales` | 0021 |
| 0024 | `copiloto` | H31 | arquitectura ([ADR 0021](0021-copiloto-preguntale-a-obsex.md)) | `consultas_copiloto` | 0020 |
| 0025 | `uso_ia` | H9 y H20b | **backend-ia** ([ADR 0024](0024-costo-y-latencia-de-la-ia.md), Propuesta) | `pedidos_ia`, `topes_ia`, `alertas_ia` | 0002, 0004, 0007, 0008 (H9) |
| 0026 | `importacion_equipos` | H14 (maestro ampliado) | arquitectura ([ADR 0027](0027-integraciones-y-avisos.md)) | `importaciones`, `importacion_filas`: vista previa, conflictos y aplicar una vez | 0002, 0004, 0007, 0012 |

Las filas 0015 a 0019 son las capacidades de campo ([ADR 0025](0025-capacidades-de-campo.md)) y las 0020 a 0024, la IA
proactiva (ADR 0020 a 0022); la 0025, el uso de la IA (ADR 0024, Propuesta), con SQL de backend-ia. La 0010 y la 0013 (H12 y
H21, reservadas para backend-ia sin SQL escrito) y la 0026 (importación de equipos, H14) tienen su SQL en el
[ADR 0027](0027-integraciones-y-avisos.md) (10/12/2026). El SQL de cada una está en su ADR, no acá, y
`docs/contratos/comprobar.py` sube y baja todas las que tienen SQL escrito (las de este ADR, 0010, 0013, 0015 a 0017, 0020 a
0024 y 0026) en el orden de la tabla; la 0025 tiene un borrador en el ADR 0024, que entra a `comprobar.py` cuando backend-ia
lo pase al formato del ADR 0010. Las de campo van antes porque ninguna depende de la IA proactiva, que sigue en Propuesta: si
no se acepta, las de campo se fusionan igual. El SQL de ninguna de las dos tandas usa 0005, 0008, 0014, 0018, 0019 ni 0025
(las escriben otros dueños o llegan después; `comprobar.py` sube todo sin ellas): si alguna de esas se atrasa, vale el
intercambio de la regla que sigue, mirando también la dependencia de hitos (H9, H14) que dice cada ADR. Los ADR 0020 a 0022 y
0024 citan ya estos números (alineación del 10/12/2026). La regla que sigue vale igual para todas.

**Regla para no pisarse:** el número de cada migración es el de esta tabla, no el del orden de fusión (esto ajusta ADR 0010
para la Ola 2). Una migración se fusiona solo cuando todas las de número menor ya están en `equipo-y-propuestas` (la prueba de
ADR 0010 exige números seguidos). Si una se atrasa y otra de número mayor está lista, se cambia **esta tabla** en un pull request
de arquitectura antes de fusionar, intercambiando los números de las dos sin fusionar, respetando la columna "Depende de"; nunca
se renumera una ya fusionada. Las filas marcadas en negrita las escribe su dueño con el formato de ADR 0010; acá solo se reserva
el número. Todas son `SOLO_AGREGA`.

Las ocho que están escritas acá se prueban con `python docs/contratos/comprobar.py` (ver "Cómo se verifica"): `subir` sobre el
esquema de hoy, en el orden de la tabla, y después `bajar` en orden inverso deja el esquema igual al de antes.

**Claves foráneas:** se declaran porque documentan la relación, pero SQLite solo las hace cumplir con `PRAGMA foreign_keys=ON`
en cada conexión, y hoy no está (`app/db.py:67-76`). Encenderlo es una decisión de H4 con su prueba; mientras tanto, los
servicios verifican que la observación exista antes de insertar.

### 0002 `sitio`

El valor por defecto `'principal'` hace que todo lo de hoy quede en un sitio sin tocar ninguna fila. `observaciones` no lleva
columna: hereda el sitio de su registro. **El aislamiento no se activa acá:** ninguna consulta filtra por sitio todavía. Cuando
se active (ADR 0016, punto 4), el servicio de alta elige el sitio: el del equipo del QR, si no el del dispositivo, si no el del
usuario, y si no `sin_sitio`, un sitio reservado que solo ve quien tiene alcance `todos`. El largo máximo de 40 es el de
`sitio` en `evento_auditoria.schema.json`.

```sql
-- subir sitio
CREATE TABLE sitios (
  id TEXT PRIMARY KEY CHECK (length(id) <= 40),
  nombre TEXT NOT NULL,
  creado TEXT NOT NULL
);
INSERT INTO sitios (id, nombre, creado) VALUES
  ('principal', 'Sitio principal', '2026-12-10T00:00:00+00:00'),
  ('sin_sitio', 'Sin sitio asignado', '2026-12-10T00:00:00+00:00');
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

### 0003 `sincronizacion`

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

### 0004 `usuarios_y_dispositivos`

Para H6 y ADR 0016. Los nombres de rol son los de la matriz (`operario`, `supervisor_turno`, `analista_hse`, `administrador`);
el pase de `operador` a `operario` y de `revisor` a `analista_hse` se hace en Python al importar los usuarios de `.env` la
primera vez (hoy viven ahí, `app/acceso.py`), no en este SQL. La columna de sitio se llama `sitio` en todas las tablas, como el
alcance `sitio` de la matriz.

```sql
-- subir usuarios_y_dispositivos
CREATE TABLE usuarios (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
  nombre TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('operario', 'supervisor_turno', 'analista_hse', 'administrador')),
  activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
  todos_los_sitios INTEGER NOT NULL DEFAULT 0 CHECK (todos_los_sitios IN (0, 1)),
  clave TEXT,
  creado TEXT NOT NULL,
  modificado_en TEXT NOT NULL,
  CHECK (todos_los_sitios = 0 OR rol IN ('analista_hse', 'administrador'))
);
CREATE TABLE usuarios_sitios (
  usuario_id TEXT NOT NULL REFERENCES usuarios (id),
  sitio TEXT NOT NULL REFERENCES sitios (id),
  PRIMARY KEY (usuario_id, sitio)
);
CREATE TABLE dispositivos (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  nombre TEXT,
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  token_hash TEXT NOT NULL UNIQUE CHECK (length(token_hash) = 64),
  estado TEXT NOT NULL DEFAULT 'activo' CHECK (estado IN ('activo', 'revocado')),
  creado_por TEXT,
  creado_en TEXT NOT NULL,
  revocado_por TEXT,
  revocado_en TEXT,
  motivo TEXT,
  ultimo_uso TEXT,
  CHECK (estado <> 'revocado' OR (revocado_en IS NOT NULL AND motivo IS NOT NULL))
);
ALTER TABLE registros ADD COLUMN usuario_id TEXT;
ALTER TABLE registros ADD COLUMN dispositivo_id TEXT;
ALTER TABLE registros ADD COLUMN firma TEXT CHECK (firma IS NULL OR firma IN ('sesion', 'dispositivo', 'declarado'));
ALTER TABLE registros ADD COLUMN cuarentena INTEGER NOT NULL DEFAULT 0 CHECK (cuarentena IN (0, 1));
ALTER TABLE observaciones ADD COLUMN revisor_id TEXT;
ALTER TABLE observaciones ADD COLUMN revisor_rol TEXT
  CHECK (revisor_rol IS NULL OR revisor_rol IN ('supervisor_turno', 'analista_hse'));
```

```sql
-- bajar usuarios_y_dispositivos
ALTER TABLE observaciones DROP COLUMN revisor_rol;
ALTER TABLE observaciones DROP COLUMN revisor_id;
ALTER TABLE registros DROP COLUMN cuarentena;
ALTER TABLE registros DROP COLUMN firma;
ALTER TABLE registros DROP COLUMN dispositivo_id;
ALTER TABLE registros DROP COLUMN usuario_id;
DROP TABLE dispositivos;
DROP TABLE usuarios_sitios;
DROP TABLE usuarios;
```

- `clave` guarda la contraseña de cada persona en el formato que fije seguridad-datos (hoy PBKDF2, `app/acceso.py`); la base no
  lo interpreta. `token_hash` es el SHA-256 de la credencial de dispositivo (decisión técnica 16): el token nunca se guarda.
- `todos_los_sitios` es el alcance `todos` de ADR 0016; el `CHECK` impide dárselo a un Operario o a un Supervisor de turno.
  Las demás personas tienen sus sitios en `usuarios_sitios`.
- `firma` es la de `registro.recibido` en la auditoría (`sesion`, `dispositivo` o `declarado`); `cuarentena` es la de H6 (202
  sin IA). Ninguna de las dos rechaza un registro (regla 4).
- `observaciones.revisor_rol` es el rol con el que se aprobó. El `CHECK` deja en la base la decisión confirmada 5 (el
  Administrador no aprueba) y que el Operario tampoco; quién de los dos roles que quedan puede aprobar lo decide la matriz
  (variante A o B). `revisor`, la columna de hoy, sigue con el nombre para las fichas viejas.

### 0006 `versiones_ficha`

Para H7 y ADR 0017: el texto completo de cada versión (la auditoría guarda solo hashes). Una fila por propuesta o cambio. Trae
la carga inicial desde `datos_ia` y `datos_final` (lo que se perdió antes de esta migración no se recupera, roadmap H7).

```sql
-- subir versiones_ficha
CREATE TABLE versiones_ficha (
  registro_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  version INTEGER NOT NULL CHECK (version >= 1),
  origen TEXT NOT NULL CHECK (origen IN ('ia', 'ia_repregunta', 'ia_reintento', 'manual', 'revisor')),
  esquema TEXT NOT NULL DEFAULT 'ficha.v1' CHECK (esquema IN ('ficha.v1', 'ficha.v2')),
  datos TEXT NOT NULL,
  crudo TEXT,
  modo TEXT CHECK (modo IS NULL OR modo IN ('real', 'simulado')),
  modelo TEXT,
  pregunta TEXT,
  respuesta TEXT,
  aclaracion_id TEXT,
  creada_por TEXT,
  creada_rol TEXT,
  creada_en TEXT NOT NULL,
  hash TEXT CHECK (hash IS NULL OR length(hash) = 64),
  PRIMARY KEY (registro_id, idx, version),
  FOREIGN KEY (registro_id, idx) REFERENCES observaciones (registro_id, idx)
);
CREATE TRIGGER versiones_ficha_sin_update
BEFORE UPDATE ON versiones_ficha
BEGIN
  SELECT RAISE(ABORT, 'versiones_ficha es de solo agregado');
END;
INSERT INTO versiones_ficha (registro_id, idx, version, origen, datos, modo, creada_en)
  SELECT o.registro_id, o.idx, 1, CASE o.origen WHEN 'manual' THEN 'manual' ELSE 'ia' END, o.datos_ia, r.modo, r.recibido
  FROM observaciones o JOIN registros r ON r.id = o.registro_id;
INSERT INTO versiones_ficha (registro_id, idx, version, origen, datos, creada_por, creada_en)
  SELECT o.registro_id, o.idx, 2, 'revisor', o.datos_final, o.revisor, COALESCE(o.revisado_en, r.recibido)
  FROM observaciones o JOIN registros r ON r.id = o.registro_id
  WHERE o.datos_final <> o.datos_ia;
```

```sql
-- bajar versiones_ficha
DROP TRIGGER versiones_ficha_sin_update;
DROP TABLE versiones_ficha;
```

- `crudo` es lo que devolvió el modelo tal cual, aunque no haya validado (ADR 0014, sección 7).
- `hash` es el SHA-256 de `datos` que la auditoría guarda como `hash_ficha`. SQLite no calcula SHA-256: en el módulo de la
  migración, `subir` completa el `hash` de las filas cargadas con `hashlib` antes del `COMMIT`; en el bloque de arriba queda nulo.
- En las filas cargadas desde la base vieja, `creada_por` es el texto de `observaciones.revisor` (hoy un nombre, no un id).
- **`UPDATE` está prohibido; `DELETE` no.** El contenido sigue la retención de los registros (ADR 0017: al vencer un registro
  se borra su relato y su ficha; la auditoría queda con los hashes). Ver el choque 3.

### 0007 `auditoria`

La tabla de ADR 0017: una columna por campo de `evento_auditoria.schema.json`; `actor`, `objeto` y `datos` como JSON. La cadena
la calcula `servicios/auditoria.py` (ADR 0009, "Transacciones y auditoría"); la base además la hace cumplir.

```sql
-- subir auditoria
CREATE TABLE auditoria (
  secuencia INTEGER PRIMARY KEY CHECK (secuencia >= 1),
  id TEXT NOT NULL CHECK (length(id) <= 36),
  momento TEXT NOT NULL CHECK (length(momento) <= 30),
  tipo TEXT NOT NULL,
  actor TEXT NOT NULL,
  objeto TEXT NOT NULL,
  sitio TEXT CHECK (sitio IS NULL OR length(sitio) <= 40),
  datos TEXT NOT NULL,
  hash_anterior TEXT NOT NULL CHECK (length(hash_anterior) = 64),
  hash TEXT NOT NULL CHECK (length(hash) = 64),
  sello TEXT,
  version_esquema TEXT NOT NULL DEFAULT '1'
);
CREATE INDEX auditoria_sitio_momento ON auditoria (sitio, momento);
CREATE TRIGGER auditoria_sin_update
BEFORE UPDATE ON auditoria
BEGIN
  SELECT RAISE(ABORT, 'auditoria es de solo agregado');
END;
CREATE TRIGGER auditoria_sin_delete
BEFORE DELETE ON auditoria
BEGIN
  SELECT RAISE(ABORT, 'auditoria es de solo agregado');
END;
CREATE TRIGGER auditoria_encadenada
BEFORE INSERT ON auditoria
WHEN NEW.secuencia IS NOT COALESCE((SELECT MAX(secuencia) FROM auditoria), 0) + 1
  OR NEW.hash_anterior IS NOT COALESCE((SELECT hash FROM auditoria ORDER BY secuencia DESC LIMIT 1),
                                       '0000000000000000000000000000000000000000000000000000000000000000')
  OR EXISTS (SELECT 1 FROM auditoria WHERE id = NEW.id OR hash = NEW.hash)
BEGIN
  SELECT RAISE(ABORT, 'auditoria: el evento no sigue la cadena');
END;
```

```sql
-- bajar auditoria
DROP TRIGGER auditoria_encadenada;
DROP TRIGGER auditoria_sin_delete;
DROP TRIGGER auditoria_sin_update;
DROP INDEX auditoria_sitio_momento;
DROP TABLE auditoria;
```

- **Sin `UNIQUE` a propósito.** Con una restricción `UNIQUE`, un `INSERT OR REPLACE` que choca borra la fila vieja **sin**
  disparar el trigger de `DELETE` (SQLite solo lo dispara con `recursive_triggers`). Por eso `id` y `hash` se controlan en el
  trigger de `INSERT`, y `secuencia` (clave primaria) no puede chocar porque el mismo trigger exige `MAX + 1`.
- El trigger de `INSERT` frena un evento fuera de orden o con un `hash_anterior` que no es el `hash` del último: la cadena no
  se puede cortar desde la aplicación aunque `servicios/auditoria.py` tenga un error. Que el `hash` sea el SHA-256 correcto lo
  verifica `verificar_auditoria.py` (la base no calcula SHA-256).
- `bajar()` existe por la regla de ADR 0010 (toda migración `SOLO_AGREGA` la tiene) y es solo para pruebas y desarrollo. En el
  módulo, `bajar()` se niega si la tabla tiene filas: borrar la auditoría nunca es una vuelta atrás.

### 0009 `capa`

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
- `creada_por`, `cierre_propuesto_por`, `verificada_por`, `subida_por` (y en `traspasos`, `creado_por`, `confirmado_por` y
  `recibido_por`) guardan `usuarios.id`, no el correo ni el nombre (minimización, ADR 0017). Se muestran resolviendo el id.
- Lo que pasó con cada acción (quién, cuándo, de qué estado a cuál) va a la auditoría de seguridad-datos.

### 0011 `traspasos`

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

### 0012 `activos_y_recurrencia`

El maestro ampliado de H14 y lo necesario para la recurrencia. **La recurrencia se calcula al leer** (ver la definición de
abajo); la tabla `recurrencias` solo guarda cuándo se **detectó** una que pasó el umbral, para que el aviso salga una vez y una
persona la revise. Ventana y umbral son de ejemplo, como los plazos.

#### Recurrencia: una sola definición (cambio del cierre de la IA proactiva)

**Aprobado por el dueño el 10/12/2026** (decisión 8 del pedido "Ola 1 · Expansión de campo", transmitida por el director).

Antes este ADR contaba "fichas aprobadas del mismo equipo"; el ADR 0020, `docs/producto/metricas.md` (D1) y el conjunto de
calidad (`tests/datos/ia_proactiva/`, PAR-07 a PAR-09) cuentan por condición. Queda una sola:

> **Una condición recurre** cuando hay al menos **3 condiciones** (umbral de ejemplo) con la **misma clave** dentro de una
> **ventana cerrada de 30 días** (ejemplo): desde `hasta − 30 días` hasta `hasta`, los dos bordes incluidos.

- **Clave de la condición** = sitio + objeto + falla.
  - **Objeto:** el equipo del QR (`registros.equipo`) o, si no hay, el `equipo` de la ficha normalizado; si tampoco, el `lugar`
    normalizado (minúsculas, sin tildes ni espacios de más). Sin equipo ni lugar no hay recurrencia (no se sabe dónde).
  - **Falla:** qué le pasa al objeto. La decide el **comparador del ADR 0020** (`comparar_fichas`, "¿es la misma condición?"),
    que es el mismo para agrupar y para la recurrencia: con IA, el modelo; en modo simulado o sin IA externa, reglas (mismo
    `tipo_condicion` y palabras en común en `fichas_texto`). Mismo equipo con otra falla (PAR-07 a PAR-09) **no** suma; misma
    falla en otro equipo (PAR-10, PAR-11) o en otro sitio (PAR-12 a PAR-14) tampoco.
- **Se cuentan condiciones, no reportes:** un grupo confirmado del ADR 0020 (la misma pérdida contada por tres personas en unas
  horas) cuenta **una vez**; un reporte sin grupo cuenta una vez. Antes de que exista H28, cada reporte es su propia condición.
- Solo fichas **aprobadas o corregidas** (revisadas); las simuladas no cuentan y se informan en `n_simuladas` (regla 1).
- Una **observación positiva** ([ADR 0025](0025-capacidades-de-campo.md)) no es una condición: no tiene serie (lo impide un
  `CHECK` de la migración 0016) y no cuenta.
- **Fecha de cada condición:** la hora de la observación (H10) o, si falta, `recibido`; para un grupo, la de su primer reporte.
- **Cómo se arma la serie:** cuando una ficha queda revisada, el servidor busca fichas revisadas del mismo sitio y objeto en la
  ventana; si no hay, la ficha empieza su propia serie sin llamar a nadie. Si hay, el comparador decide contra la más reciente de
  cada serie candidata; con "sí", la ficha se suma a esa serie (`observaciones.serie`, `serie_por`). En la revisión de una
  recurrencia la persona ve sus condiciones y puede sacar una que no es la misma falla, con motivo: vuelve a su propia serie
  (`serie_por = 'persona'`).
- **Agrupar no es lo mismo que recurrir:** agrupar junta reportes del mismo momento (ventana de horas, lo decide una persona); la
  recurrencia cuenta momentos distintos de la misma clave (semanas). Los pares del conjunto de calidad etiquetados `misma` miden el
  **comparador** (misma clave), aunque estén a semanas: no quiere decir que se agrupen.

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
ALTER TABLE observaciones ADD COLUMN serie TEXT;
ALTER TABLE observaciones ADD COLUMN serie_por TEXT CHECK (serie_por IS NULL OR serie_por IN ('ia', 'reglas', 'persona'));
CREATE INDEX observaciones_serie ON observaciones (serie);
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
  objeto_tipo TEXT NOT NULL CHECK (objeto_tipo IN ('equipo', 'lugar')),
  objeto TEXT NOT NULL,
  serie TEXT NOT NULL,
  ventana_desde TEXT NOT NULL,
  ventana_hasta TEXT NOT NULL,
  n INTEGER NOT NULL CHECK (n > 0),
  n_simuladas INTEGER NOT NULL DEFAULT 0,
  condiciones TEXT NOT NULL,
  umbral INTEGER NOT NULL,
  umbral_rotulo TEXT NOT NULL,
  detectada_en TEXT NOT NULL,
  revisada_por TEXT,
  revisada_en TEXT,
  accion_id TEXT REFERENCES acciones (id),
  UNIQUE (sitio, serie, ventana_hasta),
  CHECK (n >= umbral)
);
```

```sql
-- bajar activos_y_recurrencia
DROP TABLE recurrencias;
DROP TABLE parametros;
DROP INDEX observaciones_serie;
ALTER TABLE observaciones DROP COLUMN serie_por;
ALTER TABLE observaciones DROP COLUMN serie;
DROP INDEX registros_equipo_recibido;
ALTER TABLE equipos DROP COLUMN clase_iso14224;
ALTER TABLE equipos DROP COLUMN padre;
ALTER TABLE equipos DROP COLUMN tipo_objeto;
ALTER TABLE equipos DROP COLUMN sistema_externo;
ALTER TABLE equipos DROP COLUMN codigo_externo;
ALTER TABLE equipos DROP COLUMN estado;
```

- `serie` es el id de la primera observación de la serie (`"{registro_id}/{idx}"`); `condiciones` es la lista JSON de las
  condiciones que se contaron (`g:{grupo_id}` o `{registro_id}/{idx}`). `n` cuenta solo las reales y es al menos el umbral;
  `n_simuladas` se informa aparte.
- La `UNIQUE` hace que correr la detección dos veces no cree dos filas (idempotente, como H12).
- Un equipo en `baja` sigue aceptando registros por QR (regla 4, "hecho cuando" de H14).

## Choques con los ADR 0016 y 0017 (conciliación del 10/12/2026)

| # | Choque | Cómo queda | Qué tiene que cambiar seguridad-datos |
|---|---|---|---|
| 1 | ADR 0016 (punto 4) deja un registro "sin sitio" cuando no hay equipo, dispositivo ni usuario; este ADR pone `sitio NOT NULL DEFAULT 'principal'` para que el programa de hoy siga insertando | `sin_sitio` es un **sitio reservado** (fila en `sitios`), no un nulo. Con un solo sitio todo cae en `principal` como hoy; con el aislamiento activo, el servicio de alta asigna `sin_sitio` explícitamente | ADR 0016 punto 4 y `casos-negativos.md`: "sin sitio" se escribe `sitio = 'sin_sitio'`, visible solo con alcance `todos` |
| 2 | ADR 0016 da a cada usuario "una lista de sitios (o `todos`)" sin decir cómo se guarda `todos` | Columna `usuarios.todos_los_sitios` (0 o 1), con `CHECK` que solo la permite a `analista_hse` y `administrador`; el resto, en `usuarios_sitios (usuario_id, sitio)` | Usar esos nombres en `app/permisos.py` (H6) |
| 3 | H7 dice que `versiones_ficha` es "de solo agregado"; ADR 0017 dice que el contenido sigue la retención de los registros (se borra al vencer) | Trigger contra `UPDATE`; `DELETE` permitido, solo para la retención. La auditoría queda con los hashes | Sumar a `evento_auditoria.schema.json` un tipo para el borrado por retención (por ejemplo `registro.purgado`, `datos.motivo`), para que ese `DELETE` quede en la cadena |
| 4 | La auditoría y la matriz no tienen eventos ni acciones para lo nuevo de la Ola 1: acciones CAPA, evidencias, traspasos, recurrencias, aclaraciones y subidas | Las tablas están; los servicios llaman a `servicios/auditoria.agregar` con los tipos que fije seguridad-datos | Sumar tipos de evento (`accion.creada`, `accion.cierre_propuesto`, `accion.verificada`, `accion.rechazada`, `accion.anulada`, `evidencia.agregada`, `traspaso.confirmado`, `recurrencia.detectada`, `recurrencia.serie_corregida` (una persona saca una condición de una serie, con `hash_motivo`), `aclaracion.recibida`), valores de `objeto.tipo` (`accion`, `traspaso`, `aclaracion`) y acciones de la matriz (`accion.crear`, `accion.proponer_cierre`, `accion.verificar`, `accion.anular`, `traspaso.crear`, `traspaso.confirmar`, `recurrencia.revisar`, y `aclaracion.crear` con `por_id` para el anónimo, regla 4) |
| 5 | ADR 0016 llama `observacion.resolver` al "cierre de CAPA en campo" del Supervisor; este ADR separa proponer el cierre de verificarlo, con personas distintas | `observacion.resolver` sigue marcando `resuelta_en` en una ficha **sin** acciones. Con acciones, el Supervisor de turno propone el cierre (`accion.proponer_cierre`) y otra persona con permiso lo verifica (`accion.verificar`); el `CHECK` impide que sea la misma | En la matriz, `accion.proponer_cierre` para `supervisor_turno` y `analista_hse` (sitio) y `accion.verificar` para `analista_hse` (sitio); el Administrador, `no` en las dos |
| 6 | ADR 0017 pide triggers que aborten `UPDATE` y `DELETE`; con una restricción `UNIQUE`, `INSERT OR REPLACE` borra sin disparar el trigger de `DELETE` | La tabla no tiene `UNIQUE`: el trigger de `INSERT` controla `id`, `hash`, `secuencia` y `hash_anterior`. `comprobar.py` prueba que un `INSERT OR REPLACE` no borra nada | Sumar el caso a `casos-negativos.md` |
| 7 | Los ADR 0013 (primera versión) y 0012 guardaban quién creó, cerró o verificó como texto libre (correos en los ejemplos) | Esas columnas guardan `usuarios.id`; los ejemplos de `capa.schema.json` y `traspaso.schema.json` pasan a ids ficticios | Nada |
| 8 | El roadmap reservaba otros números (H6 0002-0003, H7 0004-0005, …) y ADR 0010 dejaba el número al orden de fusión | Rige la tabla "Orden único" de este ADR; ADR 0010 sigue para todo lo demás | Usar 0005 para `sesiones_y_credenciales` y 0014 para `claves_integracion` |
| 9 | ADR 0016 pide que el Administrador no apruebe; hoy solo lo frena el código | Además, `observaciones.revisor_rol` tiene un `CHECK` que solo admite `supervisor_turno` y `analista_hse` | Nada (refuerza la regla) |

Lo que **no** choca y se deja escrito: el `momento` de la auditoría usa `Z` (su esquema) y el resto de las tablas `+00:00`
(`ahora()` de hoy); son UTC las dos. El largo de `sitio` (40) es el mismo en `sitios.id` y en la auditoría.

## Consecuencias

- **A favor:** todo lo nuevo tiene lugar sin tocar filas existentes; la versión anterior sigue abriendo la base; el sitio
  existe antes de que haya datos de dos plantas; las reglas que más importan (quien cierra no verifica, cierre con evidencia,
  confirmado con persona) están también en la base, no solo en el código.
- **En contra:** las migraciones tienen `DROP COLUMN` en `bajar` (SQLite 3.35 o más, ADR 0010); los `CHECK` y el trigger se
  saltean editando el archivo; `equipos.codigo` sigue siendo global.
- **Pendiente:** encender `foreign_keys` (H4); aislamiento por sitio y clave `(sitio, codigo)` (ADR propio); los cambios de
  seguridad-datos de la tabla de choques (3, 4, 5, 6 y 8); actualizar los números de migración que cita el roadmap (H6, H7, H9,
  H11 a H14, H21) a los de la tabla "Orden único".

## Qué la haría cambiar

- Pasar a PostgreSQL (3.2): mismas tablas, otra herramienta de migración.
- Que el cliente quiera CAPA fuera de una observación: es la suite EHS que la decisión confirmada 1 descartó.
- Que la recurrencia calculada al leer sea lenta con la base real del piloto: guardar el conteo por día.

## Dónde se ve en el código

- Hoy: `app/db.py:9-51` (esquema), `app/db.py:79-93` (columnas que faltan).
- Con la Ola 2: `app/bd/migraciones/m0002_sitio.py` a `m0014_claves_integracion.py` (ADR 0010, números de la tabla);
  servicios `app/servicios/auditoria.py`, `acciones.py`, `traspasos.py`, `recurrencia.py` y `subidas.py` (ADR 0009).

## Cómo se verifica

- **Ya, en esta propuesta:** `python docs/contratos/comprobar.py` toma los bloques `-- subir` y `-- bajar` de este archivo, crea
  una base temporal con el esquema de hoy (leído de `app/db.py` sin importarlo), aplica las ocho migraciones escritas acá en el
  orden de la tabla dentro de transacciones, prueba los `CHECK` y los triggers con filas ficticias (incluida la cadena de ejemplo
  de `docs/contratos/seguridad/ejemplos/cadena-valida.jsonl`, que entra entera, y los `UPDATE`, `DELETE`, `INSERT OR REPLACE` y
  eventos fuera de cadena, que la tabla rechaza), aplica los `bajar` en orden inverso y verifica que `sqlite_master` y
  `PRAGMA table_info` queden como antes.
- **En la Ola 2:** `tests/prueba_migraciones.py` (ADR 0010) con estos mismos casos sobre los módulos reales; `prueba_api.py`
  con los "hecho cuando" de H6, H7, H11, H13 y H14.

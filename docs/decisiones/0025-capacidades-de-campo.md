# 0025. Capacidades de campo: estado crítico de equipo, observaciones positivas, ronda sin señal, reporte confidencial y plano

- **Estado:** Propuesta. Las siete decisiones de producto de la sección "Decisiones del dueño" las aprobó el dueño el
  10/12/2026 (las transmitió el director); lo que este ADR agrega encima (migraciones, contratos, cola v2 y rutas) espera la
  revisión del equipo.
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004). El reporte confidencial, además,
  espera el dictamen del abogado (decisión 5).
- **Origen:** pedido del director "Ola 1 · Expansión de campo" (10/12/2026), con las decisiones 1 a 7 del dueño; Bloque C3 de
  `docs/propuestas/enterprise/roadmap.md` (H32 a H36).
- **Relacionado:** ADR 0002 (la IA propone), 0003 (sin señal primero), 0008 (congelamiento de `app/main.py`), 0009 (partición
  de `app/main.py`, H4), 0012 (cola y envíos idempotentes), 0013 (modelo de datos y orden único de las migraciones), 0014 (ficha
  v2), 0016 y 0017 (roles, permisos y auditoría, de seguridad-datos), 0020 (comparador; "condiciones, no reportes"), 0026
  (identidad confidencial y estado crítico: manda en acciones, roles, eventos y en qué es público); contratos
  `docs/contratos/estado_equipo.schema.json`, `ronda.schema.json`, `ficha_v2.schema.json`, `observacion_v1.schema.json` y
  `cola.schema.json`.
- **Alineación (10/12/2026):** corregido según la sección "arquitectura" de
  `docs/propuestas/campo/alineacion-ola1.md`: la acción es `ronda.registrar`; revela `analista_hse`, entre dos (ADR 0026);
  la vista pública del estado va sin id ni sitio y con `copia_en`; el texto, hasta 200 caracteres; la leyenda y el aviso sin
  estados son los del ADR 0026; `actor.tipo` en lugar de `actor.origen`; la cola trata el 405 como el 404, reconoce un portal
  de Wi-Fi y sabe qué hacer sin rutas de ronda; los ítems de ronda no se corrigen.
- **Cola v2 (10/12/2026):** los ocho huecos que encontró frontend-campo (`docs/propuestas/frontend/campo-cola-v2.md`,
  7.1) quedan decididos en la sección 5, de 5.1 a 5.8: base de respaldo, firma de cada captura, lo que dijo el servidor,
  el id de la novedad, el servidor sin rutas de ronda, el sitio y la firma de la ronda, y la falla del lote entero.

## Contexto

El dueño suma cuatro capacidades de campo: el plano de planta con pines y mapa de calor; la ronda de inspección sin señal, con
parte consolidado; las observaciones positivas y el reporte confidencial por planta; y el estado crítico de un equipo (etiqueta
roja, restricción, verificar bloqueo) en su QR. Hoy no hay nada de esto en el código ni en los ADR.

Lo que hay y condiciona el diseño (verificado en `equipo-y-propuestas`, commit `049be3b`):

1. `POST /api/registros` responde 400 a un registro sin audio ni texto (`app/main.py:439-440`), y la cola de hoy toma ese 400
   como error permanente y sigue con el siguiente (`static/app.js:311-312`). Un ítem de ronda "sin novedad", que no lleva relato,
   quedaría en "No se pudo enviar" en el celular y nunca llegaría al servidor: el parte no se enteraría de que falta.
2. La cola ordena por la hora del celular (`static/app.js:299`, `a.creado.localeCompare(b.creado)`). Con el reloj mal puesto, o
   con dos toques en el mismo milisegundo, el orden de una ronda no se puede reconstruir.
3. Un registro sin observaciones no aparece en la bandeja ni en el informe del QR: las dos consultas parten de `observaciones`
   (`app/bd/observaciones.py:42-57`). Un "sin novedad" no genera ficha, así que necesita su propio lugar.
4. `GET /api/equipos` (`app/main.py:630-634`) y el informe del QR (`app/main.py:655-680`) son públicos: lo que se les agregue lo
   ve cualquiera que tenga el enlace. `GET /api/equipos` devuelve un objeto (`{"equipos": [...]}`), así que se le puede sumar un
   campo sin romper al celular de hoy.
5. `equipos.codigo` es la clave primaria y es global (`app/bd/migraciones/m0001_esquema_2_4_1.py:47`): el mismo código no puede
   estar en dos sitios. 0002 suma `equipos.sitio` sin cambiar la clave.
6. La base del celular es IndexedDB versión 1, con un solo almacén, `cola` (`static/app.js:43-44`). ADR 0012 (H5) ya pide pasar
   a la versión 2.
7. `/e/{codigo}` devuelve la misma `index.html` del celular (`app/main.py:1018-1021`), y el service worker responde la navegación
   sin red con la `/index.html` de su caché (`static/sw.js:28`). Leer el QR con la cámara del teléfono abre la aplicación aunque
   no haya señal, si se abrió al menos una vez antes. No verificado en un teléfono real.
8. La partición de `app/main.py` (H4, ADR 0009) va por el paso 4: la rama `backend-ia/h4-paso4-archivos` (`201d5ef`) suma
   `app/servicios/errores.py` y `app/servicios/archivos.py`; todavía no hay `app/rutas/`. Mientras dure el congelamiento de
   ADR 0008, no entra nada nuevo a `app/main.py`.
9. La migración 0012 `activos_y_recurrencia` (ADR 0013) ya suma `equipos.estado` (`activo`, `fuera_servicio`, `baja`),
   `equipos.tipo_objeto` (`equipo`, `ubicacion_tecnica`) y `equipos.padre`.

## Decisiones del dueño (10/12/2026)

Las aprobó el dueño y las transmitió el director. Este ADR las registra tal cual y no las reinterpreta.

1. **Orden:** primero el estado crítico y las positivas; después la ronda; después el confidencial (con abogado). El plano y el
   mapa de calor, después del piloto.
2. **Estado crítico:** solo informativo; nunca bloquea registrar ni dice "liberado". Lo ponen y lo levantan `supervisor_turno`
   o `analista_hse` con sesión; la IA nunca. Historial de solo agregado. En el QR público: tipo, texto y fecha, sin nombre. Viaja
   en la lista de equipos con la hora de la copia. Convive con `equipos.estado` de 0012. Leyenda fija: no reemplaza el bloqueo y
   etiquetado.
3. **Positivas:** un campo único, declarado por el operario con un chip; la IA solo propone. Sin prioridad, `potencial_dano` ni
   urgente. Fuera de "abiertas", del mapa, de CAPA y de la recurrencia. Nunca como métrica por persona. Las fichas viejas se leen
   como condición.
4. **Ronda:** se acepta sin sesión, rotulada "declarado" (regla 4), y no puede ser confidencial. Ítems `sin_novedad` y
   `no_accesible` (con motivo), sin IA ni bandeja; una persona marca "visto", sin aprobar en lote. Escaneo con la cámara del
   teléfono (`/e/CODIGO`) y el selector de equipo como respaldo, sin escáner propio. Orden por una secuencia entera por ronda,
   asignada al guardar; `creado` queda solo como dato informativo.
5. **Confidencial:** por sitio y custodiado. Revelación por dos personas, nunca el Administrador, con auditoría. El audio queda
   fuera de la bandeja. Solo después de H6/H7 y del abogado.
6. **Plano:** planta = sitio (0002) y sector = ubicación técnica con padre (H14). En el piloto la ubicación sale del QR. Tocar el
   plano y el mapa de calor, en la PC.
7. **Mapa de calor:** cuenta condiciones aprobadas y no resueltas, no reportes. Crítico = `urgente_ahora` o prioridad alta. Lo
   pendiente va en otra capa, lo simulado se excluye y se cuenta, y las observaciones sin ubicar van a una lista aparte.

## Opciones

Las decisiones del dueño fijan el qué. Quedan cuatro elecciones de cómo:

| Elección | Opciones | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **Dónde va la marca positiva** | **A. Un campo `positiva` dentro de la ficha, con `valor`, `fuente` y `estado` como los demás (recomendada).** B. Un tipo de registro aparte. C. Un valor más de `tipo_condicion`. | A: S. B: M (otra tabla, otra bandeja). C: S. | A: ninguno nuevo; las fichas viejas no lo tienen y se leen como condición. B: duplica la revisión. C: mezcla "qué es" con "qué falla" y obliga a clasificar. | A y C: ficha v2 (H10). B: ninguna. |
| **Cómo llega un ítem sin relato** | A. Permitir un registro vacío en `/api/registros`. **B. Rutas propias de la ronda, con envío en lote y resultado por ítem (recomendada).** | A: S. B: M. | A: un registro sin texto ni audio pasa por la IA y por la bandeja para nada, y se pierde el 400 que hoy frena capturas vacías. B: una ruta más que probar. | B: H4 paso 7 y cola v2 (H5). |
| **Orden de la ronda** | A. Hora del celular. **B. Secuencia entera por ronda, asignada al guardar (decisión 4).** | — | A: reloj mal puesto o dos toques en el mismo milisegundo. | — |
| **Historial del estado crítico** | A. Columnas en `equipos`. **B. Tabla de solo agregado con triggers (decisión 2).** | A: S. B: S. | A: se pierde quién lo puso y cuándo se levantó. | 0002 y 0004. |

## Recomendación

### 1. Números de migración

Manda la tabla de ADR 0013 ("Orden único de las migraciones de la Ola 2"); acá se repiten las cinco filas nuevas con lo que
necesitan. Van **antes** que las de la IA proactiva, que pasan de 0015-0019 a 0020-0024: ninguna de las de campo usa algo de los
ADR 0020 a 0022, que siguen en Propuesta. Si la IA proactiva no se acepta, las de campo se fusionan igual.

| N.º | Nombre | Hito | Escribe el SQL | Crea | Depende de | No depende de |
|---|---|---|---|---|---|---|
| 0015 | `estado_equipo` | H32 | arquitectura (acá) | `estados_equipo`: historial de solo agregado y cuatro triggers | 0002 (sitio), 0004 (roles); convive con `equipos.estado` de 0012 sin usarlo | 0005 a 0014 |
| 0016 | `positiva` | H33 | arquitectura (acá) | `observaciones.positiva` y `positiva_por`; dos triggers contra CAPA | 0009 (`acciones`), 0012 (`observaciones.serie`, H14); el campo de la ficha, de H10 | 0005, 0008, 0010, 0011, 0013, 0014 |
| 0017 | `rondas` | H34 | arquitectura (acá) | `rondas`, `ronda_items` (con `secuencia`), `registros.ronda_id` | 0002, 0004 (firma `declarado`); del lado del celular, la cola v2 (H5) | 0005 a 0014 |
| 0018 | `identidad_por_sitio` | H35 | **seguridad-datos** | política por sitio, custodia de la identidad y revelaciones (sección 6) | 0004, 0007 (auditoría), 0017 (`registros.ronda_id`); H6, H7 y el abogado | 0008 a 0016 |
| 0019 | `planos` | H36 | arquitectura, al llegar a H36 | `planos`, `pines` y la ubicación de la observación sobre el plano (sección 7) | 0002 (planta = sitio), 0012 (sector = ubicación técnica con `padre`, H14) | 0003 a 0011, 0013 a 0018 |

La columna "No depende de" es para la regla de ADR 0013: si una de estas está lista y alguna de número menor de esa columna no,
se intercambian los números en un pull request de arquitectura antes de fusionar. Con el calendario de hoy, 0015 y 0017 pueden
adelantarse a 0005-0014; 0016 espera a 0012 (H14, durante el piloto) o lleva el `CHECK` contra `serie` a una migración aparte,
y eso se decide cuando llegue.

### 2. Estado crítico de equipo (0015, H32)

**Qué es.** Un aviso que pone una persona sobre un equipo: `etiqueta_roja`, `restriccion` o `verificar_bloqueo`, con un texto
corto. Puede haber varios vigentes a la vez, uno por tipo. No es el estado operativo (`equipos.estado` de 0012: `activo`,
`fuera_servicio`, `baja`), que sigue igual: un equipo puede estar `activo` y tener una etiqueta roja puesta.

**Quién.** Lo ponen y lo levantan `supervisor_turno` o `analista_hse`, con sesión. La IA nunca: ningún camino de `app/ia.py` ni
de un trabajo de IA lo escribe, la columna `rol` solo admite esos dos roles y el contrato exige `actor.tipo = "usuario"` (el mismo campo y vocabulario que la auditoría). Sin
sesión, la ruta responde 401; con otro rol, 403 (y el evento `permiso.denegado`, ADR 0017).

**Historial de solo agregado.** Cada puesta y cada levantada es una fila nueva de `estados_equipo`; nada se edita ni se borra
(triggers). Lo vigente es, por equipo y tipo, la última fila: si dice `puesto`, está vigente. Un trigger rechaza poner un tipo que
ya está vigente y levantar uno que no lo está: para cambiar el texto se levanta y se vuelve a poner, y quedan las dos filas.

**Nunca bloquea registrar.** Ninguna ruta de captura lee `estados_equipo`. Registrar sobre un equipo con etiqueta roja da la
misma respuesta que sin ella; hay prueba (ver "Cómo se verifica").

**Nunca muestra el equipo como liberado.** Cuando no queda ninguno vigente, la pantalla dice el aviso fijo del ADR 0026
(`aviso_sin_estados` en `seguridad/qr_estado_equipo.schema.json`): "No hay estados críticos cargados en ObseX para este
equipo. Esto no indica que el equipo esté liberado." Ninguna pantalla dice que un equipo está "liberado", "habilitado" o
"seguro", ni usa verde o un tilde para eso; la palabra solo aparece en esa negación. `levantado` es un dato del historial, no
un texto de pantalla.

**Qué se ve en público.** El informe del QR y `GET /api/equipos` son públicos (contexto, punto 4). Muestran solo la vista
pública: tipo, texto y fecha de puesta (`en`), nunca quién (decisión 2) ni ids internos ni el sitio (ADR 0026, 2.1). La
vista interna, con id, sitio y la persona, la ve un revisor con sesión en el historial. Como el texto se publica, la pantalla
de carga avisa que no lleve nombres. El texto tiene hasta 200 caracteres, el tope del QR (ADR 0026).

**Viaja en la lista de equipos.** `GET /api/equipos` suma `copia_en` (la hora del servidor al armar la respuesta) y, en cada
equipo, `estados_criticos`: los vigentes en su vista pública. El celular guarda la lista para usarla sin señal y muestra "Estado
al {copia_en}" junto a cada aviso, para que nadie tome por actual una copia de hace tres días.

**Leyenda fija.** Toda vista del estado crítico lleva el mismo texto, el del ADR 0026 (2.3), que los dos contratos
(`estado_equipo` y `seguridad/qr_estado_equipo`) fijan como único valor posible: "Solo informativo. Este estado lo cargó una
persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: antes de intervenir,
verificá en el equipo el candado y la tarjeta, y consultá al responsable del área." `comprobar.py` falla si los dos contratos
no dicen lo mismo. Otra redacción cambia los dos contratos y los ADR 0025 y 0026 en el mismo pull request.

**Contrato:** `docs/contratos/estado_equipo.schema.json`: un movimiento del historial en la vista `interna` (con `id`, `sitio`
y `actor`) o un vigente en la vista `publica` (sin `id`, `sitio` ni `actor`; con `copia_en`). Coherencia en `comprobar.py`: la
pública no lleva persona, ids ni sitio y solo muestra lo puesto; la interna lleva los tres y no lleva `copia_en`; poner pide
texto. El contrato del QR (`seguridad/qr_estado_equipo.schema.json`, de seguridad-datos) es ese mismo vigente: allá se
alinean el nombre de la fecha (`en`) y `copia_en`.

```sql
-- subir estado_equipo
CREATE TABLE estados_equipo (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  equipo TEXT NOT NULL REFERENCES equipos (codigo),
  accion TEXT NOT NULL CHECK (accion IN ('puesto', 'levantado')),
  tipo TEXT NOT NULL CHECK (tipo IN ('etiqueta_roja', 'restriccion', 'verificar_bloqueo')),
  texto TEXT CHECK (texto IS NULL OR length(texto) <= 200),
  usuario_id TEXT NOT NULL,
  rol TEXT NOT NULL CHECK (rol IN ('supervisor_turno', 'analista_hse')),
  en TEXT NOT NULL,
  CHECK (accion = 'levantado' OR length(trim(coalesce(texto, ''))) > 0)
);
CREATE INDEX estados_equipo_equipo ON estados_equipo (equipo, tipo);
CREATE TRIGGER estados_equipo_sin_update BEFORE UPDATE ON estados_equipo
BEGIN
  SELECT RAISE(ABORT, 'estados_equipo es de solo agregado');
END;
CREATE TRIGGER estados_equipo_sin_delete BEFORE DELETE ON estados_equipo
BEGIN
  SELECT RAISE(ABORT, 'estados_equipo es de solo agregado');
END;
CREATE TRIGGER estados_equipo_sitio BEFORE INSERT ON estados_equipo
WHEN NOT EXISTS (SELECT 1 FROM equipos WHERE codigo = NEW.equipo AND sitio = NEW.sitio)
BEGIN
  SELECT RAISE(ABORT, 'estado de equipo: el equipo no existe en ese sitio');
END;
CREATE TRIGGER estados_equipo_vigente BEFORE INSERT ON estados_equipo
WHEN (NEW.accion = 'puesto') = (coalesce((SELECT accion FROM estados_equipo
                                           WHERE equipo = NEW.equipo AND tipo = NEW.tipo
                                           ORDER BY rowid DESC LIMIT 1), 'levantado') = 'puesto')
BEGIN
  SELECT RAISE(ABORT, 'estado de equipo: no se pone uno vigente ni se levanta uno que no está vigente');
END;
```

```sql
-- bajar estado_equipo
DROP TRIGGER estados_equipo_vigente;
DROP TRIGGER estados_equipo_sitio;
DROP TRIGGER estados_equipo_sin_delete;
DROP TRIGGER estados_equipo_sin_update;
DROP INDEX estados_equipo_equipo;
DROP TABLE estados_equipo;
```

### 3. Observaciones positivas (0016, H33)

**Un solo nombre: `positiva`.** Es el mismo en todos los datos. El texto que ve el operario en el chip es "Buena práctica"
(criterio de la alineación del 10/12/2026; los textos de pantalla los fija producto-docs):

| Dónde | Forma | Sin el campo (fichas viejas) |
|---|---|---|
| chip del celular (`chips` de la cola, ADR 0012) | el valor `"positiva"`; en pantalla, "Buena práctica" | — |
| `ficha_v2`: `observaciones[].campos.positiva` | `{valor, fuente, estado}`, como los demás campos; `valor` booleano | condición |
| `observacion_v1`: `positiva` (arriba) y `ficha.campos.positiva` | booleano, y el mismo campo de la ficha | condición |
| base: `observaciones.positiva` y `positiva_por` | 0 o 1, y `operario` o `revisor` | 0: condición |

**Quién la declara.** El operario, con el chip "Buena práctica" del celular (valor `positiva`): el servidor la pasa a la ficha con `fuente = "declarado"`.
La IA solo propone, con `fuente = "relato"`, cuando el relato lo dice; nunca la deduce (`deducido` y `foto` no valen con
`valor = true`). Una positiva mal puesta saca una condición de "abiertas", de CAPA y de la recurrencia, y ese error cuesta más que
el contrario. Tampoco la saca la IA sola: si el operario puso el chip y el relato describe un peligro, la IA propone
`valor = false` con `fuente = "relato"` y decide la persona. En la base, `positiva_por` solo admite `operario` o `revisor`: lo que
propuso el modelo vive en `datos_ia` (regla 2) y nunca escribe la columna.

**Qué no lleva.** Con `valor = true`: `prioridad_sugerida`, `potencial_dano`, `riesgo_probabilidad` y `riesgo_severidad` en nulo
(los dos de riesgo arman la prioridad); `peligro_inmediato.valor` distinto de `true` y `confirmar_urgencia = false`;
`motivo_prioridad` vacío. Esos cuatro campos no cuentan como faltantes en `observacion_v1.faltantes` (no corresponden), y la
aclaración de un toque nunca pregunta por ellos (no están en su lista, ADR 0014).

**Por dónde pasa.** Una positiva va a la bandeja como cualquier observación y la aprueba una persona (regla 2). Queda **fuera**
de:

- "abiertas": las consultas de abiertas filtran `positiva = 0`. En el informe del QR se listan con el rótulo "Positiva" y no
  suman a `abiertas` ni a `urgentes_abiertas`;
- el mapa de calor (sección 7);
- CAPA: un trigger rechaza crear una acción sobre una positiva y otro rechaza pasar a positiva una observación con una acción
  vigente (primero se anula la acción, con su motivo);
- la recurrencia: un `CHECK` impide que una positiva tenga `serie` (ADR 0013, "Recurrencia: una sola definición");
- toda métrica por persona: ninguna ruta, exportación ni indicador cuenta positivas por reportante, por revisor ni por usuario.
  Se cuentan por sitio y por período. Una prueba lo busca en el código (ver "Cómo se verifica").

Los grupos de la IA proactiva (ADR 0020, en Propuesta) también deberían dejarlas afuera; va en "Qué necesita de otros" porque
este ADR no toca el 0020.

**Fichas viejas.** Ni `ficha_v2` ni `observacion_v1` exigen el campo: una ficha sin `positiva`, con `valor` nulo o con
`valor = false` es una condición. La columna nace en 0 para todas las filas de antes.

**Regla 9.** `positiva` no es un parámetro del pedido a Claude: es un campo opcional más de la salida. Un modelo que lo omite da
una ficha válida que se lee como condición; ningún registro pasa a "a mano" por este campo. El camino sin `tool_choice` forzado no
cambia y `tests/prueba_modelo_sin_forzar.py` lo sigue cubriendo.

```sql
-- subir positiva
ALTER TABLE observaciones ADD COLUMN positiva INTEGER NOT NULL DEFAULT 0 CHECK (positiva IN (0, 1));
ALTER TABLE observaciones ADD COLUMN positiva_por TEXT
  CHECK (positiva_por IS NULL OR positiva_por IN ('operario', 'revisor'))
  CHECK (positiva = 0 OR (positiva_por IS NOT NULL AND serie IS NULL));
CREATE TRIGGER acciones_sin_positiva BEFORE INSERT ON acciones
WHEN EXISTS (SELECT 1 FROM observaciones WHERE registro_id = NEW.registro_id AND idx = NEW.idx AND positiva = 1)
BEGIN
  SELECT RAISE(ABORT, 'una observación positiva no lleva CAPA');
END;
CREATE TRIGGER observaciones_positiva_sin_capa BEFORE UPDATE OF positiva ON observaciones
WHEN NEW.positiva = 1 AND EXISTS (SELECT 1 FROM acciones WHERE registro_id = NEW.registro_id AND idx = NEW.idx
                                                          AND estado <> 'anulada')
BEGIN
  SELECT RAISE(ABORT, 'una observación con CAPA vigente no pasa a positiva: primero se anula la acción');
END;
```

```sql
-- bajar positiva
DROP TRIGGER observaciones_positiva_sin_capa;
DROP TRIGGER acciones_sin_positiva;
ALTER TABLE observaciones DROP COLUMN positiva_por;
ALTER TABLE observaciones DROP COLUMN positiva;
```

### 4. Ronda de inspección sin señal (0017, H34)

**Qué es.** Una persona recorre equipos y en cada uno deja un ítem: `sin_novedad`, `no_accesible` (con motivo) o `con_novedad`.
Los dos primeros no tienen relato, ni IA, ni bandeja. Un `con_novedad` es un registro común (relato, audio, foto, IA y bandeja,
aprobado de a uno) que además lleva su lugar en la ronda.

**Cómo se identifica el equipo.** Con la cámara del teléfono, que lee el QR y abre `/e/CODIGO` (contexto, punto 7): si hay una
ronda en curso, la pantalla del equipo ofrece "Sin novedad", "No accesible" y "Contar una novedad". Si el QR no se lee (sucio,
sin luz, sin etiqueta), el selector de equipos de la captura sirve de respaldo. No se agrega un lector de QR propio (regla 8).
Cada ítem guarda `como`: `qr` o `selector`.

**Orden.** Al guardar un ítem, el celular le asigna `secuencia`, la siguiente de esa ronda, en la misma transacción de IndexedDB
que lee y sube el contador de la ronda (sección 5): dos toques seguidos no pueden sacar el mismo número. Empieza en 1 y en el
celular no tiene huecos. `creado` se guarda como dato informativo y no ordena nada.

**Sin sesión.** Las rutas de captura de la ronda aceptan pedidos sin sesión (regla 4). La ronda guarda `firma`: `sesion` si había
sesión, `dispositivo` si vino con la credencial del dispositivo (ADR 0016) y, si no, `declarado`, que el parte muestra como
"Declarado: sin sesión". El nombre de quien recorre es el que se escribió en el celular. La firma, la persona y el sitio los
fija el primer pedido que llega de esa ronda y no cambian después (5.6 y 5.7).

**No puede ser confidencial.** Si el celular manda una ronda, o un `con_novedad` de una ronda, marcada como confidencial, el
servidor la acepta e ignora la marca (regla 4: la cola no se traba), y la firma queda la que corresponda. El parte
(`ronda.schema.json`) siempre dice `confidencial = false`, y 0018 (seguridad-datos) no custodia un registro con `ronda_id`.
Una ronda dice quién pasó por dónde: esconder la identidad no tiene sentido.

**Envío.** Tres rutas, todas idempotentes por identificador y huella (ADR 0012):

| Ruta | Qué lleva | Respuesta |
|---|---|---|
| `POST /api/v1/rondas/{ronda_id}/items` | un **lote** de hasta 50 ítems `sin_novedad` o `no_accesible`, en orden de `secuencia`, con `reportante` y `version_app` (`ronda_lote.schema.json`; el sitio lo pone el servidor, 5.6) | 200 con `resultados: [{id, status, error}]`, uno por ítem: 201 nuevo, 200 ya estaba con la misma huella, 409 mismo id con otra huella o secuencia ocupada por otro id, 400 inválido. Al lote entero: 400 si el sobre está mal, 413 con más de 50, 409 `ronda_de_otra_persona` (5.7). Contrato: `ronda_lote_respuesta.schema.json`. |
| `PUT /api/v1/registros/{id}` (ADR 0012) | un `con_novedad`: el registro de siempre, con `ronda: {id, secuencia, como}` en los metadatos; el ítem de ronda es el registro, con su mismo id (5.4) | la de ADR 0012 |
| `PUT /api/v1/rondas/{ronda_id}` | el cierre: `iniciada_cliente`, `cerrada_cliente`, `items_declarados` y `huella` | 201 o 200; 409 con otra huella |

El servidor crea la fila de `rondas` con lo primero que llegue de esa ronda (un lote, un registro o el cierre), en la misma
transacción: el orden de llegada no importa, y ese primer pedido fija la firma y el sitio (5.6 y 5.7). Cada ítem del lote se guarda en su propio `SAVEPOINT`, así uno inválido no tira a los
demás. **Un `sin_novedad` no lleva texto ni audio y se acepta así**; un `no_accesible` sin motivo da 400 para ese ítem.
`POST /api/registros` sigue respondiendo 400 a un registro vacío: esa ruta es para relatos, y la cola v2 nunca le manda un ítem
de ronda.

**Parte consolidado.** `GET /api/rondas/{ronda_id}` (con sesión) devuelve la ronda con sus ítems en orden de `secuencia` y
`faltan`: las secuencias que todavía no llegaron, de 1 a `items_declarados` (o a la mayor recibida, si la ronda no cerró). Un hueco
se ve como "Ítem 4: todavía no llegó"; nunca se saltea en silencio. Los `con_novedad` enlazan a su registro y muestran su estado
de revisión. Contrato: `docs/contratos/ronda.schema.json`.

**Visto, de a uno.** `POST /api/rondas/{ronda_id}/items/{item_id}/visto` marca como visto un ítem `sin_novedad` o `no_accesible`
(`supervisor_turno` o `analista_hse`, con sesión). No hay ruta para marcar varios ni la ronda entera (decisión 4), y "visto" no
es "aprobado": no cambia nada más. Un `con_novedad` no se marca visto: se revisa en la bandeja. En la base, un trigger deja
cambiar un ítem solo para marcarlo visto, una sola vez, y otro impide borrarlo.

**Sin corregir ni reemplazar.** Un ítem guardado no cambia ni se borra, ni en el celular ni en el servidor: su contenido es el
de su huella, y un reenvío nunca cambia de contenido. No hay "Corregir" ni "Cambiar" en la pantalla, ni un campo `reemplaza`
en los contratos (`cola` y `ronda` tienen `additionalProperties: false`). Lo que sí puede hacer la pantalla es confirmar antes
de guardar (diseno-ux decide cómo). Si alguien se equivocó, el ítem queda como llegó y se lo dice al revisor; si hay algo que
contar, se cuenta como novedad. Agregar una corrección (un ítem nuevo con `reemplaza` y un parte que diga cuál vale) pide antes
una decisión de producto y después un cambio de este ADR y de los dos contratos.

**El informe del QR** sigue mostrando observaciones; un `sin_novedad` no es una observación y no aparece ahí. Mostrar "Última
ronda: sin novedad, {fecha}" en el QR es otra decisión de producto.

```sql
-- subir rondas
CREATE TABLE rondas (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  reportante TEXT,
  usuario_id TEXT,
  dispositivo_id TEXT,
  firma TEXT NOT NULL CHECK (firma IN ('sesion', 'dispositivo', 'declarado')),
  iniciada_cliente TEXT,
  cerrada_cliente TEXT,
  items_declarados INTEGER CHECK (items_declarados IS NULL OR items_declarados >= 0),
  huella_cierre TEXT,
  version_app TEXT,
  recibida TEXT NOT NULL,
  modificado_en TEXT NOT NULL,
  CHECK (firma <> 'sesion' OR usuario_id IS NOT NULL),
  CHECK (firma <> 'dispositivo' OR dispositivo_id IS NOT NULL),
  CHECK ((cerrada_cliente IS NULL) = (items_declarados IS NULL))
);
CREATE TABLE ronda_items (
  id TEXT PRIMARY KEY CHECK (length(id) <= 64),
  ronda_id TEXT NOT NULL REFERENCES rondas (id),
  sitio TEXT NOT NULL DEFAULT 'principal',
  secuencia INTEGER NOT NULL CHECK (secuencia >= 1),
  equipo TEXT NOT NULL,
  como TEXT NOT NULL CHECK (como IN ('qr', 'selector')),
  resultado TEXT NOT NULL CHECK (resultado IN ('sin_novedad', 'no_accesible', 'con_novedad')),
  motivo TEXT CHECK (motivo IS NULL OR length(motivo) <= 200),
  registro_id TEXT REFERENCES registros (id),
  creado_cliente TEXT,
  huella TEXT NOT NULL,
  recibido TEXT NOT NULL,
  visto_por TEXT,
  visto_rol TEXT CHECK (visto_rol IS NULL OR visto_rol IN ('supervisor_turno', 'analista_hse')),
  visto_en TEXT,
  UNIQUE (ronda_id, secuencia),
  CHECK ((resultado = 'no_accesible') = (length(trim(coalesce(motivo, ''))) > 0)),
  CHECK ((resultado = 'con_novedad') = (registro_id IS NOT NULL)),
  CHECK ((visto_por IS NULL) = (visto_en IS NULL) AND (visto_por IS NULL) = (visto_rol IS NULL)),
  CHECK (resultado <> 'con_novedad' OR visto_por IS NULL),
  CHECK (resultado <> 'con_novedad' OR id = registro_id)
);
ALTER TABLE registros ADD COLUMN ronda_id TEXT;
CREATE TRIGGER ronda_items_mismo_sitio BEFORE INSERT ON ronda_items
WHEN NOT EXISTS (SELECT 1 FROM rondas WHERE id = NEW.ronda_id AND sitio = NEW.sitio)
BEGIN
  SELECT RAISE(ABORT, 'ítem de ronda: la ronda no existe o no es del mismo sitio');
END;
CREATE TRIGGER ronda_items_solo_visto BEFORE UPDATE ON ronda_items
WHEN OLD.visto_por IS NOT NULL OR NEW.ronda_id IS NOT OLD.ronda_id OR NEW.sitio IS NOT OLD.sitio
  OR NEW.secuencia IS NOT OLD.secuencia OR NEW.equipo IS NOT OLD.equipo OR NEW.como IS NOT OLD.como
  OR NEW.resultado IS NOT OLD.resultado OR NEW.motivo IS NOT OLD.motivo OR NEW.registro_id IS NOT OLD.registro_id
  OR NEW.creado_cliente IS NOT OLD.creado_cliente OR NEW.huella IS NOT OLD.huella OR NEW.recibido IS NOT OLD.recibido
BEGIN
  SELECT RAISE(ABORT, 'un ítem de ronda solo cambia para marcarlo visto, una sola vez');
END;
CREATE TRIGGER ronda_items_sin_delete BEFORE DELETE ON ronda_items
BEGIN
  SELECT RAISE(ABORT, 'un ítem de ronda no se borra');
END;
CREATE TRIGGER rondas_firma_fija BEFORE UPDATE ON rondas
WHEN NEW.sitio IS NOT OLD.sitio OR NEW.reportante IS NOT OLD.reportante OR NEW.usuario_id IS NOT OLD.usuario_id
  OR NEW.dispositivo_id IS NOT OLD.dispositivo_id OR NEW.firma IS NOT OLD.firma
BEGIN
  SELECT RAISE(ABORT, 'la firma, la persona y el sitio de la ronda los fija el primer pedido');
END;
```

```sql
-- bajar rondas
DROP TRIGGER rondas_firma_fija;
DROP TRIGGER ronda_items_sin_delete;
DROP TRIGGER ronda_items_solo_visto;
DROP TRIGGER ronda_items_mismo_sitio;
ALTER TABLE registros DROP COLUMN ronda_id;
DROP TABLE ronda_items;
DROP TABLE rondas;
```

### 5. Cola v2 del celular: una sola migración de IndexedDB

H5 (ADR 0012) y H34 (la ronda) necesitan cambiar IndexedDB. Se hace **una sola** subida de versión, de 1 a 2, que deja listo lo
de las dos: si la ronda sale después que H5, su almacén ya existe vacío y no hace falta una versión 3.

```js
const r = indexedDB.open('obsex', 2);
r.onupgradeneeded = (ev) => {
  const db = r.result, t = r.transaction;
  if (ev.oldVersion < 1) db.createObjectStore('cola', { keyPath: 'uuid' });
  if (ev.oldVersion < 2) {
    const cola = t.objectStore('cola');
    cola.createIndex('por_ronda', ['ronda_id', 'secuencia']);   // solo indexa los ítems que tienen los dos
    db.createObjectStore('rondas', { keyPath: 'id' });           // {id, iniciada, cerrada, proxima_secuencia,
                                                                 //  reportante, usuario_al_guardar} (5.2)
    cola.openCursor().onsuccess = (e) => {                       // convierte cada ítem v1, dentro de la misma transacción
      const c = e.target.result;
      if (!c) return;
      c.update(itemV1aV2(c.value));
      c.continue();
    };
  }
};
r.onblocked = () => { usarRespaldo(); avisar('Cerrá las otras pestañas de ObseX para terminar de actualizar.'); };  // 5.1
// y en la base ya abierta: db.onversionchange = () => { db.close(); avisarRecarga(); };
```

Reglas de la subida:

- **Según `oldVersion`:** una instalación nueva (0) crea todo; una v1 crea lo que falta y convierte cada ítem; una v2 no hace
  nada.
- **Nada asíncrono adentro.** La transacción de la subida se cierra sola si se espera algo que no sea un pedido de IndexedDB.
  `crypto.subtle.digest` es asíncrono, así que la huella no se calcula acá: queda en `null` y la calcula el envío antes del primer
  `PUT` (o el servidor, por http, ADR 0012). Lo mismo el `sha256` de cada adjunto.
- **Conversión de un ítem v1** (`static/app.js:243-245` y `366-367`):

| v1 | v2 |
|---|---|
| `tipo: 'respuesta'` | `tipo: 'aclaracion'`, con el mismo `registro_id` |
| `estado: 'pendiente'` o `'enviando'` | `guardado` (un `enviando` es un envío que se cortó) |
| `estado: 'enviado'` | `entregado`, `metadatos_confirmados: true`, adjuntos con `completo: true` |
| `estado: 'error'` | `requiere_atencion`, con el mismo `ultimo_error` (nunca se borra) |
| `audio` y `foto` (Blob) | un adjunto cada uno: `{tipo, mime: blob.type, bytes: blob.size, sha256: null, recibidos: 0, completo, datos: blob}` |
| `reenviado: true` | `reenvios_404: 1` |
| `server` | `vista_servidor`, recortada a lo que muestra la tarjeta, con `consultado_en: null` (5.3) |
| `sinFirma` | se descarta: `usuario_al_guardar: null` en todos los ítems, porque v1 no guardaba de quién era la sesión (5.2) |
| `duracion` | se descarta: el servidor no la usa |
| — | `huella: null`, `chips: []`, `hora_declarada: null`, `version_app: 'v1-migrado'`, `intentos` igual, `proximo_intento: null`, `ultimo_status: null`, y los campos de ronda en `null` |

  H5 ya pide la prueba: "una base v1 con `pendiente`, `enviando` y `error` abre como v2 sin perder nada".

**Ítems de ronda en la cola.** Dos tipos nuevos en `cola.schema.json`: `ronda_item` (`sin_novedad` o `no_accesible`, sin
adjuntos) y `ronda_cierre`. Un `con_novedad` es un ítem `registro` con `ronda_id`, `secuencia` y `resultado = "con_novedad"`.
La coherencia la revisa `comprobar.py` (un ítem de ronda sin secuencia no vale).

**Envío en lote, en orden y sin trabarse.**

1. Para cada ronda con ítems `ronda_item` listos (`guardado`, o `esperando_reintento` con la hora cumplida), el envío los toma
   por el índice `por_ronda`, en orden de `secuencia`, en lotes de hasta 50.
2. Cada ítem toma el resultado que le toca en `resultados`: 200 o 201 pasa a `entregado`; 400 o 409, a `requiere_atencion`, con
   el error en pantalla y sin borrar nada. Los demás ítems del lote siguen su camino: uno que falla no frena al resto.
3. Si falla el lote entero, cada ítem sigue la tabla de 5.8. La cola sigue con lo que no es de esa ronda (sin bloqueo de
   cabeza, ADR 0012).
4. Los `con_novedad` van por el camino de un registro (metadatos y después adjuntos), en orden de `secuencia` dentro de su ronda.
5. El `ronda_cierre` se manda cuando ya llegó algún ítem o novedad de su ronda, o cuando ninguno queda por salir (todos
   entregados, en "Requiere atención" o quitados), sin esperar a que lleguen todos: si falta alguno, el parte lo muestra en
   `faltan` hasta que llegue. Así el primer pedido de la ronda trae un equipo y de ahí sale el sitio (5.6).
6. Lo que no es de una ronda se manda como hoy. El orden entre registros independientes no cambia ningún resultado; `creado`
   sigue siendo un dato informativo.

**Códigos que la cola trata igual (amplía el ADR 0012).** frontend-campo midió que un `PUT` o `POST` a una ruta que el
servidor no tiene contesta 405, no 404; el código lo confirma: `app/main.py:962` monta `static/` en `/` con `StaticFiles`, que
contesta 405 a todo método que no sea `GET` o `HEAD` (Starlette 1.10, `staticfiles.py:119-120`). Un `GET` sí da 404. Las rutas
de la sección 4 aceptan el método que usa la cola, así que un 405 solo sale de ese montaje. Desde este ADR:

| Respuesta | Qué hace la cola | Transición (`cola_transiciones.json`) |
|---|---|---|
| 404 o 405 a un registro o una aclaración (`PUT /api/v1/...`) | servidor sin rutas v1: reenvía por la ruta vieja (`POST /api/registros` o `/respuesta`) con el mismo `id`, una vez | `enviando_metadatos → guardado` |
| 404 o 405 a un trozo de adjunto | el servidor no conoce el registro o perdió las rutas v1: reenvía los metadatos, una vez | `subiendo_adjunto → guardado` |
| 404 o 405 al lote o al cierre de una ronda | el servidor todavía no recibe rondas: los ítems quedan en el celular, en `esperando_reintento` con espera larga (una hora), sin sumar intentos, y la pantalla lo dice (el texto lo fija producto-docs; frontend-campo propone "El servidor todavía no recibe rondas"). **Nunca** van por `POST /api/registros`: un `sin_novedad` daría 400 y se perdería, y con un texto inventado sería una condición falsa (regla 3) | `enviando_metadatos → esperando_reintento` (nueva) |
| 404 o 405 a un `con_novedad` | es un registro: sale por la ruta vieja como cualquier otro, porque el relato no espera (reglas 4 y 5). El enlace con la ronda no viaja por esa ruta, y el parte muestra esa secuencia en `faltan`, a la vista | `enviando_metadatos → guardado` |
| 2xx sin el JSON esperado (el `id` del ítem; en un lote, `resultados` con una entrada por ítem) | portal de Wi-Fi u otro intermediario: se trata como sin red, nunca como `entregado` | `enviando_metadatos → esperando_reintento` |

Un ítem de ronda pasa de `guardado` a `enviando_metadatos` mientras viaja el lote o el cierre, y de ahí a `entregado`,
`requiere_atencion` o `esperando_reintento`; nunca a `subiendo_adjunto`. El único estado nuevo es `en_respaldo` (5.1).
`comprobar.py` sigue revisando que cada estado tenga entrada y salida y que ninguno atrape.

#### Lo que faltaba definir (10/12/2026)

frontend-campo encontró ocho huecos al diseñar la cola v2 (`docs/propuestas/frontend/campo-cola-v2.md`, 7.1). Quedan
decididos así; cada uno tiene su ejemplo en `docs/contratos/ejemplos/` y lo revisa `comprobar.py`.

**5.1 Migración bloqueada: una base de respaldo (regla 4).** Con una pestaña vieja abierta, la subida a v2 queda bloqueada
(`onblocked`) hasta que esa pestaña se cierra, y lo capturado mientras tanto quedaría solo en la memoria de la pestaña nueva: si
se cierra antes que la vieja, se pierde. frontend-campo comprobó en Chromium que otra base sí abre. Decisión:

- Una segunda base, `obsex-respaldo`, con la versión 1 fija: **no sube nunca**, así nunca se bloquea. Un solo almacén,
  `pendientes` (`keyPath: 'uuid'`).
- Mientras `obsex` no abre (bloqueada o con error), Guardar escribe el ítem en el respaldo, con la forma de `cola.schema.json` y
  el estado `en_respaldo`, y recién entonces la pantalla dice "Guardado en el celular". Si tampoco abre el respaldo, la pantalla
  lo dice y no descarta lo capturado (ADR 0012, sección 5).
- Al respaldo van registros y aclaraciones, nunca ítems de ronda: el contador de la ronda (`proxima_secuencia`) vive en `obsex`,
  y una secuencia inventada rompería el orden. La pantalla de la ronda dice que está en pausa hasta cerrar las otras pestañas;
  una novedad que no puede esperar se cuenta con la captura de siempre, como registro suelto del mismo equipo.
- Cuando `obsex` abre (y en cada arranque), cada ítem del respaldo pasa a `cola` en una transacción que primero lo busca por
  `uuid`: si no está, lo agrega en `guardado`; si está, no lo toca (nunca pisa uno que ya avanzó). Terminada esa transacción, se
  borra del respaldo. Si algo se corta en el medio, la vuelta siguiente repite el paso sin duplicar.
- Lo del respaldo no se envía desde ahí: sale cuando pasa a la cola, así hay una sola cola y un solo ciclo de envío. Mientras
  tanto la pantalla dice que se envía al terminar de actualizar y que hay que cerrar las otras pestañas (texto de
  producto-docs); la pestaña vieja sigue enviando lo suyo. El puente de frontend-campo (obsex-v10, con `onversionchange`)
  acorta estos bloqueos.
- En `cola_transiciones.json`, `en_respaldo` es un estado: entra desde `inicio` y sale a `guardado` (abrió `obsex`) o a `fin`
  (Quitar, con confirmación).
- **Sin verificar:** Safari en iPhone. calidad-pruebas lo prueba a mano antes de darlo por bueno.

**5.2 La firma de cada captura: `usuario_al_guardar`.** v1 guardaba `sinFirma` para no mandar la sesión con un relato hecho "sin
entrar"; sin ese dato, el relato saldría con la sesión de quien entre después. Comparar el nombre escrito con el de la sesión
falla con dos personas del mismo nombre. Decisión:

- Cada ítem guarda `usuario_al_guardar`: quién tenía la sesión abierta cuando se tocó Guardar (el `id` del usuario que da
  `GET /api/acceso/estado` desde H6; hasta H6, el correo que ya devuelve, en minúsculas), o `null` si se guardó sin entrar.
- Al enviar, la cookie de sesión va **solo** si `usuario_al_guardar` no es nulo y es el usuario de la sesión de ese momento. Si
  no, el pedido sale con `credentials: 'omit'` y el servidor lo firma `declarado`, con el nombre escrito. Nada sale firmado por
  otra persona; lo peor que pasa es que algo hecho con sesión llegue como declarado, que dice menos y no algo falso (regla 3).
- La credencial del dispositivo (H6) va siempre: identifica el celular, no a la persona. seguridad-datos la mantiene aparte de la
  cookie de sesión, para que omitir una no omita la otra.
- Con sesión, `reportante` es el nombre de la sesión: un ítem con `usuario_al_guardar` y sin nombre no vale.
- Migración de v1: `usuario_al_guardar` queda en `null` en todos los ítems, porque v1 no guardaba de quién era la sesión. Lo que
  quedó pendiente de v1 llega como declarado, con el nombre que tenía.
- En la ronda, `usuario_al_guardar` y `reportante` se fijan al tocar "Empezar ronda" (almacén `rondas`) y se copian en cada ítem
  y en el cierre: una ronda no mezcla firmas.

**5.3 Lo que dijo el servidor: `vista_servidor` (reglas 1 y 5).** v1 guardaba en el ítem la última respuesta del servidor
(`server`), y de ahí salían la prioridad, el rótulo "simulado" y el "Avisar ya". Si se descarta, después de actualizar y sin
señal desaparece el aviso de lo ya enviado. Decisión:

- El ítem guarda `vista_servidor`: la última respuesta de `GET` del registro, recortada a lo que muestra la tarjeta: `estado`,
  `modo`, las observaciones con `urgente`, `motivo`, `prioridad`, `resumen`, `lugar` y `estado_revision`, las `preguntas`,
  `puede_responder`, `respondido` y `consultado_en`. Sin la transcripción ni lo demás: el contrato no lo admite.
- Va en el ítem de IndexedDB y no en `localStorage`: se guarda y se borra con el ítem, y la migración la copia en la misma
  transacción (si la subida se aborta, no queda nada a medias).
- Solo la reemplaza una respuesta más nueva del servidor. No la borran la falta de señal, una recarga, la migración ni un 404 al
  consultar (v1 la ponía en `null` al reenviar). La tarjeta dice de cuándo es: "Según el servidor, a las {consultado_en}".
- Migración de v1: `server` pasa a `vista_servidor`, recortada, con `consultado_en: null` ("antes de actualizar").
- Solo un `registro` la lleva, y un urgente guarda su motivo, que es el texto del "Avisar ya".

**5.4 La novedad de ronda no tiene un id aparte.** El `PUT` pedía `ronda.item_id` y la cola no tenía dónde guardarlo. Decisión:
en un `con_novedad`, el ítem de ronda **es** el registro. Su `id` en `ronda_items` es el `uuid` del registro, y `registro_id`
repite ese valor (un `CHECK` de 0017 lo exige). El `PUT /api/v1/registros/{id}` lleva `ronda: {id, secuencia, como}`, sin
`item_id`, y la cola no suma campos. El parte lo muestra igual: en un `con_novedad`, `id` = `registro_id`.

**5.5 Servidor sin rutas de ronda.** Queda como dice la tabla de códigos de arriba: 404 o 405 al lote o al cierre deja los ítems
en `esperando_reintento`, con `proximo_intento` a una hora, sin sumar intentos y nunca por `POST /api/registros`. Además:

- Desde H5, `PUT /api/v1/registros/{id}` acepta la clave `ronda` y, si el servidor todavía no tiene rondas, la ignora: la
  novedad entra igual (reglas 4 y 5) y su secuencia aparece en `faltan` cuando la ronda llegue. Un servidor con H5 y sin H34 no
  frena una novedad.
- Un ítem de ronda o un cierre nunca va por la ruta vieja (`reenvios_404` queda en 0).
- La combinación aparece solo si el servidor vuelve atrás: la aplicación la sirve el mismo servidor, así que un celular con la
  pantalla de ronda la sacó de un servidor que tenía las rutas.

**5.6 El sitio de la ronda lo pone el servidor.** El celular no sabe de qué sitio es un equipo (la lista pública no lo dice, ADR
0026) y no tiene que decidirlo. Decisión:

- El lote no lleva `sitio`: `ronda_lote.schema.json` no lo admite, y el servidor responde 400 al sobre.
- El servidor lo fija con el primer pedido de la ronda, con la regla del ADR 0016 para los registros: el sitio del equipo del
  primer ítem; si el equipo no está registrado, el del dispositivo; si no, el del usuario; si no, `sin_sitio`. Cada ítem toma el
  sitio de su ronda; un ítem de un equipo de otro sitio se acepta igual (regla 4).
- Para que el primer pedido traiga un equipo, el cierre espera a que llegue algún ítem o novedad (regla 5 del envío). Una ronda
  sin ítems toma el sitio del dispositivo, del usuario o `sin_sitio`.

**5.7 La firma de la ronda la fija el primer pedido.** El pedido que crea la fila de `rondas` (lote, novedad o cierre) fija
`firma`, `usuario_id`, `dispositivo_id`, `reportante` y `sitio`, y el trigger `rondas_firma_fija` impide cambiarlos después: la
firma nunca sube (un pedido posterior con sesión no vuelve `sesion` una ronda `declarado`) ni baja.

- Un pedido posterior sin sesión se acepta: el `id` de la ronda es un `uuid` que solo conoce ese celular.
- Un pedido posterior con la sesión de **otra** persona, o con otra credencial de dispositivo, responde 409
  `ronda_de_otra_persona` al lote entero (o al cierre). Con la regla de 5.2 no pasa; si pasa, es un error que tiene que
  verse. Una novedad en ese caso no se rechaza: entra como registro con su propia firma (reglas 4 y 5), queda en la ronda con
  su secuencia, y la firma de la ronda no cambia.

**5.8 Si falla el lote entero.** Qué hace el celular con cada respuesta al lote (el cierre se trata igual, como un ítem solo):

| Respuesta | Sus ítems | El ciclo |
|---|---|---|
| 200 con `resultados` (`ronda_lote_respuesta.schema.json`) | cada uno según su `status`: 200 o 201, `entregado`; 400 o 409, `requiere_atencion` con su `error`; el que no tiene resultado, `esperando_reintento` | sigue |
| 2xx sin ese JSON (portal de Wi-Fi) | `esperando_reintento`, como sin red; nunca `entregado` | corta, como sin red |
| sin red o tiempo agotado | suman un intento y pasan a `esperando_reintento` (espera del ADR 0012) | corta; en la vuelta siguiente salen los demás |
| 401, 403, 408, 429 o 5xx | suman un intento y pasan a `esperando_reintento` (espera del ADR 0012, o `Retry-After`) | sigue con lo que no es de esa ronda |
| 404 o 405 | `esperando_reintento` a una hora, sin sumar intentos (5.5) | sigue |
| 413 | el celular parte el lote a la mitad y lo manda de nuevo en la misma pasada; un ítem solo con 413 pasa a `requiere_atencion` | sigue |
| 400 al sobre o 409 `ronda_de_otra_persona` | todos pasan a `requiere_atencion` con el error; nada se borra y "Reintentar" los vuelve a `guardado` | sigue con lo demás |


### 6. Reporte confidencial por sitio (0018, H35, reservado)

Solo después de H6, H7 y del dictamen del abogado (decisión 5). El SQL lo escribe **seguridad-datos**, con el formato de ADR
0010, en un ADR suyo. Este ADR reserva el número y fija lo que la migración tiene que cumplir:

- **Por sitio y apagado de entrada.** Una política por sitio (confidencial sí o no). Prenderla pide la referencia al dictamen del
  abogado y queda en la auditoría (ADR 0017).
- **Custodia.** En un registro confidencial, `reportante`, `usuario_id` y `dispositivo_id` no quedan en `registros` sino en una
  tabla de custodia que ninguna ruta de la bandeja lee.
- **Revelación por dos.** La pide, con un motivo, una persona con `identidad.revelar`, que la matriz da solo a `analista_hse`
  del sitio (ADR 0026, 1.2); la aprueba otra distinta, con el mismo permiso en el mismo sitio. Nunca el Administrador ni un
  `supervisor_turno`. Cada paso queda en la auditoría. La base lo hace cumplir con `CHECK` (quien pide no es quien aprueba;
  rol permitido).
- **El audio queda fuera de la bandeja.** La voz identifica. Para un registro confidencial, la ruta del audio responde 404 a
  todos y la bandeja muestra solo la transcripción limpia. La foto queda a criterio de seguridad-datos y del abogado.
- **La ronda no puede ser confidencial:** un registro con `ronda_id` no se custodia; si llega marcado, se acepta y se ignora la
  marca (sección 4).

### 7. Plano y mapa de calor (0019, H36, después del piloto, reservado)

- **Modelo.** Planta = sitio (0002). Sector = ubicación técnica con `padre` (0012: `equipos.tipo_objeto = 'ubicacion_tecnica'`).
  Un plano es una imagen por sitio o por sector, guardada en `datos/planos/`, con su `sha256`, su ancho y su alto. Un pin ubica
  un equipo o una ubicación técnica en el plano, con coordenadas relativas (`x` e `y` entre 0 y 1).
- **Ubicación de una observación.** En el piloto sale del QR: el equipo del registro lleva a su pin o al pin de su sector.
  Después del piloto, una persona en la PC puede tocar el plano para ubicar una observación sin QR: se guardan `plano_id`, `x`,
  `y` y `ubicada_por` (`qr` o `persona`). La IA no ubica.
- **Mapa de calor** (en la PC, no en el celular):
  - cuenta **condiciones**, no reportes: observaciones `aprobada` o `corregida`, sin `resuelta_en` y con `positiva = 0`; si se
    acepta la agrupación de ADR 0020, un grupo cuenta una vez;
  - **crítico** = `urgente_ahora` (peligro inmediato) o `prioridad_sugerida = 'alta'` en `datos_final`;
  - lo `pendiente` va en **otra capa**, apagada de entrada, que no suma a la principal;
  - lo **simulado** no se dibuja y se cuenta: "N observaciones del modo de prueba no se muestran" (regla 1);
  - lo que **no tiene ubicación** (sin equipo, o con un equipo sin pin) va a una **lista aparte** junto al plano, nunca a un punto
    inventado (regla 3).
- **Migración 0019** (arquitectura, al llegar a H36): `planos`, `pines` y, en `observaciones`, las columnas de la ubicación sobre
  el plano. Se escribe entonces, para no fijar ahora un modelo que el piloto puede cambiar.

### 8. Dónde caen las rutas nuevas (partición de H4)

Ninguna entra a `app/main.py` (congelamiento de ADR 0008): cada una entra cuando exista su módulo de `app/rutas/`. Los servicios
siguen el patrón de ADR 0009: la transacción la abre el servicio, la auditoría va con `servicios.auditoria.agregar(c, ...)` en la
misma transacción, y los rechazos son `Rechazo`, no `HTTPException`.

| Ruta | Quién | `rutas/` | `servicios/` | `bd/` | Desde |
|---|---|---|---|---|---|
| `POST /api/v1/rondas/{id}/items` (lote) | celular, sin sesión | `celular.py` | `rondas.py` (nuevo) | `rondas.py` (nuevo) | H4 paso 7 y H5 |
| `PUT /api/v1/rondas/{id}` (cierre) | celular, sin sesión | `celular.py` | `rondas.py` | `rondas.py` | H4 paso 7 |
| `PUT /api/v1/registros/{id}` con `ronda` | celular, sin sesión | `celular.py` | `registros.py`, que llama a `rondas.py` | `registros.py`, `rondas.py` | H4 paso 7 y H5 |
| `GET /api/rondas` y `GET /api/rondas/{id}` (parte) | revisor con sesión | `revision.py` | `rondas.py` | `rondas.py` | H4 paso 8 |
| `POST /api/rondas/{id}/items/{item}/visto` | `supervisor_turno` o `analista_hse` | `revision.py` | `rondas.py` y auditoría | `rondas.py` | H4 paso 8 y H7 |
| `POST /api/equipos/{codigo}/estados` (poner) y `POST /api/equipos/{codigo}/estados/{tipo}/levantar` | `supervisor_turno` o `analista_hse` | `equipos.py` | `estados_equipo.py` (nuevo) y auditoría | `estados_equipo.py` (nuevo) | H4 paso 7, H6 y H7 |
| `GET /api/equipos/{codigo}/estados` (historial, vista interna) | revisor con sesión | `equipos.py` | `estados_equipo.py` | `estados_equipo.py` | H4 paso 7 y H6 |
| `GET /api/equipos` (con `copia_en` y `estados_criticos`) y el informe del QR (vigentes; positivas fuera de los totales) | público | `equipos.py` | `equipos.py`, que lee de `estados_equipo.py` | `equipos.py`, `observaciones.py` | H4 paso 7 |
| revisar con `positiva` (la ruta de revisión que ya existe) | revisor | `revision.py` | `revision.py` (y `ficha.py`, ADR 0014) | `observaciones.py` | H4 paso 8 y H10 |
| planos, pines y mapa | revisor en la PC | `planos.py` (nuevo) | `planos.py`, `mapa.py` (nuevos) | `planos.py` (nuevo) | H4 paso 9 y H14 |
| pedir y aprobar una revelación | `analista_hse` del sitio, dos personas distintas (ADR 0026); nunca el Administrador | `confidencial.py` (nuevo, seguridad-datos) | `custodia.py` (nuevo, seguridad-datos) | `custodia.py` | H4 paso 9, H6 y H7 |

Los módulos nuevos (`servicios/rondas.py`, `estados_equipo.py`, `planos.py`, `mapa.py` y `custodia.py`, con sus pares en `bd/`)
entran a la tabla de dueños en el paso 9 de H4: `rondas`, `estados_equipo`, `planos` y `mapa` para backend-ia; `custodia` para
seguridad-datos. `tests/prueba_rutas.py` suma cada ruta nueva a su lista fija en el mismo pull request que la crea.

### 9. Revisión contra las reglas

| Regla | Cómo la cumple este diseño |
|---|---|
| 1. Nada simulado como real | El estado crítico y la ronda no pasan por la IA: no hay contenido simulado. Una positiva propuesta en modo de prueba lleva el rótulo como cualquier ficha. El mapa excluye lo simulado y dice cuánto excluyó. Los `con_novedad` son registros comunes, con su rótulo. |
| 2. La IA propone, decide una persona | `estados_equipo.rol` solo admite dos roles de personas y el contrato exige `actor.tipo = "usuario"`. `positiva_por` no admite `ia`; lo que propone el modelo queda en `datos_ia`. Los ítems sin relato no pasan por la IA y los marca vistos una persona, de a uno; las novedades se aprueban en la bandeja, de a una. |
| 3. No inventar datos | Una positiva no se deduce: la declara el operario o la dice el relato. En una positiva, la prioridad y el potencial de daño quedan nulos, sin rellenar. El mapa no pone en el plano lo que no tiene ubicación. Un hueco de la ronda se muestra como hueco, y un ítem no se corrige después. |
| 4. Sin señal primero | La ronda se acepta sin sesión (`declarado`); la secuencia se asigna en el celular; el lote devuelve un resultado por ítem y la cola no se traba; el estado crítico viaja en la lista guardada, con su `copia_en`; el QR se lee con la cámara y abre la aplicación sin red (`static/sw.js:28`). El estado crítico nunca bloquea capturar. Un 404 o 405 de un servidor sin las rutas nuevas, o un portal de Wi-Fi, no pierden nada ni marcan nada como entregado (sección 5). Con la actualización bloqueada, lo capturado va a `obsex-respaldo` y no se pierde (5.1); nada sale firmado con una sesión ajena (5.2). |
| 5. Peligro inmediato | La leyenda fija del estado crítico dice que no reemplaza el bloqueo y etiquetado, como la aplicación no reemplaza el aviso por radio. Una positiva no puede ser urgente. Ninguna pantalla muestra un equipo como liberado. En la ronda, "Contar una novedad" lleva a la captura de siempre, con su aviso de radio o teléfono. El "Avisar ya" de lo ya enviado sigue a la vista sin señal y después de actualizar (`vista_servidor`, 5.3). |
| 8. Pocas dependencias | Ningún paquete nuevo: sin lector de QR propio (cámara del teléfono); el plano es una imagen y el mapa se dibuja con SVG o canvas del navegador. |
| 9. `tool_choice` | `positiva` es un campo opcional de la salida, no un parámetro del pedido; un modelo que lo omite da una ficha válida. Lo demás no usa la IA. |
| 12. Service worker | La pantalla de la ronda vive en `index.html` y `app.js`; si se suma un archivo (por ejemplo `ronda.js`, o `plano.html` en H36), va a la lista de `static/sw.js` y sube `obsex-vN`. La lectura del QR sin red depende de la respuesta de navegación de `static/sw.js:28`, y una prueba la cubre. |

## Consecuencias

- **Se gana:** las cuatro capacidades que pidió el dueño, con el mismo "decide una persona" y el mismo "sin señal primero"; la
  ronda deja constancia de lo recorrido aunque no haya novedades; el estado crítico deja historial de quién lo puso y quién lo
  levantó.
- **Cuesta:** tres tablas nuevas y dos tipos de ítem más en la cola, con sus pruebas; marcar vistos de a uno puede ser lento en
  rondas largas (lo decidió el dueño; si el piloto lo muestra, se le vuelve a preguntar); las rutas no entran hasta el paso 7 de
  H4.
- **Riesgos:** `equipos.codigo` es global: dos sitios no pueden repetir un código. Si el multi-sitio de la Etapa 2 lo cambia a
  `(sitio, codigo)`, `estados_equipo` y `ronda_items` ya guardan `sitio`. La lista de equipos con su estado crítico es pública:
  el texto del aviso no puede llevar nombres (lo avisa la pantalla de carga y lo revisa seguridad-datos).
- **Corregido en la alineación:** los ADR 0020 a 0022 citan sus migraciones como 0020 a 0024, y la del ADR 0024 (`uso_ia`)
  tiene su fila, la 0025, en la tabla del ADR 0013.

## Qué necesita de otros

- **seguridad-datos:** los nombres de acciones, roles y eventos son los del ADR 0026 y la matriz (`equipo_estado.poner`,
  `equipo_estado.levantar`, `ronda.registrar`, `ronda.ver`, `ronda.marcar_visto`, `identidad.revelar`); faltan
  `equipo_estado.historial` y los eventos por ítem de ronda visto y `observacion.positiva_cambiada` (alineación, sección
  seguridad-datos). En `seguridad/qr_estado_equipo.schema.json`: la fecha con el nombre `en` y `copia_en`. El ADR y la
  migración 0018; qué pasa con la foto en el confidencial; la credencial del dispositivo aparte de la cookie de sesión
  (5.2).
- **backend-ia:** `positiva` en `prompts/esquema_respuesta.json` y en `prompts/sistema_estructurar.md` (proponerla solo si el
  relato lo dice, nunca deducirla); el chip "Buena práctica" (`chips: ["positiva"]`) pasa a la ficha con `fuente = "declarado"`; los módulos `m0015` a `m0017`,
  y los servicios y las rutas de la sección 8 cuando llegue su paso. De la cola v2: el `id` del usuario en
  `GET /api/acceso/estado` (H6); desde H5, `PUT /api/v1/registros/{id}` acepta e ignora `ronda` (5.5); el sitio y la firma
  de la ronda con el primer pedido y el 409 `ronda_de_otra_persona` (5.6 y 5.7); los contratos `ronda_lote` y
  `ronda_lote_respuesta`.
- **frontend-campo:** la subida a IndexedDB v2, junto con H5; la pantalla de la ronda; el estado crítico en el QR y en la lista,
  con "Estado al …"; el chip "Buena práctica"; los códigos de la sección 5; de 5.1 a 5.8, la base `obsex-respaldo`,
  `usuario_al_guardar`, `vista_servidor`, la espera del cierre y la tabla de la falla del lote.
- **diseno-ux:** la leyenda y el color del estado crítico (variables de `:root`, regla 11; nada verde que sugiera "liberado"); el
  chip "Buena práctica"; los colores del mapa.
- **producto-docs:** textos de pantalla y glosario (positiva, ronda, parte, visto, estado crítico); dejar escrito en
  `docs/producto/metricas.md` que las positivas no se miden por persona; los textos de 5.1 (guardado en el respaldo, ronda
  en pausa), de 5.3 ("Según el servidor, a las …") y de 5.5 (el servidor todavía no recibe rondas).
- **calidad-pruebas:** las pruebas de "Cómo se verifica", y a mano el respaldo de 5.1 en Safari de iPhone.
- **El dueño, por el director:** dónde entra el Bloque C3 en el calendario (antes del piloto, corriéndolo, o durante el piloto).

## Qué la haría cambiar

- Que el piloto muestre que marcar vistos de a uno no se sostiene: haría falta otra decisión del dueño, no un cambio técnico.
- Que el abogado pida algo que la custodia en una tabla no cubre (por ejemplo, cifrar la identidad con una clave que no esté en
  el servidor).
- Que leer el QR con la cámara no abra la aplicación sin red en los teléfonos del piloto (T11): habría que repensar el respaldo
  del selector, no sumar un lector propio sin acordarlo (regla 8).
- Que el multi-sitio cambie la clave de `equipos`.

## Dónde se ve en el código

Todavía en ningún lado: es diseño. Cuando se haga: `app/bd/migraciones/m0015_estado_equipo.py`, `m0016_positiva.py` y
`m0017_rondas.py`; `app/servicios/estados_equipo.py` y `rondas.py`; `app/rutas/celular.py`, `equipos.py` y `revision.py`;
`static/app.js` (IndexedDB v2, ronda, chip y estado crítico); `prompts/esquema_respuesta.json`.

## Cómo se verifica

- **Ya, en esta propuesta:** `python docs/contratos/comprobar.py` sube 0015, 0016 y 0017 entre la 0012 y las de la IA proactiva;
  prueba sus `CHECK` y triggers con filas ficticias (un estado puesto por un rol que no corresponde, poner uno vigente, editar o
  borrar el historial, una positiva puesta por la IA, una positiva con serie o con CAPA, un ítem sin secuencia o con la secuencia
  repetida, un `no_accesible` sin motivo, un ítem de otro sitio, marcar visto dos veces), y las baja dejando el esquema igual.
  Los contratos `estado_equipo`, `ronda`, `cola`, `ficha_v2` y `observacion_v1` tienen ejemplos válidos e inválidos (un estado
  puesto por la IA, un texto de más de 200 caracteres, una vista pública con id o sitio, una ronda sin secuencia, una positiva
  con prioridad); `comprobar.py` también compara la leyenda, los tipos y el tope del texto con el contrato del QR de
  seguridad-datos. De la cola v2 (5.1 a 5.8), un ejemplo por caso: un registro `en_respaldo` y un ítem de ronda en el
  respaldo (inválido); con sesión y sin nombre (inválido); `vista_servidor` con un urgente y simulado, en un ítem de ronda
  (inválido) y con la transcripción (inválido); una novedad con un id distinto del de su registro (inválido, también en la
  base); un ítem de ronda esperando por un 405 y uno por la ruta vieja (inválido); un lote con `sitio` (inválido); la firma
  o el sitio de una ronda cambiados después (la base lo rechaza); un lote entero rechazado en `requiere_atencion` y una
  respuesta al lote con un 409 sin error (inválida).
- **Cuando se haga** (lo arma calidad-pruebas):
  - `prueba_api.py`: registrar sobre un equipo con etiqueta roja da la misma respuesta que sin ella; `GET /api/equipos` y el
    informe del QR traen tipo, texto, fecha y `copia_en` y ningún nombre, id ni sitio; un lote con un ítem inválido guarda los otros y da 400 solo para
    ese; un lote con `sitio` da 400; un pedido con la sesión de otra persona da 409 `ronda_de_otra_persona`; reenviar el mismo lote da 200 en cada ítem sin duplicar; un `sin_novedad` sin texto se acepta; el parte muestra `faltan`
    con un hueco; marcar visto un `con_novedad` da 409; poner un estado sin sesión da 401 y con rol `operario`, 403; una acción de
    CAPA sobre una positiva da 409; `abiertas` del QR no cuenta positivas.
  - `prueba_navegador.py`: una base v1 con `pendiente`, `enviando` y `error` abre como v2 sin perder nada; una ronda de 5 ítems sin
    red numera de 1 a 5 aunque el reloj del celular retroceda; con el servidor rechazando el ítem 3, llegan 1, 2, 4 y 5 y el 3
    queda en "Requiere atención"; `/e/P-101` sin red abre la pantalla del equipo con la ronda en curso; la leyenda fija se ve en
    el QR; con el servidor contestando 405 a `/api/v1/**`, los registros salen por la ruta vieja y los ítems de ronda quedan
    en el celular; un 200 con HTML (portal de Wi-Fi) no marca nada como entregado; con una pestaña v1 abierta, un relato
    guardado en la pestaña nueva sigue en `obsex-respaldo` aunque esa pestaña se cierre primero, y pasa a la cola una sola
    vez; un relato guardado sin entrar sale sin la cookie aunque después alguien entre; sin red y después de actualizar,
    la tarjeta de un urgente ya enviado sigue mostrando "Avisar ya".
  - Una prueba de código verifica que ninguna ruta agrupe positivas por `reportante`, `revisor` ni `usuario_id`.

# 0020. Agrupación de reportes de la misma condición

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004)
- **Origen:** Ola 1 de la IA proactiva (pedido del director, 10/12/2026): el dueño quiere una capa preventiva con agrupación,
  copiloto, patrones y sugerencia de CAPA. Este ADR es la primera parte; siguen el ADR 0021 (copiloto) y el 0022 (patrones y
  sugerencia de CAPA). Hito H28 del roadmap.
- **Relacionado:** ADR 0013 (orden único de migraciones, CAPA y recurrencia), ADR 0014 (ficha v2 y camino sin `tool_choice`
  forzado), ADR 0016 (sitio y permisos), ADR 0017 (auditoría); roadmap H9 (`trabajos_ia`), H10 (ficha v2), H11 (CAPA),
  H14 (recurrencia) y H16 (indicadores); contrato `docs/contratos/grupo.schema.json`
- **Pide a otras áreas:** seguridad-datos alinea el ADR 0023 con la sección 9; producto-docs define los textos de pantalla y cómo
  se explican las dos métricas (sección 6).
- **Cierre de la Ola 1 (10/12/2026):** suma las razones de la sugerencia por separado y la ficha corta (sección 8), el sitio en
  cada miembro con dos triggers (pedido del ADR 0023, sección 7) y una sola definición de recurrencia, que vive en el ADR 0013
  (migración 0012) y usa el comparador de este ADR.

## Contexto

Cuando hay una fuga en un pad, tres operarios la cuentan en la misma hora. Hoy son tres fichas sueltas: el analista de HSE las
revisa tres veces, puede abrir tres acciones CAPA para lo mismo, y los indicadores cuentan tres "condiciones" donde hubo una.
Lo contrario también es un problema: unir dos fichas que **no** son lo mismo esconde una condición.

Hay que distinguir dos cosas que se parecen:

| | Agrupación (este ADR, H28) | Recurrencia (ADR 0013, H14) |
|---|---|---|
| Pregunta | ¿estos reportes son **la misma condición**, vista por varias personas? | ¿una condición **vuelve a aparecer** después de tratada? |
| Escala de tiempo | horas (ventana de ejemplo: 12 h) | semanas (ejemplo: 3 casos en 30 días) |
| Qué cuenta | reportes dentro de una condición | condiciones con la misma clave (sitio, objeto y falla) |
| Quién decide | una persona vincula cada reporte | el servidor detecta; una persona revisa |
| Efecto en métricas | 3 reportes, 1 condición | 3 condiciones, 1 recurrencia |

Las dos usan **el mismo comparador** ("¿es la misma condición?", sección 2, paso 2), con ventanas distintas: 12 h para sugerir
un grupo, 30 días para sumar a la serie de una recurrencia. La definición completa de la recurrencia está en el ADR 0013
(migración 0012, "Recurrencia: una sola definición"): una fuga contada por tres personas en dos horas es **una** condición; la
misma pérdida del sello de la P-101 que vuelve tres veces en el mes son **tres** y recurre; la P-101 con el sello un día y la
guarda del acople otro día no suman (otra falla).

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Candidatos por reglas y FTS5, el modelo compara solo los candidatos (recomendada)** | El servidor arma hasta 5 candidatos por sitio, ventana, QR, equipo, lugar y texto (FTS5 de SQLite); Claude dice si cada uno es la misma condición, con salida estructurada | S–M; un pedido corto a Claude por ficha que tiene candidatos | Se escapa un par con palabras muy distintas y sin equipo ni lugar en común | Ninguna: FTS5 viene con `sqlite3` (verificado: SQLite 3.50.4 del proyecto) |
| **B. Embeddings** | Vector por ficha y búsqueda por similitud | M–L | Más recall, pero el puntaje no se explica en una línea; hay que guardar vectores | Proveedor nuevo de embeddings (Anthropic no ofrece uno propio) o `numpy` y un modelo local: **excepción a la regla 8** y otra transferencia internacional |
| **C. Solo reglas** | Mismo QR o equipo y ventana, sin modelo | S | Muchos falsos "iguales" (dos condiciones distintas en el mismo equipo) | Ninguna |

**Embeddings como alternativa futura:** se reabre si en el piloto la tasa de reportes que la persona vincula a mano sin que el
sistema los haya sugerido pasa del 20 % (umbral de ejemplo). El costo a pagar entonces: un proveedor nuevo (contrato, DPA,
transferencia a otro país, ver `docs/investigacion/normativa.md` §3) o una dependencia nueva con un modelo local (ADR 0011).

## Recomendación

**A.** C queda como el camino de los modos "simulado" y "sin IA externa" (sección 3).

### 1. Qué es un grupo

Un **grupo** es una condición observada que reúne uno o más reportes (observaciones `registro_id/idx`) del mismo sitio. Un
reporte está **vinculado** a lo sumo a un grupo. Un reporte sin grupo es su propia condición. El grupo tiene un título que
escribe la persona (o acepta el que propone el servidor: el resumen del primer reporte) y un estado:

- `propuesto`: el servidor sugirió que dos o más reportes son lo mismo y ninguna persona lo confirmó todavía.
- `confirmado`: una persona vinculó al menos dos reportes.
- `cerrado`: la condición se trató (todas sus acciones `verificada` o `anulada`, o la persona lo cierra con motivo).
- `anulado`: la persona rechazó la sugerencia o desvinculó hasta dejar un solo reporte.

### 2. Cuándo se calcula

Después de que la IA ordena el relato. En `trabajos_ia` (H9, migración 0008) un trabajo `agrupar` se encola cuando una
observación queda con ficha (`listo` o `a_mano` con ficha guardada por una persona) y cuando el revisor la corrige. Corre con
la misma espera y reintentos que el resto de `trabajos_ia`; si falla, la ficha sigue sin sugerencia (nunca se traba la revisión).

1. **Candidatos (servidor, sin modelo).** Del **mismo sitio** (ADR 0016) y con `recibido` o `hora_observacion` dentro de
   **12 h** antes o después (parámetro `agrupar_ventana_h`, rotulado "ejemplo"), que cumplan al menos una:
   - mismo equipo por QR (`registros.equipo`);
   - mismo `campos.equipo.valor` normalizado (mayúsculas, sin espacios ni guiones);
   - mismo `campos.lugar.valor` normalizado (minúsculas, sin tildes) o la misma ubicación técnica padre (`equipos.padre`, H14);
   - coincidencia en `fichas_texto` (FTS5, migración 0020) con los términos del resumen y la descripción; la consulta la arma el
     servidor con cada término entre comillas (ningún operador de FTS5 viene del texto).

   Puntaje por reglas: QR 3, equipo 2, lugar o ubicación padre 2, mismo `tipo_condicion` 1, rango de FTS5 normalizado 0 a 1.
   Cada parte se guarda por separado en `razones` (sección 8), y el puntaje es su suma: la pantalla muestra **por qué** (mismo
   QR, 3 h de diferencia, mismo lugar, palabras en común "sello", "aceite"), no un número suelto. Se mandan los **5 mejores** con
   puntaje ≥ 2 (ejemplo). Las observaciones `descartada`, las simuladas cuando la nueva es real (y al revés) y
   las de otro sitio nunca son candidatas.
2. **Comparación (modelo).** Un pedido a Claude con la ficha nueva y los candidatos. Cada uno va con un **id corto** (`c1`…`c5`)
   que el servidor traduce; el modelo nunca ve `registro_id`. Va solo: resumen, `tipo_condicion`, `categoria_peligro`, lugar,
   equipo, hora de observación y `peligro_inmediato`. **No van** el relato, la transcripción, nombres de reportante ni revisor,
   audio ni foto. El texto de las fichas va dentro de `<fichas id="NONCE">` con los marcadores neutralizados como en H9.
   Salida estructurada con la herramienta `comparar`: por candidato, `misma_condicion` (`si | no | dudoso`) y `motivo` (hasta
   200 caracteres), que se guardan en `razones.comparacion`. "Misma condición" quiere decir mismo objeto y misma falla: el
   prompt lo dice con ejemplos (mismo equipo y otra falla es "no"; misma falla en otro equipo es "no"). Camino de la regla 9: primero con `tool_choice` forzado; si el modelo lo rechaza, el mismo pedido sin
   forzar, y se lee la herramienta o el JSON del texto. Un id que no esté entre los enviados se descarta; una salida inválida
   deja la sugerencia por reglas.
3. **Sugerencia.** Los candidatos con `si` (o `dudoso` con puntaje ≥ 4) quedan como miembros `sugerido` del grupo del candidato
   (si ya tenía uno) o de un grupo nuevo `propuesto`.

### 3. Modos

| Modo | Candidatos | Comparación | Rótulo |
|---|---|---|---|
| real | reglas y FTS5 | Claude | "Sugerencia: posible misma condición" |
| simulado (`MODO=simulado` o sin clave) | reglas y FTS5 | ninguna: sugiere los de puntaje ≥ 4 | "simulado" (regla 1) |
| solo texto (decisión 9) | reglas y FTS5 | Claude (solo texto; igual que arriba) | igual que real |
| sin IA externa (H24) o `IA_AGRUPAR=no` | reglas y FTS5 | ninguna, como en simulado | "por reglas, sin IA" |

### 4. La sugerencia nunca vincula sola

- `vinculado` exige `decidido_por` con el id de una persona (`CHECK` en la base y control en el servicio). Ningún trabajo de
  fondo escribe `vinculado`.
- La persona ve la sugerencia en el detalle de la ficha y en la bandeja ("Posible misma condición que 2 reportes"), con el motivo
  y el rótulo del modo, y elige **Vincular** o **No es lo mismo** (`rechazado`, no se vuelve a sugerir ese par).
- **Desvincular:** cualquier miembro vinculado se puede sacar con motivo obligatorio. La fila no se borra: pasa a
  `desvinculado`. Si el grupo queda con un solo reporte vinculado, pasa a `anulado` y el reporte vuelve a ser su propia condición.
  Las acciones CAPA del grupo no se borran: se quedan en el grupo anulado y la persona las reasigna o anula (H11).
- Aprobar o descartar una ficha (regla 2) es independiente de agruparla: un grupo no aprueba nada.

### 5. Urgencia del grupo (regla 5)

La urgencia del grupo es **la máxima de sus miembros vinculados o sugeridos**, calculada al leer (no se guarda, así no queda
vieja): si algún miembro tiene `peligro_inmediato.valor = true` o `confirmar_urgencia`, el grupo lo muestra; la prioridad es la
más alta de `prioridad` final o sugerida (`alta > media > baja > null`). Agrupar **nunca baja** la urgencia de un reporte: en la
bandeja cada reporte conserva su orden propio y el grupo se ordena por el máximo. El aviso de que la aplicación no reemplaza la
radio sigue en pantalla.

### 6. CAPA y métricas

- **La CAPA cuelga de la condición.** `acciones` suma `grupo_id` (migración 0021). Una acción creada sobre un reporte vinculado se
  guarda con el `grupo_id` del grupo; la bandeja del grupo muestra una sola lista de acciones. `registro_id/idx` siguen siendo el
  reporte desde donde se creó (sin cambiar H11).
- **Dos métricas, siempre separadas** (H16 y H16a): **reportes** (observaciones) y **condiciones** (grupos `confirmado` o
  `cerrado` más reportes sin grupo vinculado). Los grupos `propuesto` no cambian las condiciones hasta que una persona confirma.
  `GET /api/indicadores` devuelve cada indicador con `{valor, n, excluidos_simulados, unidad: "reportes" | "condiciones"}`:
  - recibidos y revisados: por **reportes**;
  - cierre a tiempo, MTTR y vencidas: por **condiciones** (son de las acciones);
  - mapa equipo × tipo y recurrencia (H14): por **condiciones**;
  - nuevo: "reportes por condición" (mediana y máximo), útil para ver cuánto se repite el reporte de lo mismo.

### 7. Auditoría y permisos (los fija seguridad-datos en el ADR 0023)

El ADR 0023 ya usa estos nombres (alineado el 10/12/2026). Permisos: `grupo.ver`, `grupo.vincular` y `grupo.desvincular`, del
Supervisor de turno y del Analista HSE de su sitio (vincular no aprueba ninguna ficha, así que no choca con la variante A);
Operario, Administrador y anónimo, no. Eventos, con `objeto.tipo = "grupo"`, `objeto.id = grupo_id` y `datos` sin texto:

| Evento | Cuándo | `datos` |
|---|---|---|
| `grupo.sugerido` | el trabajo `agrupar` deja miembros `sugerido` | `miembros`, `modo`, `modelo`, `puntajes` |
| `grupo.vinculado` | una persona vincula un reporte | `miembro`, `estado_antes`, `estado_despues`, `origen_sugerencia` |
| `grupo.sugerencia_rechazada` | "No es lo mismo" | `miembro` |
| `grupo.desvinculado` | se saca un reporte | `miembro`, `estado_antes`, `estado_despues`, `origen_sugerencia`, `hash_motivo` |
| `grupo.estado_cambiado` | confirmado, cerrado o anulado | `estado_antes`, `estado_despues` |

Las razones de la sección 8 no van a la auditoría: `puntajes` alcanza para saber por qué se sugirió, y las palabras en común son
texto de la ficha.

### 8. Razones y ficha corta (lo que la pantalla muestra)

**Razones** (`razones`, en cada miembro sugerido): `comparado_con` (el otro reporte del grupo contra el que se comparó: el
que disparó la sugerencia), `mismo_qr`, `mismo_equipo`, `mismo_lugar`, `misma_ubicacion_padre`,
`mismo_tipo` (sí o no), `horas_diferencia` (entre las fechas de los dos reportes), `rango_texto` (0 a 1) con
`palabras_en_comun` (hasta 10, sacadas de `fichas_texto`, nunca del relato), y `comparacion` (`si`, `no`, `dudoso` o nada, con el
`motivo` del modelo; nada en modo simulado o sin IA). El `puntaje` es la suma de la sección 2 y el contrato lo comprueba. Un
miembro que agregó una persona a mano no lleva razones ni puntaje.

**Ficha corta** (`ficha`): lo que se muestra de un reporte en una fila o en una tarjeta, igual en los ADR 0020 a 0022: `id`,
`sitio`, `equipo`, `lugar`, `fecha` (hora de observación o, si falta, recibido, con `fecha_origen`), `resumen` (hasta 120
caracteres), `tipo_condicion`, `prioridad`, `revisada` y `simulada`. **Sin nombres de personas**: el contrato no tiene dónde
ponerlos (`additionalProperties: false`). Es lo que la persona ya puede ver con `observacion.ver`; no se manda al modelo.

### 9. Qué tiene que alinear seguridad-datos en el ADR 0023

1. La sección 7 del 0023 dice que `grupo_miembros` no tiene sitio y que falta el trigger. Ya está en la migración 0021:
   `grupo_miembros.sitio` y los triggers `grupo_miembros_mismo_sitio` (al insertar) y `grupo_miembros_mismo_sitio_vincular`
   (al pasar a `vinculado`), que abortan si el sitio del reporte o el del grupo no coinciden. Hay que sacar el "falta".

### Migraciones (continúan el orden único del ADR 0013)

Números del orden único del ADR 0013 (corregidos en la alineación del 10/12/2026: las 0015 a 0019 son de las
capacidades de campo, ADR 0025).

| N.º | Nombre | Hito | Escribe el SQL | Crea | Depende de |
|---|---|---|---|---|---|
| 0020 | `busqueda_texto` | H28 | arquitectura (acá) | `fichas_texto` (FTS5) con carga inicial | 0002 |
| 0021 | `grupos` | H28 | arquitectura (acá) | `grupos`, `grupo_miembros`; `acciones.grupo_id` | 0009 |
| 0022 | `sugerencias_capa` | H29 | arquitectura (ADR 0022) | `sugerencias_capa`; `acciones.tipo_accion`, `causa_raiz`, `sugerencia_id` | 0021 |
| 0023 | `patrones` | H30 | arquitectura (ADR 0022) | `alertas_patron`, `resumenes_semanales` | 0021 |
| 0024 | `copiloto` | H31 | arquitectura (ADR 0021) | `consultas_copiloto` | 0020 |

La misma regla del ADR 0013: si H21 (0013 y 0014) se atrasa y H28 está listo, se intercambian números en un pull request de
arquitectura antes de fusionar, respetando "Depende de". Todas son `SOLO_AGREGA`.

### 0020 `busqueda_texto`

FTS5 viene en el `sqlite3` de Python en Windows y en las distribuciones Linux usuales; el módulo de la migración lo comprueba con
`sqlite_compileoption_used('ENABLE_FTS5')` y, si falta, **no crea la tabla** y la búsqueda cae a `LIKE` (más lenta, mismos
resultados con una palabra). Solo entran campos de la ficha, nunca el relato ni la transcripción. El servicio que guarda una
ficha (`servicios/ficha.py`) reescribe su fila; el borrado por retención (ADR 0017) la borra.

```sql
-- subir busqueda_texto
CREATE VIRTUAL TABLE fichas_texto USING fts5(
  texto,
  registro_id UNINDEXED,
  idx UNINDEXED,
  sitio UNINDEXED,
  tokenize = 'unicode61 remove_diacritics 2'
);
INSERT INTO fichas_texto (texto, registro_id, idx, sitio)
  SELECT trim(
           COALESCE(json_extract(o.datos_final, '$.campos.resumen.valor'), json_extract(o.datos_final, '$.resumen'), '') || ' ' ||
           COALESCE(json_extract(o.datos_final, '$.campos.descripcion.valor'), json_extract(o.datos_final, '$.descripcion'), '') || ' ' ||
           COALESCE(json_extract(o.datos_final, '$.campos.lugar.valor'), json_extract(o.datos_final, '$.lugar'), '') || ' ' ||
           COALESCE(json_extract(o.datos_final, '$.campos.equipo.valor'), r.equipo, '')),
         o.registro_id, o.idx, r.sitio
  FROM observaciones o JOIN registros r ON r.id = o.registro_id
  WHERE json_valid(o.datos_final) AND o.estado <> 'descartada';
```

```sql
-- bajar busqueda_texto
DROP TABLE fichas_texto;
```

### 0021 `grupos`

```sql
-- subir grupos
CREATE TABLE grupos (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL DEFAULT 'principal',
  titulo TEXT NOT NULL CHECK (length(titulo) <= 200),
  estado TEXT NOT NULL DEFAULT 'propuesto' CHECK (estado IN ('propuesto', 'confirmado', 'cerrado', 'anulado')),
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado', 'reglas')),
  creado_en TEXT NOT NULL,
  confirmado_por TEXT,
  confirmado_en TEXT,
  cerrado_por TEXT,
  cerrado_en TEXT,
  motivo TEXT,
  modificado_en TEXT NOT NULL,
  CHECK (estado = 'propuesto' OR estado = 'anulado' OR confirmado_por IS NOT NULL),
  CHECK (estado <> 'cerrado' OR cerrado_por IS NOT NULL),
  CHECK (estado <> 'anulado' OR motivo IS NOT NULL)
);
CREATE INDEX grupos_sitio_estado ON grupos (sitio, estado, modificado_en);
CREATE TABLE grupo_miembros (
  grupo_id TEXT NOT NULL REFERENCES grupos (id),
  registro_id TEXT NOT NULL,
  idx INTEGER NOT NULL,
  estado TEXT NOT NULL DEFAULT 'sugerido' CHECK (estado IN ('sugerido', 'vinculado', 'rechazado', 'desvinculado')),
  sitio TEXT NOT NULL,
  sugerido_por TEXT NOT NULL CHECK (sugerido_por IN ('ia', 'reglas', 'persona')),
  puntaje REAL,
  razones TEXT,
  sugerido_en TEXT NOT NULL,
  decidido_por TEXT,
  decidido_en TEXT,
  motivo TEXT,
  PRIMARY KEY (grupo_id, registro_id, idx),
  FOREIGN KEY (registro_id, idx) REFERENCES observaciones (registro_id, idx),
  CHECK (estado = 'sugerido' OR (decidido_por IS NOT NULL AND decidido_en IS NOT NULL)),
  CHECK (decidido_por IS NULL OR decidido_por NOT IN ('ia', 'reglas', 'sistema')),
  CHECK (estado <> 'desvinculado' OR motivo IS NOT NULL),
  CHECK (sugerido_por = 'persona' OR razones IS NOT NULL)
);
CREATE TRIGGER grupo_miembros_mismo_sitio
BEFORE INSERT ON grupo_miembros
WHEN NEW.sitio IS NOT (SELECT sitio FROM grupos WHERE id = NEW.grupo_id)
  OR NEW.sitio IS NOT (SELECT sitio FROM registros WHERE id = NEW.registro_id)
BEGIN
  SELECT RAISE(ABORT, 'grupo_miembros: el reporte y el grupo tienen que ser del mismo sitio');
END;
CREATE TRIGGER grupo_miembros_mismo_sitio_vincular
BEFORE UPDATE ON grupo_miembros
WHEN NEW.estado = 'vinculado' AND (
  NEW.sitio IS NOT (SELECT sitio FROM grupos WHERE id = NEW.grupo_id)
  OR NEW.sitio IS NOT (SELECT sitio FROM registros WHERE id = NEW.registro_id))
BEGIN
  SELECT RAISE(ABORT, 'grupo_miembros: el reporte y el grupo tienen que ser del mismo sitio');
END;
CREATE UNIQUE INDEX grupo_miembros_un_grupo ON grupo_miembros (registro_id, idx) WHERE estado = 'vinculado';
CREATE INDEX grupo_miembros_observacion ON grupo_miembros (registro_id, idx);
ALTER TABLE acciones ADD COLUMN grupo_id TEXT;
CREATE INDEX acciones_grupo ON acciones (grupo_id);
```

```sql
-- bajar grupos
DROP INDEX acciones_grupo;
ALTER TABLE acciones DROP COLUMN grupo_id;
DROP TRIGGER grupo_miembros_mismo_sitio_vincular;
DROP TRIGGER grupo_miembros_mismo_sitio;
DROP TABLE grupo_miembros;
DROP TABLE grupos;
```

- El índice único parcial hace que un reporte esté vinculado a un solo grupo; los `sugerido` y `rechazado` pueden repetirse.
- `decidido_por` no admite `ia`, `reglas` ni `sistema`: lo que no decidió una persona no puede quedar `vinculado`.
- La urgencia del grupo no es columna (sección 5).
- `razones` es el JSON de la sección 8; un miembro que agregó una persona a mano no lo lleva.
- Los dos triggers frenan un vínculo entre sitios aunque el servicio tenga un error (ADR 0023, sección 7): uno al insertar
  (también una sugerencia) y otro cuando un miembro pasa a `vinculado`, por si el sitio del reporte cambió entre la sugerencia y
  la decisión.

## Revisión contra las reglas y las decisiones confirmadas

| Regla o decisión | Cómo queda |
|---|---|
| 2. La IA propone, decide una persona | Vincular exige una persona (`CHECK`); la sugerencia es una sugerencia; aprobar sigue siendo por ficha |
| 3. No inventar datos | El modelo solo compara fichas existentes; ids fuera de los enviados se descartan; no escribe campos de la ficha |
| 5. Peligro inmediato | La urgencia del grupo es la máxima; agrupar no baja la de nadie; el aviso de radio sigue |
| 8. Pocas dependencias | FTS5 y `json_extract` vienen con `sqlite3`; el pedido va con `urllib`; sin embeddings |
| 9. API de Claude | Herramienta `comparar` con el camino sin forzar y lectura del texto; sin parámetros opcionales nuevos |
| 1. Nada simulado como real | Grupo con `modo`; en modo simulado la sugerencia lleva el rótulo; reales y simulados nunca se mezclan en un grupo |
| Decisión 1 (CAPA acotado) | La CAPA sigue naciendo de observaciones; el grupo solo las junta |
| Decisión 9 (solo texto) | No se manda audio ni foto; sí el texto mínimo de la sección 2 |
| Decisiones del 10/12 (ningún aviso antes de la revisión, SMTP apagado) | La sugerencia no avisa a nadie: se ve en la bandeja |
| ADR 0016 (sitio) | Candidatos solo del mismo sitio; `sin_sitio` solo con `sin_sitio`; la base frena un vínculo entre sitios (trigger) |
| ADR 0023 | Mismos permisos y eventos que el 0023; la base frena un vínculo entre sitios al insertar y al vincular; la ficha corta no tiene nombres; las razones no van a la auditoría |

## Consecuencias

- **A favor:** una sola acción CAPA por condición; indicadores que distinguen ruido de reporte y condiciones; la recurrencia deja
  de dispararse por tres personas que vieron lo mismo; todo explicable ("mismo QR, misma hora, el modelo dice: misma fuga").
- **En contra:** un pedido más a Claude por ficha con candidatos (costo a medir en el piloto); `fichas_texto` duplica texto de la
  ficha (hay que borrarlo con la retención); con texto muy distinto y sin equipo ni lugar, se escapa una sugerencia (la persona
  puede vincular a mano desde la búsqueda).
- **Pendiente:** el umbral de puntaje y la ventana de 12 h son ejemplos; se ajustan con los datos del piloto.

## Qué la haría cambiar

- Más del 20 % de vínculos hechos a mano sin sugerencia: probar embeddings (opción B) con su excepción a la regla 8.
- Que el cliente quiera agrupar entre sitios: hace falta el alcance `todos` y un ADR propio.

## Dónde se ve en el código

- Ola 2: `app/bd/migraciones/m0020_busqueda_texto.py`, `m0021_grupos.py`; `app/servicios/agrupar.py` (candidatos, puntaje,
  pedido y sugerencia); `app/ia.py` suma `comparar_fichas()` con el mismo camino que `estructurar()`; rutas
  `GET /api/grupos`, `GET /api/grupos/{id}`, `POST /api/grupos/{id}/miembros` (vincular), `PUT /api/grupos/{id}/miembros/{rid}/{idx}`
  (rechazar o desvincular) y `PUT /api/grupos/{id}` (título, cerrar).

## Cómo se verifica

- **Ya:** `python docs/contratos/comprobar.py` sube 0020 y 0021 sobre el resto de la Ola 2, prueba que vincular sin persona, que
  un reporte en dos grupos, que un vínculo entre sitios y que desvincular sin motivo se rechazan, que FTS5 encuentra una ficha sin tildes, y baja todo. Valida
  `grupo.schema.json` y su coherencia (urgencia = máxima de los miembros; vinculado con persona; puntaje = suma de las razones;
  ficha corta del mismo sitio que el grupo).
- **Ola 2 (H28):** ver "Hecho cuando" en el roadmap.

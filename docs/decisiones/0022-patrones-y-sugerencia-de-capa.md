# 0022. Patrones de riesgo emergente y sugerencia de CAPA con casos previos

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa arquitectura y backend-ia, ADR 0004); define los umbrales producto-docs
- **Origen:** Ola 1 de la IA proactiva (pedido del director, 10/12/2026). Hitos H29 (sugerencia de CAPA) y H30 (patrones).
- **Relacionado:** ADR 0013 (CAPA, `parametros`, recurrencia), ADR 0016 (sitio, roles), ADR 0017 (auditoría), ADR 0020
  (condiciones y grupos), ADR 0021 (verificación de citas); roadmap H11, H14 y H16; contratos
  `docs/contratos/alerta_patron.schema.json` y `docs/contratos/sugerencia_capa.schema.json`
- **Pide a otras áreas:** seguridad-datos (ADR 0023) suma eventos y acciones de la matriz (sección 4); producto-docs revisa los
  umbrales de ejemplo y los textos de las alertas.

## Contexto

Las fichas aprobadas ya dicen dónde se repite el riesgo, pero nadie lo mira hasta que pasa algo. El dueño pide dos cosas:
**patrones** que avisen de un riesgo que crece antes del incidente, y una **sugerencia de CAPA** que aproveche lo que ya funcionó
en casos parecidos. En los dos, un número inventado o una "causa raíz" sin respaldo hacen más daño que no decir nada.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Patrones por SQL con umbrales de ejemplo; el modelo solo redacta, con citas (recomendada)** | Tres patrones fijos calculados por el servidor; el modelo escribe el resumen semanal y la sugerencia de CAPA citando casos | M | Un patrón real que no entra en los tres tipos no se detecta | Ninguna |
| **B. Detección de anomalías estadística o con modelo** | Series por eje y un detector | L | Alertas que nadie sabe explicar; con pocos datos del piloto, ruido | `numpy`/`scipy` (regla 8) |
| **C. El modelo lee todas las fichas de la semana y encuentra patrones** | Un pedido grande | M | Inventa patrones y cuentas; manda mucho más fuera del país | Ninguna |

## Recomendación

**A.**

### 1. Patrones (H30): los calcula el servidor

Corren en `trabajos_ia` como trabajo `patrones` una vez por día (y a pedido desde la pantalla), por sitio, **solo con fichas
aprobadas o corregidas** (revisadas por una persona: decisión del 10/12, "ningún aviso antes de la revisión") y por **condiciones**
(ADR 0020: un grupo cuenta una vez). Los simulados se excluyen y se cuentan (regla 1). Umbrales en `parametros` (ADR 0013),
todos rotulados **"ejemplo"**:

| Tipo | Qué mira | Ventana | Umbral de ejemplo |
|---|---|---|---|
| `equipo_tipo_turno` | mismo equipo × mismo `tipo_condicion` × mismo turno | 14 días | 3 condiciones |
| `leves_en_aumento` | condiciones de prioridad `baja` por `tipo_condicion` o por sector | 28 días contra los 28 anteriores | al menos 4 y al menos el doble que antes |
| `vencidas_por_sector` | acciones CAPA vencidas (`vence_en` pasado y estado `abierta` o `en_curso`) por sector | al día del cálculo | 3 acciones |

- **Turno:** sale de `hora_observacion` (o de `recibido` si falta, y entonces la alerta lo dice), con turnos de ejemplo
  `06-14`, `14-22`, `22-06` en `parametros`.
- **Sector:** la ubicación técnica padre del equipo (`equipos.padre`, H14) o, si no hay, `lugar` normalizado.
- **Ningún eje por persona.** Los ejes posibles son una lista cerrada (`equipo`, `tipo_condicion`, `turno`, `sector`,
  `categoria_peligro`) en el contrato; reportante, revisor y responsable no están ni pueden agregarse sin otro ADR.
- **Idempotente:** la misma alerta (sitio, tipo, clave, fin de ventana) no se crea dos veces (`UNIQUE`). Una alerta guarda los ids
  de las condiciones que la forman (`miembros`), `n`, la ventana y el umbral con su rótulo.
- **Dónde se ve:** un panel "Riesgo emergente" en la aplicación de PC y en la bandeja del analista. No hay correo ni aviso
  externo (SMTP apagado en el piloto). Una persona marca cada alerta como `vista`, `descartada` (con motivo) o `convertida`
  (abrió una acción CAPA desde ella: la acción queda con su `grupo_id` o su observación, como siempre).

### 2. Resumen semanal: el modelo solo redacta

Cada lunes (o a pedido) el servidor arma los números de la semana (reportes, condiciones, acciones abiertas y vencidas, alertas
nuevas) y le pide a Claude **un texto de hasta 8 oraciones** con la herramienta `resumir`. Va: los números (como marcas
`{{m.condiciones}}`), las alertas con sus ejes y `n`, y el resumen de hasta 10 condiciones citables. Las cifras y las citas se
verifican como en el ADR 0021: una cita que no esté entre los ids enviados se quita y se avisa; una cifra fuera de las marcas
quita la oración. Rótulo: **"Resumen generado por IA; los números los calcula el servidor."** Sin IA externa, sin clave o con
`IA_RESUMEN` apagado: el resumen es la tabla de números y alertas, sin texto. Camino de la regla 9 como en 0020 y 0021.

### 3. Sugerencia de CAPA (H29)

Al crear una acción sobre una condición (ficha o grupo), el analista puede pedir **"Ver casos parecidos"**.

1. **Casos (servidor).** Acciones `verificada` del **mismo sitio** (o de los sitios del usuario con alcance `todos`), de los últimos
   **24 meses** (ejemplo), cuya condición tenga el mismo `tipo_condicion` y además el mismo equipo, la misma clase de equipo
   (`clase_iso14224`) o coincidencia FTS5 con el resumen. Hasta 5, las más recientes primero. Las acciones `rechazada` o
   `anulada` no son antecedentes.
2. **Sin antecedentes:** si no hay ninguno, **no hay pedido** y la pantalla dice "No hay acciones cerradas y verificadas parecidas
   en tu sitio. La acción se define sin antecedentes." (`sin_antecedentes = true`).
3. **Pedido.** A Claude va la condición nueva (los mismos campos mínimos del ADR 0021, sección 6) y por cada caso un id corto
   (`k1`…`k5`): tipo, equipo o clase, resumen de la condición, descripción de la acción, nivel, plazo cumplido o no, y la nota de
   cierre. **Sin** responsable, quién verificó, nombres ni fotos. Salida con la herramienta `sugerir`, en dos listas separadas:
   - `contencion`: medidas inmediatas para controlar el riesgo mientras se corrige;
   - `causa_raiz`: hipótesis de causa raíz, cada una con la acción correctiva que le corresponde.

   Cada ítem lleva al menos una cita a un caso (`k1`…). El servidor traduce las citas a ids de acción; **un ítem sin cita válida se
   quita** y se avisa. Si quedan las dos listas vacías, la sugerencia se muestra como "sin antecedentes útiles".
4. **Nada se crea sin una persona.** La sugerencia se guarda (`sugerencias_capa`) y se muestra al lado del formulario de la acción
   con el rótulo "Sugerencia generada por IA a partir de los casos citados". La persona elige **Usar** en un ítem, que **copia** el
   texto al formulario para editarlo; recién al guardar el formulario se crea la acción (`POST` de H11), con `tipo_accion`
   (`contencion` o `correctiva`), `causa_raiz` (texto que dejó la persona) y `sugerencia_id`. **El modelo no propone nivel ni
   plazo:** el nivel lo elige la persona y el plazo sale de `plazos_riesgo` (H11).

### 4. Auditoría y permisos (los define seguridad-datos en el ADR 0023)

| Evento | `objeto.tipo` | `datos` propuestos |
|---|---|---|
| `patron.detectado` | `patron` | `accion` (tipo), `filas` (n), `vence` (fin de ventana) |
| `patron.revisado` | `patron` | `estado_antes`, `estado_despues`, `motivo` (hash) |
| `resumen.generado` | `resumen` | `modo`, `modelo`, `hash_respuesta`, `citas_quitadas` |
| `capa.sugerida` | `sugerencia_capa` | `modo`, `modelo`, `filas` (casos), `citas_quitadas` |
| `capa.sugerencia_usada` | `sugerencia_capa` | el id de la acción creada |

Acciones de la matriz: `patron.ver` y `patron.revisar` (`analista_hse` sitio; `supervisor_turno` sitio solo ver);
`capa.sugerir` (quien puede `accion.crear`).

### Migraciones (orden único: ADR 0020)

#### 0017 `sugerencias_capa`

```sql
-- subir sugerencias_capa
CREATE TABLE sugerencias_capa (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL,
  registro_id TEXT,
  idx INTEGER,
  grupo_id TEXT,
  pedida_por TEXT NOT NULL,
  pedida_en TEXT NOT NULL,
  casos TEXT NOT NULL DEFAULT '[]',
  sin_antecedentes INTEGER NOT NULL CHECK (sin_antecedentes IN (0, 1)),
  contencion TEXT NOT NULL DEFAULT '[]',
  causa_raiz TEXT NOT NULL DEFAULT '[]',
  items_quitados INTEGER NOT NULL DEFAULT 0 CHECK (items_quitados >= 0),
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado', 'sin_ia')),
  modelo TEXT,
  CHECK (registro_id IS NOT NULL OR grupo_id IS NOT NULL),
  CHECK (sin_antecedentes = 0 OR (casos = '[]' AND contencion = '[]' AND causa_raiz = '[]'))
);
CREATE INDEX sugerencias_capa_condicion ON sugerencias_capa (registro_id, idx, grupo_id);
ALTER TABLE acciones ADD COLUMN tipo_accion TEXT CHECK (tipo_accion IS NULL OR tipo_accion IN ('contencion', 'correctiva'));
ALTER TABLE acciones ADD COLUMN causa_raiz TEXT;
ALTER TABLE acciones ADD COLUMN sugerencia_id TEXT;
```

```sql
-- bajar sugerencias_capa
ALTER TABLE acciones DROP COLUMN sugerencia_id;
ALTER TABLE acciones DROP COLUMN causa_raiz;
ALTER TABLE acciones DROP COLUMN tipo_accion;
DROP INDEX sugerencias_capa_condicion;
DROP TABLE sugerencias_capa;
```

#### 0018 `patrones`

```sql
-- subir patrones
CREATE TABLE alertas_patron (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('equipo_tipo_turno', 'leves_en_aumento', 'vencidas_por_sector')),
  clave TEXT NOT NULL,
  ventana_desde TEXT NOT NULL,
  ventana_hasta TEXT NOT NULL,
  n INTEGER NOT NULL CHECK (n > 0),
  n_anterior INTEGER,
  umbral INTEGER NOT NULL CHECK (umbral > 0),
  umbral_rotulo TEXT NOT NULL DEFAULT 'ejemplo',
  miembros TEXT NOT NULL,
  excluidos_simulados INTEGER NOT NULL DEFAULT 0,
  estado TEXT NOT NULL DEFAULT 'nueva' CHECK (estado IN ('nueva', 'vista', 'descartada', 'convertida')),
  detectada_en TEXT NOT NULL,
  revisada_por TEXT,
  revisada_en TEXT,
  motivo TEXT,
  UNIQUE (sitio, tipo, clave, ventana_hasta),
  CHECK (n >= umbral),
  CHECK (tipo <> 'leves_en_aumento' OR (n_anterior IS NOT NULL AND n >= 2 * n_anterior)),
  CHECK (estado = 'nueva' OR revisada_por IS NOT NULL),
  CHECK (estado <> 'descartada' OR motivo IS NOT NULL)
);
CREATE INDEX alertas_patron_sitio ON alertas_patron (sitio, estado, detectada_en);
CREATE TABLE resumenes_semanales (
  id TEXT PRIMARY KEY,
  sitio TEXT NOT NULL,
  semana TEXT NOT NULL,
  numeros TEXT NOT NULL,
  texto TEXT,
  citas TEXT NOT NULL DEFAULT '[]',
  citas_quitadas INTEGER NOT NULL DEFAULT 0,
  modo TEXT NOT NULL CHECK (modo IN ('real', 'simulado', 'sin_ia')),
  modelo TEXT,
  generado_en TEXT NOT NULL,
  UNIQUE (sitio, semana),
  CHECK (modo <> 'sin_ia' OR texto IS NULL)
);
```

```sql
-- bajar patrones
DROP TABLE resumenes_semanales;
DROP INDEX alertas_patron_sitio;
DROP TABLE alertas_patron;
```

## Revisión contra las reglas y las decisiones confirmadas

| Regla o decisión | Cómo queda |
|---|---|
| 2. La IA propone, decide una persona | Las alertas se revisan; la sugerencia de CAPA copia texto a un formulario y la acción la crea una persona; el modelo no elige nivel ni plazo |
| 3. No inventar datos | Patrones y números por SQL; cada ítem de CAPA con cita a un caso verificado o se quita; "sin antecedentes" lo dice sin llamar al modelo |
| 5. Peligro inmediato | Los patrones son de fichas revisadas y no reemplazan ningún aviso; una condición con peligro inmediato sigue su camino de siempre |
| 8. Pocas dependencias | SQL y `urllib`; sin bibliotecas estadísticas |
| 9. API de Claude | Herramientas `resumir` y `sugerir` con el camino sin forzar; sin parámetros opcionales nuevos |
| 1. Nada simulado como real | Simulados excluidos y contados; modo en cada fila; rótulos de IA |
| Decisión 1 (CAPA acotado) | La sugerencia trabaja sobre acciones que nacen de observaciones; no es una suite EHS |
| Decisión confirmada 7 y valores del 10/12 (plazos 24/72/336/720 h; recurrencia 3 en 30 días) | Los umbrales nuevos se guardan igual: en `parametros`, rotulados "ejemplo" |
| Decisiones del 10/12 (SMTP apagado, ningún aviso antes de la revisión) | Patrones solo con fichas revisadas; las alertas se ven en la aplicación, sin correo |
| H16 (ningún eje por persona) | Ejes en lista cerrada sin personas |

## Consecuencias

- **A favor:** alertas que se explican en una línea ("3 condiciones eléctricas en P-101 en el turno noche en 14 días"); CAPA que
  aprende de lo que funcionó en el sitio, con la cita a la acción verificada.
- **En contra:** tres tipos de patrón no cubren todo; con pocos datos del piloto casi no habrá alertas ni antecedentes (es
  esperable y la pantalla lo dice).
- **Pendiente:** umbrales reales con datos del piloto; si el cliente quiere comparar entre sitios, alcance `todos` y otro ADR.

## Qué la haría cambiar

- Que producto-docs encuentre en el piloto un cuarto patrón que los analistas piden: se suma como SQL fijo con su umbral.
- Que la transferencia internacional no se acepte: sin IA externa, el resumen es la tabla y la sugerencia es la lista de casos.

## Dónde se ve en el código

- Ola 2: `app/bd/migraciones/m0017_sugerencias_capa.py`, `m0018_patrones.py`; `app/servicios/patrones.py`,
  `app/servicios/sugerencias.py`; `app/ia.py` suma `resumir()` y `sugerir_capa()`; rutas `GET /api/patrones`,
  `PUT /api/patrones/{id}`, `GET /api/resumen-semanal`, `POST /api/acciones/sugerencia`.

## Cómo se verifica

- **Ya:** `comprobar.py` sube 0017 y 0018, prueba que una alerta bajo el umbral, una de leves sin el doble, una descartada sin
  motivo y una alerta repetida se rechazan, y que una sugerencia "sin antecedentes" con ítems falla; valida
  `alerta_patron.schema.json` y `sugerencia_capa.schema.json` con su coherencia (n = cantidad de miembros; ítems con citas que
  estén entre los casos).
- **Ola 2 (H29 y H30):** ver "Hecho cuando" en el roadmap.

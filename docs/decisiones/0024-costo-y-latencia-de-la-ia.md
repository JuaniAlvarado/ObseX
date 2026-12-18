# 0024. Costo y latencia de la IA: un registro por pedido, precios configurables y tope diario por sitio

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño del producto (valores del tope, qué es opcional y quién ve el costo); arquitectura (lugar de la
  migración en el orden único); prepara plataforma-entrega
- **Origen:** Ola 1 de IA proactiva. Las capacidades nuevas (agrupación, copiloto, patrones, sugerencia de CAPA) multiplican
  los pedidos a Claude, y el dueño quiere ver costo y latencia.
- **Relacionado:** ADR 0010 (forma de las migraciones), ADR 0013 (orden único de migraciones, `sitios`, `usuarios`,
  `auditoria`), ADR 0014 (pipeline de IA y "a mano"), ADR 0016 (roles: Administrador sin evidencia), ADR 0017 (auditoría),
  ADR 0020 a 0022 (IA proactiva, de arquitectura, en paralelo), roadmap H9 (`trabajos_ia`), H20a (`OBSEX_CONFIG`) y H20b
  (`/api/salud`)

## Contexto

- Hoy cada registro hace hasta dos pedidos a ElevenLabs (con y sin `keyterms`, H9) y hasta cuatro a Claude: dos intentos
  (`app/ia.py`, `estructurar`, con 1,5 s entre uno y otro), y en cada uno el camino forzado y el camino sin forzar de la
  regla 9 (`_llamar_claude`, `sin_forzar`). Con H9 se suma el modelo de respaldo. **No se guarda nada de eso:** `app/ia.py` no
  lee el campo `usage` de la respuesta de Claude ni mide el tiempo de cada pedido. El costo de un registro hoy no se sabe.
- La API de mensajes de Claude devuelve en cada respuesta `usage` con `input_tokens` y `output_tokens` y, si hay caché de
  prompt, `cache_creation_input_tokens` y `cache_read_input_tokens`. Es la única fuente de tokens que se usa acá: no se cuentan
  tokens del lado nuestro (haría falta una biblioteca, regla 8) ni se estiman.
- ElevenLabs cobra la voz a texto por tiempo de audio. No está verificado que su respuesta informe la duración. El celular sí
  sabe cuánto duró la grabación.
- H9 crea `trabajos_ia` (tipo, intento, `proximo_en`, `clase_error`): es una **cola**, con una fila por trabajo que se reintenta.
  Pero el costo y la latencia son **por pedido HTTP**: un trabajo con dos intentos, el camino sin forzar y el respaldo son
  cuatro pedidos con cuatro costos.
- H20b define `/api/salud` con "último pedido bien y mal a cada proveedor", hoy pensado en memoria (se pierde al reiniciar).
- Las capacidades nuevas no son iguales frente a la regla 4. Ordenar un registro (voz a texto y estructura) es parte de no
  perder nada. El copiloto y el resumen son ayudas que se pueden pausar sin que se pierda nada.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Tabla hermana `pedidos_ia`, una fila por pedido (recomendada)** | Cada pedido HTTP a un proveedor deja una fila con tipo, modelo, tokens, latencia, resultado y costo calculado al momento. `trabajos_ia` sigue siendo la cola | Una migración `SOLO_AGREGA`, un envoltorio alrededor de cada pedido en `app/ia/` | Muchas filas: unas pocas por registro y una por consulta. Se resume y se poda (ver Retención) | Ninguna |
| B. Columnas en `trabajos_ia` (tokens y latencia acumulados) | Suma los pedidos de un trabajo en su fila | Menos filas | Se pierde qué intento o qué camino costó qué; el copiloto y el resumen no son trabajos de la cola (son pedidos al momento) y no tendrían dónde quedar | Ninguna |
| C. Solo el panel del proveedor | Mirar el consumo en la consola de Anthropic y en la de ElevenLabs | Nada | No separa por sitio, por registro ni por tipo; no permite tope ni alerta dentro de ObseX; con la clave de un cliente, el panel es del cliente | Ninguna |

## Decisión

Usamos la **opción A**. Todo con la biblioteca estándar (`sqlite3`, `json`, `time.monotonic`, `statistics`), sin dependencias
nuevas (regla 8).

### 1. Qué se guarda por pedido

Una fila de `pedidos_ia` por **cada pedido HTTP** a un proveedor, bien o mal: también el 400 del camino forzado (regla 9), los
reintentos y el respaldo. En modo de prueba se guarda igual, con `proveedor = 'simulado'` y costo 0 (regla 1: se ve como simulado).

| Campo | De dónde sale |
|---|---|
| `tipo` | `transcribir`, `estructurar`, `agrupar`, `copiloto`, `resumen`, `sugerencia` (sugerencia de CAPA). Los nombres de las capacidades nuevas se alinean con ADR 0020 antes de fusionar la migración |
| `obligatorio` | 1 para `transcribir` y `estructurar` de un registro (no se cortan por tope, sección 4); 0 para el resto |
| `proveedor`, `modelo`, `camino` | `anthropic` o `elevenlabs`; el modelo que se pidió; `forzado`, `sin_forzar` o `respaldo` (regla 9 y H9) |
| `trabajo_id`, `registro_id`, `consulta_id`, `intento` | El trabajo de `trabajos_ia` si lo hay; el registro al que pertenece; el id de la consulta del copiloto o del resumen (lo genera quien pregunta); el número de intento de H9 |
| `tokens_entrada`, `tokens_salida`, `tokens_cache_lectura`, `tokens_cache_escritura` | `usage` de la respuesta de Claude, tal cual. NULL si la respuesta no los trae (error, ElevenLabs) |
| `segundos_audio` | Duración que informa el celular al grabar. NULL si no la hay (entonces el costo de voz a texto queda "sin estimar", no se inventa) |
| `latencia_ms` | Desde que se manda el pedido hasta que llega la respuesta completa (`time.monotonic`). Sin la espera en la cola |
| `espera_ms` | Para trabajos de la cola: desde que se creó el trabajo hasta que salió el pedido. Es lo que siente el revisor |
| `http_estado`, `resultado`, `clase_error` | Código HTTP; `bien`, `salida_invalida`, `error_api`, `error_red`, `tiempo_agotado`, `sin_cupo` o `simulado`; la misma clase de error que `trabajos_ia` (H9) |
| `costo_micro`, `moneda`, `precios_vigente_desde` | Costo calculado **al guardar** con la tabla de precios vigente, en millonésimas de la moneda (entero, sin errores de redondeo), y la fecha de esa tabla. NULL si el modelo no está en la tabla: se muestra "sin precio" |
| `creado`, `dia`, `sitio` | UTC con `+00:00` como el resto de las tablas (ADR 0013); `dia` es la fecha local de la instalación (para el tope); el sitio del registro o de quien consulta (ADR 0016) |

**Qué no se guarda (regla 6):** ni el relato, ni el texto de la respuesta, ni el prompt, ni las claves, ni encabezados. Solo
números, ids y la clase de error. El detalle del error ya queda donde está hoy (la ficha "a mano", ADR 0014).

**Guardar la fila nunca rompe el pedido.** Se escribe después de tener la respuesta; si la escritura falla, se anota en el
registro de la aplicación y el resultado de la IA se usa igual (regla 4: el registro no queda colgado por la contabilidad).

### 2. Tabla de precios configurable y fechada

Los precios **no** van en el código. Van en `precios_ia.json`, en la carpeta de configuración (`OBSEX_CONFIG`, la del `.env`,
H20a). El repositorio trae `precios_ia.example.json` con la forma y **los valores en `null`**: no inventamos precios, los carga
una persona desde la lista vigente del proveedor.

```json
{
  "vigente_desde": "AAAA-MM-DD",
  "fuente": "de dónde se copiaron (página o contrato del proveedor)",
  "moneda": "USD",
  "modelos": {
    "<modelo de Claude>": { "entrada_por_millon": null, "salida_por_millon": null,
                            "cache_lectura_por_millon": null, "cache_escritura_por_millon": null },
    "<modelo de voz a texto>": { "por_hora_de_audio": null }
  }
}
```

- Se lee al arrancar y con "Ya las guardé: recargar" de la pestaña Celular (la misma recarga del `.env`). Se valida con el
  validador propio (`app/validar.py`); si no abre o no valida, se sigue sin precios (costo NULL), y `/api/salud` y el panel lo dicen.
- Cada fila guarda `precios_vigente_desde`: si cambian los precios, **lo pasado no se recalcula**. El panel avisa cuando la
  tabla tiene más de 90 días.
- El archivo no tiene secretos (regla 6). Un modelo que no está en la tabla da costo NULL ("sin precio"), nunca 0.

### 3. Costo por registro y por consulta

- **Por registro:** la suma de `costo_micro` de las filas con ese `registro_id` (voz a texto, estructura, reintentos, respaldo y
  sugerencia de CAPA ligada al registro). Si alguna fila tiene costo NULL, el total se muestra como "al menos X" y no como X.
- **Por consulta:** la suma por `consulta_id` (copiloto y resumen). La agrupación y los patrones, que no son de un registro ni de
  una consulta, se ven por día y por sitio.
- Se informan promedio, mediana y máximo por día, y la cantidad de registros "a mano" (que costaron y no dieron ficha).

### 4. Tope diario por sitio

- Cada sitio tiene un tope diario en `topes_ia.tope_diario_micro`. Si no tiene fila, rige el de `.env`, `IA_TOPE_DIARIO`
  (en la moneda de la tabla de precios). Sin ninguno de los dos no hay tope: no se apaga nada ni hay alerta, y salud dice "sin tope".
- El gasto del día es la suma de `costo_micro` de ese sitio con `dia` igual a hoy. Las filas sin precio no suman, y el panel lo dice.
- **Al llegar al tope se apaga solo lo opcional** (`obligatorio = 0`: copiloto, resumen y, según decida el dueño, agrupación y
  sugerencia). La ruta responde 429 con `{"error": "tope_ia_diario", "vuelve": "<mañana 00:00 local>"}`, y la pantalla dice
  "en pausa hasta mañana" sin bloquear nada más. El pedido rechazado deja una fila con `resultado = 'sin_cupo'` y costo 0.
- **El ordenado de un registro nunca se corta por el tope** (`transcribir` y `estructurar`, incluido Reintentar). Pasar el tope
  solo suma a la alerta.
- **Techo duro, opcional y apagado por defecto** (`topes_ia.techo_duro_micro`): si el dueño lo define y se alcanza, el registro
  nuevo no llama a la IA y queda "a mano" con `clase_error = 'sin_cupo'`, por el camino de ADR 0014. El relato, el audio y la
  foto ya están guardados y Reintentar funciona al día siguiente. Nada se pierde (regla 4). Lo mismo pasa hoy si el proveedor
  rechaza por cuota (H9).
- Si no se puede calcular el cupo (error de base), lo opcional se rechaza ("no se pudo verificar el cupo") y lo obligatorio sigue.
- Lo que ya está en vuelo puede pasar el tope por unos pocos pedidos. Se acepta y queda escrito: el control es antes de cada
  pedido, no una reserva.

### 5. Alerta al 80 % del tope

- Al guardar una fila, si el gasto del día del sitio cruza el 80 % del tope, se inserta una fila en `alertas_ia (sitio, dia, 80)`.
  La clave primaria impide repetirla en el mismo día. Al cruzar el 100 %, otra con umbral 100: "opcionales apagados".
- Cada alerta deja un evento en la auditoría (ADR 0017) y se ve en el panel del Administrador y en `/api/salud`.
- Un aviso fuera de la aplicación (correo, mensaje) queda para cuando exista un canal (H12 `avisos` o H21, ADR 0027). Hoy no hay
  canal, y no se agrega una dependencia para esto.

### 6. Qué suma `/api/salud` (H20b)

Un bloque `ia`, con la misma regla de acceso que H20b y lo mismo que H20b prohíbe: sin claves, sin relatos y sin rutas de archivos.

```json
"ia": {
  "precios": { "vigente_desde": "AAAA-MM-DD", "dias": 9, "estado": "ok | sin_archivo | invalido | viejo" },
  "hoy": { "pedidos": 42, "costo": 1.23, "moneda": "USD", "pedidos_sin_precio": 0 },
  "sitios": [ { "sitio": "principal", "porcentaje_tope": 41, "estado": "normal | alerta_80 | opcionales_apagados | sin_tope" } ],
  "latencia_ms_24h": { "estructurar": { "p50": 0, "p95": 0, "n": 0 }, "transcribir": { "p50": 0, "p95": 0, "n": 0 } },
  "ultimo": { "anthropic": { "bien": "<fecha>", "mal": "<fecha>", "clase_error": "..." }, "elevenlabs": { "...": "..." } }
}
```

- "Último pedido bien y mal a cada proveedor", que H20b pensaba en memoria, sale de `pedidos_ia`: sobrevive a un reinicio.
- Las latencias son de las últimas 24 h, solo con `resultado = 'bien'`, calculadas con `statistics.quantiles`. Con menos de
  5 pedidos se informa `n` y no los percentiles.
- Los números de ejemplo de arriba son ilustrativos, no medidos.

### 7. Qué ve el Administrador (ADR 0016: metadatos, sin evidencia)

Una pantalla "Uso de IA" con:
- por día y sitio: pedidos, tokens de entrada y de salida, costo, % del tope y estado;
- latencia p50 y p95 por tipo, y espera en cola de `estructurar`;
- costo por registro (promedio, mediana y máximo) y por consulta; registros "a mano" del día;
- la tabla de precios: fecha, fuente y modelos sin precio;
- las alertas del 80 % y del 100 %;
- editar el tope diario y el techo duro de cada sitio (queda en la auditoría).

No ve relatos, respuestas, fotos ni audios. Solo ids y números, porque `pedidos_ia` no guarda texto.

### 8. La migración en el orden único (ADR 0013)

`uso_ia`, `SOLO_AGREGA`. Depende de 0002 (`sitios`), 0004 (`usuarios`), 0007 (`auditoria`) y **0008 (`trabajos_ia`, H9)**.
**Número: 0025** (`m0025_uso_ia.py`), con su fila en la tabla "Orden único" del ADR 0013 desde la alineación del
10/12/2026. Va después de la IA proactiva (0020 a 0024), cuyos tipos de pedido nombra, aunque su SQL no usa ninguna de esas
tablas; las 0015 a 0019 son de las capacidades de campo (ADR 0025). Si está lista antes que alguna de menor número, se
intercambian con la regla del ADR 0013, respetando que depende de 0008 (H9). Escribe el SQL backend-ia (dueño de `trabajos_ia`), con este borrador:

```sql
CREATE TABLE pedidos_ia (
  id INTEGER PRIMARY KEY,
  creado TEXT NOT NULL,
  dia TEXT NOT NULL CHECK (length(dia) = 10),
  sitio TEXT NOT NULL DEFAULT 'principal' REFERENCES sitios (id),
  tipo TEXT NOT NULL CHECK (tipo IN ('transcribir', 'estructurar', 'agrupar', 'copiloto', 'resumen', 'sugerencia')),
  obligatorio INTEGER NOT NULL CHECK (obligatorio IN (0, 1)),
  proveedor TEXT NOT NULL CHECK (proveedor IN ('anthropic', 'elevenlabs', 'simulado')),
  modelo TEXT NOT NULL,
  camino TEXT CHECK (camino IS NULL OR camino IN ('forzado', 'sin_forzar', 'respaldo')),
  trabajo_id REFERENCES trabajos_ia (id),          -- mismo tipo que trabajos_ia.id
  registro_id TEXT REFERENCES registros (id),
  consulta_id TEXT CHECK (consulta_id IS NULL OR length(consulta_id) <= 64),
  intento INTEGER NOT NULL DEFAULT 1,
  http_estado INTEGER,
  resultado TEXT NOT NULL CHECK (resultado IN ('bien', 'salida_invalida', 'error_api', 'error_red', 'tiempo_agotado',
                                               'sin_cupo', 'simulado')),
  clase_error TEXT,
  tokens_entrada INTEGER, tokens_salida INTEGER, tokens_cache_lectura INTEGER, tokens_cache_escritura INTEGER,
  segundos_audio REAL,
  latencia_ms INTEGER NOT NULL CHECK (latencia_ms >= 0),
  espera_ms INTEGER,
  costo_micro INTEGER CHECK (costo_micro IS NULL OR costo_micro >= 0),
  moneda TEXT,
  precios_vigente_desde TEXT
);
CREATE INDEX pedidos_ia_sitio_dia ON pedidos_ia (sitio, dia);
CREATE INDEX pedidos_ia_registro ON pedidos_ia (registro_id);
CREATE INDEX pedidos_ia_consulta ON pedidos_ia (consulta_id);

CREATE TABLE topes_ia (
  sitio TEXT PRIMARY KEY REFERENCES sitios (id),
  tope_diario_micro INTEGER CHECK (tope_diario_micro IS NULL OR tope_diario_micro > 0),
  techo_duro_micro INTEGER CHECK (techo_duro_micro IS NULL OR techo_duro_micro >= tope_diario_micro),
  actualizado_por TEXT REFERENCES usuarios (id),
  actualizado_en TEXT NOT NULL
);

CREATE TABLE alertas_ia (
  sitio TEXT NOT NULL REFERENCES sitios (id),
  dia TEXT NOT NULL,
  umbral INTEGER NOT NULL CHECK (umbral IN (80, 100)),
  creada TEXT NOT NULL,
  PRIMARY KEY (sitio, dia, umbral)
);
-- bajar(): DROP TABLE alertas_ia; DROP TABLE topes_ia; DROP TABLE pedidos_ia;  (solo pruebas, ADR 0010)
```

**Retención:** las filas de `pedidos_ia` de más de 13 meses se pueden borrar (permite comparar con el mismo mes del año
anterior). Antes se guarda un resumen por día, sitio y tipo, que tiene el mismo esquema que las filas agregadas del panel.
Lo decide el dueño junto con la retención general (H20 y la propuesta de seguridad, punto 2.8).

### Cómo encaja con H9 y H20b

- **H9:** `trabajos_ia` sigue siendo la cola. Cada intento de un trabajo es una fila de `pedidos_ia` con `trabajo_id` e
  `intento`; la `clase_error` usa el mismo vocabulario; el modelo de respaldo queda con `camino = 'respaldo'` y su `modelo`, que es
  lo que pide el "Hecho cuando" de H9 ("ficha con `modelo` registrado"). El `Retry-After` de H9 no cambia; un 429 del proveedor
  queda con `http_estado = 429` y no se confunde con `sin_cupo` (el tope nuestro).
- **H20b:** el bloque `ia` de la sección 6 se suma a `/api/salud`, con su regla de acceso y su prohibición de claves, relatos y
  rutas. "Último pedido bien y mal" sale de esta tabla. Los precios viven en `OBSEX_CONFIG` (H20a), junto al `.env`.

### Reglas del proyecto

- **Regla 4 (sin señal primero, nada se pierde):** el tope no toca la captura ni el envío (`POST /api/registros` no lo mira)
  ni el ordenado de un registro. Solo pausa ayudas opcionales. Con el techo duro, si el dueño lo activa, el registro queda "a
  mano" con todo guardado y Reintentar. Guardar la fila de uso nunca hace fallar el pedido.
- **Regla 6 (secretos):** `pedidos_ia` no guarda texto, claves ni encabezados; la tabla de precios no tiene secretos y vive fuera
  del repositorio (la de ejemplo, con valores `null`); `/api/salud` no devuelve claves, relatos ni rutas (H20b).
- **Regla 8 (pocas dependencias):** tokens leídos del `usage` de la respuesta, sin contar tokens con una biblioteca; percentiles
  con `statistics`; JSON con `json`; validación con `app/validar.py`. Ninguna dependencia nueva, ni de ejecución ni de desarrollo.
- También: **regla 1**, porque el modo de prueba deja filas `simulado` con costo 0 y el panel lo rotula. **Regla 3**: sin precio
  no se inventa uno, y sin duración de audio no se estima. **Regla 9**: el 400 del camino forzado y el camino sin forzar quedan
  como pedidos separados.

## Consecuencias

- **A favor:**
  - el dueño ve costo y latencia por sitio, por registro y por consulta, con datos de la propia instalación;
  - el tope protege el presupuesto sin tocar lo que no se puede perder;
  - salud deja de depender de la memoria del proceso.
- **En contra:**
  - una tabla que crece con cada pedido (se resume y se poda);
  - un envoltorio más alrededor de cada pedido en `app/ia/`;
  - el costo es una **estimación** con la tabla cargada a mano: si la tabla está vieja o mal cargada, el número está mal (por
    eso la fecha, la fuente y el aviso a los 90 días).
- **Sin verificar:**
  - si ElevenLabs informa la duración del audio (se usa la del celular);
  - cuánto cuesta de verdad un registro: se mide en el piloto, no se supone acá.
- **Pendiente:** que ADR 0020 confirme los nombres de los tipos (el número ya está: 0025); la pantalla "Uso de IA"
  (frontend-campo y diseno-ux); un canal de aviso fuera de la aplicación (H12 o H21).

## Dónde se ve en el código

Hoy en ninguno. Con la implementación (estructura de ADR 0009):

| Archivo | Qué |
|---|---|
| `app/bd/migraciones/m0025_uso_ia.py` | Las tres tablas (backend-ia) |
| `app/ia/uso.py` | Envoltorio `medir()` de cada pedido, cálculo de costo, control de cupo y alertas (backend-ia) |
| `app/config.py` | `ruta_precios()` junto a `ruta_env()` (H20a) |
| `precios_ia.example.json` | Forma de la tabla de precios, con valores `null` (plataforma-entrega) |
| `app/rutas/salud.py` | El bloque `ia` (plataforma-entrega, H20b) |
| `app/rutas/` y `static/` | La pantalla "Uso de IA" del Administrador (frontend-campo y diseno-ux) |

## Cómo se verifica

- `tests/prueba_llamadas_externas.py`, contra el falso, con un `usage` conocido en la respuesta y la tabla de ejemplo con precios
  de prueba en una carpeta `OBSEX_CONFIG` temporal:
  - la fila de `pedidos_ia` tiene esos tokens, `latencia_ms > 0` y el costo esperado;
  - el 400 del camino forzado deja su propia fila con `http_estado = 400`;
  - un modelo fuera de la tabla deja `costo_micro` NULL.
- Con un tope chiquito:
  - el copiloto responde 429 `tope_ia_diario` y deja una fila `sin_cupo`;
  - un registro nuevo se ordena igual y tiene ficha;
  - aparece una sola alerta de 80 % y una de 100 % en el día.
- Con techo duro alcanzado, el registro queda `a_mano` con `clase_error = 'sin_cupo'`, y Reintentar lo ordena al día siguiente
  (con el reloj de prueba).
- `prueba_api.py`: `/api/salud` trae el bloque `ia` y su cuerpo no contiene `API_KEY`, `sk-` ni el texto de ningún relato (el
  mismo control que H20b).
- En modo de prueba, las filas son `simulado` con costo 0.
- `prueba_migraciones.py` (ADR 0010): `subir` y `bajar` de `uso_ia` dejan el esquema como estaba.

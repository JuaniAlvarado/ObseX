# 0014. Contrato del pipeline de IA: entrada, ficha v2, peligro, aclaraciones y respaldo

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (supervisa backend-ia). El texto de `prompts/` no cambia hasta H10
- **Origen:** Ola 1 del plan enterprise (pedido del director, 10/12/2026); hitos H0, H9, H10 y H15 de
  `docs/propuestas/enterprise/roadmap.md`; reglas 1, 2, 3, 5 y 9 de `CLAUDE.md`; ADR 0002 (la IA propone, decide una persona)
- **Relacionado:** ADR 0012 (aclaraciones con id propio), ADR 0013 (tabla `aclaraciones`), ADR 0015 (contrato
  `obsex.observacion.v1`, que se deriva de esta ficha); contrato `docs/contratos/ficha_v2.schema.json`

## Contexto

- **Hoy** (`equipo-y-propuestas`, 18147db): `procesar()` (`app/main.py:218-246`) transcribe el audio si hay
  (`_transcribir_archivo`), arma el relato (`_relato_de`, texto tipeado más transcripción), llama a `ia.estructurar` con la foto
  y el equipo del QR, y si no hay salida válida llama a `_dejar_a_mano` (`app/main.py:249-254`): una observación hecha con
  `ia.observacion_manual` y el registro en `a_mano`. Ese es el respaldo de H0: ningún error deja el registro colgado.
- La ficha de hoy (`prompts/esquema_respuesta.json`) tiene 16 campos por observación, hasta 4 observaciones, y dos listas de
  nombres: `faltantes` (lo que no se dijo) e `inferido` (lo que se dedujo). Lo demás se asume dicho. No dice **de dónde** salió
  cada valor (relato, foto o QR) y la repregunta es un texto libre, una por observación.
- `app/ia.py` ya tiene el camino de la regla 9: si la API rechaza `tool_choice`, prueba sin forzar y recuerda la decisión
  (`_SIN_FORZAR`, `app/ia.py:113` y `140-180`).
- H10 planeaba `origen_campos` con `dicho | deducido | foto | qr | chip` en una sola lista. Este ADR lo separa en dos ejes
  (fuente y estado), como pidió el director, y H10 lo implementa así.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Cada campo como `{valor, fuente, estado}` (recomendada)** | El modelo devuelve, por campo, el valor, de dónde salió y si fue dicho, deducido o falta | Esquema más largo (más tokens de salida) | Que el modelo marque "dicho" algo deducido: lo frena el chequeo de coherencia y la cita | Ninguna |
| **B. Ficha plana más listas `faltantes`, `inferido` y `fuentes`** | Lo de hoy más una lista | Menos tokens | Las tres listas se contradicen fácil y no hay dónde poner la cita | Ninguna |
| **C. Confianza numérica por campo** | Un número de 0 a 1 por campo | Igual que A | Un número sin calibrar parece preciso y termina ordenando o aprobando solo (choca con la regla 2) | Ninguna |

## Recomendación

**A**, con confianza solo como dato opcional rotulado "no calibrada".

### 1. Entrada

| Dato | Obligatorio | De dónde | Cómo llega al modelo |
|---|---|---|---|
| Texto tipeado | uno de los dos | celular (`registros.texto_tipeado`) | dentro de `<relato id="NONCE">` (H9) |
| Audio | uno de los dos | celular; se transcribe antes (ElevenLabs, con `keyterms` y su respaldo, H9) | su transcripción, en el mismo `<relato>` |
| Foto | no | celular, tipo verificado por bytes | imagen en el mismo pedido, salvo en modo "solo texto" (decisión 9) |
| Equipo del QR | no | `registros.equipo` y la tabla `equipos` | bloque aparte, fuera del relato; sus campos salen con `fuente = declarado` |
| Chips y hora declarada | no | celular (H15) | bloque aparte; `fuente = declarado` |
| Aclaraciones respondidas | no | tabla `aclaraciones` (ADR 0013) | dentro de `<respuesta_operador>` (H9), con la pregunta |

- Sin texto ni transcripción no se llama al modelo: va directo a "a mano" (lo de hoy, `app/main.py:237-239`).
- En modo "solo texto" (decisión confirmada 4) ni el audio ni la foto salen de la instalación: el operador escribe, o el
  audio queda guardado para que lo escuche el revisor.
- La entrada original (texto, audio, foto y respuestas) se guarda **antes** de llamar a nada y no se modifica nunca.

### 2. Salida: la ficha v2

Esquema completo y ejemplos en `docs/contratos/ficha_v2.schema.json` y `docs/contratos/ejemplos/ficha_v2/`. Resumen:

- **Nivel registro:** `version = "ficha.v2"`, `registro_id`, `resultado` (`ia` | `a_mano`), `modo` (`real` | `simulado`, regla 1),
  `modelo`, `camino` (`forzado` | `sin_forzar` | `respaldo` | `ninguno`: qué camino de la regla 9 la produjo), `entrada_usada`,
  `transcripcion_limpia`, `observaciones` (0 a 4), `aclaraciones` (0 a 2) y `error`.
- **Cada campo de una observación** es un objeto `{valor, fuente, estado, cita}`:
  - `fuente`: `relato` | `foto` | `deducido` | `declarado` | `null`. `declarado` es lo que dio el operador por un medio que no
    es el relato: QR, chip, hora elegida en la captura.
  - `estado`: `dicho` | `deducido` | `faltante`. Es lo que ve el revisor.
  - `cita`: opcional, las palabras del relato que sostienen el valor (hasta 200 caracteres). Ayuda al revisor a ver de dónde
    salió y hace visible un "dicho" que no está en el relato.
- **Coherencia entre fuente y estado** (la verifica el código, porque el validador no tiene condicionales; ver la sección 6):

  | fuente | estado | valor |
  |---|---|---|
  | `relato` | `dicho` | no nulo |
  | `declarado` | `dicho` | no nulo |
  | `foto` | `deducido` (lo que se ve en una foto es una interpretación del modelo) | no nulo |
  | `deducido` | `deducido` | no nulo |
  | `null` | `faltante` | nulo |

- **Campos:** los 13 de hoy que son datos (`resumen`, `tipo_condicion`, `lugar`, `tarea_en_curso`, `descripcion`,
  `potencial_dano`, `exposicion_personas`, `control_afectado`, `accion_inmediata`, `casi_accidente_o_evento`,
  `prioridad_sugerida`, más `equipo`) y los de H10: `categoria_peligro` (del catálogo del cliente), `acto_o_condicion`,
  `hora_observacion`, `posible_incidente`, `riesgo_probabilidad` y `riesgo_severidad` (1 a 5 o nulo; el nivel lo calcula el
  código con la matriz, decisión 15, nunca el modelo). `motivo_prioridad` queda como texto aparte, obligatorio.
- `faltantes` e `inferido` **ya no se escriben**: se derivan de `estado`. El contrato `obsex.observacion.v1` (ADR 0015) los sigue
  exponiendo, calculados, para quien lea con el formato de hoy.
- **Hora de la observación:** `fuente = declarado` si la eligió el operador (H15) y el modelo no la pisa; `relato` si la dijo;
  `deducido` si sale de algo como "al empezar el turno"; si no, `faltante`. **Nunca** se completa con `creado_cliente` ni con
  `recibido` (regla 3, H10).

### 3. Peligro inmediato

Cada observación lleva `peligro_inmediato`:

- `valor` (`true` | `false` | `null`), `fuente`, `estado` y `cita`, como cualquier campo;
- `senales`: las palabras o chips que lo sostienen (hasta 5);
- `confirmar_urgencia`: lo pone **el servidor**, no el modelo, cuando el piso de urgencia de H9 (`app/peligro.py`) encuentra
  señales y el modelo dijo `false` o `null`. No cambia `valor`: agrega el pedido de que una persona lo mire.

Para qué sirve y para qué **no**:

- **Sí:** que el celular muestre "Avisá ya por radio o teléfono" en cuanto vuelve la ficha (el celular ya lo muestra antes, sin
  red, por sus propias palabras clave, H15); que la bandeja ordene primero lo que tiene `valor = true` o `confirmar_urgencia`.
- **No:** ningún aviso automático a nadie, ni correo, ni webhook, ni Teams (regla 5: la aplicación no reemplaza el aviso por radio
  o teléfono). El aviso de urgencia antes de la revisión de H21 sigue apagado hasta que decida el dueño (pregunta 9 del roadmap).
- Nunca se muestra "sin peligro": `false` no se dice en pantalla (H15).

### 4. Aclaraciones (0 a 2)

- A nivel registro, no por observación: como máximo **2** preguntas por relato, para que el operador conteste en segundos.
- Cada una: `id` (lo pone el servidor), `observacion_idx`, `campo` (el campo que completaría, que tiene que estar `faltante` o
  `deducido`), `pregunta` (hasta 120 caracteres), `opciones` (hasta 4, cada una con `etiqueta` de hasta 30 caracteres para un
  botón y el `valor` que tomaría el campo) y `admite_texto` (si además puede contestar con texto o audio).
- Las opciones no pueden **sugerir** un dato que el relato no tiene como si fuera el correcto: son alternativas posibles, y
  siempre se puede no contestar. Lo que se elige entra con `fuente = declarado`.
- La respuesta viaja por la cola (ADR 0012) con su propio id y **siempre se guarda**; si la ficha ya fue revisada, queda como
  nota para el revisor.
- Una ficha "a mano" no lleva aclaraciones.

### 5. Confianza (opcional)

Si se agrega, va por observación como `confianza: {valor, rotulo}` con `rotulo = "no_calibrada"` siempre (el esquema solo acepta
ese valor). **No ordena la bandeja, no aprueba, no oculta nada y no dispara nada.** Se muestra, si se muestra, con el rótulo.
Calibrarla requiere fichas revisadas del piloto: es un ADR aparte.

### 6. Validación y coherencia

1. La salida del modelo se valida contra `ficha_v2.schema.json` con `app/validar.py` (sin dependencias, decisión 6).
2. Después, el chequeo de coherencia (código, en `app/servicios/ficha.py` en la Ola 2; hoy, la versión de referencia está en
   `docs/contratos/comprobar.py`, función `coherencia_ficha`):
   - la tabla fuente/estado/valor de la sección 2;
   - `resultado = a_mano` ⇒ sin aclaraciones;
   - cada aclaración apunta a una observación que existe y a un campo `faltante` o `deducido`;
   - `confirmar_urgencia` solo puede ser verdadero si el servidor encontró señales (lo pone el servidor; si viene del modelo se
     ignora y se recalcula).
3. Si falla la validación o la coherencia, se reintenta **una vez** con el error en el pedido (lo de hoy). Si vuelve a fallar,
   "a mano".

### 7. Respaldo: nada se pierde y todo error termina en "a mano"

| Falla | Qué pasa | Estado del registro |
|---|---|---|
| Voz a texto falla (red, 5xx, 401, tiempo) | Se sigue con el texto tipeado si hay; si no, "a mano" con el motivo | `listo` o `a_mano` |
| `keyterms` rechazado (400/422 que lo nombra) | Se repite una vez sin el parámetro y se recuerda (H9, regla 9) | sigue |
| `tool_choice` rechazado | Camino sin forzar (`app/ia.py:140-180`, regla 9) | sigue |
| Modelo principal en 5xx o 429 | Espera con `Retry-After` y cola de trabajos (H9); después, modelo de respaldo por el mismo camino | sigue |
| Salida inválida o incoherente dos veces | "a mano" | `a_mano` |
| Excepción no prevista | `procesar_seguro` la atrapa (H0) y deja "a mano" | `a_mano` |

- En "a mano" la ficha tiene `resultado = a_mano`, `error = {clase, detalle}` y una observación con `descripcion` = el relato
  (`fuente = relato`, `estado = dicho`) y todo lo demás `faltante`. El revisor la completa (regla 2).
- El relato original, la transcripción, el audio y la foto **no se borran ni se reescriben** en ningún caso: el botón
  Reintentar de hoy vuelve a correr todo desde ahí.
- Lo que devolvió el modelo, aunque sea inválido, se guarda tal cual en la versión de la ficha (H7, `versiones_ficha`), para
  poder ver por qué falló.

### 8. Reglas 3 y 9, explícitas

- **Regla 3:** lo que el relato no dice queda `faltante`; lo deducido dice `deducido` y, si hay, la cita. El prompt (H10) no se
  relaja para "completar" la ficha; las opciones de una aclaración no son respuestas sugeridas; la hora nunca se rellena con la
  de captura; el nivel de riesgo lo calcula el código.
- **Regla 9:** cada parámetro opcional nuevo (`keyterms`, modelo de respaldo, cualquier otro) entra con su camino sin el
  parámetro y una prueba con un falso que lo rechaza. No se vuelve a un pedido único y forzado.

## Consecuencias

- **A favor:** el revisor ve, campo por campo, qué se dijo, qué se dedujo y qué falta; las aclaraciones son de un toque; el
  peligro ordena la bandeja sin avisar solo; el contrato de integración se deriva sin ambigüedad; ningún error pierde el relato.
- **En contra:** la salida del modelo crece (más tokens: medir en el piloto); hay que convertir al leer las fichas v1 guardadas
  (`datos_ia` no se reescribe, H10); un esquema más grande para un validador chico.
- **Pendiente:** el texto del prompt (H10, backend-ia); el catálogo de categorías del cliente (T5 y H10); medir si el modelo
  respeta la tabla fuente/estado con relatos reales (T15).

## Qué la haría cambiar

- Que el modelo no respete la coherencia en más de una de cada diez fichas del piloto: pedir menos campos con fuente y estado
  (solo los que el revisor mira) y dejar el resto planos.
- Que los operadores no contesten las aclaraciones: bajar a una.
- Una confianza calibrada con datos del piloto: un ADR nuevo puede dejarla ordenar, nunca aprobar.

## Dónde se ve en el código

- Hoy: `app/main.py:218-254` (procesar y "a mano"), `app/ia.py:140-180` (camino sin forzar), `app/ia.py:322-372`
  (estructurar y observación manual), `prompts/esquema_respuesta.json` (v1, no se toca hasta H10).
- Con la Ola 2: `prompts/esquema_respuesta.json` pasa a v2 en H10 a partir de `docs/contratos/ficha_v2.schema.json`;
  `app/servicios/ficha.py` (coherencia y lectura de v1), `app/peligro.py` (H9).

## Cómo se verifica

- **Ya:** `python docs/contratos/comprobar.py` valida el esquema y sus ejemplos con `app/validar.py` y corre `coherencia_ficha`
  sobre los ejemplos (los válidos pasan, el inválido falla).
- **En la Ola 2** (`prueba_llamadas_externas.py`, `prueba_modelo_sin_forzar.py`, `prueba_api.py`): un falso que devuelve
  `estado = dicho` con `valor = null` dispara el reintento y después "a mano"; con el falso de voz a texto caído y texto tipeado,
  la ficha sale igual; sin texto, "a mano" con el motivo; tres aclaraciones del modelo se recortan a dos; una aclaración sobre un
  campo `dicho` se descarta; con "olor a gas y gente trabajando" y el falso diciendo `false`, `confirmar_urgencia` es verdadero
  y `valor` sigue `false`; ningún falso de Teams, correo o webhook recibe nada por un peligro inmediato.

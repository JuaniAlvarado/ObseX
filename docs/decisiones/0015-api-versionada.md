# 0015. API versionada: `/api/v1`, convivencia con las rutas de hoy y contrato `obsex.observacion.v1`

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Juani (servidor) con seguridad-datos (claves de integración y `/docs`)
- **Origen:** Ola 1 del plan enterprise (pedido del director, 10/12/2026); hito H21 de `docs/propuestas/enterprise/roadmap.md`;
  decisión técnica 24 del mismo documento; regla 4 de `CLAUDE.md`
- **Relacionado:** ADR 0009 (rutas en `app/rutas/`), ADR 0012 (rutas de captura v1), ADR 0014 (ficha v2, de la que se deriva el
  contrato); contrato `docs/contratos/observacion_v1.schema.json`

## Contexto

- Hoy hay 27 rutas en `app/main.py` (contadas en 18147db); 24 están bajo `/api/`, sin versión: captura (`POST /api/registros`,
  `GET /api/registros/{rid}`, `POST /api/registros/{rid}/respuesta`), revisión (`/api/bandeja`, `/api/observaciones/...`,
  reintentar, audio, foto, CSV), equipos, acceso y las de la aplicación de PC (`/api/pc/...`, solo locales).
- Las usan tres clientes que no se actualizan juntos: el celular (que puede tener una versión vieja en caché del service
  worker **con relatos en la cola**), la bandeja y la aplicación de PC (que se sirven del mismo servidor) y el cliente de v0
  (`integraciones/v0/`).
- H21 suma clientes de afuera (Power BI, SAP PM, Teams, el sistema del cliente) que necesitan un contrato estable, con versión,
  que no cambie cuando cambia la pantalla.
- FastAPI publica `/docs` y `/openapi.json` por defecto; H21 los cierra salvo desde la propia computadora.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Prefijo `/api/v1` para lo nuevo; lo de hoy congelado como v0 (recomendada)** | Rutas nuevas y contratos públicos bajo `/api/v1/`; las de hoy siguen igual, sin campos nuevos, hasta que nadie las use | Dos rutas para la captura durante un tiempo | Mantener dos versiones de la captura | Ninguna |
| **B. Versión por cabecera** (`Accept: application/vnd.obsex.v1+json`) | Mismas URL | Igual | Menos visible en registros y en pruebas; Power BI y los webhooks se arman con URL | Ninguna |
| **C. Mover todo a `/api/v1` de una vez** | Una sola versión | Menor a largo plazo | Un celular con la versión vieja en caché y relatos en la cola recibe 404 y no los entrega (choca con la regla 4) | Ninguna |

## Recomendación

**A.**

### 1. Qué es v0 y qué es v1

- **v0** son las rutas de hoy, tal como están en `equipo-y-propuestas` (18147db). Quedan **congeladas**: se corrigen fallas y se
  endurecen (seguridad), pero no suman campos ni cambian respuestas. Lo nuevo va a v1.
- **v1** es todo lo que se escriba desde la Ola 2: las rutas de captura de ADR 0012, la API de lectura y los webhooks de H21, y
  las rutas nuevas de CAPA, traspaso y recurrencia (ADR 0013). Las pantallas propias (bandeja, PC) pasan a v1 a medida que se
  tocan, en el mismo pull request que la pantalla.
- Las rutas `/api/pc/...` y `/api/acceso/...` no son API pública: no se versionan y siguen solo para las pantallas propias.

### 2. Reglas de v1

- **Cambios dentro de v1:** solo agregados. Un campo nuevo opcional en una respuesta o en un pedido, una ruta nueva, un valor
  nuevo de un `enum` **documentado como extensible** (`estado` de una acción, eventos de webhook). Quien consume tiene que
  ignorar campos que no conoce.
- **Cambio que rompe** (sacar o renombrar un campo, cambiar su tipo o su sentido, un `enum` cerrado que cambia): va a `/api/v2`,
  con su ADR, y v1 sigue funcionando.
- **Errores:** siempre `{"error": {"codigo": "...", "mensaje": "...", "detalle": {...}}}`, con `codigo` estable en minúsculas
  (`huella_distinta`, `desfase`, `sha256`, `ya_revisado`, `no_existe`, `transicion_no_permitida`). El `mensaje` está en español
  y puede cambiar; el `codigo` no.
- **Idempotencia:** las altas desde el celular son `PUT` con el id en la ruta (ADR 0012). Las altas desde la bandeja (acciones,
  evidencias, traspasos) aceptan la cabecera `Idempotency-Key`; si llega dos veces con el mismo cuerpo, la segunda devuelve el
  mismo resultado.
- **Paginación:** por cursor opaco (`cursor` y `siguiente`), con `modificado_desde` para leer solo lo cambiado (H21).
- **Horas:** ISO 8601 con zona (`+00:00`), siempre en UTC en la API; la pantalla convierte.
- **Versión de la aplicación:** el celular manda `X-Obsex-Version-App` en cada pedido v1; el servidor la guarda en
  `registros.version_app` (ADR 0013). Sirve para saber cuándo se puede retirar v0 (sección 4).

### 3. Quién entra a qué

| Grupo de rutas | Autenticación | Por qué |
|---|---|---|
| Captura v1 (`PUT /api/v1/registros/{id}`, adjuntos, aclaraciones y sus `GET`) | **ninguna**; credencial de dispositivo opcional (`X-Obsex-Dispositivo`, H6, nunca rechaza) | Regla 4 |
| Pantallas propias v1 (bandeja, acciones, traspasos, equipos) | sesión (H6) y la matriz de permisos | Regla 2: decide una persona identificada |
| Lectura para integraciones (`GET /api/v1/observaciones`, `/api/v1/observaciones/{id}`) | clave de integración (`Authorization: Bearer ...`), guardada como hash, con alcance, revocable (H21) | No es una persona: no usa sesión |
| `/docs`, `/openapi.json` | solo desde la propia computadora; el OpenAPI va como archivo en el paquete del integrador (H23) | H21 |

### 4. Convivencia y retiro de v0

- Las rutas de captura v0 (`POST /api/registros` y `POST /api/registros/{rid}/respuesta`) se mantienen **por lo menos** hasta
  que se cumplan las dos cosas: (a) 30 días seguidos sin ningún pedido a ellas en una instalación, medidos con un contador por
  ruta en `/api/salud` (H20b), y (b) dos versiones publicadas desde que el celular usa v1. Retirarlas es un cambio con su línea
  en el CHANGELOG.
- Mientras convivan, las dos escriben en las mismas tablas con el mismo id: un registro que entra por v0 y se reenvía por v1
  (o al revés) es el mismo registro. La huella (ADR 0012) solo se compara cuando las dos llegadas la traen.
- La aclaración que llegue por la ruta v0 sobre un registro ya revisado sigue dando 409, como hoy (v0 congelada); por v1 da 200
  con `aplicada: false` (ADR 0012).
- El cliente de v0 (`integraciones/v0/`) sigue con las rutas de hoy; si se actualiza, pasa a v1 entero.
- Las rutas de la bandeja v0 se retiran cuando la bandeja deja de usarlas (no hay clientes de afuera).

### 5. Contrato `obsex.observacion.v1`

Esquema completo y ejemplos en `docs/contratos/observacion_v1.schema.json` y `docs/contratos/ejemplos/observacion_v1/`. Es **uno
solo** para la API de lectura, el cuerpo de los webhooks y las columnas del CSV de integración (H21). Lo que fija:

- `tipo = "obsex.observacion"` y `version_contrato = "1"`. Un cambio que rompe es `obsex.observacion` versión `2`.
- `id = "{registro_id}:{idx}"`, estable para siempre; `registro_id` e `idx` también por separado.
- `estado` de la revisión: `pendiente` | `aprobada` | `corregida` | `descartada`; `resuelta` (sí o no) y `resuelta_en` aparte.
- `modo`: `real` | `simulado` (regla 1). Un destino de webhook con `acepta_simulado = false` no recibe los simulados (H21).
- **Tres horas separadas:** `hora_observacion` (con su `fuente` y `estado`, ADR 0014; puede ser nula), `capturado_en` (la del
  celular, `registros.creado_cliente`) y `recibido_en` (la del servidor). Para SAP PM, la hora de inicio de la falla es
  `hora_observacion`, **no** `capturado_en`; si es nula, el integrador la deja vacía (corrige la tabla de
  `docs/investigacion/integracion.md`, como ya dice el README de la investigación en su sección 3).
- `revisado_en`, `revisor`, `reportante`, `sitio`, `equipo` (`codigo` y, si hay maestro ampliado, `codigo_externo` y
  `sistema_externo`), `modificado_en` (para `modificado_desde`).
- `ficha`: lo que quedó después de la revisión (`datos_final`), con la forma `{valor, fuente, estado}` de la ficha v2.
- `propuesta_ia`: lo que propuso el modelo (`datos_ia`), con la misma forma, o `null` si la ficha fue "a mano" (regla 2: se ve
  qué propuso el modelo y qué decidió la persona).
- `faltantes` e `inferido`: listas de nombres de campo, **calculadas** desde `estado` en `ficha`, para quien lea con el formato de
  hoy.
- `peligro_inmediato`: el de la ficha revisada. Es un dato, no un evento: ningún webhook sale por él (regla 5; el aviso previo a
  la revisión de H21 sigue apagado).
- `posible_incidente`: dentro de `ficha`, confirmado o descartado por una persona; tampoco genera eventos.
- `enlace`: la URL de la ficha en la bandeja (pide sesión para verla).
- **Qué no viaja:** el audio, la foto y la transcripción completa no van en el contrato (H21: tampoco en la tarjeta de Teams).
  Se puede pedir el audio o la foto por su ruta, con sesión.

Solo se publica lo revisado por una persona (regla 2): una observación `pendiente` aparece en la API de lectura **solo** si la
clave tiene el alcance `leer_pendientes` (para tableros internos) y nunca genera un webhook.

## Consecuencias

- **A favor:** un celular viejo con relatos en la cola sigue entregando; los integradores tienen un contrato con versión que no
  depende de la pantalla; el mismo contrato sirve para API, webhooks y CSV; los errores tienen un código estable.
- **En contra:** dos rutas de captura durante un tiempo, con pruebas para las dos; disciplina para no sumar campos a v0.
- **Pendiente:** el OpenAPI de v1 como archivo (H23); el alcance `leer_pendientes` lo confirma seguridad-datos; el contador por
  ruta en `/api/salud` (H20b).

## Qué la haría cambiar

- Un cliente que exija OData: se agrega una ruta de lectura aparte; el contrato no cambia.
- Que los celulares se actualicen siempre al abrir (sin versión vieja en caché): v0 se retira antes.
- Un cambio que rompa el contrato pedido por un cliente: `obsex.observacion` versión 2 y `/api/v2`.

## Dónde se ve en el código

- Hoy: `app/main.py`, rutas desde la línea 370 (`/api/estado`) hasta la 972, `integraciones/v0/` (cliente de v0).
- Con la Ola 2: `app/rutas/v1/` (captura, revisión, integración) y `app/rutas/` para lo congelado (ADR 0009);
  `prompts/contrato_observacion_v1.json` se copia de `docs/contratos/observacion_v1.schema.json` en H21.

## Cómo se verifica

- **Ya:** `python docs/contratos/comprobar.py` valida el contrato y sus ejemplos con `app/validar.py`.
- **En la Ola 2:** `tests/prueba_integracion.py` (H21) valida cada ítem de `GET /api/v1/observaciones` contra el contrato; una
  prueba recorre `app.routes` y falla si aparece una ruta bajo `/api/` que no sea v1, v0 de la lista congelada, `/api/pc/` o
  `/api/acceso/`; los chequeos de captura de `prueba_api.py` corren contra v0 y contra v1 y dan el mismo registro.

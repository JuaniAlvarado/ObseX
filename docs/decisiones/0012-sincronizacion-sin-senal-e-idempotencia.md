# 0012. Sincronización sin señal e idempotencia

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo; aprueba Santiago (interfaz, dueño de `static/`) con Juani (servidor), porque el contrato tiene
  dos lados
- **Origen:** Ola 1 del plan enterprise (pedido del director, 10/12/2026); hitos H1, H5 y H15 de
  `docs/propuestas/enterprise/roadmap.md`; regla 4 de `CLAUDE.md`; ADR 0003 (sin señal primero)
- **Relacionado:** ADR 0013 (tablas `subidas` y `aclaraciones`), ADR 0014 (aclaraciones de un toque), ADR 0015 (rutas `/api/v1`),
  contratos `docs/contratos/cola.schema.json` y `docs/contratos/cola_transiciones.json`

## Contexto

Lo que hay hoy (verificado en el código de `equipo-y-propuestas`, commit 18147db):

- El celular guarda cada relato en IndexedDB **antes** de enviar (`static/app.js:236-253`), con un `uuid` propio por registro
  (`static/app.js:242`). Capturar no depende de la red ni de la sesión.
- El envío es **uno solo, todo junto**: `POST /api/registros` en `multipart/form-data` con id, metadatos, audio y foto
  (`static/app.js:258-270`, `app/main.py:393-440`). Si el audio pesa mucho o la red se corta a mitad, se vuelve a mandar todo
  desde cero; el texto, que pesa poco, viaja atado al audio.
- El servidor es idempotente por `id`: si ya existe devuelve `duplicado: true` (`app/main.py:409-412`) y un `IntegrityError`
  también (`app/main.py:430-431`). El contenido del segundo envío no se compara: dos envíos distintos con el mismo id no se
  detectan.
- La respuesta a la repregunta lleva `resp_id` (`static/app.js:267`) pero el servidor **no lo guarda**: la idempotencia sale de
  `registros.respondido` (`app/main.py:497-505`). Si el registro ya fue revisado, el servidor contesta 409
  (`app/main.py:499-501`) y el celular deja la respuesta en "error" (`static/app.js:282`): la respuesta del operador no llega a
  nadie.
- Estados del ítem en el celular: `pendiente`, `enviando`, `enviado`, `error` (`static/app.js:244, 296-313`). Un 4xx que no sea
  408 ni 429 se trata como permanente (`static/app.js:282`). Un 404 al consultar el estado provoca un reenvío, una sola vez
  (`static/app.js:327-331`). Al abrir, lo que quedó en `enviando` vuelve a `pendiente` (`static/app.js:621`).
- H5 ya planea la cola v2 (espera por ítem con variación, sin bloqueo de cabeza, Background Sync) y H15 suma chips y hora
  declarada al alta. Falta un contrato que diga qué viaja, en qué orden y qué hace cada lado ante cada respuesta.

## Opciones

| Opción | Qué es | Costo | Riesgo | Dependencias |
|---|---|---|---|---|
| **A. Seguir con un solo envío multipart** | Lo de hoy, con la espera de H5 | Cero | Un audio de 2 MB con señal de una barra no termina nunca; el texto queda preso del audio | Ninguna |
| **B. Metadatos y binarios separados, con reanudación propia (recomendada)** | Primero un `PUT` chico con el texto y los metadatos; después cada adjunto en trozos con `Content-Range`, reanudable desde lo recibido | Rutas nuevas en el servidor, tabla `subidas` (ADR 0013), cola v2 en el celular | Más estados que probar | Ninguna: `Request.body()` de FastAPI, `hashlib` y `crypto.subtle` del navegador |
| **C. Protocolo tus** | Estándar de subidas reanudables | Implementar el protocolo entero o sumar una biblioteca | Biblioteca de interfaz y de servidor (**excepción a la regla 8**, descartada para este plan) | Sí |

## Recomendación

**B.** El detalle:

### 1. Identificadores

| Qué | Identificador | Quién lo crea | Para qué |
|---|---|---|---|
| Registro | `id`: UUID v4 en minúsculas | el celular, al tocar Guardar, antes de cualquier envío | clave primaria en el servidor; ruta del `PUT`; nunca cambia |
| Aclaración (respuesta a una pregunta) | `id`: UUID v4 | el celular, al guardar la respuesta | clave primaria de `aclaraciones` (ADR 0013); ruta del `PUT` |
| Adjunto | `(id del dueño, tipo)`; tipo `audio` o `foto` | derivado | una subida por adjunto; el registro y cada aclaración pueden tener su audio |
| Contenido | `sha256` de los bytes del adjunto y `huella` de los metadatos | el celular (`crypto.subtle.digest`) | detectar el mismo id con otro contenido |

- La `huella` de los metadatos es el SHA-256 del JSON canónico (claves ordenadas, sin espacios) de los campos que manda el
  celular. Sirve para distinguir un reenvío (misma huella: 200) de un choque (otra huella: 409).
- `crypto.subtle` solo existe en contextos seguros (https o `localhost`). Hoy los celulares entran por el túnel con https; en
  `--red` por http no hay `crypto.subtle`: el celular manda la huella vacía y el servidor la calcula y la devuelve
  (**sin verificar** en un celular por http; lo cubre la prueba manual T11).

### 2. Orden de los envíos

1. **Metadatos:** `PUT /api/v1/registros/{id}` con JSON: `creado_cliente`, `reportante`, `texto`, `equipo`, `chips`,
   `hora_declarada`, `version_app`, `huella` y `adjuntos` (lista de `{tipo, bytes, sha256, mime}` que van a venir).
   - 201 la primera vez; 200 si ya existía con la misma huella; 409 si existía con otra huella (ver tabla de respuestas).
   - La respuesta trae, por cada adjunto, `recibidos` (bytes que el servidor ya tiene) y los límites (`max_bytes`, `trozo`).
   - Desde este momento **el texto está a salvo en el servidor**, aunque el audio todavía no haya llegado.
2. **Adjuntos:** `PUT /api/v1/registros/{id}/adjuntos/{tipo}` con el cuerpo crudo de un trozo (256 KB por defecto) y la
   cabecera `Content-Range: bytes inicio-fin/total`.
   - Si `inicio` no es igual a lo que el servidor tiene, contesta 409 con `{"motivo": "desfase", "recibidos": n}` y el celular
     sigue desde `n`. No es un error para la persona.
   - Con el último trozo, el servidor compara el `sha256` con el declarado: si coincide, mueve el archivo de
     `datos/subidas/` a `datos/audios/` o `datos/fotos/` y contesta `{"completo": true}`; si no coincide, borra lo parcial y
     contesta 422 con `{"motivo": "sha256"}`: el celular vuelve a subir desde 0.
   - `GET` en la misma ruta devuelve `{recibidos, total, completo}` para reanudar después de un corte.
3. **Aclaraciones:** `PUT /api/v1/aclaraciones/{id}` con `registro_id`, `pregunta_id`, `opcion` (si eligió una de un toque),
   `texto` y la lista de adjuntos; su audio sigue el paso 2 en `/api/v1/aclaraciones/{id}/adjuntos/audio`. Una aclaración
   espera a que su registro esté entregado.

**Cuándo procesa el servidor:** cuando llegaron todos los adjuntos declarados, o cuando pasa el plazo de adjuntos (24 h por
defecto, configurable) con lo que haya llegado. Si en ese plazo el audio no llegó y no hay texto, el registro pasa a
"a mano" con el motivo "el audio no terminó de llegar" (lo de H0: nunca queda colgado). El celular **no borra** el audio
hasta que el servidor confirmó el `sha256`; si el audio llega después del plazo, se guarda igual y el revisor puede
reintentar (el botón Reintentar de hoy).

**Una aclaración siempre se guarda.** Si el registro ya fue revisado, el servidor guarda la aclaración igual y contesta 200 con
`{"aplicada": false, "motivo": "ya_revisado"}`; el revisor la ve como nota. Cambia el 409 de hoy (`app/main.py:499-501`) por
una respuesta que no deja al operador con un error que no puede resolver.

**Compatibilidad:** `POST /api/registros` y `POST /api/registros/{rid}/respuesta` siguen funcionando para celulares con la
versión anterior en caché (ADR 0015). Si el `PUT` de metadatos da 404 (servidor viejo), el celular manda el mismo registro por
la ruta vieja, una vez, con el mismo id.

### 3. Máquina de estados de la cola (en el celular)

Nombres **técnicos**. Lo que ve el operador lo propone producto-docs con diseno-ux (decisión abierta "nombres de los estados
de la cola"); la columna "En pantalla" queda para eso. `inicio` y `fin` no son estados: marcan que el ítem entra a la cola
(se guarda en IndexedDB) y que sale (se borra del celular).

| Estado | Qué quiere decir | Se entra desde | Se sale hacia | En pantalla (producto-docs) |
|---|---|---|---|---|
| `guardado` | En IndexedDB; nada confirmado por el servidor | `inicio`, `esperando_reintento`, `requiere_atencion`, `entregado` (404 al consultar) | `enviando_metadatos`, `fin` (Quitar) | _a definir_ |
| `enviando_metadatos` | `PUT` de metadatos en curso | `guardado` | `subiendo_adjunto`, `entregado`, `esperando_reintento`, `requiere_atencion`, `guardado` (404: ruta vieja) | _a definir_ |
| `subiendo_adjunto` | Trozos en curso; guarda `adjunto_actual` y `recibidos` | `enviando_metadatos`, `esperando_reintento` | `entregado`, `esperando_reintento`, `requiere_atencion` | _a definir_ |
| `esperando_reintento` | Falló algo pasajero; tiene `proximo_intento` | `enviando_metadatos`, `subiendo_adjunto`, apertura de la página con un envío cortado | `guardado` (sin metadatos confirmados), `subiendo_adjunto` (con metadatos confirmados), `fin` (Quitar, con confirmación) | _a definir_ |
| `requiere_atencion` | Falló algo que reintentar solo no arregla; **nada se borra** | `enviando_metadatos`, `subiendo_adjunto`, `entregado` (segundo 404) | `guardado` (Reintentar), `fin` (Quitar, con confirmación si no está entregado) | "Requiere atención" (ya en uso, `static/app.js:398`) |
| `entregado` | El servidor confirmó metadatos y todos los adjuntos | `enviando_metadatos` (sin adjuntos), `subiendo_adjunto` | `guardado` (404 al consultar, primera vez), `requiere_atencion` (segundo 404), `fin` (Quitar o limpieza) | _a definir_ |

El archivo `docs/contratos/cola_transiciones.json` tiene la misma máquina como datos, con quién dispara cada transición, y
`docs/contratos/comprobar.py` verifica que cada estado tenga al menos una entrada y una salida.

**Quién dispara cada transición:**

- **La persona:** Guardar (`inicio → guardado`), Reintentar (`requiere_atencion → guardado`), Quitar (`→ fin`).
- **El ciclo de envío:** el latido de la página (hoy cada 3 s, `static/app.js:12`), el evento `online`, el evento `sync` del
  service worker (H5) y la apertura de la página. Toma los ítems en `guardado` y los `esperando_reintento` con
  `proximo_intento` vencido, sin bloqueo de cabeza: un ítem que espera no frena a los demás.
- **El servidor:** con su respuesta a cada pedido (tabla siguiente) y con el 404 al consultar el estado.
- **La apertura de la página:** lo que quedó en `enviando_metadatos` o `subiendo_adjunto` (la página se cerró a mitad) pasa a
  `esperando_reintento` con `proximo_intento` = ahora. Es lo que hoy hace `static/app.js:621` con `enviando`.

### 4. Qué hace el celular con cada respuesta

| Respuesta | Al `PUT` de metadatos | Al `PUT` de un trozo | Al consultar el estado (`GET`) |
|---|---|---|---|
| 200, 201 | `subiendo_adjunto` si faltan adjuntos; si no, `entregado` | siguiente trozo; con `completo: true`, siguiente adjunto o `entregado` | actualiza lo que muestra |
| 202 (cuarentena por credencial, H6) | igual que 201: está entregado; se muestra que espera revisión | igual que 200 | igual |
| 400 | `requiere_atencion` (dato inválido: es un error del programa, se guarda el detalle) | `requiere_atencion` | se ignora y se vuelve a consultar más tarde |
| 401, 403 | **no debería pasar**: las rutas de captura no piden sesión (regla 4). Se trata como pasajero (`esperando_reintento`, espera larga) y se anota para que lo vea el revisor; nunca bloquea | igual | se ignora |
| 404 | el servidor no tiene la ruta v1: se manda por `POST /api/registros` con el mismo id (una vez) | el servidor no conoce el registro (por ejemplo, otra carpeta de datos): vuelve a `guardado` para mandar los metadatos, una vez; la segunda, `requiere_atencion` | el servidor no lo tiene: `entregado → guardado` una vez; la segunda, `requiere_atencion` (lo de hoy, `static/app.js:327-331`) |
| 409 `desfase` | — | sigue desde `recibidos` (no es error) | — |
| 409 `huella_distinta` | `requiere_atencion`: el mismo id llegó antes con otro contenido; **no se pisa nada** y el revisor ve los dos | — | — |
| 413 | — (los metadatos no pasan el límite) | el adjunto pasa el límite: el texto ya está entregado; la foto se marca como no enviada y el registro sigue (lo de hoy, `app/main.py:418-427`); el audio pasa a `requiere_atencion` y **queda en el celular** | — |
| 422 `sha256` | — | vuelve a subir ese adjunto desde 0; a la tercera vez, `requiere_atencion` | — |
| 408, 429, 5xx, sin red, tiempo agotado | `esperando_reintento`, espera `min(300 s, 5 s·2^intentos)` con variación al azar, o `Retry-After` si viene | igual, sin perder lo ya subido | se vuelve a consultar en el próximo latido |

### 5. Regla 4: capturar y enviar nunca dependen de la red ni de la sesión

- Guardar escribe en IndexedDB y no espera nada del servidor. Si IndexedDB falla, la pantalla lo dice (lo de hoy,
  `static/app.js:247`) y no borra lo capturado.
- Las rutas de captura (`PUT` de registros, adjuntos y aclaraciones y sus `GET`) **no piden sesión**; si hay sesión, se usa para
  el nombre del reportante, como hoy (`app/main.py:399-401`). La credencial de dispositivo es opcional y nunca rechaza (decisión
  confirmada 6: cuarentena con 202).
- Ningún estado de la cola espera a otro ítem: una aclaración espera a **su** registro, nada más.
- Quitar un ítem no entregado pide confirmación y dice que se pierde. Es la única forma de que un relato se pierda en el
  celular, y la decide la persona.

## Consecuencias

- **A favor:** el texto llega con cualquier señal, aunque el audio tarde horas; un corte a mitad de un audio no obliga a
  empezar de nuevo; el mismo id con otro contenido se detecta en vez de ignorarse; la respuesta a una aclaración nunca se
  pierde; cada respuesta HTTP tiene un destino escrito y probable.
- **En contra:** más rutas y más estados; el servidor guarda archivos parciales en `datos/subidas/` que hay que limpiar (los
  completos se mueven; los parciales de más de 7 días se borran, solo si el registro ya está procesado); el registro puede
  quedar esperando adjuntos hasta el plazo.
- **Pendiente:** nombres en pantalla (producto-docs y diseno-ux); tamaño del trozo y plazo de adjuntos medidos en campo; qué
  pasa con `crypto.subtle` por http (T11).

## Qué la haría cambiar

- Que los audios del piloto pesen tan poco (32 kbps, H5) que el envío único nunca se corte: se puede dejar el multipart para el
  audio y separar solo el texto.
- Que el plazo de 24 h haga que los revisores vean fichas tarde: bajar el plazo o procesar el texto apenas llega y reprocesar
  cuando llega el audio (agrega una versión, H7).
- Que el navegador corte el service worker durante una subida larga: trozos más chicos.

## Dónde se ve en el código

- Hoy: `static/app.js:236-335` (cola, envío y consulta), `app/main.py:393-440` (alta), `app/main.py:478-515` (respuesta).
- Con la Ola 2: rutas en `app/rutas/captura.py` (ADR 0009), servicio de subidas en `app/servicios/subidas.py`, tablas de
  ADR 0013, cola v2 en `static/cola.js` (cargable por el service worker con `importScripts`, H5). Ese archivo nuevo va a la
  lista de `static/sw.js` y sube `obsex-vN` (regla 12).

## Cómo se verifica

Lo escribe calidad-pruebas con frontend-campo y backend-ia en la Ola 2:

- `prueba_api.py`: el mismo `PUT` dos veces da 201 y 200 y una sola fila; con otra huella, 409 y la fila original intacta; un
  trozo con `inicio` corrido da 409 `desfase` con `recibidos`; un `sha256` que no coincide da 422 y borra lo parcial; una
  aclaración sobre un registro revisado da 200 `aplicada: false` y queda guardada; sin sesión, todas las rutas de captura
  contestan 2xx.
- `prueba_navegador.py`: con la red cortada a mitad del audio, el texto ya figura en el servidor y el audio termina al volver
  la red sin reenviar lo recibido; cerrar la página a mitad deja el ítem en `esperando_reintento` al abrir; un 413 en el audio
  deja el texto entregado y el audio en el celular; cada transición de `docs/contratos/cola_transiciones.json` tiene al menos un
  caso.
- `python docs/contratos/comprobar.py`: la máquina no tiene estados sin entrada ni sin salida.

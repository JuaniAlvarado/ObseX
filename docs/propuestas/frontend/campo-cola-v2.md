# Campo: cola v2 y ronda de inspección sin señal

- **Estado:** Propuesta, sin código. Ola 1 de la expansión de campo, alineada con el ADR 0025.
- **Fecha:** 10/12/2026
- **Autor:** frontend-campo
- **Base:** `equipo-y-propuestas`, commit 643ac4b
- **Relacionado:** [ADR 0012](../../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md),
  [ADR 0025](../../decisiones/0025-capacidades-de-campo.md); contratos [cola](../../contratos/cola.schema.json),
  [transiciones](../../contratos/cola_transiciones.json), [ronda](../../contratos/ronda.schema.json) y
  [estado de equipo](../../contratos/estado_equipo.schema.json); hitos H5, H32 y H34

Las rutas, el modelo y los nombres de campos son los del ADR 0025 y sus contratos. Este documento dice cómo los usa el
celular. Lo que no está resuelto ahí va marcado **[pendiente]** y junto en la sección 7.

Decisiones del dueño que se dan por cerradas: la ronda es libre, se acepta sin sesión como "declarado" y nunca es
confidencial; "sin_novedad" y "no_accesible" (con motivo) no usan IA; se escanea con la cámara del teléfono (`/e/CODIGO`) y el
selector de equipo es el respaldo; la secuencia es el orden de guardado; hay una sola migración de IndexedDB v1→v2; el estado
crítico es público sin nombre y viaja en la lista de equipos; el plano es solo de la PC (queda fuera de este documento).

## 0. Qué se verificó en el código y en el navegador

Medido sobre 049be3b; `static/` no cambió desde entonces.

| Hecho | Dónde | Resultado |
|---|---|---|
| La cola ordena por `creado`, el reloj del celular | `static/app.js:299` | Confirmado |
| Un 4xx marca `error` y sigue; un corte de red corta el ciclo | `static/app.js:311-316` | Confirmado. **Además, un 5xx también corta el ciclo:** un ítem que siempre da 500 frena para siempre a los que vienen detrás |
| El servidor da 400 a un alta sin audio ni texto | `app/main.py:440-441` | Confirmado. Con el código de hoy, un ítem con un `tipo` nuevo se enviaría como respuesta y la lista no lo mostraría |
| IndexedDB está en la versión 1 | `static/app.js:43` | Confirmado |
| El informe del QR solo se ve sin señal si se abrió antes | `static/app.js:520-524` | Confirmado |
| Un `PUT` o `POST` a una ruta que el servidor no tiene | servidor en modo de prueba | **Contesta 405, no 404** (`GET` sí da 404). El ADR 0012 reconoce un servidor viejo por el 404 |
| Pestaña v1 sin `onversionchange` abierta mientras otra pide v2 | Chromium, comprobación aparte | El pedido de v2 queda **bloqueado**; una tercera pestaña que abre la base sin número tampoco recibe respuesta |
| Código que pide v1 sobre una base ya migrada a v2 | Chromium | `VersionError`: no puede ni guardar |

Otros problemas que la ronda agrava, porque cada escaneo puede abrir una pestaña:

- La elección "Registrar sin entrar" vive en `sessionStorage` (`static/acceso.js:25-27`), que es por pestaña: con inicio de
  sesión configurado y señal, cada QR escaneado volvería a mostrar la pantalla de ingreso.
- Al abrir, lo que está `enviando` vuelve a `pendiente` (`static/app.js:634`) aunque otra pestaña lo esté enviando ahora.
- `refrescarEquipos` sale sin hacer nada si la lista no cambió (`static/app.js:474`): la hora de la copia quedaría vieja.

## 1. Migración de IndexedDB v1 a v2

### 1.1 Almacenes (ADR 0025, sección 5)

| Almacén de `obsex` v2 | Clave e índices | Qué guarda |
|---|---|---|
| `cola` (ya existe) | `uuid`; índice nuevo `por_ronda` `['ronda_id','secuencia']` | ítems `registro`, `aclaracion`, `ronda_item` y `ronda_cierre` |
| `rondas` (nuevo) | `id` | `{id, iniciada, cerrada, proxima_secuencia}` |

La capa de datos y envío pasa a `static/cola.js` (ADR 0012, H5) y la ronda a `static/ronda.js`; los dos van a `BASE` en
`sw.js` y suben `obsex-vN` (regla 12).

### 1.2 Cómo no perder la cola de un celular con obsex-v9

La migración corre dentro de la transacción de `onupgradeneeded`: si algo falla, se aborta entera y la base queda en v1,
intacta.

- Se recorre `cola` con un cursor y **solo se hacen operaciones de IndexedDB**. La `huella` y los `sha256` quedan en `null` y
  se calculan antes del primer envío (`crypto.subtle` es asíncrono y cerraría la transacción).
- No se borra ningún ítem ni ningún audio o foto.

| v1 | v2 |
|---|---|
| `tipo: 'respuesta'` | `tipo: 'aclaracion'`, mismo `uuid` y `registro_id` |
| `pendiente` o `enviando` | `guardado` |
| `enviado` | `entregado`, `metadatos_confirmados: true`, adjuntos con `completo: true` |
| `error` | `requiere_atencion`, con el mismo `ultimo_error` |
| `audio` y `foto` (Blobs) | `adjuntos[]`: `{tipo, mime, bytes, sha256: null, recibidos: 0, completo, datos}` |
| `reenviado: true` | `reenvios_404: 1` |
| `server`, `duracion`, `sinFirma` | se descartan |
| `respuesta_uuid` | no está en el contrato: la respuesta se encuentra por su `registro_id` |
| (no existe) | `huella: null`, `chips: []`, `hora_declarada: null`, `version_app: 'v1-migrado'`, `proximo_intento: null`, `ultimo_status: null`, campos de ronda en `null` |

Descartar dos de esos campos tiene efectos que se ven (sección 7): sin `sinFirma` hace falta otra forma de no firmar con la
sesión ajena, y sin `server` la lista pierde, hasta volver a consultar, la prioridad y el "Avisar ya".

La misma traducción se aplica **en cada arranque** a cualquier ítem que tenga un estado de v1: después de una vuelta atrás
(1.5) quedan ítems así en una base que ya es v2 y la migración no vuelve a correr.

### 1.3 Si la migración queda bloqueada

Es probable con la ronda: una pestaña de ayer abierta, vuelve la señal y la cámara abre otra con la versión nueva.

1. `onblocked`: aviso fijo "Cerrá las otras pestañas de ObseX para terminar de actualizar".
2. Lo que se grabe o escriba mientras tanto queda en la memoria de la pestaña y se guarda apenas abre la base. La pantalla
   **no** dice "Guardado en el celular" hasta que está guardado.
3. El código nuevo siempre pone `onversionchange`: cierra la conexión y muestra "Recargá para seguir".

No se fuerza la recarga de la pestaña vieja desde el service worker: puede estar grabando.

Esto **no cumple del todo la regla 4**: si la pestaña nueva se cierra antes que la vieja, lo capturado se pierde.
**[pendiente]**

### 1.4 Celular viejo y servidor nuevo, y al revés

| Combinación | Qué pasa |
|---|---|
| obsex-v9 + servidor nuevo | Usa `POST /api/registros` y `/respuesta`, que siguen (ADR 0015). No ve rondas ni estado crítico |
| Cola v2 + servidor sin rutas v1 | Registros y aclaraciones salen por la ruta vieja con el mismo `id` (ADR 0012, ante un 404). El servidor de hoy contesta 405: **[pendiente]** |
| Ronda + servidor sin rutas de ronda | **[pendiente]**. Propuesta: los ítems quedan en el celular con espera larga y se dice "El servidor todavía no recibe rondas". **Nunca** van por `POST /api/registros` |
| Lista de equipos sin `estados_criticos` (servidor viejo) | No se muestra nada: la falta del campo no es "sin estado crítico" (regla 3) |

### 1.5 Vuelta atrás

Publicar de nuevo la v9 **no sirve**: da `VersionError` y no se puede guardar. Propuesta, en dos publicaciones; ninguna suma
otra migración:

1. **Puente (obsex-v10), sin cambiar el esquema.** Abre la base sin número de versión y pone `onversionchange`. Sabe leer una
   base v2: traduce los estados (así no muestra "Recibido" para algo que nunca salió), trata `aclaracion` como respuesta, saca
   el audio y la foto de `adjuntos[].datos`, y **no envía** `ronda_item` ni `ronda_cierre`, pero dice cuántos hay sin enviar.
2. **Cola v2 (obsex-v11):** la migración.

La vuelta atrás es publicar el contenido del puente con un número mayor (obsex-v12). Las novedades son registros y se siguen
enviando; las anotaciones sin relato quedan en el celular hasta volver a avanzar. El puente además reduce los bloqueos de 1.3.

## 2. Ronda: máquina de estados

### 2.1 Datos

- **Ronda (almacén `rondas`):** `id`, `iniciada`, `cerrada`, `proxima_secuencia`.
- **Ítem de `cola` de una ronda:** además de los campos de la cola, `ronda_id`, `secuencia`, `equipo`, `resultado`, `motivo` y
  `como` (`qr` o `selector`).

| Qué se anota | Ítem de `cola` |
|---|---|
| Sin novedad | `tipo: 'ronda_item'`, `resultado: 'sin_novedad'`, sin adjuntos |
| No accesible | `tipo: 'ronda_item'`, `resultado: 'no_accesible'`, con `motivo`, sin adjuntos |
| Contar una novedad | `tipo: 'registro'` (relato, audio, foto) con `resultado: 'con_novedad'`; **no hay un ítem aparte** |
| Terminar la ronda | `tipo: 'ronda_cierre'` con `items_declarados`, `iniciada_cliente` y `cerrada_cliente`; sin `secuencia` |

### 2.2 Estados

| Ronda | Quiere decir | Pasa a |
|---|---|---|
| (sin ronda) | | abierta: la persona toca "Empezar ronda" |
| abierta (`cerrada` nulo) | Se puede anotar. Hay una sola abierta por celular | cerrada ("Terminar ronda") |
| cerrada | No se anota más; puede haber cosas sin enviar | "entregada" se **calcula**: todos los ítems de `por_ronda` y el cierre en `entregado` |

Los ítems usan los seis estados de la cola (`cola_transiciones.json` no cambia).

- Escanear **no anota nada**: la persona toca "Sin novedad", "No accesible" o "Contar una novedad". `no_accesible` pide motivo.
- La ronda es libre: no hay lista de equipos previstos ni "sin dato" para lo no visitado.
- Una anotación guardada **no se corrige** (el ADR 0025 no tiene reemplazo). Si se vuelve a un equipo ya anotado, se muestra lo
  anotado; algo nuevo se cuenta con la captura de siempre, fuera de la ronda.
- "Sin novedad" no reemplaza ningún aviso: el cartel de peligro inmediato queda a la vista.

### 2.3 Sobrevivir a la recarga y a la cámara

Todo el estado de la ronda está en IndexedDB; la memoria de la página no guarda nada propio.

- La secuencia se asigna en **una sola transacción** `readwrite` sobre `rondas` y `cola`: lee `proxima_secuencia`, escribe el
  ítem y suma uno. Dos pestañas no pueden repetir número. `items_declarados` es `proxima_secuencia - 1` al cerrar.
- Al arrancar, si hay una ronda abierta: franja "Ronda en curso · 4 anotados". En `/e/CODIGO` aparecen las tres opciones.
- Con una ronda abierta no salta la pantalla de ingreso (hay un botón "Entrar").
- **Quién:** cada ítem lleva el `reportante` con que se anotó. Al enviar, se mandan las credenciales **solo si coincide con el
  nombre de la sesión actual**; si no, o si está vacío, se envía sin ellas y el servidor lo toma como declarado. Así nada queda
  a nombre de quien no lo hizo. La misma regla vale para los registros sueltos.
- Un relato a medio grabar **no** sobrevive a una recarga (como hoy). Antes de salir de la pestaña con algo sin guardar
  conviene avisar; en celulares ese aviso no es confiable.

Condiciones para que funcione sin señal:

1. El QR tiene que apuntar al **mismo origen** donde se abrió la aplicación. Con un túnel de dirección cambiante, el celular
   no tiene la página guardada para la dirección nueva ni su base.
2. El service worker necesita un tope de 3 s para navegar (ya está en H5): con una rayita de señal, "primero la red" deja
   la página colgada al escanear.
3. En iPhone, una aplicación agregada a la pantalla de inicio no comparte almacenamiento con Safari (por lo que se sabe,
   **sin verificar** en un dispositivo): la cámara abriría Safari, sin la ronda. Ahí vale el selector de equipo, y hay que
   probarlo a mano antes de prometer el escaneo.

## 3. Envío

### 3.1 Cómo corre

Un solo ciclo para toda la cola, protegido con `navigator.locks` (`obsex-envio`) para que lo corra una pestaña por vez. Sin
esa API (http en `--red`) se sigue como hoy y alcanza la idempotencia. Solo quien tiene el candado pasa a
`esperando_reintento` lo que quedó a medio enviar (ADR 0012). Se envía con la ronda todavía abierta apenas hay señal.

Por cada ronda, en este orden (ADR 0025):

1. Los `ronda_item` listos, por el índice `por_ronda`, en orden de `secuencia`, en **lotes de hasta 50**:
   `POST /api/v1/rondas/{ronda_id}/items`, con los datos de la ronda (`sitio`, `reportante`, `version_app`). Cada ítem viaja
   con `id` (su `uuid`), `secuencia`, `equipo`, `como`, `resultado`, `motivo` y `creado_cliente`.
2. Cada novedad, como un registro: `PUT /api/v1/registros/{id}` con `ronda: {id, item_id, secuencia, como}` y después sus
   adjuntos, en orden de `secuencia`.
3. El cierre: `PUT /api/v1/rondas/{ronda_id}` con `iniciada_cliente`, `cerrada_cliente`, `items_declarados` y `huella`.
   Se manda después de intentar lo anterior, sin esperar a que llegue todo: el parte muestra lo que falta.

No hace falta dar de alta la ronda antes: el servidor la crea con lo primero que llegue. Lo que no es de una ronda se manda
como hoy, sin bloqueo de cabeza.

### 3.2 Qué pasa con cada respuesta

**Al lote de ítems:**

| Respuesta | Los ítems | El ciclo |
|---|---|---|
| 200 con `resultados: [{id, status, error}]` | según `status`: 200 o 201, `entregado`; 400 o 409, `requiere_atencion` con su `error` | sigue; un ítem que falla no frena al resto |
| 200 sin eso, o un ítem sin resultado (por ejemplo un portal de Wi-Fi) | `esperando_reintento`; nunca `entregado` | sigue con lo que no es de esa ronda |
| 400 al sobre, o 413 (más de 50) | `requiere_atencion` con el detalle: es un error del programa. No se borra nada **[pendiente]** | sigue con lo demás |
| 5xx, sin red o tiempo agotado | cada ítem suma un intento y pasa a `esperando_reintento` | sigue con lo que no es de esa ronda |
| 404 (o 405) | quedan en el celular, con espera larga **[pendiente]** | sigue |

**A un registro, aclaración o cierre:**

| Respuesta | El ítem | El ciclo |
|---|---|---|
| 200 o 201 con lo esperado | `entregado` | sigue |
| 400, 409 con otro contenido, 413 del audio | `requiere_atencion`; no se borra nada | sigue |
| 404 en un registro o aclaración | ruta vieja, una vez | sigue |
| 401, 403, 408, 429, 5xx | `esperando_reintento` con la espera del ADR 0012, o `Retry-After` | sigue |
| Sin red o tiempo agotado | `esperando_reintento` | corta; en la vuelta siguiente se saltea y salen los otros |

La espera es `min(300 s, 5 s·2^intentos)` con variación. Hoy 401 y 403 se tratan como permanentes: pasan a pasajeros. El
tiempo límite crece con el tamaño (`20 s + bytes / 2 KB/s`, tope 10 min) en lugar de los 60 s fijos.

### 3.3 Qué ve la persona

- En la tarjeta de la ronda: "Ronda de las 08:10 · 12 anotados · 9 llegaron · 2 en el celular · 1 requiere atención".
- Nunca "ronda enviada" mientras falte un ítem, el cierre o una novedad.
- Un ítem en `requiere_atencion` aparece con su equipo, lo anotado y el motivo, con **Reintentar** y **Quitar**. Quitarlo
  deja un hueco en el parte: la confirmación lo dice. No se borra solo.
- El contador "sin enviar" suma los ítems de ronda. Los rótulos siguen
  [estados-de-la-cola.md](../../producto/estados-de-la-cola.md) ("Guardado en el celular", "Llegó", "Requiere atención").

### 3.4 Idempotencia

- `uuid` por ítem, creado al guardar; el contenido no cambia después; `huella` para detectarlo.
- El servidor: 200 al mismo ítem con la misma huella; 409 al mismo `id` con otra, o a una `secuencia` ocupada por otro.
- Reenviar un lote o un cierre entero no duplica.

## 4. Estado crítico en la lista de equipos

- `GET /api/equipos` suma `copia_en` (hora del **servidor**) y, en cada equipo, `estados_criticos` (vista pública: `tipo`,
  `texto`, `en`, `leyenda`; puede haber uno por tipo).
- La lista sigue en `localStorage['obsex.equipos']` **con la forma de hoy** (un arreglo; los estados van dentro de cada
  equipo): cambiarla rompería la pantalla de una versión anterior. `copia_en` va aparte, en `obsex.equipos.copia_en`.
- `copia_en` se actualiza en **cada** respuesta correcta, aunque los equipos no hayan cambiado.
- Se refresca al abrir, al volver a la pestaña, al volver la señal y cada pocos minutos (no en cada latido de 3 s).
- Junto a cada aviso: **"Estado al {copia_en}"**, con día y hora, haya o no señal (con turnos 14x7 la copia puede tener días).
- La leyenda se muestra tal como viene en el dato, así un cambio de redacción no pide publicar el celular.
- Sin estados vigentes: "No hay estados críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado.". Nunca "liberado", "habilitado" ni "seguro".
- Sin señal y sin copia: no se sabe, y hay que decirlo. El texto lo fija producto-docs.
- Sirve para equipos nunca abiertos en este celular, porque la lista baja entera. Nunca bloquea registrar.
- Colores y ubicación los define diseno-ux; no puede depender solo del color.

## 5. Peso de `static/`

Hoy: **335.910 bytes**; base 324.889; límite 373.622. Queda un margen de **37.712 bytes** (medido con
`herramientas/ci/peso_static.py`). Lo que sigue es una **estimación**, tomando como vara que el envío y la consulta de hoy
ocupan unos 5 KB de `app.js`:

| Parte | Suma neta estimada |
|---|---|
| `cola.js` (esquema, migración, envío, lotes, candado), menos lo que sale de `app.js` | 9 a 12 KB |
| `ronda.js` | 10 a 12 KB |
| Cambios en `app.js`, `index.html`, `sw.js` | 3 a 4 KB |
| Estado crítico | 1 a 1,5 KB |
| Estilos de ronda y estado (diseno-ux) | 2 a 4 KB |
| **Total** | **25 a 34 KB** |

Entra en el margen, pero lo deja casi en cero, y el plano (en la PC, también dentro de `static/`) no está contado. Hay que
subir `BASE_BYTES` con fecha y motivo, en el cambio que lo haga necesario.

## 6. Cortes de red: comportamiento y prueba

Herramientas, todas ya disponibles: `context.set_offline`, `page.route` (abortar, contestar un código o `route.fetch()` y
después abortar, para "llegó pero se perdió la respuesta") y una base v1 armada con `page.evaluate`.

| # | Corte o falla | Comportamiento | Prueba |
|---|---|---|---|
| C1 | Ronda entera sin señal, con el reloj del celular atrasándose | Se numera 1 a 5; al volver sale en orden y con su cierre | Sin red, anotar 5; volver; el lote lleva `secuencia` 1 a 5 y llega el `PUT` de la ronda |
| C2 | Se corta antes de que el pedido llegue | Espera y reintenta | Abortar el primer lote; llega en el segundo, una vez |
| C3 | Llega, pero se pierde la respuesta | Reenvía; 200 en cada ítem; no duplica | `route.fetch()` y abortar; una sola fila por ítem |
| C4 | Se corta a mitad de un audio | Sigue desde lo recibido | Abortar el segundo trozo; el siguiente arranca en `recibidos` |
| C5 | Más de 50 ítems y se corta en el segundo lote | El primero queda entregado; no se reenvía | Anotar 51; abortar el segundo lote |
| C6 | Un registro da 500 siempre | Ese espera; los demás salen | 500 solo para el primero; el segundo llega en menos de 15 s |
| C7 | Un ítem del lote vuelve con 400 | Llegan 1, 2, 4 y 5; el 3 queda en "Requiere atención"; la ronda no figura entregada | Contestar `resultados` con un 400 |
| C8 | Portal de Wi-Fi (200 con HTML) | Nada se marca entregado | Contestar 200 `text/html` |
| C9 | Se recarga o se cierra a mitad de un envío | Vuelve a espera y se envía | Recargar con el pedido retenido; llega una vez |
| C10 | Señal muy lenta | No aborta un envío que avanza | 200 KB a 2 KB/s |
| C11 | Dos pestañas a la vez | Un solo envío por ítem; secuencias distintas | Dos páginas anotando y sincronizando; contar pedidos |
| C12 | Servidor sin rutas nuevas | Registros por la ruta vieja; la ronda queda en el celular | Contestar 404 y 405 a `/api/v1/**` |
| C13 | Se escanea un QR sin señal | La página abre desde el service worker con la ronda | Sin red, ir a `/e/P-102`; aparece "Ronda en curso" |
| C14 | La señal es mala al escanear | Abre en unos 3 s desde lo guardado | Retener la navegación 10 s |
| C15 | Pestaña vieja abierta al actualizar | Aviso; el relato se guarda al cerrar la vieja y no se anuncia antes | Página con v1 abierta; capturar en la nueva; cerrar la vieja |
| C16 | Cola v1 con `pendiente`, `enviando`, `error` y una respuesta | Abre como v2 sin perder nada; cada ítem cumple `cola.schema.json` | Armar la base v1 con Blobs y comparar bytes |
| C17 | Vuelta atrás al puente | Envía registros con sus adjuntos, no manda anotaciones de ronda, dice cuántas hay | Base v2, cargar el puente |
| C18 | Sin espacio en el celular | Se avisa; no se gasta un número de secuencia | Forzar el error de escritura |
| C19 | Otra persona inicia sesión antes de enviar | Nada queda a su nombre | Anotar como A, entrar como B, enviar; revisar la firma |
| C20 | Sin señal con estado crítico guardado | Aviso con "Estado al …" y la leyenda | Cargar la lista, cortar, recargar |
| C21 | El lote entero da 500 | Los ítems esperan; un registro suelto sale igual | 500 al lote; el registro llega |

Pruebas a mano (con calidad-pruebas): escanear con la cámara en Android e iPhone, con y sin la aplicación instalada; una
ronda real con corte de señal; bloqueo de pantalla a mitad de un envío.

## 7. Pendientes y orden de trabajo

Orden: puente → cola v2 (`cola.js`) → estado crítico → ronda.

### 7.1 Lo que el ADR 0025 no resuelve

| Pendiente | Por qué importa | Propuesta |
|---|---|---|
| El servidor viejo contesta 405 | Un `PUT` no daría el 404 que espera el ADR 0012 | Tratar 405 como 404. Arquitectura lo está definiendo |
| Qué hace la cola si no existen las rutas de ronda | La ronda se aceptaría en el celular y no habría adónde mandarla | Quedan guardadas, con espera larga y aviso |
| Migración bloqueada | Lo capturado vive solo en memoria (regla 4) | Una base aparte, `obsex-respaldo`, que Chromium abre aunque `obsex` esté bloqueada (comprobado). No está en el diseño hasta que el ADR la sume |
| Se descarta `sinFirma` | Un relato "sin entrar" saldría con la sesión de quien entre después | La regla del `reportante` de 2.3, que no pide campos nuevos. Falla si dos personas tienen el mismo nombre |
| Se descarta `server` | Después de actualizar y sin señal, desaparece el "Avisar ya" de lo ya enviado (regla 5) | Guardar la última vista del servidor fuera de la cola (`localStorage`), también al migrar |
| `item_id` de una novedad | El `PUT` lo pide y `cola.schema.json` no tiene dónde guardarlo | `item_id` = `uuid` del registro |
| `sitio` del lote | El ADR lo manda con el lote y el celular no lo sabe | Que lo ponga el servidor |
| Firma de la ronda | La fila se crea con lo primero que llega: de ahí sale la firma | Dejarlo escrito en el ADR |
| 400 o 413 al lote entero | El ADR da los códigos, no qué hace el celular | La fila de 3.2 |

### 7.2 Qué hace falta de otros

| De quién | Qué |
|---|---|
| Dueño | Aprobar las dos publicaciones (puente y v2) |
| arquitectura | Los pendientes de 7.1 |
| backend-ia | Las rutas de la sección 3.1 y `copia_en` con `estados_criticos` en `/api/equipos` |
| producto-docs | Texto de "sin señal y sin copia"; motivos de "no accesible"; rótulos |
| diseno-ux | Franja de ronda, las tres opciones, el aviso de estado y el de actualización |
| plataforma-entrega | Dirección estable para los QR |
| calidad-pruebas | Casos C1 a C21 |

# Campo: cola v2 y ronda de inspección sin señal

- **Estado:** Propuesta, sin código. Ola 1 de la expansión de campo.
- **Fecha:** 10/12/2026
- **Autor:** frontend-campo
- **Base:** `equipo-y-propuestas`, commit 049be3b
- **Relacionado:** [ADR 0012](../../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md), contratos
  [cola](../../contratos/cola.schema.json) y [transiciones](../../contratos/cola_transiciones.json), hito H5 del roadmap

**[PROVISORIO]** El ADR 0025 y los contratos de ronda y cola de arquitectura no estaban en la base ni en su rama al
escribir esto. Todo nombre de campo o ruta de la ronda y del estado crítico es una propuesta y puede cambiar.

Decisiones del dueño que este diseño da por cerradas (10/12/2026): la ronda se acepta sin sesión como "declarado"; los ítems
"sin_novedad" y "no_accesible" (con motivo) no usan IA; se escanea con la cámara del teléfono (`/e/CODIGO`) y el selector de
equipo es el respaldo; el orden es una secuencia entera por ronda; hay una sola migración de IndexedDB v1→v2; el estado
crítico viaja en la lista de equipos con la hora de la copia; el plano es solo de la PC (queda fuera de este documento).

## 0. Qué se verificó

| Hecho | Dónde | Resultado |
|---|---|---|
| La cola ordena por `creado`, el reloj del celular | `static/app.js:299` | Confirmado |
| Un 4xx marca `error` y sigue; un corte de red corta el ciclo | `static/app.js:311-316` | Confirmado. **Además, un 5xx también corta el ciclo:** un ítem que siempre da 500 frena para siempre a los que vienen detrás |
| El servidor da 400 a un alta sin audio ni texto | `app/main.py:440-441` | Confirmado. Con el código de hoy sería **silencioso** si el ítem tuviera un `tipo` nuevo: se enviaría como respuesta (`static/app.js` no distingue más tipos) y la lista solo muestra `registro` |
| IndexedDB está en la versión 1 | `static/app.js:43` | Confirmado |
| El informe del QR solo se ve sin señal si se abrió antes | `static/app.js:520-524` | Confirmado |
| Un `PUT` o `POST` a una ruta que el servidor no tiene | servidor en modo de prueba | **Contesta 405, no 404** (`GET` sí da 404). El ADR 0012 detecta el servidor viejo por el 404: no alcanza |
| Pestaña vieja (v1, sin `onversionchange`) abierta mientras otra pide v2 | Chromium, comprobación aparte | El pedido de v2 queda **bloqueado**; una tercera pestaña que abre la base sin número tampoco recibe respuesta; **otra base** sí abre |
| Código que pide v1 sobre una base ya migrada a v2 | Chromium | `VersionError`: no puede ni guardar |

Otros problemas que la ronda agrava, porque cada escaneo puede abrir una pestaña:

- La elección "Registrar sin entrar" vive en `sessionStorage` (`static/acceso.js:25-27`), que es por pestaña: con inicio de
  sesión configurado y señal, cada QR escaneado volvería a mostrar la pantalla de ingreso.
- Al abrir, lo que está `enviando` vuelve a `pendiente` (`static/app.js:634`) aunque otra pestaña lo esté enviando ahora.
- `refrescarEquipos` sale sin hacer nada si la lista no cambió (`static/app.js:474`): la hora de la copia quedaría vieja.

## 1. Migración de IndexedDB v1 a v2

### 1.1 Almacenes

| Base y almacén | Clave | Qué guarda |
|---|---|---|
| `obsex` v2 · `cola` (ya existe) | `uuid` | registros y aclaraciones (hoy `respuesta`), con los campos del contrato `cola.v2` |
| `obsex` v2 · `rondas` (nuevo) | `id` | la cabecera de cada ronda y su próximo número de secuencia |
| `obsex` v2 · `ronda_items` (nuevo) | `uuid`; índice único `[ronda_id, seq]` | lo anotado en cada equipo y el cierre |
| `obsex-respaldo` v1 · `cola` (nuevo) | `uuid` | **solo** lo capturado mientras la migración está bloqueada (1.3) |

Los ítems de ronda van en su propio almacén para que ningún código anterior los tome por respuestas y los mande a otra ruta.
Un problema observado durante la ronda es un registro común de `cola`, con `ronda_id` y `seq` de más.

La capa de datos y envío pasa a `static/cola.js` (ADR 0012, H5) y la ronda a `static/ronda.js`; los dos van a `BASE` en
`sw.js` y suben `obsex-vN` (regla 12).

### 1.2 Cómo no perder la cola de un celular con obsex-v9

La migración corre dentro de la transacción de `onupgradeneeded`: si algo falla, se aborta entera y la base queda en v1,
intacta. Reglas:

- Se recorre `cola` con un cursor y **solo se hacen operaciones de IndexedDB**. Nada asíncrono de afuera
  (`crypto.subtle.digest` cerraría la transacción): la `huella` y los `sha256` se calculan antes del primer envío, no acá.
- No se borra ningún ítem ni ningún audio o foto. Un ítem que no se entiende se deja como está y queda en
  `requiere_atencion`.

| v1 | v2 |
|---|---|
| `tipo: 'respuesta'` | `tipo: 'aclaracion'`, mismo `uuid` y `registro_id`, `pregunta_id: null` |
| `pendiente` | `guardado` |
| `enviando` | `esperando_reintento`, `proximo_intento` = ahora |
| `error` | `requiere_atencion`, con su `ultimo_error` |
| `enviado` | `entregado`, `metadatos_confirmados: true`, adjuntos `completo: true` |
| `audio`, `foto` (Blobs) | `adjuntos[]`: `{tipo, mime, bytes, sha256: null, recibidos, completo, datos}` |
| `intentos`, `creado`, `reportante`, `texto`, `equipo`, `server`, `duracion`, `sinFirma`, `reenviado`, `respuesta_uuid` | se conservan |
| (no existe) | `version_app: 'v9'`, `huella: null`, `reenvios_404: reenviado ? 1 : 0` |

La misma traducción se aplica **en cada arranque** a cualquier ítem que tenga un estado de v1, no solo en la migración: después
de una vuelta atrás (1.5) quedan ítems así en una base que ya es v2 y la migración no vuelve a correr.

**Para arquitectura:** `cola.schema.json` tiene `additionalProperties: false` y no lista `server`, `duracion`, `sinFirma`,
`respuesta_uuid`, `reenviado`, que la pantalla usa hoy. Hay que sumarlos al contrato.

### 1.3 Si la migración queda bloqueada

Es el caso normal de la ronda: una pestaña de ayer abierta, vuelve la señal y la cámara abre otra con la versión nueva.

1. `onblocked`: aviso fijo "Cerrá las otras pestañas de ObseX para terminar de actualizar".
2. **Guardar sigue funcionando** y escribe en `obsex-respaldo` (regla 4). La pantalla dice "Guardado en el celular".
3. Cuando la base abre, lo de `obsex-respaldo` pasa a `cola` y recién entonces se borra del respaldo (por `uuid`, así que
   repetirlo no duplica).
4. El código nuevo siempre pone `onversionchange`: cierra la conexión y muestra "Recargá para seguir".

No se fuerza la recarga de la pestaña vieja desde el service worker: puede estar grabando.

### 1.4 Celular viejo y servidor nuevo, y al revés

| Combinación | Qué pasa |
|---|---|
| obsex-v9 + servidor nuevo | Usa `POST /api/registros` y `/respuesta`, que siguen (ADR 0015). No ve rondas ni estado crítico |
| Cola v2 + servidor sin rutas nuevas | `PUT` contesta **405 o 404**: registros y aclaraciones salen por la ruta vieja con el mismo `id` |
| Ronda + servidor sin rutas de ronda | Los ítems quedan en el celular con espera larga y el texto "El servidor todavía no recibe rondas". **Nunca** se mandan por `POST /api/registros`: darían 400 o, con un texto inventado, una condición falsa |
| Lista de equipos sin el campo de estado crítico | No se muestra nada. La falta del dato no es "equipo en condiciones" (regla 3) |

### 1.5 Vuelta atrás

Publicar de nuevo la v9 **no sirve**: da `VersionError` y no se puede guardar. Propuesta, en dos publicaciones:

1. **Puente (obsex-v10), sin cambiar el esquema:** abre la base sin número de versión; pone `onversionchange`; si lee
   estados de v2 los traduce (así no muestra "Recibido" para algo que nunca salió); si existe `ronda_items` con pendientes,
   dice cuántos hay.
2. **Cola v2 (obsex-v11):** la migración.

La vuelta atrás es publicar el contenido del puente con un número mayor (obsex-v12). Los hallazgos son registros comunes y se
siguen enviando; las anotaciones de una ronda quedan en el celular, sin enviarse, hasta volver a avanzar. El puente además reduce los bloqueos de 1.3.

## 2. Ronda: máquina de estados

### 2.1 Datos [PROVISORIO]

- **Ronda:** `id` (UUID), `estado`, `inicio`, `declarante {tipo: 'sesion' | 'declarada' | 'sin_firma', nombre, email}`,
  `proximo_seq`, `equipos_previstos` (puede estar vacía), `cierre`.
- **Ítem:** `uuid`, `ronda_id`, `seq`, `equipo`, `resultado` (`sin_novedad`, `no_accesible`, `con_hallazgo`, `cierre`),
  `motivo`, `registro_uuid`, `reemplaza`, `creado` (informativo), `estado_critico_visto` y los campos de envío de la cola.

### 2.2 Estados

| Ronda | Quiere decir | Pasa a |
|---|---|---|
| (sin ronda) | | `abierta`: la persona toca "Empezar ronda" |
| `abierta` | Se puede anotar. Hay una sola abierta por celular | `cerrada` (Terminar ronda); se borra solo con "Descartar" y confirmación |
| `cerrada` | No se anota más; puede haber cosas sin enviar | queda así; "entregada" se **calcula**: todos los ítems, el cierre y sus registros llegaron |

Cada equipo, dentro de la ronda: `sin visitar` → `sin_novedad` | `no_accesible` | `con_hallazgo`.

- Escanear **no anota nada**: la persona toca una de las tres opciones. `no_accesible` pide motivo.
- Terminar la ronda nunca marca como "sin novedad" lo no visitado (regla 3): queda como no visitado y se dice.
- Cambiar una anotación: si el ítem nunca se intentó enviar, se corrige en el lugar; si ya se intentó, no se toca y se crea
  otro con `reemplaza`. Así un reenvío nunca cambia de contenido.
- "Sin novedad" no reemplaza ningún aviso: el cartel de peligro inmediato queda a la vista.

### 2.3 Sobrevivir a la recarga y a la cámara

Todo el estado de la ronda está en IndexedDB; la memoria de la página no guarda nada propio.

- La secuencia se asigna en **una sola transacción** `readwrite` sobre `rondas`, `ronda_items` y `cola`: lee
  `proximo_seq`, escribe el ítem (y el registro, si hay hallazgo) y suma uno. Dos pestañas no pueden repetir número.
- Al arrancar, si hay una ronda abierta: franja "Ronda en curso · 4 equipos anotados". En `/e/CODIGO` aparecen las tres
  opciones; si ese equipo ya está anotado, se muestra lo anotado y "Cambiar".
- **Quién:** se elige al empezar y queda en la ronda. Con una ronda abierta no salta la pantalla de ingreso (hay un botón
  "Entrar"). Si la ronda es de una sesión y al enviar hay otra persona o ninguna, se envía sin credenciales y queda como
  nombre declarado: nunca a nombre de quien no la hizo.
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

## 3. Envío en lote

### 3.1 Cómo corre

- Un solo ciclo para toda la cola, protegido con `navigator.locks` (`obsex-envio`) para que lo corra una pestaña por vez.
  Sin esa API (http en `--red`) se sigue como hoy y alcanza la idempotencia. Solo quien tiene el candado devuelve a espera
  los envíos cortados.
- Primero lo liviano (anotaciones y metadatos), después audios y fotos. Los ítems de una ronda salen en orden de `seq`.
- Cada ítem de ronda **se explica solo** (ronda, secuencia, quién, cuándo): no hay un alta previa de la ronda que, si
  falla, trabe a todos. El servidor acepta el ítem aunque su registro todavía no haya llegado y los une después [PROVISORIO].
- Al terminar la ronda se encola un ítem `cierre` con la cantidad de anotaciones: el servidor ve si falta alguna secuencia.
- Se envía con la ronda todavía abierta apenas hay señal; un hallazgo urgente no puede esperar al final.

### 3.2 Qué pasa con cada respuesta

| Respuesta | El ítem | El ciclo |
|---|---|---|
| 200 o 201 con JSON y el `id` esperado | `entregado` | sigue |
| 200 sin eso (portal de Wi-Fi) | espera y reintenta; nunca `entregado` | corta |
| 400, 409 con otro contenido, 413 del audio | `requiere_atencion`; no se borra nada | **sigue con los demás** |
| 404 o 405 en una ruta nueva | ruta vieja (registros) o espera larga (ronda) | sigue |
| 401, 403, 408, 429, 5xx | espera `min(300 s, 5 s·2^intentos)` con variación, o `Retry-After` | **sigue con los demás** |
| Sin red o tiempo agotado | ese ítem queda en espera | corta; en la vuelta siguiente se saltea y salen los otros |

Hoy 401 y 403 se tratan como permanentes: pasan a pasajeros (ADR 0012). El tiempo límite crece con el tamaño
(`20 s + bytes / 2 KB/s`, tope 10 min) en lugar de los 60 s fijos.

### 3.3 Qué ve la persona

- En la tarjeta de la ronda: "Ronda de las 08:10 · 12 anotados · 9 llegaron · 2 en el celular · 1 requiere atención".
- Nunca "ronda enviada" mientras falte un ítem, el cierre o un hallazgo.
- Un ítem con error permanente aparece con su equipo, lo anotado y el motivo, con **Reintentar** y **Quitar** (confirma que
  se pierde). No se borra solo.
- El contador "sin enviar" suma los ítems de ronda. Los rótulos siguen
  [estados-de-la-cola.md](../../producto/estados-de-la-cola.md) ("Guardado en el celular", "Llegó", "Requiere atención").

### 3.4 Idempotencia

- `uuid` por ítem creado al guardar; el contenido no cambia después del primer intento; `huella` para detectarlo.
- El servidor tiene que tener además `(ronda_id, seq)` único: mismo ítem, 200; mismo lugar con otro contenido, 409.
- El cierre se puede mandar dos veces sin efecto.

## 4. Estado crítico en la lista de equipos

- La lista sigue en `localStorage['obsex.equipos']` **con la forma de hoy** (un arreglo): cambiarla rompería la pantalla de
  una versión anterior. La hora de la copia va aparte, en `obsex.equipos.hora`.
- La hora se actualiza en **cada** respuesta correcta, aunque la lista no haya cambiado.
- Se refresca al abrir, al volver a la pestaña, al volver la señal y cada pocos minutos (no en cada latido de 3 s).
- En pantalla: con señal, el estado; sin señal, el estado y **"dato de las HH:MM"**; si la copia es de otro día,
  "dato del 09/12 a las 18:40" (con turnos 14x7 puede tener días). Sin copia: "Sin dato del estado de este equipo".
- Sirve para equipos nunca abiertos en este celular, porque la lista baja entera; el informe sigue como hoy.
- La ronda guarda en cada ítem el estado que la persona tenía a la vista (`estado_critico_visto`), con su hora.
- Colores y ubicación los define diseno-ux; no puede depender solo del color.

`GET /api/equipos` no pide sesión: el estado crítico quedaría visible para cualquiera con la dirección. **Lo tiene que
decidir seguridad-datos.**

## 5. Peso de `static/`

Hoy: **335.910 bytes**; base 324.889; límite 373.622. Queda un margen de **37.712 bytes** (medido con
`herramientas/ci/peso_static.py`). Lo que sigue es una **estimación**, tomando como vara que el envío y la consulta de hoy
ocupan unos 5 KB de `app.js`:

| Parte | Suma neta estimada |
|---|---|
| `cola.js` (esquema, migración, envío, candado, respaldo), menos lo que sale de `app.js` | 10 a 13 KB |
| `ronda.js` | 10 a 12 KB |
| Cambios en `app.js`, `index.html`, `sw.js` | 3 a 4 KB |
| Estado crítico | 1 a 1,5 KB |
| Estilos de ronda y estado (diseno-ux) | 2 a 4 KB |
| **Total** | **26 a 35 KB** |

Entra en el margen, pero lo deja casi en cero, y el plano de planta (en la PC, también dentro de `static/`) no está contado:
una imagen de plano no entra. Hay que subir `BASE_BYTES` con fecha y motivo, en el cambio que lo haga necesario.

## 6. Cortes de red: comportamiento y prueba

Herramientas, todas ya disponibles: `context.set_offline`, `page.route` (abortar, contestar un código o `route.fetch()` y
después abortar, para "llegó pero se perdió la respuesta") y una base v1 armada con `page.evaluate`.

| # | Corte o falla | Comportamiento | Prueba |
|---|---|---|---|
| C1 | Ronda entera sin señal | Todo queda guardado con su secuencia; al volver sale en orden | Sin red, anotar 3 equipos; volver; el servidor recibe `seq` 1, 2, 3 y el cierre |
| C2 | Se corta antes de que el pedido llegue | Espera y reintenta | Abortar el primer pedido; llega en el segundo, una vez |
| C3 | Llega, pero se pierde la respuesta | Reenvía; el servidor contesta 200; no duplica | `route.fetch()` y abortar; una sola fila |
| C4 | Se corta a mitad de un audio | Sigue desde lo recibido | Abortar el segundo trozo; el siguiente arranca en `recibidos` |
| C5 | Se corta en la mitad del lote | Lo entregado queda; el resto, en orden | Abortar a partir del tercero; volver; no se reenvían los dos primeros |
| C6 | Un ítem da 500 siempre | Ese espera; los demás salen | 500 solo para el primero; el segundo llega en menos de 15 s |
| C7 | Un ítem da 400 | "Requiere atención" a la vista; los demás salen; la ronda no figura entregada | Contestar 400 a uno; revisar tarjeta y contador |
| C8 | Portal de Wi-Fi (200 con HTML) | Nada se marca entregado | Contestar 200 `text/html` |
| C9 | Se recarga o se cierra a mitad de un envío | Vuelve a espera y se envía | Recargar con el pedido retenido; llega una vez |
| C10 | Señal muy lenta | No aborta un envío que avanza | 200 KB a 2 KB/s |
| C11 | Dos pestañas a la vez | Un solo envío por ítem; secuencias distintas | Dos páginas anotando y sincronizando; contar pedidos |
| C12 | Servidor sin rutas nuevas (405) | Registros por la ruta vieja; ronda queda en el celular | Contestar 405 a `/api/v1/**` |
| C13 | Se escanea un QR sin señal | La página abre desde el service worker con la ronda | Sin red, ir a `/e/P-102`; aparece "Ronda en curso" |
| C14 | La señal es mala al escanear | Abre en unos 3 s desde lo guardado | Retener la navegación 10 s |
| C15 | Pestaña vieja abierta al actualizar | Aviso, y guardar sigue funcionando | Página con v1 abierta; la nueva guarda; cerrar la vieja; pasa a `cola` |
| C16 | Cola v1 con `pendiente`, `enviando`, `error` y una respuesta | Abre como v2 sin perder nada | Armar la base v1 con Blobs y comparar bytes |
| C17 | Vuelta atrás al puente | Se puede guardar y nada sin enviar figura como recibido | Base v2, cargar el puente |
| C18 | Sin espacio en el celular | Se avisa; no se gasta un número de secuencia | Forzar el error de escritura |
| C19 | Otra persona inicia sesión antes de enviar | La ronda no queda a su nombre | Empezar como A, entrar como B, enviar; revisar el nombre |
| C20 | Sin señal con estado crítico guardado | "dato de las HH:MM" | Cargar la lista, cortar, recargar |

Pruebas a mano (con calidad-pruebas): escanear con la cámara en Android e iPhone, con y sin la aplicación instalada; una
ronda real con corte de señal; bloqueo de pantalla a mitad de un envío.

## 7. Orden de trabajo y qué hace falta

Orden: puente → cola v2 (`cola.js`) → estado crítico → ronda.

| De quién | Qué |
|---|---|
| Dueño | Aprobar las dos publicaciones (puente y v2) |
| arquitectura | Tratar el **405** igual que el 404 en el ADR 0012; sumar al contrato los campos de 1.2; ADR 0025: ítem autosuficiente, cierre, `reemplaza`, declarante, campos del estado crítico |
| backend-ia | Rutas de ronda idempotentes, sin sesión y sin IA para "sin novedad"; devolver el `id`; estado crítico en `/api/equipos` |
| producto-docs | Quién arma la lista de equipos de una ronda (o si es libre); motivos de "no accesible"; rótulos |
| diseno-ux | Franja de ronda, tres opciones, "dato de las HH:MM", aviso de actualización |
| seguridad-datos | Estado crítico sin sesión; "declarado" y envío sin credenciales |
| plataforma-entrega | Dirección estable para los QR |
| calidad-pruebas | Casos C1 a C20 |

# 0026. Identidad confidencial, estado crítico de equipo en el QR, rondas y plano: controles de seguridad y privacidad

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño del producto; el abogado revisa el reporte confidencial antes de encenderlo; seguridad-datos
  implementa los controles
- **Origen:** expansión de campo de la Ola 1 (10/12/2026): plano de planta con mapa de calor, ronda de inspección sin señal,
  observaciones positivas y reporte confidencial por planta, y estado crítico de equipo (etiqueta roja, restricción, verificar
  bloqueo) en el QR. Decisiones del dueño aprobadas el mismo día (abajo).
- **Se apoya en:** ADR 0016 (roles, sitios, firma "declarado"), 0017 (auditoría), 0018 (evidencias y entradas), 0023 (IA sobre
  el historial); `docs/investigacion/normativa.md` (Ley 25.326, AAIP); reglas 1, 2, 4, 5, 6 y 7 de `CLAUDE.md`
- **Se alinea con:** ADR 0025 de arquitectura (modelo de datos, rutas, contratos de ronda y de estado de equipo). Este ADR
  fija los controles y los nombres de acciones, roles y eventos y qué es público; las rutas, las tablas y los campos son del
  0025. Alineado el 10/12/2026 con `docs/propuestas/campo/alineacion-ola1.md` (sección seguridad-datos).
- **Contrato:** `docs/contratos/seguridad/matriz_permisos.json` (acciones nuevas), `evento_auditoria.schema.json` (eventos
  nuevos), `casos-negativos.md` (grupo 7)

## Contexto

Decisiones del dueño (10/12/2026), que este ADR no reabre:

- **Estado crítico:** solo informativo; nunca bloquea ni dice "liberado". Lo ponen y lo levantan `supervisor_turno` o
  `analista_hse` con sesión; la IA nunca. Historial de solo agregado. En el QR público: tipo, texto y fecha, sin nombre. Leyenda
  fija: no reemplaza el bloqueo y etiquetado.
- **Positivas:** sin prioridad; nunca como métrica por persona.
- **Ronda:** sin sesión se acepta como "declarado" (regla 4) y no puede ser confidencial. "Sin novedad" no pasa por la IA. Una
  persona marca "visto", sin aprobar en lote.
- **Confidencial:** por sitio y custodiado. La identidad se revela entre dos personas, nunca el Administrador, con auditoría. El
  audio queda fuera de la bandeja. Se enciende solo después de H6 y H7 y de que lo revise el abogado.
- **Plano y mapa de calor:** en la PC, después del piloto.

Lo que hay hoy (verificado en `app/main.py` de `equipo-y-propuestas`, 049be3b):

| Hecho | Dónde | Verificado |
|---|---|---|
| La identidad del reportante está en `registros.reportante` | `POST /api/registros`, líneas 430-464: con sesión es el nombre de la sesión; sin sesión, lo que manda el celular | sí |
| Sale en la bandeja | `_item_bandeja`, líneas 684-694 (`"reportante"`) | sí |
| Sale en el detalle | línea 743 (`row["reportante"]`) | sí; también en la lista de registros todavía sin ordenar de la bandeja (línea 712) |
| Sale en el CSV | `exportar`, líneas 869-893 (columna `reportante`) | sí |
| El informe público del QR omite personas | `informe_equipo`, línea 657 | **en parte:** no manda `reportante`, pero sí el `resumen` de la ficha (texto de la IA, que puede traer un nombre dicho en el relato), la fecha y hora exacta de recibido, y también las fichas `pendiente` que nadie revisó todavía |
| `GET /api/equipos` y el informe no piden autenticación y se ven por el túnel | líneas 630 y 655; dominio `*.trycloudflare.com` (línea 74) | sí. La captura del celular usa `GET /api/equipos` sin sesión (`static/app.js:471`), así que cerrarla rompe la regla 4 |
| `usuario_id` (migración 0004) y el actor de la auditoría (0017) pueden reidentificar | ADR 0013 (`registros.usuario_id`); ADR 0017 (`actor.id`) | sí: los dos ligan el registro con la persona, y la auditoría la leen el Analista (`sitio`) y el Administrador (`todos`) |

## Opciones para el reporte confidencial

| | Dónde queda la identidad | A favor | En contra |
|---|---|---|---|
| A. En la fila, con un permiso para verla | `registros.reportante` y `usuario_id`, ocultos en pantalla | Simple | Cualquiera con la base, la auditoría o un CSV viejo la ve; "confidencial" sería una promesa de pantalla |
| **B. Custodiada aparte, con seudónimo y revelación entre dos personas (recomendada)** | Tabla de custodia; el registro y la auditoría solo llevan un seudónimo | La identidad no está en ningún lugar que lea la operación diaria; revelar deja rastro y pide dos personas | Más código; quien controla el servidor sigue pudiendo reidentificar (ver "Límite honesto") |
| C. Anónimo puro | En ningún lado | Máxima protección | No se puede pedir aclaración ni proteger a quien reporta; no es lo que decidió el dueño |

## Recomendación

### 1. Reporte confidencial custodiado

#### 1.1 Dónde queda la identidad

- Un registro confidencial guarda `confidencial = 1` y, en `registros`, **`reportante`, `usuario_id` y `dispositivo_id` en
  NULL**. Un `CHECK` de la base lo exige. Lo escribe seguridad-datos en la migración **0018 `identidad_por_sitio`** (reservada
  en el ADR 0025, sección 6), junto con la política por sitio (apagada de entrada) y la tabla de custodia, cuando lleguen H6,
  H7 y el dictamen del abogado.
- La identidad (usuario o dispositivo, y el nombre declarado si lo hay) va a una tabla aparte, `custodia_identidades`
  (`registro_id`, `sitio`, `seudonimo`, `identidad_cifrada`, `creado_en`), escrita en la **misma transacción** que el registro.
  `identidad_cifrada` se cifra con una clave propia de custodia (`CUSTODIA_CLAVE` en la configuración, nunca en la base ni en
  el repositorio, regla 6).
- El **seudónimo** es `HMAC-SHA256(CUSTODIA_CLAVE, registro_id)` truncado a 32 caracteres: uno por registro, así que dos
  reportes confidenciales de la misma persona **no se pueden enlazar** entre sí.
- Solo hay confidencial si hay una identidad que custodiar: con sesión o con credencial de dispositivo. Sin ninguna de las dos,
  el celular ofrece "anónimo" (no se guarda identidad). **Nunca se rechaza el envío** (regla 4).
- Una **ronda nunca es confidencial**: el contrato de la ronda fija `confidencial = false` y el celular no ofrece la opción. Si
  igual llega marcada, **se acepta y se ignora la marca** (regla 4: la cola no se traba), y la migración 0018 no custodia un
  registro con `ronda_id`.

#### 1.2 Cómo se revela (dos personas, nunca el Administrador)

1. Una persona con `identidad.revelar` (recomendado: solo `analista_hse` del sitio) **pide** la revelación de un registro, con
   motivo de una lista cerrada (`incidente_grave`, `requerimiento_legal`, `riesgo_para_la_persona`) y un texto. Evento
   `identidad.revelacion_pedida`.
2. **Otra** persona con `identidad.revelar` en el mismo sitio, **distinta** de la que pidió, la aprueba o la rechaza dentro de
   las 72 horas (ejemplo); si nadie responde, vence. Eventos `identidad.revelada` (con `solicitante`) o
   `identidad.revelacion_rechazada`.
3. Al aprobarse, la identidad se muestra **una vez** a quien pidió, en pantalla, sin exportación ni copia en el registro. La
   custodia no se borra: otra revelación pide otra vez dos personas.
4. El **Administrador nunca revela**: `identidad.revelar` es `no` fijo en el esquema de la matriz, y `comprobar.py` rechaza un
   evento de revelación con actor Administrador. Tampoco gestiona `CUSTODIA_CLAVE` desde la pantalla.
5. La misma persona no puede pedir y aprobar (el servidor compara ids; `comprobar.py` rechaza el evento con
   `solicitante` igual al actor).

#### 1.3 Audio, CSV, exportación y Claude

| Salida | Registro confidencial |
|---|---|
| Bandeja y detalle | Sin `reportante` (dice "Confidencial"), sin dispositivo; la fecha se muestra **al día**, sin hora. El audio **no** se ofrece (`evidencia.ver` sobre el audio responde 404 para cualquier rol) |
| Audio | Se usa solo para transcribir y se borra cuando la transcripción queda guardada (o a las 72 horas si falla). La voz identifica: no se custodia. El celular ofrece escribir en lugar de hablar ("solo texto", decisión 9), que además evita mandar la voz a ElevenLabs |
| Foto | Se muestra, sin EXIF (ADR 0018) |
| CSV (`exportar.csv`) | `reportante` = "confidencial", fecha al día; nunca seudónimo ni dispositivo |
| API de integraciones (`/api/v1/observaciones`, ADR 0015) | Igual que el CSV |
| Claude (ficha, copiloto, agrupación, CAPA) | Lo mismo que para cualquier ficha: nunca el reportante, el usuario ni el dispositivo (ADR 0021, sección 6). El relato sí va (es lo que se estructura). El prompt de la ficha ya pide no nombrar personas |
| QR público | Las condiciones confidenciales **no** aparecen en el informe del QR (la fecha y el equipo bastan para reidentificar en un turno chico) |
| Copiloto | Puede citar la ficha, nunca dice que es confidencial ni de quién; la pregunta "¿quién reportó?" ya se rechaza (ADR 0023) |

#### 1.4 Reidentificación en turnos chicos

El contenido (lugar, hora, tarea) puede delatar a quien reporta aunque el nombre no esté. Controles:

- **Aviso al operario, no bloqueo.** Antes de enviar un confidencial, si en ese sitio reportaron **menos de 5 personas
  distintas en los últimos 30 días** (N mínimo de ejemplo, en `parametros`), el celular avisa: "En tu sitio hay pocas personas
  que reportan: lo que contás puede identificarte aunque tu nombre no aparezca." La persona decide; el envío nunca se frena
  (regla 4). El número de personas lo calcula el servidor y el celular lo guarda para usarlo sin señal.
- La bandeja muestra la fecha al día y no muestra el dispositivo ni el turno exacto.
- En el mapa de calor (sección 5), una celda con menos de 5 observaciones no se muestra separada si incluye una confidencial.
- Los indicadores ya no tienen eje por persona (H16); el confidencial tampoco entra en "reportes por persona".

#### 1.5 Que la auditoría y `usuario_id` no rompan el custodiado

- `registro.recibido` de un confidencial lleva `actor.tipo = "custodiado"`, `actor.id = seudónimo`, `actor.rol = null` y
  `datos.confidencial = true`; `comprobar.py` rechaza un evento confidencial con otro actor. Los eventos que una persona hace
  **sobre** el registro (aprobar, corregir) siguen con su actor: no exponen a quien reportó.
- `registros.usuario_id` queda NULL (1.1). Las respuestas a la repregunta de un confidencial se firman igual, con el seudónimo.
- La sesión deja `acceso.ingreso` con hora e IP: cruzarla con la hora de un confidencial puede reidentificar. Por eso el evento
  del confidencial no trae `origen`, la bandeja muestra solo el día, y el envío desde la cola del celular (que sale cuando hay
  señal, no cuando se escribió) ya separa los dos momentos. El momento exacto queda en la auditoría (la cadena lo necesita),
  que solo leen el Analista y el Administrador.
- Pedido a plataforma: el servidor no escribe la IP de `POST /api/registros` en el registro de accesos de uvicorn.
- Revelar deja su propio rastro (1.2), así que una revelación no se puede hacer "por fuera" de la auditoría.

#### 1.6 Límite honesto

Quien controla el servidor (la base y la configuración con `CUSTODIA_CLAVE`) puede reidentificar. La custodia protege frente a
los usuarios de ObseX, no frente al operador de la instalación. Esto se le dice al cliente y queda en la evaluación de impacto.
Separar la clave (por ejemplo, en manos de un tercero) es una mejora para después del piloto.

### 2. Estado crítico de equipo en el QR público

#### 2.1 Qué se publica

| Se publica en el QR | No se publica nunca |
|---|---|
| `tipo`: `etiqueta_roja`, `restriccion` o `verificar_bloqueo` | Quién lo puso o lo levantó, su rol, su correo o su id |
| `texto`: hasta 280 caracteres (contrato del ADR 0025), escrito por la persona (el formulario avisa "No escribas nombres") | El historial completo (solo los estados vigentes; el historial lo ven quienes tienen sesión) |
| `en`: fecha y hora en que se puso (mismo nombre que `estado_equipo.schema.json`) | Ids internos, sitio, dispositivo |
| La leyenda fija (2.3) | Cualquier palabra que lo muestre "liberado", "seguro" u "OK" |

- Levantar un estado **no publica nada nuevo**: el QR deja de mostrarlo. Sin estados vigentes, el QR dice "No hay estados
  críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado." Nunca un color verde ni un tilde.
- Lo ponen y lo levantan `supervisor_turno` o `analista_hse` con sesión (`equipo_estado.poner` y `equipo_estado.levantar`). El
  anónimo, el Operario, el Administrador, el dispositivo y la IA, nunca: la matriz lo fija y `comprobar.py` rechaza un evento
  `equipo_estado.*` sin persona con sesión.
- Historial de solo agregado: levantar es un evento nuevo (`equipo_estado.levantado`), no un `DELETE` ni un `UPDATE` del texto.
  La tabla `estados_equipo` (migración 0015, ADR 0025) lleva triggers que abortan el borrado y la edición. Se levanta **por
  tipo vigente**: `POST /api/equipos/{codigo}/estados/{tipo}/levantar`.
- El historial con la persona (vista interna) lo ven quienes tienen `equipo_estado.historial` (Supervisor y Analista de su
  sitio), en `GET /api/equipos/{codigo}/estados`. Nunca el anónimo ni el Administrador.
- En el informe del QR, además, se sacan las fichas sin revisar (`pendiente`): hoy se publica su resumen escrito por la IA. Se
  muestran solo como "N condiciones en revisión", sin texto. Y no se muestran las confidenciales (1.3).

#### 2.2 Qué expone el túnel

El túnel rápido (`*.trycloudflare.com`) publica en internet todo lo que no pide sesión. Con la URL, cualquiera puede:

- listar **todos** los equipos (`GET /api/equipos`: código, nombre, tipo y ubicación) y, desde ahora, sus estados críticos;
- leer el informe de cualquier equipo por su código, y con eso las condiciones abiertas, su prioridad y, desde ahora, sus
  estados críticos.

La URL cambia en cada arranque y no está indexada, pero se comparte por QR y por mensajes. Controles:

- El informe del QR solo publica lo de 2.1; nada con nombres.
- `GET /api/equipos` sigue sin sesión, porque la captura sin señal la necesita (regla 4). Decisión 2 del dueño: el estado
  crítico viaja en esa lista, para verlo sin señal. Devuelve código, nombre, tipo, `copia_en` (hora del servidor al armar la
  lista) y, en cada equipo, `estados_criticos` en la vista pública de 2.1: tipo, texto y fecha, sin nombre, sin id y sin
  sitio. La ubicación detallada pasa a pedir sesión.
- Tope por IP en el informe y la lista (mismo mecanismo que los límites de H6), para que no se recorra todo el catálogo.
- Para un piloto con datos reales, la recomendación sigue siendo `URL_PUBLICA` con un dominio propio y no el túnel rápido.

#### 2.3 Leyenda fija

En el QR, en la ficha del equipo y en la pantalla de poner un estado, siempre visible, sin opción de ocultarla:

> **Solo informativo.** Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado
> ni el permiso de trabajo: antes de intervenir, verificá en el equipo el candado y la tarjeta, y consultá al responsable del
> área.

#### 2.4 Regla 13 propuesta (para que la aprueben las personas; no se toca `CLAUDE.md`)

> **13. Bloqueo y etiquetado:** ObseX informa el estado crítico de un equipo, pero no lo bloquea ni lo libera. Ninguna pantalla
> muestra un equipo como "liberado", "seguro" u "OK", la leyenda de que no reemplaza el bloqueo y etiquetado está siempre a la
> vista, y la IA nunca pone ni levanta un estado. No lo saques.

### 3. Ronda de inspección sin señal

- `ronda.registrar` es `todos` para cualquier rol, fijo en el esquema (regla 4): sin sesión entra con firma **"declarado"**; con
  credencial de dispositivo, con el dispositivo; con sesión, con la persona.
- Rutas (ADR 0025): el celular manda los ítems en lote por `POST /api/v1/rondas/{ronda_id}/items`, el cierre por
  `PUT /api/v1/rondas/{ronda_id}` y un `con_novedad` por `PUT /api/v1/registros/{id}` con `ronda`; todas con
  `ronda.registrar`, sin sesión. El parte se lee con `GET /api/rondas` y `GET /api/rondas/{ronda_id}` (`ronda.ver`).
- Una ronda **no puede ser confidencial** (1.1). Si el celular manda `confidencial` en una ronda, se acepta y se ignora la
  marca, y la firma queda como corresponda; `comprobar.py` rechaza un evento `ronda.registrada` con `confidencial: true`.
- Los ítems `sin_novedad` y `no_accesible` no pasan por la IA ni por ElevenLabs: se guardan tal cual. Solo un `con_novedad`
  genera un registro que sigue el camino de siempre.
- `ronda.marcar_visto` lo hace una persona, **de a un ítem** `sin_novedad` o `no_accesible`:
  `POST /api/rondas/{ronda_id}/items/{item_id}/visto`. No hay ruta para marcar varios ítems ni la ronda entera (decisión 4 del
  dueño), y cada ítem deja su evento `ronda.item_visto`. Un `con_novedad` no se marca visto: se revisa en la bandeja. Marcar
  visto no aprueba ninguna ficha (regla 2).
- `ronda.ver`: Operario `propio`; Supervisor y Analista `sitio`; Administrador `no` (como con los relatos).

### 4. Observaciones positivas

- Una positiva no tiene prioridad ni urgencia: el contrato de la ficha la rechaza con prioridad (pedido a arquitectura y
  backend-ia). No entra en el mapa de calor de riesgo.
- Nunca es métrica por persona: no hay ruta ni indicador que cuente positivas por reportante, y el copiloto no responde
  preguntas por persona (ADR 0023). Sí se pueden contar por sitio, sector o equipo.
- Marcar o desmarcar `positiva` lo hace una persona al revisar (la IA solo lo propone en `datos_ia`) y deja el evento
  `observacion.positiva_cambiada`, con actor persona; `comprobar.py` rechaza ese evento con actor `ia`.
- Una positiva puede ser confidencial, con las mismas reglas de 1.

### 5. Plano de planta y mapa de calor

- Se usan en la PC, después del piloto. `plano.cargar`: Analista HSE de su sitio. `plano.ver` (plano y mapa): Supervisor y
  Analista de su sitio; nunca más que `observacion.ver` (`comprobar.py`). El Administrador no lo ve: el mapa sale de las
  observaciones.
- El archivo del plano pasa por los controles de entrada del ADR 0018 (tipo por bytes, tamaño, sin EXIF) y queda en la carpeta
  de datos, nunca en `static/`.
- Ubicar una observación tocando el plano (después del piloto, ADR 0025 sección 7) es `plano.ubicar`: Supervisor y Analista
  de su sitio, nunca más que `observacion.ver`; la IA no ubica. Deja `plano.observacion_ubicada`. La ruta la fija el 0025 al
  llegar a H36; la de la matriz es provisoria.
- Celdas con pocas observaciones: si tiene menos de 5 e incluye una confidencial, se junta con la celda vecina o no se pinta
  (1.4).
- Un plano real de una planta es información sensible del cliente: no va en el repositorio, ni en capturas ni en videos sin
  rótulo (reglas 1 y 7); los ejemplos usan un plano inventado.

### 6. Matriz y eventos

| Acción nueva | Anónimo | Operario | Supervisor | Analista | Administrador | Fijo en el esquema |
|---|---|---|---|---|---|---|
| `equipo_estado.poner` | no | no | sitio | sitio | no | anónimo, Operario y Administrador `no` |
| `equipo_estado.levantar` | no | no | sitio | sitio | no | ídem |
| `equipo_estado.historial` | no | no | sitio | sitio | no | anónimo, Operario y Administrador `no` |
| `ronda.registrar` | todos | todos | todos | todos | todos | `todos` para cualquier rol (regla 4) |
| `ronda.ver` | no | propio | sitio | sitio | no | anónimo y Administrador `no` |
| `ronda.marcar_visto` | no | no | sitio | sitio | no | anónimo, Operario y Administrador `no` |
| `identidad.revelar` | no | no | no | sitio | no | anónimo, Operario y Administrador `no`; nunca `todos` |
| `plano.cargar` | no | no | no | sitio | no | anónimo, Operario y Administrador `no` |
| `plano.ver` | no | no | sitio | sitio | no | anónimo, Operario y Administrador `no` |
| `plano.ubicar` | no | no | sitio | sitio | no | anónimo, Operario y Administrador `no` |

Regla semántica nueva en `comprobar.py`: `ronda.ver`, `plano.ver`, `plano.ubicar`, `equipo_estado.historial` e
`identidad.revelar` nunca superan `observacion.ver` del
rol. Reglas sobre eventos: `equipo_estado.*` solo con una persona con sesión (Supervisor o Analista); `identidad.revelada` con
dos personas distintas y ninguna Administrador; `ronda.registrada` nunca confidencial; `registro.recibido` confidencial solo con
actor custodiado; `observacion.positiva_cambiada` y `plano.observacion_ubicada` solo con una persona.

Eventos nuevos: `equipo_estado.puesto`, `equipo_estado.levantado` (objeto `equipo`; `tipo_estado`, `hash_texto`,
`estado_id`); `ronda.registrada` (objeto `ronda`; `firma`, `items`, `sin_novedad`, `no_accesible`); `ronda.item_visto`
(objeto `ronda_item`, id `{ronda_id}/{item_id}`); `observacion.positiva_cambiada` (objeto `observacion`; `positiva`);
`plano.observacion_ubicada` (objeto `observacion`); `identidad.revelacion_pedida`,
`identidad.revelada`, `identidad.revelacion_rechazada` (objeto `registro`; `motivo_revelacion`, `hash_motivo`, `solicitante`);
`plano.cargado` (objeto `plano`; `hash_archivo`). Actor nuevo: `custodiado`. Campo nuevo: `confidencial`.

## Revisión contra las reglas

| Regla | Cómo la respeta |
|---|---|
| 1. Nada simulado como real | Los planos y estados de ejemplo son inventados y rotulados; el mapa en modo de prueba lleva "simulado" |
| 2. La IA propone, decide una persona | La IA no pone ni levanta estados, no marca ítems como vistos, no cambia `positiva`, no ubica en el plano, no revela; marcar visto no aprueba |
| 4. Sin señal primero | Ronda y confidencial se envían sin sesión; el confidencial sin identidad pasa a anónimo; el aviso de pocas personas no frena |
| 5. Peligro inmediato | El estado crítico no reemplaza el aviso por radio ni el bloqueo; leyenda fija y regla 13 propuesta |
| 6. Secretos | `CUSTODIA_CLAVE` en la configuración, nunca en la base, el repositorio ni la documentación |
| 7. Datos ficticios | Planos, equipos y relatos de ejemplo inventados |

## Consecuencias

- **A favor:** el confidencial deja de depender de que una pantalla oculte un campo; revelar queda auditado y entre dos; el QR
  público no puede publicar un nombre ni un "liberado".
- **En contra:** más tablas y una clave más que cuidar; un confidencial no se puede enlazar con otros de la misma persona (es a
  propósito); el informe del QR muestra menos que hoy (sin resumen de lo pendiente).

## Qué la haría cambiar

- Que el abogado pida otro procedimiento de revelación (por ejemplo, con un tercero o una orden escrita): cambia 1.2, no el
  resto.
- Que el cliente tenga un custodio externo: la clave se separa (1.6).
- Que el piloto muestre que nadie usa el confidencial en sitios chicos por el aviso: se revisa el N mínimo.

## Qué necesita de otros

- **seguridad-datos (este ADR):** la migración 0018 `identidad_por_sitio` (`registros.confidencial` con su `CHECK`, la política
  por sitio y `custodia_identidades`) y los módulos `confidencial.py` y `custodia.py`, cuando lleguen H6, H7 y el abogado.
- **arquitectura (ADR 0025):** ya fija la tabla de estados de solo agregado con triggers, el contrato de ronda con
  `confidencial = false`, la positiva sin prioridad y las rutas; falta la ruta de `plano.ubicar` al llegar a H36.
- **backend-ia:** borrar el audio confidencial al guardar la transcripción; el informe del QR sin fichas pendientes ni
  confidenciales.
- **plataforma-entrega:** sin IP de `POST /api/registros` en el registro de accesos; recomendación de `URL_PUBLICA` para el
  piloto.
- **producto-docs y diseno-ux:** textos de la leyenda, del aviso de pocas personas y de "No escribas nombres".
- **El dueño y el abogado:** encender el confidencial solo después de H6, H7 y la revisión legal.

## Cómo se verifica

- `python docs/contratos/seguridad/comprobar.py`: las acciones nuevas validan con sus reglas fijas y semánticas, y los eventos
  de ejemplo (válidos e inválidos) del grupo 7.
- El grupo 7 de `docs/contratos/seguridad/casos-negativos.md`, en la Ola 3, con `tests/prueba_campo.py` y `tests/prueba_rbac.py`.

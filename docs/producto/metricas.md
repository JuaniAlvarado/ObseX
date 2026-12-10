# Métricas: qué se cuenta y cómo

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `e7a59c0`. Dueño: producto-docs. **Propuesta sin aprobar.**

Define las unidades que se cuentan, cómo cuenta cada indicador de H16a y H16 cuando hay reportes agrupados, y cómo se mide la
calidad de la IA proactiva (H28 a H31) en el piloto. **Nada de esto existe en el código.** Las historias que lo piden están en
[historias.md](historias.md), sección 10; las palabras, en [glosario.md](glosario.md).

Regla de este documento: **una métrica se calcula solo con datos que el modelo de datos guarda.** Cada una dice qué columnas o
eventos usa y dónde están definidos: en el código de hoy (`app/db.py`), en el [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md)
(tablas), en el [ADR 0017](../decisiones/0017-auditoria-de-solo-agregado.md) (eventos de auditoría) o en la sección 6 de este
documento, que es la lista de lo que los ADR 0020 a 0022 tienen que guardar. Si un ADR no lo guarda, la métrica se cae: no se
estima.

## 1. Unidades

| Unidad | Qué es | Identificador | Dónde se guarda |
|---|---|---|---|
| **Registro** | Lo que mandó el celular de una vez: un relato, una foto opcional, el equipo si se leyó el QR. | `registros.id` (lo genera el celular) | `registros` (hoy) |
| **Reporte** | Una condición tal como la contó **una** persona en un registro. Es lo que hoy se llama observación: un registro da de 0 a 4. Es la unidad de revisión: cada reporte se aprueba, se corrige o se descarta. | `{registro_id}:{idx}` | `observaciones` (hoy) |
| **Condición** | La situación física en la planta que describen uno o más reportes: la misma pérdida en el mismo equipo contada por tres personas es **una** condición con tres reportes. Un reporte sin agrupar es una condición de un reporte. Una condición de dos o más reportes existe **solo** si una persona aceptó una sugerencia de agrupación o agrupó a mano. | el que fije el ADR de H28 | sección 6, dato A1 |
| **Acción** | Una acción correctiva (CAPA) que nace de una observación aprobada (decisión confirmada 1). | `acciones.id` | `acciones` (ADR 0013, migración 0009) |
| **Sugerencia** | Lo que propone la IA y no cambia nada hasta que una persona lo acepta: agrupar reportes (H28), una acción (H29). | el que fije el ADR | sección 6, dato A2 |
| **Patrón observado** | Una repetición contada entre condiciones revisadas (por equipo, lugar, tipo o franja horaria) en una ventana, comparada con la anterior. | el que fije el ADR de H30 | sección 6, dato A4 |
| **Consulta** | Una pregunta a "Preguntale a ObseX" y su respuesta. | el que fije el ADR de H31 | sección 6, dato A5 |

Datos derivados de una condición, para que todos los indicadores la cuenten igual:

- **Primera recepción:** el `recibido` más temprano de sus reportes. Es la hora del servidor; la del celular (`creado_cliente`)
  puede estar mal y no se usa para cortar ventanas.
- **Hora de la observación:** la más temprana que se haya dicho o declarado en sus reportes (ficha v2, H10; `hora_declarada`,
  H15). Si ninguno la dice, queda faltante: no se completa con la hora de captura (regla 3).
- **Revisada:** al menos un reporte suyo está `aprobada` o `corregida`. **Descartada:** todos sus reportes están `descartada`.
- **Resuelta:** todos sus reportes aprobados o corregidos tienen `resuelta_en`. La hora de resolución es el `resuelta_en` más
  tardío de ellos.
- **Simulada:** al menos un reporte suyo viene de un registro con `modo = 'simulado'` o `modo_stt = 'simulado'`. Una condición
  simulada nunca entra en un valor de lo real (sección 2).
- **Sitio:** el de sus reportes (`registros.sitio`, ADR 0013, migración 0002). Agrupar entre sitios no está permitido (HU-92).

## 2. Reglas comunes a todas las métricas

1. **Forma:** cada valor sale como `{valor, n, excluidos_simulados}`, como pide el roadmap para H16a y H16. `n` dice con cuántos
   casos se calculó; `excluidos_simulados`, cuántos quedaron afuera por simulados (regla 1).
2. **Sin datos suficientes:** si `n` es menor que el mínimo de esa métrica, el valor se muestra como "no hay datos suficientes"
   con su `n`; no se muestra un porcentaje de 1 de 2.
3. **Ningún eje por persona.** Ningún indicador se agrupa, ordena ni filtra por `reportante`, `revisor`, `creada_por`,
   `verificada_por`, usuario ni dispositivo. Esos datos se guardan para la trazabilidad (quién decidió cada cosa, Res. SRT
   905/2015), no para medir personas. La API de indicadores rechaza esos agrupamientos con 400 (HU-113).
4. **Por sitio:** cada indicador se calcula por sitio; "todos los sitios" es una suma que solo ve quien tiene ese alcance
   (ADR 0016).
5. **Ventanas:** se cortan por la primera recepción (condición) o por `recibido` (registro y reporte), con la hora del servidor.
6. **Valores de ejemplo:** todo umbral (mínimos, ventanas, plazos) se muestra rotulado como valor de ejemplo, no como norma
   (decisiones confirmadas 7 y 15).

## 3. Indicadores de H16a y H16, con reportes agrupados

La columna "Con grupos" dice qué cambia cuando hay condiciones de más de un reporte. Sin ningún grupo, cada condición es un
reporte y los valores son los mismos que se calcularían hoy.

| Indicador (hito) | Unidad | Cómo se calcula | Con grupos | Datos |
|---|---|---|---|---|
| Demora de llegada, mediana y P90 (H16a) | Registro | `recibido − creado_cliente`. Si `creado_cliente` falta o es posterior a `recibido`, no entra y se cuenta aparte. Rotulada "según la hora del celular, que puede estar mal". | No cambia | `registros` (hoy) |
| Relatos por texto frente a voz (H16a) | Registro | Registros con `texto_tipeado` y sin `audio`, sobre el total. | No cambia | `registros` (hoy) |
| Más de 24 h en llegar (H16a) | Registro | Registros con `recibido − creado_cliente` > 24 h. | No cambia | `registros` (hoy) |
| Fichas con audio corregidas (H16a) | Reporte | Reportes `corregida` de registros con `audio`, sobre los reportes revisados de registros con `audio`. | No cambia: cada reporte se revisa | `registros`, `observaciones` (hoy) |
| Costo por registro (H16a) | Registro | Pedidos al modelo (`intentos_ia`) por el precio por pedido cargado a mano, más minutos de audio por el precio por minuto. | No cambia | `intentos_ia` existe hoy. **La duración del audio no se guarda hoy** (dato A6): sin ella, solo la parte por pedido. |
| Recibido → revisado, mediana y P90 (H16) | Reporte | De `recibido` a la **primera** revisión (`observacion.aprobada`, `corregida` o `descartada` en la auditoría; `revisado_en` se pisa si se vuelve a revisar). | No cambia: cada reporte se revisa | `registros`; eventos del ADR 0017 |
| Tiempo hasta la resolución (MTTR), mediana y P90 (H16) | Condición | De la primera recepción a la hora de resolución (sección 1). | **Cambia:** tres reportes de la misma pérdida cuentan **un** tiempo, desde el primero. Contarlos por reporte daría tres tiempos distintos para una sola reparación. | `registros`, `observaciones.resuelta_en` (hoy); pertenencia al grupo (A1) |
| Cierre a tiempo (H16) | Acción | Acciones con `vence_en` en la ventana: a tiempo si `verificada_en ≤ vence_en`. `anulada` y `rechazada` no entran y se cuentan aparte. | No cambia: una acción ya es una por condición si se crea desde la condición (decisión del dueño D2). | `acciones` (ADR 0013, migración 0009) |
| Mapa equipo × tipo (H16) | Condición | Condiciones revisadas por equipo y por tipo; al lado, cuántos reportes suman. | **Cambia:** cuenta condiciones, para que una pérdida muy reportada no parezca tres. El tipo de la condición es el de su primer reporte aprobado (D6). | `observaciones.datos_final`, `registros.equipo` (hoy); A1 |
| Por semana ISO (H16) | Condición y reporte | Dos series: condiciones por semana de su primera recepción y reportes por semana de `recibido`. | **Cambia:** se muestran las dos. La distancia entre las dos curvas es cuánto se repiten los reportes, no un problema. | `registros` (hoy); A1 |
| Recurrencia (H14) | Condición | Condiciones revisadas con el mismo sitio, objeto y falla en una ventana cerrada de 30 días ("3 casos en 30 días", decisión confirmada 15); la falla la decide el comparador del ADR 0020. Definición del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md), aprobada el 10/12/2026. | **Cambia:** un grupo cuenta una vez (tres personas que cuentan la misma pérdida no son una recurrencia, D1) y el mismo equipo con otra falla no suma. | `registros`, `observaciones` (hoy); A1 |
| Reportes por condición (nuevo, H28) | Condición | Mediana y máximo de reportes por condición revisada. Muestra que la gente reporta lo que ve, aunque otro ya lo haya contado (HU-93). Nunca dice quién. | Solo existe con grupos | A1 |

## 4. Lo que nunca se calcula

- Cualquier valor por persona: quién reporta más o menos, quién tarda más en revisar, quién crea o cierra más acciones, quién
  pregunta qué al copiloto.
- Cualquier valor que mezcle lo simulado con lo real sin rotularlo.
- Una "tasa de acierto" de la IA contra una verdad que nadie fijó: lo que se mide es qué hicieron las personas con cada
  sugerencia (sección 5), no si la IA "tenía razón".

## 5. Calidad de la IA en el piloto

Se mide solo con lo que pasó en modo real. Las sugerencias y consultas simuladas se excluyen y se cuentan. Todo valor sale con
su `n` (sección 2) y por sitio.

### 5.1 Agrupación de reportes (H28)

| Métrica | Cómo se calcula | Datos |
|---|---|---|
| Tasa de aceptación | Aceptadas / (aceptadas + rechazadas). Las que nadie contestó no entran y se cuentan aparte. | A2 |
| Tasa de rechazo | Rechazadas / (aceptadas + rechazadas). | A2 |
| Sin contestar | Sugerencias sin respuesta después de 7 días (valor de ejemplo), sobre las creadas. | A2 |
| Agrupaciones deshechas | Grupos aceptados de los que después se sacó al menos un reporte, sobre los aceptados. Es un error que la persona aceptó y corrigió después. | A1 (historia de la pertenencia), A2 |
| Agrupaciones sin sugerencia | Grupos que armó una persona a mano / (a mano + aceptados). Es una **aproximación** a lo que la IA no vio, no una medida exacta. | A1, A2 |
| Tiempo hasta decidir | Mediana de `resuelta_en − creada_en` de las sugerencias contestadas. | A2 |

### 5.2 Sugerencia de CAPA (H29)

| Métrica | Cómo se calcula | Datos |
|---|---|---|
| Usadas sin cambios | Acciones creadas desde una sugerencia con la descripción igual al texto sugerido (sin contar espacios al principio y al final), sobre las sugerencias contestadas. | A2, A3, `acciones.descripcion` |
| Usadas con cambios | Acciones creadas desde una sugerencia con la descripción distinta, sobre las contestadas. | A2, A3 |
| Rechazadas | Sugerencias rechazadas, sobre las contestadas. | A2 |
| Acciones con y sin sugerencia | Acciones creadas desde una sugerencia, sobre todas las acciones creadas. | A3, `acciones` |

### 5.3 Patrones observados (H30)

| Métrica | Cómo se calcula | Datos |
|---|---|---|
| Marcados útiles | Patrones marcados "útil" / patrones marcados (útil, no útil o descartado). Los que nadie marcó se cuentan aparte. | A4 |
| Patrones "sin datos suficientes" | Veces que la pantalla dijo "no hay datos suficientes", sobre las veces que se abrió. Muestra si el piloto tiene volumen para esta función. | A4 |
| Con una acción después | Patrones con al menos una acción creada sobre una de sus condiciones dentro de 30 días (valor de ejemplo), sobre los mostrados. Es una **coincidencia en el tiempo**, no prueba que el patrón haya causado la acción. | A4, `acciones` |

### 5.4 "Preguntale a ObseX" (H31)

| Métrica | Cómo se calcula | Datos |
|---|---|---|
| Citas verificadas | Citas que el servidor mostró después de comprobar que el identificador existe, es del sitio de quien pregunta y no es simulado en modo real. | A5 |
| Citas quitadas | Citas que devolvió el modelo y el servidor quitó (no existen, otro sitio o simuladas). Tasa: quitadas / (verificadas + quitadas). También: respuestas con al menos una cita quitada, sobre las respuestas. | A5 |
| Respuestas sin datos | Respuestas que dijeron "no hay datos suficientes", sobre las respuestas. | A5 |
| Preguntas sobre personas | Preguntas que el copiloto respondió con "ObseX no analiza personas" (HU-123). Se informa como número, sin decir quién preguntó: sirve para mostrarle a la Comisión Mixta que la regla se cumple. | A5 |
| Tiempo de respuesta | Mediana y P90 de milisegundos entre que llega la pregunta y que la respuesta queda lista. | A5 |
| Costo por consulta | Tokens de entrada y de salida de los pedidos de esa consulta, por el precio por token cargado a mano (como el precio por pedido de H16a). Sin precio cargado se muestran los tokens. Mediana por consulta y total por semana. | A5 |

## 6. Datos que hacen falta (para los ADR 0020 a 0022)

Lo que ya existe no se repite. Esta lista es el pedido de producto a arquitectura: si un dato no queda guardado, la métrica que
lo usa no se publica.

| Dato | Qué tiene que guardar | Lo usan |
|---|---|---|
| A1. Pertenencia de reportes a condiciones | Condición, reporte, desde cuándo, hasta cuándo (si se sacó), quién y con qué rol, y si vino de una sugerencia (cuál) o fue a mano. Con la historia: sacar un reporte no borra la fila (HU-91). | MTTR, mapa, semanas, recurrencia, reportes por condición, 5.1 |
| A2. Sugerencias | Tipo (`agrupar`, `capa`), a qué reportes o condición se refiere, texto propuesto si lo hay, `modo`, `modelo`, creada, resultado (`aceptada`, `rechazada`, sin contestar), cuándo y con qué rol se contestó. | 5.1, 5.2 |
| A3. Origen de una acción | En la acción (o al lado): de qué sugerencia salió, si salió de una. | 5.2 |
| A4. Patrones | Qué se mostró (eje, ventana, N, ids), cuándo, `modo`, si fue "sin datos suficientes", y la marca de una persona (útil, no útil, descartado) con cuándo y rol. | 5.3 |
| A5. Consultas | Sitio, cuándo, rol de quien preguntó, `modo`, `modelo`, milisegundos, tokens de entrada y salida, citas mostradas y quitadas (con sus ids), si fue "sin datos" y si fue una pregunta sobre personas. El texto de la pregunta y quién la hizo se guardan según lo que fije seguridad-datos en el ADR 0023. | 5.4 |
| A6. Duración del audio | Segundos de cada audio recibido. Hoy no se guarda. | Costo por registro (H16a) |

En las seis, quien decidió (usuario) se guarda para la auditoría (ADR 0017) y no se usa como eje de ninguna métrica (sección 2,
regla 3).

## 7. Decisiones del dueño

Cada una con la recomendación de producto. Ninguna está tomada.

| # | Decisión | Recomendación |
|---|---|---|
| D1 | La recurrencia de H14 ("3 casos en 30 días", decisión 15), ¿cuenta condiciones o reportes? | **Condiciones** con el mismo sitio, objeto y falla ([ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md), aprobado por el dueño el 10/12/2026). Tres personas que cuentan la misma pérdida no son tres casos; contarlas castigaría al equipo que más reporta. |
| D2 | Con grupos, ¿la acción se crea sobre la condición o sobre un reporte? | **Sobre la condición** (una acción por condición, que se ve desde todos sus reportes). Hoy `acciones` apunta a un reporte: arquitectura decide cómo se guarda en el ADR de H28. |
| D3 | Agrupar, ¿permite aprobar todos los reportes de una vez? | **No.** Cada reporte se revisa uno por uno (regla 2, HU-30). El grupo sirve para verlos juntos. |
| D4 | ¿Quién usa patrones y copiloto? | **Analista HSE y Supervisor de turno.** El operario no en el piloto: el copiloto necesita red y sesión, y la captura no tiene que necesitarlas (regla 4). El operario ya ve su informe por QR. |
| D5 | Ejes permitidos en patrones y respuestas | **Equipo, lugar, tipo, franja horaria y día de la semana.** Prohibidos: persona y dispositivo. **Empresa contratista y cuadrilla: no en el piloto**, porque en grupos chicos identifican personas. |
| D6 | Si los reportes de una condición dicen tipos distintos, ¿cuál vale? | **El del primer reporte aprobado,** y el analista lo puede cambiar al agrupar (queda en la auditoría). |
| D7 | Mínimos y ventanas de patrones | **Valores de ejemplo rotulados:** 3 condiciones en 30 días contra los 30 anteriores, como la recurrencia de la decisión 15, hasta tener datos del piloto. |
| D8 | ¿El copiloto contesta preguntas generales (normas, buenas prácticas)? | **No en el piloto.** Responde solo con lo registrado; lo demás dice que no está en los datos de ObseX (HU-121). Evita que una respuesta general se lea como dato de la planta. |
| D9 | Precio por token para el costo por consulta | **Cargado a mano,** como el precio por pedido de H16a; sin precio se muestran los tokens. |

## 8. Lo que no se puede medir

- **Lo que la IA no agrupó y debía:** no hay forma de saberlo sin revisar todos los pares. "Agrupaciones sin sugerencia" es una
  aproximación.
- **Si un patrón evitó un incidente:** no es medible con estos datos. "Con una acción después" es coincidencia en el tiempo.
- **Lo que sigue en el celular sin enviar:** el servidor no lo puede saber (H16a); se ve en el aviso "N relatos sin enviar".
- **El costo por minuto de audio** mientras no se guarde la duración (A6).

## 9. Expansión de campo (piloto): ronda y positivas

**Nada de esto existe en el código.** Las palabras están en [glosario.md](glosario.md) y las historias en
[historias.md](historias.md), sección 11. Valen las reglas de la sección 2: con `n`, sin lo simulado y **ningún eje por persona**
(tampoco por quién hizo la ronda).

| Métrica | Cómo se calcula | Datos |
|---|---|---|
| Rondas completas | Partes donde **todos** los equipos de la lista tienen resultado (condición, "Sin novedad" o "No accesible"), sobre los partes recibidos. | F1 |
| Equipos no accesibles | Resultados "No accesible" sobre los resultados recibidos, con los motivos. Una ronda completa con muchos no accesibles no es una ronda hecha: se muestran juntas. | F1 |
| Ítems sin enviar | De los partes que llegaron en parte: equipos de la lista de los que no llegó resultado. **No distingue** "quedó en el teléfono" de "no se visitó", y de un parte que no mandó nada el servidor no sabe (sección 8). En el teléfono, el operario sí ve cuántos tiene sin enviar (HU-150). | F1 |
| Demora de los ítems | Mediana y P90 de `recibido − hora del celular`, como la demora de llegada de H16a (misma salvedad sobre la hora del teléfono). | F1 |
| Positivas por semana y por sitio | Observaciones positivas aceptadas por una persona. Es una serie **aparte**, sin meta ni cuota. | F2 |

**Cómo las positivas no inflan ni diluyen el riesgo:**

- No entran en el numerador **ni en el denominador** de ningún indicador de riesgo: condiciones por semana, mapa equipo × tipo,
  mapa de calor, recibido → revisado, MTTR, cierre a tiempo, recurrencia, patrones.
- No se publica una proporción positivas sobre el total ni "positivas por cada condición": mejora sola con reportar menos riesgo.
- Sí entran en lo operativo (demora de llegada, costo por registro), porque viajan y se procesan como cualquier registro.
- Si quien revisa pasa una positiva a condición insegura (o al revés), cuenta según como quedó, y el cambio queda guardado.

| Dato | Qué tiene que guardar | Lo usan |
|---|---|---|
| F1. Rondas y partes | La lista de equipos que tenía la ronda **al momento de hacerla**, y por equipo: resultado, motivo, hora del celular, `recibido`, `modo`; en el parte, si la identidad es de sesión o declarada, y quién y cuándo marcó "visto". | Rondas completas, no accesibles, ítems, demora |
| F2. Clasificación de la observación | Positiva o condición insegura, quién lo propuso (operario o IA) y quién lo confirmó, con la historia de cambios. | Positivas y exclusión del riesgo |

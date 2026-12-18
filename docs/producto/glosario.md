# Glosario de ObseX

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `18147db`. Dueño: producto-docs.

Una palabra, un significado, en la documentación, en la interfaz y en las pruebas. Cada término dice si **existe hoy en el
código** (con dónde se ve) o si es **propuesto** (con el hito del [roadmap](../propuestas/enterprise/roadmap.md) que lo trae). Lo
propuesto no está hecho.

## Términos

### Registro
Lo que manda el celular de una vez: un relato (audio o texto), una foto opcional, el equipo leído por QR si lo hay y el nombre
de quien registra si lo puso. Tiene un identificador propio que genera el celular, y por eso reenviarlo no lo duplica (regla 4).
- **Existe hoy:** tabla `registros` (`app/db.py`); estados del servidor `recibido`, `procesando`, `listo`, `a_mano`.
- **No confundir con** observación: un registro puede tener cero, una o varias observaciones.

### Observación
Cada condición insegura que sale de un registro. Un relato que cuenta dos cosas distintas da dos observaciones; hoy, como máximo
cuatro por registro (`maxItems: 4` en `prompts/esquema_respuesta.json`). Es lo que revisa una persona, una por una.
- **Existe hoy:** tabla `observaciones` (`app/db.py`), con su estado de revisión: `pendiente`, `aprobada`, `corregida`,
  `descartada`, `resuelta`.
- En el contrato de integración propuesto, su identificador es `"{registro_id}:{idx}"` (H21, propuesto).
- **Sinónimo en la IA proactiva:** reporte (ver abajo). Observación es la palabra del código; reporte, la de las historias
  de H28 a H31, para distinguirlo de la condición.

### Ficha
Los campos ordenados de una observación: resumen, tipo de condición, lugar, descripción, prioridad sugerida y su motivo,
faltantes, inferidos y el resto de `prompts/esquema_respuesta.json`, que es la fuente de verdad de los campos. De cada ficha se
guardan dos versiones: la que propuso el modelo (`datos_ia`) y la que quedó después de la revisión (`datos_final`) (regla 2).
- **Existe hoy.** El esquema v2 (origen por campo, categoría, riesgo sugerido, hora de la observación) es **propuesto** (H10).
- **Faltante:** dato que el relato no dice; queda vacío y nombrado, no se inventa (regla 3).
- **Inferido / deducido:** dato que el modelo sacó del contexto y no fue dicho; se muestra rotulado (regla 3).

### Repregunta
La única pregunta que hace el modelo cuando falta un dato importante. Quien registró la contesta por voz o por escrito, una sola
vez y antes de que una persona modifique la ficha.
- **Existe hoy** (campo `repregunta` del esquema; GUIA, sección 10).

### Aclaración
Palabra general para lo que completa un relato después de grabarlo. Hay tres clases, y no hay que mezclarlas:
1. la **repregunta** del modelo (existe hoy);
2. los **chips de aclaración** que el operario toca al capturar, hasta tres, opcionales (propuesto, H15);
3. la **pregunta del revisor**: una persona pide un dato y el celular la muestra como "Pregunta del revisor" (propuesto, H17).

### Peligro inmediato
Situación que pone en riesgo a personas **ahora**. La aplicación muestra "Avisar ya por radio o teléfono" y una barra fija que
dice que ObseX **no reemplaza** ese aviso (regla 5). La aplicación nunca avisa sola a nadie por esto.
- **Existe hoy:** campo `urgente_ahora` del esquema, aviso "Avisar ya" en el celular y "Peligro inmediato." en la bandeja
  (`static/app.js`, `static/revisor.js`), barra fija de peligro.
- **Propuesto:** el aviso también sin señal, por palabras y chips en el celular (H15), y un "piso de urgencia" en el servidor que
  pide confirmar sin cambiar lo que dijo el modelo (H9).

### Posible incidente reportable
Propuesta del modelo de que lo contado podría ser un incidente con aviso obligatorio a un organismo (lesión, derrame, emisión,
daño mayor). Lo confirma o lo descarta una persona. ObseX no notifica a nadie, no genera ningún evento externo por esto y lo dice
en pantalla: "ObseX no reemplaza los avisos obligatorios" (regla 5 aplicada a lo legal).
- **Propuesto** (H10 para la propuesta y la confirmación; H19 para el texto fijo). La lista de canales oficiales la revisa un
  abogado (tarea T5 del roadmap).
- **No confundir con** peligro inmediato: uno es "avisá ya por radio"; el otro, "revisá si corresponde notificar".

### "A mano"
Estado de un registro que el servidor no pudo ordenar solo (falló la transcripción, el modelo, la validación, la red o el tiempo
de espera). Queda con el relato y el motivo a la vista del revisor, que completa la ficha o usa **Reintentar**. Nunca se inventa
una ficha para salir del paso (regla 3).
- **Existe hoy:** estado `a_mano` del registro; botón Reintentar en la bandeja (`POST /api/registros/{id}/reintentar`).
- Abierto: cómo se ordenan estas fichas en la bandeja (decisión 13 del plan, `docs/propuestas/README.md`).

### Simulado
Lo que sale del modo de prueba: sin claves o con `MODO=simulado`, la ficha sale de reglas simples y no del modelo. Lleva el rótulo
"simulado" en pantalla, en capturas, en videos y en todo lo que salga de la aplicación (regla 1). Nunca se presenta como real.
- **Existe hoy:** columna `modo` del registro, chip "simulado" en el celular y en la bandeja.
- **Propuesto:** fuera de los indicadores y contado aparte (H16a, H16); bloqueado hacia destinos de producción (H21).

### CAPA
Acción correctiva y preventiva. En ObseX, **acotada** (decisión confirmada 1 del dueño): solo acciones que nacen de una
observación aprobada, con responsable, plazo, evidencia de cierre y verificación por **otra** persona. No es una suite EHS.
- **Propuesto** (H11; alertas y escalamiento en H12). Los plazos por nivel de riesgo son **valores de ejemplo**, rotulados así
  (decisión confirmada 7).
- Estados propuestos: abierta, en curso, cierre propuesto, verificada, rechazada, anulada.
- Hoy solo existe marcar una observación aprobada como **resuelta** y reabrirla.

### Traspaso (de turno)
Lista de lo aprobado y sin resolver, por lugar o equipo, que recibe el turno que entra. Con diagramas como el 14x7, quien reportó
no está cuando se resuelve (`docs/investigacion/campo.md`, implicancia 6).
- **Propuesto** (H13): una lista determinística imprimible y un borrador opcional con IA, rotulado con su modo y modelo, que una
  persona confirma.

### Recurrencia
Una condición recurre cuando hay al menos 3 condiciones (umbral de ejemplo) con el **mismo sitio, objeto y falla** dentro de una
ventana cerrada de 30 días (ejemplo), con el número y la ventana a la vista. El objeto es el equipo o, si no hay, el lugar; la
falla la decide el comparador del [ADR 0020](../decisiones/0020-agrupacion-de-reportes.md). Un grupo de reportes
cuenta **una vez** y el mismo equipo con otra falla no suma. Solo cuentan condiciones revisadas y no simuladas.
- Definición del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md), aprobada por el dueño el 10/12/2026.
- **Propuesto** (H14). Hoy el informe del QR muestra las condiciones del equipo, pero no calcula recurrencia.

### Informe del equipo (o del QR)
Lo que ve quien escanea el QR de un equipo: condiciones abiertas, en revisión y resueltas, **sin nombres de personas**.
- **Existe hoy** (`/api/equipos/{codigo}/informe`; `tests/prueba_api.py` verifica que no expone nombres).

### Hora de la observación
Cuándo se vio la condición. Es distinta de la hora de captura en el celular (`creado_cliente`) y de la de recepción en el
servidor (`recibido`), porque el relato muchas veces se graba después y fuera del área. Si nadie la dice, queda faltante.
- **Propuesto** (H10 en la ficha, H15 para declararla al capturar).

### Reporte
Una condición tal como la contó **una** persona en un registro. Es lo mismo que una observación: `{registro_id}:{idx}`. Es la
unidad de revisión: cada reporte se aprueba, se corrige o se descarta, aunque esté agrupado (regla 2).
- **Existe hoy** con el nombre de observación. La palabra se usa desde las historias de H28 a H31.

### Condición
La situación física en la planta que describen uno o más reportes. La misma pérdida contada por tres personas es una condición
con tres reportes. Un reporte sin agrupar es una condición de un reporte. Los patrones, la recurrencia, el tiempo hasta la
resolución y el mapa equipo × tipo cuentan condiciones ([metricas.md](metricas.md), sección 3).
- **Propuesto** (H28). No confundir con "condición insegura" como categoría de la ficha: acá es la unidad que se cuenta.

### Reporte agrupado
Un reporte que pertenece a una condición de dos o más reportes. Solo queda agrupado si una persona aceptó una sugerencia o lo
agrupó a mano; se puede sacar del grupo sin borrar nada. Para quien lo registró no cambia nada: no es un "duplicado" ni un
"descartado" (HU-93).
- **Propuesto** (H28).

### Sugerencia
Lo que propone la IA y no cambia ningún dato hasta que una persona lo acepta, de a una: agrupar reportes (H28), el texto de una
acción (H29), vincular una condición a una acción que ya existe (H29). Guarda su modo, su modelo y qué hizo la persona
(aceptada, rechazada o sin contestar). En el modo de prueba dice "simulado".
- **Propuesto** (H28, H29). Es la misma idea que `datos_ia` frente a `datos_final` en la ficha (regla 2).

### Patrón observado
Una repetición contada: más condiciones revisadas de un tipo en un equipo, lugar o franja horaria en una ventana que en la
anterior, con el número, la ventana y los identificadores. Describe lo que se repite; no afirma causas, no predice y nunca se arma
por persona. Con pocos casos dice "no hay datos suficientes". No crea acciones ni manda avisos.
- **Propuesto** (H30). Se dice "observado" y no "riesgo emergente" en pantalla para no prometer una predicción.

### "Preguntale a ObseX" (copiloto)
Preguntas en lenguaje común sobre lo registrado en el sitio de quien pregunta. Solo lee: no aprueba, no agrupa, no crea
acciones. No contesta sobre personas ni con conocimiento general presentado como dato de la planta.
- **Propuesto** (H31).

### Cita
En una respuesta del copiloto o en un borrador con IA, el identificador de una condición o reporte que sostiene lo que se dice.
**Verificada:** el servidor comprobó que existe, que es del sitio de quien pregunta y que no es simulada, y se muestra.
**Quitada:** el servidor la sacó antes de mostrar la respuesta, y se cuenta ([metricas.md](metricas.md), 5.4).
- **Propuesto** (H31; la misma regla ya está en el borrador del traspaso, H13).

### Ronda
Recorrida de inspección libre, sin una lista de equipos planificada, que se hace con o sin señal. En cada equipo (QR con la
cámara del teléfono, o el selector) se deja un ítem: con novedad, "Sin novedad" o "No accesible". Su firma es `sesion`,
`dispositivo` o `declarado`. Nunca es confidencial.
- **Propuesto** (H34).

### Parte
La vista consolidada de una ronda: sus ítems en el orden en que se guardaron y los que todavía faltan. Cada ítem "Sin novedad"
o "No accesible" se marca **"visto"** de a uno; las novedades se revisan en la bandeja. "Visto" no aprueba nada.
- **Propuesto** (H34). **No confundir con** el traspaso (de turno).

### Sin novedad
Resultado de un equipo de la ronda: alguien lo miró y no tiene nada para contar. Se declara tocándolo, sin IA. No significa que
el equipo esté seguro ni habilitado, y **nunca** se completa solo (regla 3).
- **Propuesto** (H34).

### No accesible
Resultado de un equipo de la ronda al que no se pudo llegar o ver. Lleva **motivo** obligatorio, sin IA. No es "Sin novedad".
- **Propuesto** (H34).

### Positiva
Observación de algo que se hizo bien. En la interfaz dice **"Buena práctica"**; el campo se llama `positiva`. La marca el
operario con un chip; la IA solo puede proponerlo. No tiene
prioridad y queda fuera de los indicadores de riesgo, del mapa de calor, de las acciones (CAPA) y de la recurrencia. Nunca se
ordena ni se cuenta por persona.
- **Propuesto** (H33). No es una condición insegura.

### Estado crítico (de un equipo)
Marca **informativa** sobre un equipo: etiqueta roja, restricción o verificar bloqueo. La ponen y la levantan el supervisor de
turno o el Analista HSE; la IA nunca. Se ve en el QR, sin nombres y con la leyenda fija "Solo informativo. Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: antes de intervenir, verificá en el equipo el candado y la tarjeta, y consultá al responsable del área." Que un equipo no tenga marca no dice que esté seguro.
- **Propuesto** (H32). **No confundir con** el peligro inmediato (que se avisa por radio o teléfono) ni con la prioridad "crítica"
  del mapa (condiciones urgentes o de prioridad alta).

### Confidencial custodiado
Reporte cuya identidad no se muestra en las pantallas, exportes ni respuestas, pero queda **guardada bajo custodia** en la planta
y solo un Analista HSE la puede revelar, con la aprobación de **otro**, con motivo y registro. **No es anónimo.** Se habilita por
planta.
- **Propuesto** (H35), con revisión de un abogado antes de habilitarlo.

### Destino
A quién se le manda algo. En un escalamiento, una persona o función de la cadena (`analista_hse`, `supervisor_turno`, "jefe de
sitio", que es solo un destino y no un rol con permisos). En una integración, el sistema que recibe los eventos, con su
dirección y su secreto.
- **Propuesto** (H12 y H21).

### Entrega
El envío de **un** evento a **un** destino, con sus intentos y su resultado.
- **Propuesto** (H21).

### Entrega fallida
Una entrega que agotó los reintentos sin respuesta de éxito. Queda a la vista y se puede reenviar con el mismo identificador;
no se borra sola.
- **Propuesto** (H21).

### Escalamiento
Un aviso que sube de nivel porque algo **ya revisado** sigue sin atenderse: una ficha crítica sin acción o una CAPA crítica
vencida. **Solo avisa:** no cambia estados, no asigna y no reemplaza la radio. Crítico es `urgente_ahora` revisado, o CAPA
crítica.
- **Propuesto** (H12). **No confundir con** peligro inmediato, que no espera a ObseX.

### Silencio
Ventana en la que no se repite un aviso por lo mismo al mismo destino (4 horas, valor de ejemplo). Lo silenciado queda
registrado.
- **Propuesto** (H12).

### Tope
Máximo de avisos que recibe un destino antes de que los siguientes se agrupen (10, valor de ejemplo). Lo agrupado se cuenta:
no se pierde.
- **Propuesto** (H12). El período sobre el que se cuenta está **por fijar**.

## Personas

Los cuatro roles propuestos en H6 y una persona externa. **Hoy el código tiene dos roles:** `operador` y `revisor`.

| Persona | Rol propuesto (H6) | Rol de hoy | Qué hace |
|---|---|---|---|
| Operario | `operario` | `operador` | Ve una condición y la registra desde el celular, con o sin señal. |
| Supervisor de turno | `supervisor_turno` | — | Recibe el traspaso, sigue las acciones de su turno. **No aprueba fichas en el piloto** (decisión confirmada 12). |
| Analista HSE | `analista_hse` | `revisor` | Revisa, corrige, aprueba o descarta fichas; crea y verifica acciones; mira indicadores y exporta. |
| Administrador | `administrador` | — | Usuarios, dispositivos, equipos, despliegue. **No aprueba fichas** (decisión confirmada 5). |
| Integrador de TI | clave de integración (H21) | — | Lleva los datos de ObseX a los sistemas del cliente (SAP, Power BI, Teams). No es un usuario de la aplicación. |

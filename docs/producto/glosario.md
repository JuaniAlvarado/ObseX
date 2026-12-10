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
Cuántas observaciones aprobadas tuvo el mismo equipo (o lugar) en una ventana de tiempo, con el número y la ventana a la vista.
- **Propuesto** (H14). Hoy el informe del QR muestra las condiciones del equipo, pero no calcula recurrencia.

### Informe del equipo (o del QR)
Lo que ve quien escanea el QR de un equipo: condiciones abiertas, en revisión y resueltas, **sin nombres de personas**.
- **Existe hoy** (`/api/equipos/{codigo}/informe`; `tests/prueba_api.py` verifica que no expone nombres).

### Hora de la observación
Cuándo se vio la condición. Es distinta de la hora de captura en el celular (`creado_cliente`) y de la de recepción en el
servidor (`recibido`), porque el relato muchas veces se graba después y fuera del área. Si nadie la dice, queda faltante.
- **Propuesto** (H10 en la ficha, H15 para declararla al capturar).

## Personas

Los cuatro roles propuestos en H6 y una persona externa. **Hoy el código tiene dos roles:** `operador` y `revisor`.

| Persona | Rol propuesto (H6) | Rol de hoy | Qué hace |
|---|---|---|---|
| Operario | `operario` | `operador` | Ve una condición y la registra desde el celular, con o sin señal. |
| Supervisor de turno | `supervisor_turno` | — | Recibe el traspaso, sigue las acciones de su turno. **Si puede aprobar fichas está abierto** (pregunta 2 del dueño). |
| Analista HSE | `analista_hse` | `revisor` | Revisa, corrige, aprueba o descarta fichas; crea y verifica acciones; mira indicadores y exporta. |
| Administrador | `administrador` | — | Usuarios, dispositivos, equipos, despliegue. **No aprueba fichas** (decisión confirmada 5). |
| Integrador de TI | clave de integración (H21) | — | Lleva los datos de ObseX a los sistemas del cliente (SAP, Power BI, Teams). No es un usuario de la aplicación. |

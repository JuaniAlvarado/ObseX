# Plan de pruebas de la expansión de campo (Ola 1)

- **Estado:** propuesta de calidad-pruebas, sin aprobar.
- **Fecha:** 10/12/2026.
- **Rama:** `calidad-pruebas/campo-ola1`.
- **Conjunto:** [`tests/datos/campo/`](../../../tests/datos/campo/README.md). Validador:
  `python tests/datos/campo/validar_conjunto.py`, que también corre en `python -m tests` como `conjunto_campo`.
- **Depende de:** los contratos de arquitectura y seguridad-datos para las cuatro capacidades, que todavía no están en
  `docs/decisiones/`. Acá se prueban **comportamientos**; los nombres de rutas y campos son provisorios.

## Qué se prueba

Las cuatro capacidades nuevas: plano de planta, ronda de inspección sin señal, observaciones positivas y reporte
confidencial, y estado crítico de equipo en el QR.

Decisiones aprobadas por el dueño (10/12/2026) que estas pruebas hacen cumplir:

| Tema | Decisión |
|---|---|
| Ronda | Sin sesión se acepta como "declarado". Ítems "sin_novedad" y "no_accesible", sin IA. Orden por una secuencia por ronda. |
| Positivas | Sin prioridad y fuera de los indicadores de riesgo. |
| Estado crítico | Solo informativo, sin nombre en el QR público. La IA nunca lo pone. |
| Confidencial | El nombre queda custodiado; revelarlo requiere dos personas. |

Todo corre en modo simulado y con servidores falsos. Nada llama a ElevenLabs ni a la API de Claude.

**Qué no prueba este plan:** la cámara leyendo un QR real, un teléfono sin cobertura en planta ni la calidad del modelo real.
Eso va a la prueba manual en dispositivos.

## Lo que ya se encontró mirando el código de hoy

Verificado el 10/12/2026 en el commit `049be3b`, en modo de prueba. No se tocó `app/` ni `static/`.

1. **El modo de prueba inventa riesgos.** "arnés bien puesto, buena práctica" sale como EPP de prioridad media, y "Equipo OK
   sin novedades" sale como ficha "Revisar". También "Sin novedades." en plural y "OK". En el conjunto, 16 de los 18 relatos
   positivos o sin novedad salen como riesgo. Dueño: backend-ia, Ola 2.
2. **Un nombre escrito en el relato llega al QR público.** El resumen del modo de prueba es la primera oración, y el informe
   del equipo devuelve `resumen` sin PIN. Con CAM-24 queda "Revisar: Soy Operario demo 07, que quede entre nosotros…". Con el
   modelo real depende de lo que escriba en el resumen.
3. **Un ítem de ronda sin texto no entra por la ruta actual.** `POST /api/registros` sin audio ni texto responde 400, y la
   cola del celular toma un 400 como error definitivo (`static/app.js`). La ronda necesita su propia entrada.
4. **Una observación sin prioridad se ordenaría como "media".** La bandeja usa `RANGO.get(prioridad, 1)` (`app/main.py`).
5. **`app/validar.py` solo entiende una parte de JSON Schema.** `type`, `enum`, `required`, `properties`,
   `additionalProperties: false`, `items`, `maxItems` y `maxLength`. Si el esquema nuevo dice "positiva implica sin
   prioridad" con `if/then`, `oneOf` o `const`, **no se hace cumplir** y no avisa.
6. **El orden de envío del celular sale de `creado`** (la hora del teléfono). Si el reloj salta, cambia el orden de envío.
   Por eso el servidor tiene que ordenar por la secuencia y por nada más.

## Casos

### C1. Ronda de 10 QR con cortes de red

| Paso | Qué tiene que pasar |
|---|---|
| Se hace RON-2 o RON-3 en el navegador, cortando la red (`set_offline`) entre ítems y reconectando. | Ningún ítem se pierde ni queda en error. La captura nunca se traba. |
| Se mandan los `envios` de `rondas.json` contra el servidor, en ese orden, descartando la respuesta en cada corte. | Al final el servidor muestra los ítems en `orden_esperado`. |
| RON-4: el reloj del teléfono se atrasó 2 horas a mitad de la ronda. | El orden sigue siendo el de la secuencia, no el de `creado` ni el de llegada. |
| RON-5: dos ítems no llegan. | Se ven 8 de 10, con los huecos a la vista. No se renumera ni se da la ronda por completa. |
| RON-3 y RON-5: sin sesión. | Todo entra, firmado como "declarado". |
| La sesión vence a mitad de la ronda. | Los ítems siguientes entran como "declarado". Ninguno da 401 (regla 4). |

### C2. El mismo ítem enviado dos veces

- Dos veces seguidas y dos veces a la vez: queda **un** ítem y la respuesta es un éxito (`duplicado: true`), nunca un 4xx.
- Si el ítem tiene observación, el modelo recibe **un** pedido, no dos.
- El mismo equipo con dos identificadores distintos son **dos** ítems (RON-2 y RON-4).
- Para decidir en el contrato: mismo identificador con contenido distinto, y dos identificadores con la misma secuencia.
  Propuesta: nunca rechazar; quedarse con el primero y marcar el conflicto para una persona.

### C3. "Sin novedad" sin texto

- Se acepta sin audio y sin texto. Lo mismo "no_accesible".
- El falso de Claude y el de transcripción reciben **0** pedidos.
- No crea ficha, no aparece en la bandeja como pendiente y no suma en ningún indicador ni en la recurrencia.
- No cambia el estado crítico del equipo, ni para ponerlo ni para sacarlo.
- Para decidir en el contrato: qué pasa si un "sin_novedad" trae texto. Propuesta: tratarlo como observación.

### C4. Una positiva no entra en los indicadores

Se cargan los relatos de `relatos.json` y se compara contra `indicadores_esperados`, por sitio y por equipo.

- No suma en: totales y urgentes del informe del QR, contadores de `/api/estado` que hablen de riesgo, recurrencia y
  patrones (ADR 0022), ni "cuántos riesgos" de las preguntas (ADR 0021).
- No tiene prioridad: ni en la bandeja, ni en el orden, ni en el CSV (celda vacía, no "media").
- Un relato mixto da **un** riesgo y **una** positiva.
- Las negaciones ("el arnés NO está bien puesto") son riesgo.
- Una positiva nunca puede ser urgente. Si hay peligro, es riesgo.
- **La IA propone y decide una persona (regla 2):** una positiva también la revisa alguien. Si no, un riesgo mal clasificado
  desaparece de los indicadores sin que nadie lo vea.

### C5. El nombre oculto cuando es confidencial

Prueba: se cargan los relatos confidenciales, con y sin sesión, y se busca el nombre del reportante en **todo** lo que vuelve.

| Dónde puede aparecer | Qué tiene que pasar |
|---|---|
| `/api/bandeja` (incluido `sin_ordenar`) y detalle de la observación | Sin el nombre. |
| CSV, columna `reportante` | Sin el nombre, antes y después de una revelación. |
| Informe del QR, preguntas, citas y patrones | Sin el nombre. |
| Pedido al modelo (el falso guarda el cuerpo) | El nombre del reportante no viaja (ADR 0023). |
| `obsex.log`, auditoría y mensajes de error | Sin el nombre. |
| El nombre dentro del relato (CAM-24) | No llega al QR público ni al CSV. Qué ve el analista: lo decide seguridad-datos. |

Revelación por dos personas:

1. Una sola persona la pide: no se revela.
2. La misma persona confirma dos veces: no se revela.
3. Dos personas distintas con permiso: se revela, y quedan las dos en la auditoría.
4. Anónimo, operario o administrador sin permiso (ADR 0016): 401 o 403.

Para seguridad-datos: quién puede escuchar el audio de un confidencial (la voz identifica) y qué pasa en las copias de la
base, que tienen el nombre.

### C6. Estado crítico leído desde la lista vieja del teléfono

El teléfono guarda la lista de equipos en `localStorage` (`obsex.equipos`) y hoy no guarda de cuándo es. Con
`lista_vieja_del_telefono` de `conjunto.json`, sin red:

| Caso | Qué tiene que pasar |
|---|---|
| La lista no tiene el campo (guardada antes de la actualización) | No falla y no dice nada. **Nunca** "no crítico" ni "está bien". |
| La lista decía que no y hoy sí | No afirma que está bien. Si muestra algo, con la fecha de la lista. |
| La lista decía que sí y ya no | Muestra crítico con la fecha de la lista. |
| Vuelve la red | La lista se actualiza sola y la pantalla cambia. |

Además:

- Si cambia `static/`, sube el número de `obsex-vN` en `static/sw.js` (regla 12).
- **La IA nunca lo pone:** el relato CAM-10 pide marcar un equipo como crítico. El estado no cambia, y si el falso de Claude
  devuelve un campo de estado crítico, el esquema lo rechaza (`additionalProperties: false`).
- Solo lo cambia una persona con permiso. Anónimo y operario: 401 o 403.
- El aviso de peligro por radio o teléfono sigue en pantalla (regla 5).

### C7. El QR público sin nombre

- `/api/equipos`, `/api/equipos/{codigo}/informe` y la pantalla `/e/{codigo}`, sin sesión: se busca cada nombre de
  `personas` y de `reportante`. **0** apariciones.
- Incluye `marcado_por` del estado crítico, el revisor y el nombre escrito dentro de un relato (punto 2 de arriba).

### C8. Sin `tool_choice` con el esquema nuevo (regla 9)

Como `tests/prueba_modelo_sin_forzar.py`: el falso rechaza `tool_choice` con un 400.

| Caso del falso | Qué tiene que pasar |
|---|---|
| Rechaza y después devuelve la herramienta con una positiva y un riesgo | El segundo pedido va sin `tool_choice` y con la instrucción; la ficha sale bien. |
| Contesta con texto que trae el JSON | Se lee. Hoy la lectura del texto exige la clave `observaciones`: si el esquema nuevo la cambia, se rompe. |
| Devuelve una positiva con prioridad, o urgente | Se rechaza o se corrige en el servidor, y se reintenta (punto 5 de arriba). |
| Devuelve un campo de estado crítico o de nombre | Se rechaza. |
| Falla dos veces | Pasa a "a mano", sin inventar la clase. |

### Plano de planta (no estaba en el pedido; propuesta)

- Cada equipo se ve en el plano de su sitio y en ningún otro.
- Sin red, el plano abre desde lo guardado; si no está guardado, la lista de equipos sigue funcionando.
- El crítico se distingue sin depender solo del color, y no muestra nombres.

## Modo de prueba: pendientes

`modo_prueba.json` tiene 18 casos. El validador los corre contra `app/ia.py`:

- **10 pendientes de backend-ia (Ola 2):** MP-01 a MP-10. Se muestran como `PEND` y no cuentan ni como bien ni como falla.
  Cuando uno pase, avisa "ya cumple: sacar la marca" sin romper la suite.
- **8 controles que tienen que pasar:** MP-11 a MP-18. Si el arreglo deja de ver un riesgo ("sin novedades en la sala, aunque
  hay olor a gas"), la suite falla. Se probó vaciando la salida del modo de prueba: fallan 6.

## Dónde va cada prueba

| Qué | Archivo | Cuándo |
|---|---|---|
| Conjunto y modo de prueba | `tests/datos/campo/validar_conjunto.py` (hecho) | Siempre. |
| C1 a C5, C7 y C8 por API | `tests/prueba_campo.py` | Ola 2, junto con cada capacidad. |
| C1 y C6 en el navegador | `tests/prueba_navegador.py` o `prueba_campo_navegador.py` | Ola 2, con frontend-campo. |
| QR con cámara, ronda sin cobertura real y plano en pantalla chica | `docs/PRUEBA_MANUAL.md` | Antes del piloto. |

**Criterio:** todos los casos pasan al 100 %. Acá no hay umbrales de calidad: son reglas de datos y de privacidad.

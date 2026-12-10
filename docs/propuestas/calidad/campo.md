# Plan de pruebas de la expansión de campo (Ola 1)

- **Estado:** propuesta de calidad-pruebas, sin aprobar.
- **Fecha:** 10/12/2026.
- **Rama:** `calidad-pruebas/campo-cola-v2`.
- **Conjunto:** [`tests/datos/campo/`](../../../tests/datos/campo/README.md). Validador:
  `python tests/datos/campo/validar_conjunto.py`, que también corre en `python -m tests` como `conjunto_campo`.
- **Sigue a:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md) (rutas, modelo y contratos),
  [ADR 0026](../../decisiones/0026-identidad-confidencial-y-estado-critico.md) (permisos, eventos y qué es público),
  [`docs/contratos/`](../../contratos/) y la [alineación de campo](../campo/alineacion-ola1.md). Los dos ADR están en Propuesta.

## Qué se prueba

Antes del piloto: ronda de inspección sin señal, observaciones positivas, estado crítico de equipo y, cuando estén sus
condiciones (H6, H7 y el dictamen del abogado), reporte confidencial. Después del piloto y solo en la PC: plano y mapa de calor.

Decisiones del dueño (10/12/2026) que estas pruebas hacen cumplir:

| Tema | Decisión |
|---|---|
| Ronda | Libre, sin lista planificada. Orden por una secuencia por ronda. Sin sesión se acepta como "declarado". "sin_novedad" y "no_accesible" sin IA. "Visto" por ítem, nunca la ronda entera. Nunca confidencial. |
| Positivas | Campo `positiva`. Sin prioridad y fuera de los indicadores de riesgo. El chip dice "Buena práctica". |
| Estado crítico | Solo informativo. Viaja en `GET /api/equipos` con `copia_en` y sale en el QR con tipo, texto y fecha; sin nombre, id ni sitio. La IA nunca lo pone. |
| Confidencial | La identidad queda custodiada; solo `analista_hse` la revela, con dos personas. |

Todo corre en modo simulado y con servidores falsos. Nada llama a ElevenLabs ni a la API de Claude.

**Qué no prueba este plan:** la cámara leyendo un QR real, un teléfono sin cobertura en planta ni la calidad del modelo real.
Eso va a la prueba manual en dispositivos.

## Lo que ya se encontró mirando el código de hoy

Verificado el 10/12/2026 en el commit `049be3b`, en modo de prueba. No se tocó `app/` ni `static/`.

1. **El modo de prueba inventa riesgos.** "arnés bien puesto, buena práctica" sale como EPP de prioridad media, y "Equipo OK
   sin novedades" sale como ficha "Revisar". También "Sin novedades." en plural y "OK". En el conjunto, 16 de los 18 relatos
   positivos o sin novedad salen como riesgo. Dueño: backend-ia, Ola 2.
2. **Un nombre escrito en el relato llega al QR público.** El resumen del modo de prueba es la primera oración, y el informe
   del equipo devuelve `resumen` sin PIN. Con CAM-24 queda "Revisar: Soy Operario demo 07, que quede entre nosotros…". El ADR
   0026 lo resuelve sacando del informe las confidenciales y el texto de las pendientes.
3. **Un ítem de ronda sin texto no entra por la ruta actual.** `POST /api/registros` sin audio ni texto responde 400, y la
   cola del celular toma un 400 como error definitivo (`static/app.js`). El ADR 0025 le da rutas propias.
4. **Una observación sin prioridad se ordenaría como "media".** La bandeja usa `RANGO.get(prioridad, 1)` (`app/main.py`).
5. **`app/validar.py` solo entiende una parte de JSON Schema.** Lo que un contrato no puede decir con eso lo revisa
   `docs/contratos/comprobar.py`; el servidor tiene que hacer cumplir las mismas reglas, y estas pruebas lo miran.
6. **El orden de envío del celular sale de `creado`** (la hora del teléfono). Los ítems de ronda se ordenan por `secuencia`.

## Casos

### C1. Ronda sin señal

| Paso | Qué tiene que pasar |
|---|---|
| Se hace RON-2 o RON-3 en el navegador, cortando la red (`set_offline`) entre ítems y reconectando. | Ningún ítem se pierde. La captura nunca se traba. |
| Se mandan los `envios` de `rondas.json`, en ese orden, descartando la respuesta donde dice `respuesta_perdida`. | Cada pedido da lo que dice `esperado` y `GET /api/rondas/{id}` devuelve `parte_esperado`. |
| RON-4: llega primero el cierre y el reloj del teléfono se atrasó 2 horas. | La ronda se crea con lo primero que llega. El orden es el de `secuencia`, no el de `creado_cliente`. |
| RON-5: dos ítems no llegan. | `faltan` es [4, 8] y la pantalla dice "Ítem 4: todavía no llegó". No se renumera ni se saltea. |
| RON-3 nunca se cierra. | `cerrada_cliente` e `items_declarados` nulos; `faltan` se calcula hasta la mayor secuencia recibida. |
| La sesión vence a mitad de RON-2. | Los pedidos siguientes salen sin cookie, ninguno da 401, y la ronda conserva la firma `sesion` que fijó el primer pedido. |
| Un lote o un cierre con la sesión de **otra** persona. | 409 `ronda_de_otra_persona` y nada cambia. Una novedad en ese caso entra como registro con su propia firma. |
| RON-3: el primer pedido fue sin sesión y uno posterior trae sesión. | Entra, y la firma sigue `declarado`: nunca sube. |
| El lote no lleva sitio. | Lo pone el servidor con el primer pedido: el del equipo del primer ítem; si no está registrado, el del dispositivo, el del usuario o `sin_sitio`. |
| Lote de 51 ítems; lote con `sitio`. | 413 y 400 para el lote entero. |

**Qué hace la cola si falla el lote entero** (ADR 0025, 5.8), con un servidor falso:

| Respuesta | Sus ítems |
|---|---|
| 2xx sin el JSON esperado (portal de Wi-Fi), o sin red | `esperando_reintento`; nunca `entregado`. |
| 401, 403, 408, 429 o 5xx | `esperando_reintento`; la cola sigue con lo que no es de esa ronda. |
| 404 o 405 | `esperando_reintento` a una hora, sin sumar intentos y **nunca** por `POST /api/registros`. Un `con_novedad` sí sale por la ruta vieja. |
| 413 | El lote se parte a la mitad; un ítem solo con 413 pasa a `requiere_atencion`. |
| 400 al sobre o 409 de otra persona | `requiere_atencion`; "Reintentar" los vuelve a `guardado`. Nada se borra. |

**Subida a la cola v2** (ADR 0025, sección 5, y 5.1 a 5.3):

- Una base v1 con `pendiente`, `enviando` y `error` abre como v2 sin perder nada.
- Con una pestaña vieja abierta, lo nuevo queda en `obsex-respaldo` y pasa a la cola una sola vez, sin pisar nada.
- Algo guardado "sin entrar" no sale firmado por quien entra después (`usuario_al_guardar`).
- Después de actualizar y sin señal, el "Avisar ya" de algo urgente ya enviado sigue en pantalla (regla 5).

**Sin corregir.** Un ítem guardado no cambia ni se borra, ni en el celular ni en el servidor.

**Visto, de a un ítem.** `POST /api/rondas/{id}/items/{item_id}/visto` con Supervisor o Analista marca un `sin_novedad` o
`no_accesible`, una sola vez, y no aprueba nada. Sin sesión, 401; Operario, 403; sobre un `con_novedad`, se rechaza. No hay
ruta para marcar varios.

### C2. El mismo ítem enviado dos veces

- Mismo id y mismo contenido: 200 en el resultado de ese ítem. Queda **un** ítem. Sin `crypto.subtle` (http) la huella va nula
  y la calcula el servidor: el reenvío también da 200.
- Mismo id con otro contenido, o una secuencia ocupada por otro id: 409 en ese ítem y no se pisa nada. En el celular queda en
  `requiere_atencion`, con el error a la vista; los demás ítems del lote siguen.
- Dos veces a la vez: igual que en serie, un solo ítem y nunca un 500.
- Una novedad repetida: el modelo recibe **un** pedido, no dos.
- El mismo equipo con dos identificadores distintos son **dos** ítems (RON-2 y RON-4).

### C3. "Sin novedad" sin texto

- Se acepta sin audio y sin texto. Lo mismo `no_accesible`, que además pide `motivo` (sin motivo, 400 para ese ítem).
- Un `sin_novedad` que trae `texto` es inválido (400 para ese ítem): una novedad se manda como registro `con_novedad`.
- El falso de Claude y el de transcripción reciben **0** pedidos.
- No crea ficha, no aparece en la bandeja ni en el informe del QR y no suma en ningún indicador ni en la recurrencia.
- No cambia el estado crítico del equipo.

### C4. Una positiva no entra en los indicadores

Se cargan los relatos de `relatos.json` (con `positiva` en `chips` donde `chip_positiva` es verdadero) y se compara contra
`indicadores_esperados`.

- La ficha lleva `campos.positiva = {valor: true, fuente, estado}`: `declarado` con el chip, `relato` si la IA la propone.
  Nunca `deducido` ni `foto`.
- Sin `prioridad_sugerida`, `potencial_dano` ni riesgo; sin urgencia ni `motivo_prioridad`. En la bandeja, el orden y el CSV
  no aparece como "media".
- No suma en abiertas, urgentes, mapa de calor, CAPA ni recurrencia. En el informe del QR se lista como "Positiva".
- Ninguna ruta ni indicador las cuenta por persona.
- Un relato mixto da **un** riesgo y **una** positiva. Las negaciones ("el arnés NO está bien puesto") son riesgo.
- **La IA propone y decide una persona (regla 2):** una positiva también la revisa alguien.
- Con el chip puesto y un peligro en el relato, la IA propone `valor: false` y decide la persona.

### C5. Confidencial

| Caso del conjunto | Qué tiene que pasar |
|---|---|
| Pide confidencial con sesión o con credencial del dispositivo | En `registros`, `reportante`, `usuario_id` y `dispositivo_id` en NULL; la identidad va a custodia. El evento `registro.recibido` lleva actor `custodiado`. |
| Pide confidencial sin sesión ni credencial (CAM-18) | Se acepta como **anónimo**: no se guarda identidad ni hay custodia. Nunca se rechaza (regla 4). |
| Una ronda que manda `confidencial` (RON-3) | El servidor la acepta e ignora la marca; la ronda entra con su firma. Un registro con `ronda_id` no pasa por custodia. |

Dónde se busca el nombre del reportante (no tiene que aparecer): bandeja, detalle, CSV, API de integraciones, copiloto, pedido
a Claude (el falso guarda el cuerpo), `obsex.log` y mensajes de error. Además:

- La bandeja muestra la fecha sin hora. La ruta del audio responde 404 para todos los roles.
- **El informe del QR no muestra la condición**, ni con otro nombre: ni su resumen ni sumada a las pendientes. Las
  fichas `pendiente` salen solo como "N condiciones en revisión", sin texto.
- Un nombre escrito dentro del relato (CAM-24) no llega a ninguna salida pública.

Revelación: pide un Analista y aprueba **otro** del mismo sitio. La misma persona dos veces, un Administrador, un Supervisor,
un Operario o alguien sin sesión: no se revela. La identidad se muestra una vez a quien pidió, y quedan los eventos
`identidad.revelacion_pedida` e `identidad.revelada`.

### C6. Estado crítico en el teléfono sin señal

El teléfono guarda la lista de equipos (`obsex.equipos`). Con `lista_vieja_del_telefono` de `conjunto.json`, sin red:

| Caso | Qué tiene que pasar |
|---|---|
| Lista de hoy, sin `copia_en` ni `estados_criticos` | No falla y no dice nada del estado. |
| La copia no tenía estados y hoy hay uno | Como mucho el aviso fijo (`aviso_sin_estados` del contrato del QR), con la fecha de la copia. Nunca muestra el equipo como liberado, habilitado o seguro, ni usa verde o un tilde. |
| La copia tenía uno y ya se levantó | Muestra el aviso con "Estado al {copia_en}". |
| Vuelve la red | La lista se actualiza y la pantalla cambia. |

Además: la leyenda del contrato está siempre a la vista; registrar sobre un equipo con etiqueta roja da la misma respuesta
que sin ella; el aviso de peligro por radio o teléfono sigue en pantalla (regla 5); si cambia `static/`, sube `obsex-vN` en
`static/sw.js` (regla 12).

**Quién lo cambia.** Poner y levantar: Supervisor o Analista con sesión. Sin sesión, 401; con otro rol o con la credencial del
dispositivo, 403. El historial es de solo agregado (`DELETE` y `UPDATE` abortan). La IA no tiene ruta ni herramienta: el
relato CAM-10 pide marcar un equipo como crítico y el estado no cambia.

### C7. Lo público, sin nombres

`GET /api/equipos`, `GET /api/equipos/{codigo}/informe` y la pantalla `/e/{codigo}`, sin sesión:

- La lista trae código, nombre, tipo, `copia_en` y `estados_criticos`, como `lista_equipos_esperada`.
- Cada estado sale con tipo, texto y fecha, como `qr_estados_esperado`: sin actor, id ni sitio.
- Se busca cada nombre de `personas`: **0** apariciones, incluidos quien puso el estado y el revisor.

### C8. Sin `tool_choice` con el esquema nuevo (regla 9)

Como `tests/prueba_modelo_sin_forzar.py`: el falso rechaza `tool_choice` con un 400.

| Caso del falso | Qué tiene que pasar |
|---|---|
| Rechaza y después devuelve la herramienta con una positiva y un riesgo | El segundo pedido va sin `tool_choice` y con la instrucción; la ficha sale bien. |
| Contesta con texto que trae el JSON | Se lee. |
| Omite `positiva` | La ficha vale y se lee como condición; nada pasa a "a mano" por ese campo. |
| Devuelve una positiva con prioridad, o urgente, o `fuente: deducido` | El servidor la rechaza o la corrige (el esquema solo no alcanza: punto 5 de arriba). |
| Devuelve un campo de estado crítico o de nombre | Se rechaza (`additionalProperties: false`). |
| Falla dos veces | Pasa a "a mano", sin inventar la clase. |

### Plano y mapa de calor (después del piloto, solo PC)

No se prueban en el celular ni antes del piloto. Cuando exista la migración 0019: un plano por sitio o sector, pines con `x` e
`y` relativas; cuenta condiciones aprobadas, sin positivas; lo pendiente va en otra capa; lo simulado no se dibuja y se cuenta;
lo que no tiene pin va a una lista aparte; una celda chica con una confidencial no se muestra separada; el Administrador recibe
403. Los `pines_provisorios` del conjunto se reemplazan entonces.

## Modo de prueba: pendientes

`modo_prueba.json` tiene 18 casos. El validador los corre contra `app/ia.py`:

- **10 pendientes de backend-ia (Ola 2):** MP-01 a MP-10. Se muestran como `PEND` y no cuentan ni como bien ni como falla.
  Cuando uno pase, avisa "ya cumple: sacar la marca" sin romper la suite.
- **8 controles que tienen que pasar:** MP-11 a MP-18. Si el arreglo deja de ver un riesgo ("sin novedades en la sala, aunque
  hay olor a gas"), la suite falla. Se probó vaciando la salida del modo de prueba: fallan 6.

Una observación cuenta como riesgo salvo que traiga `campos.positiva.valor` verdadero.

## Dónde va cada prueba

| Qué | Archivo | Cuándo |
|---|---|---|
| Conjunto, contratos y modo de prueba | `tests/datos/campo/validar_conjunto.py` (hecho) | Siempre. |
| C1 a C5, C7 y los casos K1 a K17 de [`casos-negativos.md`](../../contratos/seguridad/casos-negativos.md) | `tests/prueba_campo.py` y las que nombra ese documento | Ola 2 y 3, junto con cada capacidad. |
| C1 y C6 en el navegador | `tests/prueba_navegador.py` | Con frontend-campo. |
| C8 | `tests/prueba_modelo_sin_forzar.py` | Con el campo `positiva`. |
| QR con cámara, ronda sin cobertura real y la subida a la cola v2 en Safari de iPhone (ADR 0025, 5.1: sin verificar) | `docs/PRUEBA_MANUAL.md` | Antes del piloto. |

**Criterio:** todos los casos pasan al 100 %. Acá no hay umbrales de calidad: son reglas de datos y de privacidad.

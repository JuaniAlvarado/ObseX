# Historias de usuario y criterios de aceptación

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `18147db`. Dueño: producto-docs. **Propuesta sin aprobar.**
La sección de IA proactiva (HU-90 a HU-123) se sumó el 10/12/2026 sobre el commit `e7a59c0`, también sin aprobar.

Este documento dice **qué tiene que lograr cada persona**. Cómo se construye lo escriben arquitectura (contratos y ADR) y
seguridad-datos; cuándo, el [roadmap](../propuestas/enterprise/roadmap.md). La correspondencia historia → hito → contrato →
prueba está en [trazabilidad.md](trazabilidad.md); las palabras, en [glosario.md](glosario.md); los nombres de los estados de la
cola, en [estados-de-la-cola.md](estados-de-la-cola.md).

## Cómo leerlo

- **Formato:** cada historia tiene un identificador (`HU-NN`), una persona, el hito que la entrega y criterios en la forma
  **Dado / Cuando / Entonces**. Los criterios describen el **resultado**, no una pantalla: "el operario ve…", "la API responde…".
- **Cómo se verifica cada criterio:**
  - `[auto, existe]`: ya lo comprueba una prueba de hoy; se nombra el archivo y el chequeo.
  - `[auto, H#]`: lo tiene que comprobar una prueba automática que entrega ese hito; se nombra el archivo que propone el roadmap.
  - `[manual]`: no se puede automatizar; se nombra el caso de `docs/PRUEBA_MANUAL.md` o la tarea T11 del roadmap.
- **Estado de hoy:** `hecho` (está en el código y probado), `parcial` o `no` (no hay nada en el código). Lo `hecho` se puede
  comprobar en `docs/ESTADO.md` y `CHANGELOG.md`.
- **Datos de ejemplo:** ficticios (regla 7). Los equipos `P-101` y `P-102` son los de ejemplo de la aplicación.

## Reglas que ningún criterio puede romper

Antes de aceptar o cambiar una historia, comprobá que no contradiga ninguna de estas:

1. Nada simulado se presenta como real (regla 1).
2. La IA propone, decide una persona; nada se aprueba solo ni en lote (regla 2).
3. No se inventan datos: lo que no se dijo queda faltante o deducido y rotulado (regla 3).
4. Capturar y enviar no depende de la red ni de una sesión; la cola no se traba (regla 4).
5. Peligro inmediato: la aplicación no reemplaza el aviso por radio o teléfono y lo dice (regla 5).
6. Decisiones confirmadas del dueño: CAPA acotada a acciones que nacen de una observación; plazos de CAPA y de escalamiento como
   **valores de ejemplo**; el Administrador **no aprueba** fichas y el Supervisor de turno tampoco en el piloto; **ningún aviso
   automático** antes de la revisión y el correo apagado en el piloto; se puede registrar sin entrar; credencial de dispositivo
   `opcional` y sin rechazar envíos. Son las decisiones 1, 5, 6, 7, 12, 13, 14 y 15 de la sección "Decisiones confirmadas por
   el dueño" del [roadmap](../propuestas/enterprise/roadmap.md).

---

## 1. Captura sin señal

### HU-01 · Operario · Lo que registro sin señal llega solo, una vez
**Hito:** H5. **Estado hoy:** parcial (la cola existe; no se vacía con la aplicación cerrada).
Como operario, quiero registrar sin señal y olvidarme, para no tener que acordarme de abrir la aplicación al volver a la base.
1. Dado el celular sin conexión, cuando guardo un relato, entonces queda guardado en el celular y sigue ahí después de recargar
   la aplicación. `[auto, existe]` `tests/prueba_navegador.py`: "la cola sobrevive a la recarga".
2. Dado dos relatos guardados sin conexión, cuando vuelve la conexión, entonces cada uno llega al servidor **una sola vez**.
   `[auto, existe]` `tests/prueba_navegador.py`: "no se duplican con los reintentos".
3. Dado un relato pendiente y la aplicación **cerrada**, cuando el navegador dispara la sincronización en segundo plano,
   entonces el relato llega al servidor una sola vez. `[auto, H5]` `tests/prueba_navegador.py` (evento `sync` disparado por el
   protocolo de depuración). En un Android real: `[manual]` T11.
4. Dado un navegador sin sincronización en segundo plano, cuando abro la aplicación con conexión, entonces lo pendiente se
   envía como hoy. `[auto, H5]` `tests/prueba_navegador.py`.
5. Dado dos relatos sin enviar, cuando abro la aplicación, entonces veo que hay **2 relatos sin enviar** sin tener que buscar
   la lista. Hoy existe el contador junto a la lista: `[auto, existe]` `tests/prueba_navegador.py`: "el contador dice '2 sin
   enviar'"; el aviso al abrir `[auto, H5]`.

### HU-02 · Operario · Un envío que falla no traba a los demás
**Hito:** H5. **Estado hoy:** parcial (un error deja el ítem en "Requiere atención"; no hay espera por ítem).
1. Dado dos relatos pendientes y el servidor respondiendo error 500 al primero, cuando hay conexión, entonces el segundo llega
   en menos de 15 s. `[auto, H5]` `tests/prueba_navegador.py`.
2. Dado un relato que sigue fallando, cuando se reintenta solo, entonces cada espera es al menos 1,5 veces la anterior (sin la
   variación al azar) y el relato no se borra. `[auto, H5]` `tests/prueba_navegador.py`.
3. Dado un relato que el servidor rechaza, cuando miro el celular, entonces dice qué pasó y me ofrece reintentar, sin usar el
   color de peligro. `[auto, existe]` `tests/prueba_navegador.py`: "un registro rechazado se ve como 'Requiere atención'".

### HU-03 · Operario · Con señal débil el relato igual sube
**Hito:** H5. **Estado hoy:** no.
1. Dado una conexión de 2 KB/s, cuando envío un relato de 200 KB, entonces llega sin que el celular corte el envío por tiempo.
   `[auto, H5]` `tests/prueba_navegador.py`.
2. Dado una grabación de 10 s, cuando se guarda, entonces pesa menos de 60 KB. `[auto, H5]` `tests/prueba_navegador.py`. Que
   la transcripción siga siendo buena con ese tamaño: `[manual]` RUI-1 a RUI-4 con claves reales.
3. Dado 10 s de latencia de red, cuando abro la aplicación, entonces puedo empezar a registrar en menos de 4 s.
   `[auto, H5]` `tests/prueba_navegador.py`.
4. Dado señal que se corta a mitad de un envío, cuando vuelve, entonces el relato llega una sola vez. `[manual]` SEN-2.

### HU-04 · Operario · Una actualización no me borra lo pendiente
**Hito:** H5. **Estado hoy:** no.
1. Dado relatos pendientes, enviándose y con error guardados con la versión anterior de la cola, cuando se actualiza la
   aplicación, entonces siguen todos, con su estado. `[auto, H5]` `tests/prueba_navegador.py` (base v1 abierta como v2).
2. Dado una versión nueva publicada, cuando estoy registrando, entonces la aplicación me avisa y no se recarga sola en medio
   de la captura. `[auto, H5]` `tests/prueba_navegador.py`.

### HU-05 · Operario · Registro con guantes, ruido y protección auditiva
**Hitos:** H15 (modo campo). **Estado hoy:** parcial (hay "Prefiero escribir"; no hay medidor, vibración ni aviso de ruido).
1. Dado la pantalla de captura, cuando la miro, entonces escribir es una opción del mismo tamaño y lugar que grabar, no un
   enlace secundario. `[auto, H15]` `tests/prueba_navegador.py`.
2. Dado que estoy grabando con mucho ruido alrededor, cuando el nivel medio pasa el umbral, entonces la aplicación me sugiere
   alejarme o escribirlo. `[auto, H15]` `tests/prueba_navegador.py` (micrófono falso de nivel alto).
3. Dado que guardo un relato, cuando el celular puede vibrar, entonces vibra una vez y además lo confirma en pantalla; si no
   puede vibrar, solo en pantalla y sin error. `[auto, H15]` `tests/prueba_navegador.py`.
4. Dado que estoy grabando, cuando hablo, entonces veo que el nivel de audio cambia. `[auto, H15]` `tests/prueba_navegador.py`.
5. Dado guantes de trabajo y −5 °C, cuando registro un relato completo, entonces no tengo que sacarme los guantes. `[manual]`
   GUA-1 a GUA-4 y T11.

### HU-06 · Operario · Leer y tocar todo con sol y con guantes
**Hito:** H8b. **Estado hoy:** no.
1. Dado un celular de 390x844, cuando abro la captura, entonces todo lo que se toca mide 56 px o más, salvo enlaces dentro de
   un texto. `[auto, H8b]` prueba de interfaz que mide objetivos.
2. Dado el tema de campo, cuando se mide el contraste del texto sobre su fondo, entonces el percentil 5 es 4,5:1 o más.
   `[auto, H8b]`.
3. Dado sol directo, cuando leo el estado de un relato, entonces lo entiendo sin acercar el celular. `[manual]` (sumar a
   `docs/PRUEBA_MANUAL.md`).

### HU-07 · Operario · Registrar sin entrar
**Hito:** H8b ("Registrar sin entrar"). **Estado hoy:** parcial: hoy enviar no exige sesión, pero con el ingreso activado la
pantalla pide entrar primero. **Decisión 7 del plan: confirmada, se puede registrar sin entrar** (decisión confirmada 13).
1. Dado el ingreso activado y nadie con sesión en el celular, cuando registro un relato, entonces se guarda y se envía igual y
   queda sin firma de persona. `[auto, H8b]` `tests/prueba_navegador.py`.
2. Dado que el servidor no responde la consulta de sesión, cuando abro la captura, entonces puedo registrar igual.
   `[auto, existe]` `tests/prueba_acceso.py`: "si no puede consultar al servidor, no bloquea la captura".

### HU-08 · Operario · Decir cuándo lo vi
**Hitos:** H15 (al capturar) y H10 (en la ficha). **Estado hoy:** no.
1. Dado que estoy sin conexión, cuando elijo "hace un rato" al capturar, entonces esa hora llega al servidor como hora
   declarada. `[auto, H15]` `tests/prueba_navegador.py`.
2. Dado que no elijo ninguna hora, cuando guardo, entonces el relato se envía igual. `[auto, H15]` `tests/prueba_navegador.py`.
3. Dado un relato sin hora y sin hora declarada, cuando se ordena, entonces la hora de la observación queda faltante aunque el
   celular tenga su hora de captura. `[auto, H10]` prueba del esquema v2.

---

## 2. Peligro inmediato

### HU-10 · Operario · El aviso de radio aparece aunque no haya señal
**Hito:** H15. **Estado hoy:** parcial (hoy "Avisar ya" aparece cuando la ficha vuelve del servidor; la barra fija está siempre).
1. Dado el celular sin conexión, cuando escribo "olor a gas" o toco la aclaración de peligro, entonces veo "Avisá ya por radio o
   teléfono". `[auto, H15]` `tests/prueba_navegador.py`.
2. Dado cualquier relato, cuando se analiza en el celular, entonces nunca aparece un texto que diga que no hay peligro.
   `[auto, H15]`.
3. Dado cualquier pantalla del celular, cuando la abro con o sin conexión, entonces la barra de peligro inmediato está visible
   y dice que la aplicación no reemplaza el aviso por radio o teléfono (regla 5). `[auto, existe]` `tests/prueba_navegador.py`:
   "la barra de peligro inmediato está" y "la aplicación abre sin conexión (service worker)".
4. Dado un relato de peligro inmediato con claves reales, cuando llega la ficha, entonces aparece "Avisar ya". `[manual]` AND-8, IOS-7.

### HU-11 · Operario · Los avisos de campo están siempre a la vista
**Hito:** H19. **Estado hoy:** no (solo existe la barra de peligro).
1. Dado la captura sin sesión y sin conexión, cuando la abro, entonces veo que no tengo que usar el celular en áreas clasificadas
   salvo que sea un equipo certificado, y que no tengo que grabar manejando. `[auto, H19]` `tests/prueba_navegador.py`.
2. Dado la misma pantalla, cuando la abro, entonces veo que ObseX no reemplaza los avisos obligatorios (ART, SRT, Secretaría de
   Energía, autoridad provincial). `[auto, H19]`.
3. Dado un celular de 390x844, cuando están todos los avisos, entonces ninguno tapa la acción de grabar o escribir. `[auto, H19]`.
4. Dado que registré algo en un equipo, cuando cualquiera abre el informe de ese QR, entonces no aparece mi nombre ni el de
   nadie. `[auto, existe]` `tests/prueba_api.py`: "el informe no expone nombres de personas"; en pantalla `[auto, H19]`.

### HU-12 · Analista HSE · Si el modelo baja la urgencia, me pide confirmarla
**Hito:** H9. **Estado hoy:** no.
1. Dado un relato con señales de peligro inmediato ("olor a gas y gente trabajando") y el modelo diciendo que no es urgente,
   cuando llega la ficha, entonces la ficha pide **confirmar la urgencia** y el valor del modelo queda como estaba (regla 2).
   `[auto, H9]` `tests/prueba_inyeccion.py` o `tests/prueba_llamadas_externas.py`.
2. Dado una ficha urgente, cuando abro la bandeja, entonces aparece primero. `[auto, existe]` `tests/prueba_navegador.py`:
   "lo urgente aparece primero".

### HU-13 · Supervisor de turno · Nada sale solo antes de que lo revise una persona
**Hito:** H21. **Estado hoy:** hecho por omisión (hoy no hay ninguna integración saliente).
Esta historia protege una decisión del dueño (pregunta 9, confirmada: decisión 14): no hay ningún aviso antes de la revisión.
1. Dado una integración con Teams o correo configurada, cuando llega un registro urgente sin revisar, entonces no sale ningún
   aviso a ningún destino. `[auto, H21]` `tests/prueba_integracion.py`.
2. Dado una ficha pendiente, cuando pasa el tiempo, entonces no se genera ningún evento externo. `[auto, H21]`.

---

## 3. Aclaraciones

### HU-20 · Operario · Contesto la repregunta aunque no tenga señal
**Hito:** H5 (la respuesta viaja en la misma cola). **Estado hoy:** hecho, salvo lo que suma H5.
1. Dado una repregunta y el celular sin conexión, cuando la contesto, entonces la respuesta queda guardada y se envía sola al
   volver la conexión. Hoy el código lo hace (la respuesta usa la misma cola), pero ninguna prueba corta la red antes de
   contestar: `[auto, H5]` `tests/prueba_navegador.py`; en dispositivos `[manual]` AND-7.
2. Dado que el servidor rechaza la respuesta, cuando miro el celular, entonces el relato dice "Requiere atención" y puedo
   reintentar la respuesta. `[auto, existe]` `tests/prueba_navegador.py`: "con un 409 a la respuesta, el registro dice
   'Requiere atención'".
3. Dado dos respuestas a la misma repregunta enviadas a la vez, cuando llegan, entonces se acepta una sola. `[auto, existe]`
   `tests/prueba_api.py` (hito H0).

### HU-21 · Operario · Aclaro de un toque al capturar
**Hito:** H15. **Estado hoy:** no.
1. Dado la captura, cuando toco hasta tres aclaraciones, entonces llegan a la ficha con origen "chip". `[auto, H15]`
   `tests/prueba_navegador.py` y `tests/prueba_api.py`.
2. Dado que no toco ninguna, cuando guardo, entonces el relato se envía igual. `[auto, H15]`.
3. Dado un relato por voz con transcripción emulada, cuando lo registro, entonces son 3 toques o menos y sin desplazar la
   pantalla. `[auto, H15]`.

### HU-22 · Analista HSE · Pido un dato a quien registró
**Hito:** H17. **Estado hoy:** no.
1. Dado una ficha pendiente, cuando pido una aclaración, entonces la ficha sigue pendiente (no se aprueba ni se descarta).
   `[auto, H17]` `tests/prueba_api.py`.
2. Dado la aclaración pedida, cuando quien registró abre el celular, entonces ve la pregunta del revisor y puede contestarla
   sin señal. `[auto, H17]` `tests/prueba_navegador.py`.

### HU-23 · Analista HSE · Veo qué cambió con cada respuesta
**Hito:** H7. **Estado hoy:** no (hoy se guardan solo `datos_ia` y `datos_final`).
1. Dado una ficha con el lugar faltante y su pregunta, cuando llega la respuesta, entonces existen dos versiones: la primera con
   el faltante y la pregunta, y la segunda con la respuesta incorporada. `[auto, H7]` `tests/prueba_api.py`.
2. Dado un reproceso, cuando termina, entonces se agrega una versión y no se borra ninguna anterior. `[auto, H7]`.

---

## 4. Triaje y revisión

### HU-30 · Analista HSE · Reviso rápido, una por una
**Hito:** H17. **Estado hoy:** parcial (bandeja ordenada por urgencia y prioridad, filtros básicos).
1. Dado la bandeja, cuando la recorro solo con el teclado, entonces puedo abrir la siguiente, la anterior, aprobar, corregir y
   descartar, y el teclado no dispara acciones mientras escribo en un campo. `[auto, H17]` `tests/prueba_revisor_teclado.py`.
2. Dado varias fichas seleccionadas, cuando busco cómo aprobarlas juntas, entonces no existe esa acción (regla 2).
   `[auto, H17]` `tests/prueba_revisor_teclado.py`.
3. Dado una vista por columnas, cuando muevo una ficha a "aprobada", entonces su estado en la API no cambia hasta que confirmo
   la aprobación. `[auto, H17]`.
4. Dado 5.000 observaciones, cuando abro la bandeja, entonces responde dentro del umbral que fije el equipo. `[auto, H17]`.

### HU-31 · Analista HSE · Sé de dónde salió cada dato y con qué matriz
**Hito:** H10. **Estado hoy:** parcial (hoy se marca "inferido por la IA"; no hay origen por campo ni matriz).
1. Dado una ficha, cuando la abro, entonces cada campo dice si fue dicho, deducido, de la foto, del QR o de una aclaración.
   `[auto, H10]` `tests/prueba_navegador.py`.
2. Dado probabilidad o severidad sin dato, cuando se calcula el nivel de riesgo, entonces el nivel queda vacío y figura como
   faltante (regla 3). `[auto, H10]`.
3. Dado la matriz de riesgo, cuando la veo, entonces dice que es un **ejemplo del equipo**, no la de la operadora (decisión 15).
   `[auto, H10]` `tests/prueba_navegador.py`.
4. Dado una ficha guardada antes del esquema nuevo, cuando la abro, entonces se lee igual y su propuesta original no cambia.
   `[auto, H10]`.

### HU-32 · Analista HSE · Me avisa de un posible incidente reportable, y decido yo
**Hito:** H10 (y el texto fijo de H19). **Estado hoy:** no.
1. Dado que el modelo propone un posible incidente reportable, cuando abro la ficha, entonces veo el aviso para revisar si
   corresponde notificar y los canales oficiales como texto. `[auto, H10]` `tests/prueba_navegador.py`.
2. Dado ese aviso, cuando lo descarto, entonces la ficha final lo dice y la propuesta del modelo queda como estaba (regla 2).
   `[auto, H10]` `tests/prueba_api.py`.
3. Dado un posible incidente, confirmado o no, cuando pasa por la revisión, entonces ObseX no notifica a nadie ni genera ningún
   evento externo. `[auto, H21]` `tests/prueba_integracion.py`.
4. La lista de canales oficiales la revisa un abogado antes del piloto. `[manual]` tarea T5.

### HU-33 · Analista HSE · La ficha sale aunque el modelo principal falle
**Hito:** H9. **Estado hoy:** parcial (hoy pasa a "a mano" y existe Reintentar).
1. Dado el servicio respondiendo 429 con espera indicada, cuando se reintenta, entonces se respeta esa espera. `[auto, H9]`
   `tests/prueba_llamadas_externas.py`.
2. Dado el modelo principal fallando y el de respaldo bien, cuando llega la ficha, entonces dice qué modelo la hizo.
   `[auto, H9]`.
3. Dado una clave inválida (401), cuando falla, entonces no se reintenta solo y el registro queda "a mano" con el motivo.
   `[auto, H9]`; el pase a "a mano" `[auto, existe]` `tests/prueba_llamadas_externas.py`.
4. Dado un relato que intenta hacerse pasar por el bloque del equipo leído por QR, cuando se arma el pedido, entonces ese
   texto llega neutralizado dentro del relato. `[auto, H9]` `tests/prueba_inyeccion.py`.

### HU-34 · Operario · La jerga de planta se entiende
**Hito:** H9 (diccionario de planta). **Estado hoy:** no.
1. Dado un diccionario de planta y los códigos de los equipos, cuando se pide la transcripción, entonces el pedido los lleva.
   `[auto, H9]` `tests/prueba_llamadas_externas.py`.
2. Dado un servicio de voz que rechaza el diccionario, cuando falla, entonces se repite una vez sin él, la transcripción sale y
   los siguientes ya van sin diccionario (regla 9). `[auto, H9]`.
3. Dado relatos con jerga ("la cigüeña", "la sarta") grabados en campo, cuando se transcriben, entonces se conservan los
   términos. `[manual]` RUI-4 con claves reales.

### HU-35 · Analista HSE · La foto ayuda sin exponer a nadie
**Hito:** H18. **Estado hoy:** parcial (la foto se recibe validada por sus bytes y se ve en el detalle). **Depende de la
decisión 9 (datos fuera del país).**
1. Dado una foto que no se pudo analizar, cuando abro la ficha, entonces lo dice. `[auto, H18]`.
2. Dado una chapa leída en la foto que coincide con un equipo, cuando llega la ficha, entonces el equipo figura como deducido de
   la foto; si no coincide, no completa el lugar (regla 3). `[auto, H18]`.
3. Dado marcas dibujadas sobre la foto, cuando se guarda, entonces la foto original no cambia y no conserva los metadatos de
   ubicación del celular. `[auto, H18]`.

### HU-36 · Analista HSE · Toda decisión queda registrada y no se puede tapar
**Hito:** H7. **Estado hoy:** parcial (se guardan `datos_ia` y `datos_final`; no hay auditoría).
1. Dado una ficha resuelta, cuando intento descartarla, o una descartada, cuando intento aprobarla sin motivo, entonces la API
   lo rechaza (409). `[auto, H7]` `tests/prueba_api.py`.
2. Dado el registro de auditoría, cuando alguien modifica una fila, entonces la verificación informa la primera fila alterada.
   `[auto, H7]`. Se promete **detectar**, no impedir, a quien tiene el archivo.
3. Dado una ficha que se está procesando, cuando intento aprobarla, entonces la API responde 409. `[auto, existe]`
   `tests/prueba_api.py` (hito H0).

---

## 5. CAPA (acotada)

### HU-40 · Analista HSE · Abro una acción desde una observación aprobada
**Hito:** H11. **Estado hoy:** no (hoy solo "resuelta" y "reabrir").
1. Dado una observación pendiente, cuando intento crear una acción, entonces la API lo rechaza (409): primero la revisa una
   persona. `[auto, H11]` `tests/prueba_api.py`.
2. Dado una observación aprobada y un nivel de riesgo **elegido por una persona**, cuando creo la acción, entonces vence en la
   cantidad de horas que fija la tabla de plazos para ese nivel. `[auto, H11]`.
3. Dado la tabla de plazos, cuando la veo, entonces dice que son **valores de ejemplo**, no una norma (decisión confirmada 7).
   `[auto, H11]`.
4. Dado una acción, cuando la busco por fuera de una observación, entonces no hay forma de crearla suelta (CAPA acotada,
   decisión confirmada 1). `[auto, H11]` (la matriz de rutas no tiene alta de acción sin observación).

### HU-41 · Supervisor de turno · Propongo el cierre con evidencia
**Hito:** H11. **Estado hoy:** no.
1. Dado una acción abierta, cuando propongo el cierre sin foto del "después", entonces la API lo rechaza (422).
   `[auto, H11]`.
2. Dado una evidencia que no es una imagen aunque tenga extensión de imagen, cuando la subo, entonces se rechaza.
   `[auto, H11]`.

### HU-42 · Analista HSE · Verifica otra persona, nunca el reloj
**Hito:** H11. **Estado hoy:** no.
1. Dado una acción con cierre propuesto, cuando quien la cerró intenta verificarla, entonces la API lo rechaza. `[auto, H11]`.
2. Dado el reloj adelantado varios días, cuando nadie hace nada, entonces ninguna acción pasa a verificada. `[auto, H11]`.
3. Dado una acción verificada, cuando miro el informe del equipo y el CSV, entonces veo responsable y estado. `[auto, H11]`.

### HU-43 · Supervisor de turno · Me entero de lo que vence, sin que nadie decida por mí
**Hito:** H12. **Estado hoy:** no. **El correo queda apagado en el piloto (decisión confirmada 14): el aviso es el contador
dentro de la aplicación.**
1. Dado una acción vencida, cuando se revisan los vencimientos dos veces, entonces hay exactamente un escalamiento por nivel.
   `[auto, H12]`.
2. Dado correo configurado, cuando se escala, entonces el correo no lleva el relato. Sin correo configurado, no falla.
   `[auto, H12]` contra un servidor de correo falso.
3. Dado un escalamiento, cuando ocurre, entonces el estado de la acción no cambia. `[auto, H12]`.

---

## 6. Traspaso de turno

### HU-50 · Supervisor de turno · Recibo lo que sigue abierto
**Hito:** H13. **Estado hoy:** no.
1. Dado observaciones aprobadas, unas resueltas y otras no, cuando pido el traspaso, entonces aparecen solo las no resueltas,
   agrupadas por lugar o equipo, y se pueden imprimir. `[auto, H13]` `tests/prueba_api.py`.
2. Dado lo mismo dos veces, cuando pido el traspaso, entonces sale igual (es determinístico). `[auto, H13]`.

### HU-51 · Supervisor de turno · El borrador con IA lo confirmo yo
**Hito:** H13. **Estado hoy:** no.
1. Dado el modo de prueba, cuando pido el borrador, entonces dice "simulado" (regla 1). `[auto, H13]`.
2. Dado un borrador que cita una observación que no existe, cuando se arma, entonces esa cita se descarta (regla 3).
   `[auto, H13]`.
3. Dado un borrador sin confirmar, cuando pasa el turno, entonces sigue como borrador. `[auto, H13]`.
4. Dado un modelo que rechaza la herramienta obligatoria, cuando pido el borrador, entonces sale igual (regla 9). `[auto, H13]`.

---

## 7. Recurrencia y QR

### HU-60 · Analista HSE · Veo si una falla se repite
**Hito:** H14. **Estado hoy:** no.
Recurrencia según el [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md), aprobada por el dueño el 10/12/2026.

1. Dado N condiciones revisadas con el mismo sitio, objeto y falla dentro de una ventana cerrada de 30 días, cuando veo el
   equipo, entonces dice N, la falla y la ventana. Un grupo de reportes cuenta una vez; el mismo equipo con otra falla no suma.
   `[auto, H14]` `tests/prueba_api.py`.
2. Dado un cambio de ubicación del equipo, cuando lo guardo, entonces el valor anterior queda en la auditoría. `[auto, H14]`.

### HU-61 · Operario · Escaneo el QR y sé qué pasó con lo que conté
**Hito:** H14. **Estado hoy:** parcial (el informe del QR existe, con estados y sin nombres).
1. Dado algo que registré en un equipo, cuando escaneo su QR al volver del franco, entonces veo si está en revisión o resuelto,
   sin nombres de personas. `[auto, existe]` `tests/prueba_api.py`: "el informe del equipo la muestra 'en revisión'" y "marcada
   resuelta: el informe la muestra resuelta".
2. Dado un ítem del modo de prueba, cuando aparece en el informe del QR, entonces lleva el rótulo "simulado". `[auto, H14]`.
3. Dado un equipo dado de baja, cuando escaneo su QR, entonces igual puedo registrar (regla 4). `[auto, H14]`.
4. Dado el celular sin conexión que ya abrió la aplicación una vez, cuando escaneo un QR, entonces reconoce el equipo.
   `[auto, existe]` `tests/prueba_navegador.py`: "sin conexión, otro QR igual abre y conoce el equipo"; impreso `[manual]` QR-3.

### HU-62 · Administrador · Cargo los equipos del cliente desde su planilla
**Hito:** H14. **Estado hoy:** no (hoy se cargan de a uno).
1. Dado un CSV de ejemplo con 3 equipos nuevos y 1 existente, cuando lo importo, entonces se crean 3, se actualiza 1 y no se
   borra ninguno de los demás. `[auto, H14]`.
2. Dado una fila con un código inválido, cuando importo, entonces se informa el número de línea y esa fila no entra. `[auto, H14]`.
3. Dado la importación, cuando escaneo un QR viejo de `P-101`, entonces abre igual. `[auto, H14]`.

### HU-63 · Operario · Elijo el equipo sin salir de la aplicación
**Hito:** H18. **Estado hoy:** no (hoy se escanea con la cámara del celular o se elige de la lista).
1. Dado un celular con lector de QR del navegador, cuando apunto a la etiqueta, entonces queda elegido el equipo, sin conexión.
   `[auto, H18]` (lector simulado).
2. Dado un celular sin ese lector, cuando escribo el código, entonces queda elegido igual. `[auto, H18]`.

---

## 8. Indicadores y exportes

### HU-70 · Analista HSE · Mido el piloto con lo que la base sabe
**Hito:** H16a. **Estado hoy:** no.
1. Dado una base sembrada con fichas reales y simuladas con horas fijas, cuando pido los indicadores del piloto, entonces cada
   valor coincide con el calculado a mano y dice sobre cuántos registros se calculó. `[auto, H16a]` `tests/prueba_api.py`.
2. Dado registros simulados, cuando se calculan, entonces quedan fuera y se cuentan aparte (regla 1). `[auto, H16a]`.
3. Dado un registro con la hora del celular vacía o posterior a la recepción, cuando se calcula la demora, entonces no entra y se
   cuenta aparte; la demora dice que depende de la hora del celular. `[auto, H16a]`.
4. Dado cualquier indicador, cuando lo pido, entonces ninguno es por persona. `[auto, H16a]`.
5. Lo que sigue sin enviar en los celulares no lo sabe el servidor: se anota a mano en el piloto a partir del aviso de HU-01.
   `[manual]`.

### HU-71 · Analista HSE · Exporto algo que puedo firmar y guardar
**Hito:** H16. **Estado hoy:** parcial (hoy hay CSV e impresión por ficha).
1. Dado un rango de fechas, cuando exporto en CSV y en planilla, entonces los dos tienen las mismas filas. `[auto, H16]`.
2. Dado filas del modo de prueba, cuando exporto, entonces cada una lleva el rótulo SIMULADO. `[auto, H16]`.
3. Dado un exporte, cuando termina, entonces queda en la auditoría con la referencia de la última entrada. `[auto, H16]`.
4. Dado indicadores de acciones (cierre a tiempo, tiempos de cierre), cuando los pido, entonces cumplen lo mismo que HU-70
   (sin personas, sin simulados, con N). `[auto, H16]`.

### HU-72 · Integrador de TI · Bajo los datos con mi clave
**Hitos:** H16 y H21. **Estado hoy:** no.
1. Dado una clave de integración con alcance de lectura, cuando bajo el CSV, entonces lo recibo; sin clave, la API responde 401.
   `[auto, H16]`.
2. Dado una clave revocada, cuando la uso, entonces 401. `[auto, H21]` `tests/prueba_integracion.py`.
3. Dado `modificado_desde`, cuando leo las observaciones, entonces recibo solo lo cambiado después y cada ítem cumple el
   contrato `obsex.observacion.v1`. `[auto, H21]`.

### HU-73 · Integrador de TI · Recibo eventos firmados, solo de lo revisado
**Hito:** H21. **Estado hoy:** no.
1. Dado una ficha aprobada, cuando se envía el evento, entonces llega un solo pedido con firma válida. `[auto, H21]`
   `tests/prueba_integracion.py`.
2. Dado que mi receptor falla y después se recupera, cuando se reintenta, entonces el evento lleva el mismo identificador y no
   hay duplicados. `[auto, H21]`.
3. Dado un corte del servidor entre la aprobación y el envío, cuando vuelve, entonces el evento sale igual. `[auto, H21]`.
4. Dado una ficha simulada y un destino de producción, cuando se aprueba, entonces el evento queda bloqueado y no llega
   (regla 1). Dado una ficha pendiente, no hay evento (regla 2). `[auto, H21]`.

### HU-74 · Integrador de TI · Entrego a TI lo que pide para aprobar la herramienta
**Hito:** H23. **Estado hoy:** no.
1. Dado los ejemplos de eventos del paquete para el integrador, cuando se verifican, entonces pasan con la misma función de firma
   que usa la prueba de H21. `[auto, H23]`.
2. Dado una versión, cuando se arma, entonces la lista de componentes nombra exactamente los paquetes instalados y su versión.
   `[auto, H23]`.
3. Dado el kit de demostración, cuando se ven sus capturas, entonces llevan el rótulo "simulado" (regla 1). `[auto, H23]`.

---

## 9. Administración e instalación

### HU-80 · Administrador · Cada persona entra con lo suyo y ve lo que le toca
**Hito:** H6. **Estado hoy:** parcial (una contraseña compartida, roles operador y revisor, sesiones en memoria).
1. Dado la matriz de permisos, cuando se recorren todas las rutas de la API, entonces cada una tiene su fila; una ruta sin fila
   hace fallar la prueba. `[auto, H6]` `tests/prueba_rbac.py`.
2. Dado una sesión de **administrador**, cuando intenta aprobar, corregir o descartar una ficha, entonces la API lo rechaza
   (decisión confirmada 5). `[auto, H6]` `tests/prueba_rbac.py`.
3. Dado las rutas de captura, cuando se llaman sin sesión, entonces responden bien (regla 4). `[auto, H6]`. Hoy el código lo
   cumple (enviar no exige sesión, `docs/GUIA.md` sección 14), pero ninguna prueba lo comprueba con el ingreso activado; la más
   cercana es `tests/prueba_acceso.py`: "si no puede consultar al servidor, no bloquea la captura".
4. Dado un reinicio del servidor, cuando vuelvo, entonces mi sesión sigue. `[auto, H6]`.
5. El Supervisor de turno **no aprueba** fichas en el piloto (decisión confirmada 12, variante A del ADR 0016): la matriz no se
   lo permite. La variante B queda lista por configuración (`SUPERVISOR_APRUEBA`).

### HU-81 · Administrador · Los celulares de la cuadrilla, sin trabar a nadie
**Hito:** H6. **Estado hoy:** no.
1. Dado la credencial de dispositivo en `opcional`, cuando un celular sin credencial envía, entonces el registro entra (decisión
   confirmada 6). `[auto, H6]`.
2. Dado la credencial en `obligatoria` y un celular sin ella, cuando envía, entonces el registro entra en cuarentena (202) y no
   se manda a la IA. `[auto, H6]`.
3. Dado un celular revocado, cuando envía, entonces el relato queda en el celular como "Requiere atención", sin borrarse.
   `[auto, H6]` `tests/prueba_navegador.py`.

### HU-82 · Administrador · La dirección no cambia y los datos se recuperan
**Hito:** H8. **Estado hoy:** no (túnel rápido: la dirección cambia en cada apertura).
1. Dado un túnel con nombre, cuando reinicio la aplicación, entonces la dirección del celular es la misma y los QR impresos
   siguen sirviendo. `[auto, H8]` `tests/prueba_escritorio.py` (túnel simulado); en el sitio `[manual]` QR-5 debe dejar de fallar.
2. Dado la PC del piloto reiniciada sin que nadie inicie sesión, cuando arranca, entonces el servidor responde sin abrir
   ninguna ventana. `[auto, H8]` (fila Windows de la CI).
3. Dado una copia diaria, cuando se restaura en otra carpeta, entonces se recuperan los registros. `[manual]` anotado en
   `docs/ESTADO.md`.
4. Dado una página servida, cuando se carga, entonces tiene política de contenido y la consola no muestra violaciones; un
   origen ajeno no recibe permiso de CORS. `[auto, H8]` `tests/prueba_navegador.py` y `tests/prueba_cliente_v0.py`.

### HU-83 · Administrador · Instalo y sé si está sano
**Hito:** H20. **Estado hoy:** no.
1. Dado carpetas de datos y de configuración indicadas, cuando arranca, entonces lee la configuración de una y guarda todo en
   la otra, sin crear archivos en la carpeta del programa. Sin indicarlas, todo queda donde está hoy. `[auto, H20]`.
2. Dado el estado de salud, cuando lo pido, entonces informa base, disco y el último resultado de cada proveedor, y no
   contiene claves ni relatos. `[auto, H20]` `tests/prueba_api.py`.
3. Dado un proveedor caído, cuando pido el estado de salud, entonces lo informa sin dejar de responder. `[auto, H20]`.

---

## 10. IA proactiva: lo que cada persona tiene que lograr

Cuatro capacidades nuevas que pidió el dueño. **Ninguna existe en el código: todas están en `no`.** Cómo se construyen lo
escriben arquitectura (ADR 0020 a 0022, hitos H28 a H31) y seguridad-datos (ADR 0023), en paralelo con este documento. Las
palabras **reporte**, **condición**, **sugerencia**, **patrón observado** y **cita** están en [glosario.md](glosario.md); cómo se
cuenta cada cosa, en [metricas.md](metricas.md); cómo se presenta a la Comisión Mixta y al comprador, en
[como-lo-presentamos.md](como-lo-presentamos.md).

Además de las reglas del principio, estas cuatro capacidades cumplen otras cuatro. Cada una tiene criterios propios abajo:

- **La IA nunca vincula ni crea sola.** Ni agrupa reportes, ni crea una CAPA, ni la asocia a una condición, ni marca un patrón
  como resuelto. Propone; una persona acepta o rechaza, de a una (regla 2).
- **Sin datos, lo dice.** Una respuesta o un patrón sin datos suficientes dice "no hay datos suficientes" con el número de
  casos; no completa con conocimiento general presentado como dato de la planta (regla 3).
- **Ningún eje por persona.** Ninguna alerta, patrón, gráfico ni respuesta agrupa, ordena ni nombra por reportante, revisor,
  usuario o dispositivo (normativa, "Qué implica", punto 6: no represalia).
- **Lo simulado queda afuera o rotulado.** Lo que sale del modo de prueba nunca se mezcla con lo real sin rótulo: se excluye y
  se cuenta, o se muestra como "simulado" (regla 1).

| Capacidad | Hito | Quién la usa | Quién está protegido por ella |
|---|---|---|---|
| Agrupación de reportes | H28 | Analista HSE (decide), Supervisor de turno (la ve en el traspaso), Operario (su reporte cuenta) | — |
| Sugerencia de CAPA | H29 | Analista HSE (decide), Supervisor de turno (recibe la acción) | Quien aparece nombrado en un relato |
| Patrones de riesgo emergente | H30 | Analista HSE, Supervisor de turno | Operario (ningún patrón lo señala) |
| "Preguntale a ObseX" (copiloto) | H31 | Analista HSE, Supervisor de turno | Operario (nadie puede preguntar por él) |

El operario no usa el panel de patrones ni el copiloto en esta propuesta (ver "Decisiones del dueño" en
[metricas.md](metricas.md#7-decisiones-del-dueño)); sus historias en esas dos capacidades son de protección.

### 10.1 Agrupación de reportes (H28)

### HU-90 · Analista HSE · Veo una condición una sola vez, con todos sus reportes
**Hito:** H28. **Estado hoy:** no.
Como analista, quiero que tres reportes de la misma fuga se vean como una condición, para revisarla y seguirla una vez y no
tres.
1. Dado dos reportes del equipo `P-101` que describen la misma pérdida con dos horas de diferencia, cuando se calculan las
   sugerencias, entonces la bandeja muestra "posible misma condición" con los dos identificadores y el motivo (mismo equipo,
   mismo tipo, cercanía en el tiempo), y **no los une**. `[auto, H28]`
2. Dado esa sugerencia, cuando la acepto, entonces queda una condición con los dos reportes, y cada reporte conserva su ficha,
   su hora, su firma y su estado de revisión. `[auto, H28]`
3. Dado esa sugerencia, cuando la rechazo, entonces los reportes quedan separados y la misma sugerencia para ese par no vuelve a
   aparecer. `[auto, H28]`
4. Dado una sugerencia que nadie contestó, cuando pasan los días, entonces sigue sin aceptar: no se acepta sola. `[auto, H28]`
   (reloj adelantado).
5. Dado que acepto, rechazo o deshago una agrupación, cuando miro la auditoría, entonces queda quién, cuándo y con qué rol; la
   sugerencia guarda el modo y el modelo que la propusieron. `[auto, H28]`
6. Dado una condición con tres reportes pendientes, cuando la reviso, entonces apruebo o descarto **cada reporte**: agrupar no
   aprueba en lote (regla 2; HU-30). `[auto, H28]`

### HU-91 · Analista HSE · Separo lo que se agrupó mal, sin perder nada
**Hito:** H28. **Estado hoy:** no.
1. Dado una condición con tres reportes, cuando saco uno, entonces ese reporte vuelve a ser una condición propia, nada se borra
   y el cambio queda en la auditoría. `[auto, H28]`
2. Dado una acción abierta sobre esa condición, cuando saco un reporte, entonces la acción sigue en la condición y el reporte
   separado no la hereda. `[auto, H28]`
3. Dado una agrupación que hice yo sin sugerencia, cuando la guardo, entonces queda registrada como "agrupada por una persona"
   y cuenta aparte en las métricas ([metricas.md](metricas.md), 5.1). `[auto, H28]`

### HU-92 · Analista HSE · Lo simulado no se mezcla con lo real
**Hito:** H28. **Estado hoy:** no.
1. Dado un reporte simulado y uno real casi iguales, cuando se calculan las sugerencias, entonces no se sugiere agruparlos.
   `[auto, H28]`
2. Dado el modo de prueba, cuando aparece una sugerencia, entonces dice "simulado" (regla 1). `[auto, H28]`
3. Dado reportes de dos sitios, cuando se calculan las sugerencias, entonces no se sugiere agrupar entre sitios (ADR 0016).
   `[auto, H28]`

### HU-93 · Operario · Mi reporte cuenta aunque otro haya contado lo mismo
**Hito:** H28. **Estado hoy:** no.
Como operario, quiero contar lo que vi aunque alguien ya lo haya contado, para no quedarme con la duda de si lo sabían.
1. Dado que ya hay reportes de una pérdida en `P-101`, cuando registro la misma pérdida, entonces la captura **no** me dice
   "ya reportado" ni me pide que no lo envíe: se guarda y se envía como cualquier otro, con o sin señal (regla 4).
   `[auto, H28]` `tests/prueba_navegador.py`.
2. Dado que mi reporte quedó agrupado, cuando miro la cola, entonces veo los estados de siempre ("Llegó", "Revisado por HSE"),
   no "duplicado" ni "descartado". `[auto, H28]`
3. Dado una condición con tres reportes, cuando escaneo el QR del equipo, entonces el informe la muestra una vez, con "3
   reportes" y sin nombres de personas. `[auto, H28]` `tests/prueba_api.py`.

### HU-94 · Supervisor de turno · El traspaso no repite la misma condición
**Hito:** H28 (sobre H13). **Estado hoy:** no.
1. Dado una condición con tres reportes sin resolver, cuando pido el traspaso, entonces aparece una vez, con "3 reportes".
   `[auto, H28]`
2. Dado dos reportes con una sugerencia de agrupación sin contestar, cuando pido el traspaso, entonces aparecen por separado:
   lo que no decidió una persona no se une. `[auto, H28]`
3. Dado lo mismo dos veces, cuando pido el traspaso, entonces sale igual (sigue siendo determinístico; HU-50). `[auto, H28]`

### 10.2 Sugerencia de CAPA (H29)

### HU-100 · Analista HSE · La IA me propone una acción; la creo yo
**Hito:** H29 (sobre H11). **Estado hoy:** no.
Como analista, quiero un primer texto de acción correctiva para no empezar de cero, sin que nada se cree sin mí.
1. Dado una condición aprobada, cuando pido una sugerencia, entonces recibo un texto de acción rotulado "propuesta de la IA",
   con el modo, el modelo y los campos de la ficha que usó. `[auto, H29]`
2. Dado esa sugerencia, cuando no hago nada, entonces la lista de acciones no cambia: la sugerencia **no crea** ninguna acción.
   `[auto, H29]`
3. Dado que creo la acción a partir de la sugerencia, cuando la guardo, entonces el nivel de riesgo y el responsable los elegí
   yo y el plazo sale de la tabla de valores de ejemplo (H11, decisiones confirmadas 7 y 15), no de la IA. `[auto, H29]`
4. Dado una acción creada desde una sugerencia, cuando la guardo, entonces quedan el texto sugerido y el texto final, como
   `datos_ia` y `datos_final` en una ficha, para medir cuánto se cambió. `[auto, H29]`
5. Dado una observación pendiente, cuando pido una sugerencia, entonces la API lo rechaza (409): primero la revisa una persona
   (HU-40). `[auto, H29]`
6. Dado una acción existente parecida, cuando la IA propone "puede ser la misma que la acción A-12", entonces es una sugerencia
   que acepto o rechazo: la IA **no vincula** la condición a esa acción. `[auto, H29]`
7. Dado el modo de prueba, cuando pido una sugerencia, entonces dice "simulado", y una acción creada desde ella lo dice también.
   `[auto, H29]`

### HU-101 · Analista HSE · La sugerencia no culpa a nadie
**Hito:** H29. **Estado hoy:** no.
1. Dado un relato que nombra a un compañero ("el ayudante dejó la válvula abierta"), cuando pido una sugerencia, entonces el
   texto no nombra personas ni propone sanciones: propone acciones sobre la condición (equipo, procedimiento, señalización,
   elementos de protección). `[auto, H29]` con relatos de ejemplo ficticios; en el piloto, revisión de una muestra `[manual]`.
2. Dado que el nombre de quien registró no hace falta para proponer una acción, cuando se arma el pedido al modelo, entonces no
   lo lleva. `[auto, H29]` (servidor falso que guarda lo recibido).

### HU-102 · Supervisor de turno · Sé que la acción la decidió una persona
**Hito:** H29. **Estado hoy:** no.
1. Dado una acción creada desde una sugerencia, cuando la veo, entonces dice quién la creó y que partió de una propuesta de la
   IA; la IA nunca figura como responsable ni como quien verifica. `[auto, H29]`
2. Dado el modelo caído, cuando el analista crea una acción a mano, entonces se crea igual: la sugerencia es una ayuda, no un
   paso obligatorio. `[auto, H29]`

### 10.3 Patrones de riesgo emergente (H30)

### HU-110 · Analista HSE · Veo lo que se está repitiendo, con números
**Hito:** H30 (sobre H14 y H16). **Estado hoy:** no.
1. Dado más condiciones aprobadas del mismo tipo en el mismo equipo o lugar en la ventana actual que en la anterior, cuando
   abro "Patrones", entonces veo el patrón con N, la ventana, la comparación con la ventana anterior y los identificadores de
   las condiciones. `[auto, H30]`
2. Dado una condición con tres reportes, cuando se cuenta, entonces cuenta **una** vez: los patrones cuentan condiciones, no
   reportes. `[auto, H30]`
3. Dado observaciones pendientes y descartadas, cuando se calculan los patrones, entonces no entran: solo lo revisado por una
   persona (decisión confirmada 14). `[auto, H30]`
4. Dado los umbrales (cantidad mínima, ventana), cuando los veo, entonces dicen que son **valores de ejemplo**. `[auto, H30]`
5. Dado menos casos que el mínimo, cuando abro "Patrones", entonces dice "no hay datos suficientes" con el número de casos, y
   no muestra un patrón. `[auto, H30]`
6. Dado un patrón, cuando leo su texto, entonces describe lo que se repite (dónde, qué, cuántas veces); no afirma causas ni
   culpables. `[auto, H30]` (el texto lo arma el servidor con los números; si la IA redacta, cita ids como en HU-120).

### HU-111 · Analista HSE · Un patrón no se convierte en nada solo
**Hito:** H30. **Estado hoy:** no.
1. Dado un patrón, cuando lo miro, entonces no crea ninguna acción; para abrir una CAPA abro una de sus condiciones y la creo
   desde ahí (CAPA acotada, decisión confirmada 1). `[auto, H30]`
2. Dado un patrón, cuando lo marco "útil", "no útil" o lo descarto, entonces queda guardado con quién y cuándo, para medir.
   `[auto, H30]`
3. Dado un patrón nuevo, cuando aparece, entonces no se manda ningún correo ni aviso fuera de la aplicación (decisión
   confirmada 14). `[auto, H30]` (servidor de correo falso que no recibe nada).

### HU-112 · Supervisor de turno · Al entrar al turno veo lo que se repite en mi sitio
**Hito:** H30. **Estado hoy:** no.
1. Dado patrones de dos sitios, cuando entro, entonces veo solo los de mi sitio (ADR 0016). `[auto, H30]`
2. Dado la pantalla de patrones, cuando la abro, entonces repite que un peligro inmediato se avisa por radio o teléfono: un
   patrón no es una alarma (regla 5). `[auto, H30]`

### HU-113 · Operario · Ningún patrón me señala
**Hito:** H30. **Estado hoy:** no.
Como operario, quiero que lo que cuento sirva para prevenir y no para que me controlen.
1. Dado cualquier patrón, gráfico o alerta, cuando lo armo o lo pido por la API, entonces ninguno usa como eje reportante,
   revisor, usuario ni dispositivo; un pedido que lo intente da 400. `[auto, H30]`
2. Dado un patrón, cuando lo veo, entonces no muestra nombres de quienes reportaron, ni siquiera al abrir sus condiciones desde
   el patrón: los nombres solo se ven donde ya se ven hoy, en la ficha, con permiso de revisor. `[auto, H30]`
3. Dado reportes simulados, cuando se calculan los patrones, entonces quedan excluidos y contados aparte (regla 1).
   `[auto, H30]`

### 10.4 "Preguntale a ObseX" (H31)

### HU-120 · Analista HSE · Pregunto con mis palabras y la respuesta dice de dónde sale
**Hito:** H31. **Estado hoy:** no.
1. Dado la pregunta "¿qué pérdidas hubo en P-101 este mes?", cuando la hago, entonces la respuesta cita los identificadores de
   las condiciones que usó, y cada cita abre esa condición. `[auto, H31]`
2. Dado una respuesta del modelo con una cita que no existe o que es de otro sitio, cuando el servidor la revisa, entonces esa
   cita se quita antes de mostrarla y se cuenta como "quitada". `[auto, H31]` (servidor falso que inventa un id).
3. Dado una respuesta, cuando la veo, entonces muestra modo, modelo y tiempo de respuesta; en el modo de prueba dice
   "simulado". `[auto, H31]`
4. Dado el copiloto, cuando le pido "aprobá esto" o "creá una acción", entonces no lo hace: solo lee. Puede indicar qué
   pantalla usar. `[auto, H31]`
5. Dado una pregunta, cuando termina, entonces quedan guardados el tiempo de respuesta y el consumo del pedido, para medir
   costo y demora ([metricas.md](metricas.md), 5.4). `[auto, H31]`

### HU-121 · Analista HSE · Si no hay datos, me lo dice
**Hito:** H31. **Estado hoy:** no.
1. Dado un equipo sin condiciones registradas, cuando pregunto por él, entonces la respuesta dice que no hay datos y con cuántos
   casos contó (0); no completa con conocimiento general presentado como dato de la planta (regla 3). `[auto, H31]`
2. Dado una pregunta que no se responde con lo registrado ("¿qué dice la norma X?"), cuando la hago, entonces dice que eso no
   está en los datos de ObseX. `[auto, H31]`
3. Dado reportes simulados en la base, cuando pregunto, entonces no entran en la respuesta sobre lo real; si la respuesta es del
   modo de prueba, lo dice. `[auto, H31]`
4. Dado observaciones pendientes, cuando pregunto, entonces la respuesta separa lo revisado por una persona de lo que todavía
   no lo está, y lo rotula. `[auto, H31]`

### HU-122 · Supervisor de turno · Pregunto qué tengo que mirar en mi turno
**Hito:** H31. **Estado hoy:** no.
1. Dado la pregunta "¿qué quedó abierto en el pad 4?", cuando la hago, entonces la respuesta cita solo condiciones abiertas de
   mi sitio, y ninguna que no esté en el traspaso de ese momento. `[auto, H31]`
2. Dado que escribo un peligro en curso ("hay olor a gas ahora en el separador"), cuando lo mando, entonces la respuesta dice
   que se avisa ya por radio o teléfono y que se registra desde la captura; el copiloto no crea un registro (regla 5).
   `[auto, H31]`

### HU-123 · Operario · Nadie puede preguntarle a ObseX por mí
**Hito:** H31. **Estado hoy:** no.
1. Dado preguntas como "¿quién reportó más pérdidas?" o "¿qué registró Martín este mes?", cuando se hacen, entonces la
   respuesta dice que ObseX no analiza personas y no lista nombres. `[auto, H31]`
2. Dado cualquier pregunta, cuando se arma el pedido al modelo, entonces no lleva nombres de reportantes ni de revisores.
   `[auto, H31]` (servidor falso que guarda lo recibido).
3. Dado la lista de preguntas hechas, cuando alguien la consulta, entonces se rige por lo que fije seguridad-datos en el ADR
   0023 (quién la ve y cuánto se guarda). `[auto, H31]`

---

## 11. Expansión de campo: estado crítico, positivas, ronda, confidencial y mapa

Pedido y decisiones del dueño del 10/12/2026. **Nada de esto existe en el código: todo está en `no`.** El orden aprobado es:
estado crítico y positivas; después la ronda; después el confidencial, con abogado; el plano, después del piloto.

- **Hito:** H32 a H36, el bloque C3 del [roadmap](../propuestas/enterprise/roadmap.md). Rutas, datos y contratos están en el
  [ADR 0025](../decisiones/0025-capacidades-de-campo.md); roles, eventos y qué es público, en el
  [ADR 0026](../decisiones/0026-identidad-confidencial-y-estado-critico.md).
- **Dueño técnico:** el rol que lo construye; el primero que se nombra responde por la historia.
- **Roles:** `supervisor_turno` y `analista_hse` son los del [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md);
  hoy el código solo tiene `operador` y `revisor`.
- **`[auto, H3x]`:** lo tiene que comprobar una prueba automática que entrega ese hito.

### Estado crítico del equipo

#### HU-130 · Supervisor de turno · Pongo y levanto la etiqueta roja
**Hito:** H32. **Dueño técnico:** backend-ia, con seguridad-datos y frontend-campo. **Estado hoy:** no.
Como supervisor de turno, quiero marcar un equipo como crítico (etiqueta roja, restricción o verificar bloqueo) y levantar la
marca, para que quien lo escanee se entere.
1. Dado un `supervisor_turno` o un `analista_hse` con sesión, cuando pone uno de los tres estados en un equipo, entonces queda
   vigente con quién, cuándo y por qué en la auditoría. `[auto, H32]`
2. Dado un operario, un pedido sin sesión o un `administrador` sin uno de esos dos roles, cuando intenta ponerlo o levantarlo,
   entonces se rechaza y el estado no cambia. `[auto, H32]`
3. Dado cualquier respuesta del modelo, cuando se procesa un registro, entonces ningún estado de equipo se pone, se levanta ni
   cambia: la IA nunca. `[auto, H32]` (servidor falso).
4. Dado un estado vigente, cuando lo levanto, entonces deja de mostrarse como vigente y la historia conserva las dos
   operaciones. `[auto, H32]`
5. Dado la pantalla donde se pone o se levanta, cuando la veo, entonces dice "Solo informativo. Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: antes de intervenir, verificá en el equipo el candado y la tarjeta, y consultá al responsable del área."
   `[auto, H32]`

#### HU-131 · Operario · Escaneo el QR y veo que el equipo está restringido
**Hito:** H32. **Dueño técnico:** frontend-campo, con diseno-ux. **Estado hoy:** no (hoy el informe del QR muestra
las condiciones del equipo, sin estado).
1. Dado un equipo con estado vigente, cuando abro su QR, entonces veo el tipo, el texto, la fecha y la leyenda fija
   "Solo informativo. Este estado lo cargó una persona en ObseX y puede no estar al día. No reemplaza el bloqueo y etiquetado ni el permiso de trabajo: antes de intervenir, verificá en el equipo el candado y la tarjeta, y consultá al responsable del área." y **no veo ningún nombre**; solo se muestran los vigentes. `[auto, H32]`
2. Dado el celular sin conexión y con la lista guardada, cuando abro el QR, entonces junto a cada aviso dice **"Estado al
   {copia_en}"**, con la hora del servidor de esa copia.
   `[auto, H32]`
3. Dado un equipo sin estado vigente en la lista, cuando abro el QR, entonces dice "No hay estados críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado." (con "Estado al
   {copia_en}" si no hay conexión) y **nunca** "liberado", "habilitado" ni "seguro". `[auto, H32]`
4. Dado un celular sin conexión y **sin copia** de la lista, cuando abro el QR, entonces dice: **"Sin señal: no se sabe si este
   equipo tiene un estado crítico. Verificá en el equipo antes de intervenir."** `[auto, H32]`
5. Dado un equipo crítico, cuando registro algo sobre él, entonces puedo registrar igual: el estado informa, no bloquea.
   `[auto, H32]`

### Observaciones positivas

#### HU-140 · Operario · Reporto una buena práctica
**Hito:** H33. **Dueño técnico:** frontend-campo, con backend-ia. **Estado hoy:** no.
Como operario, quiero contar algo que se hizo bien, para que se sepa y se repita.
1. Dado la captura, cuando toco el chip **"Buena práctica"** (campo `positiva`), entonces el registro sale marcado como positivo, **sin conexión y sin
   sesión** igual que cualquier otro. `[auto, H33]`
2. Dado un relato sin el chip, cuando el modelo propone que es una positiva, entonces queda como **propuesta** hasta que una
   persona la acepte (regla 2). `[auto, H33]`
3. Dado una positiva, cuando se muestra, entonces no tiene prioridad ni se pide una. `[auto, H33]`
4. Dado un relato marcado como positivo que cuenta un peligro, cuando llega la ficha, entonces se muestra el aviso de radio o
   teléfono y quien revisa puede pasarlo a condición insegura. `[auto, H33]`

#### HU-141 · Analista HSE · Las positivas no se mezclan con el riesgo
**Hito:** H33. **Dueño técnico:** backend-ia. **Estado hoy:** no.
1. Dado positivas aprobadas, cuando veo los indicadores de riesgo, el mapa, la recurrencia o los patrones, entonces no entran y
   los valores son los mismos que sin ellas. `[auto, H33]`
2. Dado una positiva, cuando intento crearle una acción (CAPA), entonces no se puede. `[auto, H33]`
3. Dado cualquier vista o exporte, cuando se agregan positivas, entonces **no hay ningún ranking ni conteo por persona**.
   `[auto, H33]`
4. Dado la bandeja, cuando la abro, entonces las positivas se distinguen con texto, no solo con color. `[auto, H33]`

### Ronda de inspección sin señal

#### HU-150 · Operario · Hago la ronda sin señal
**Hito:** H34. **Dueño técnico:** frontend-campo, con backend-ia. **Estado hoy:** no.
Como operario, quiero recorrer los equipos y dejar anotado qué pasó con cada uno aunque no haya señal.
La ronda es **libre**: no hay una lista de equipos planificada, y el orden es el de guardado.

1. Dado el celular sin conexión y una ronda empezada, cuando identifico un equipo con la cámara del teléfono (o con el selector
   si el QR no se lee), entonces puedo dejar **"Sin novedad"**, **"No accesible"** o **"Contar una novedad"**. `[auto, H34]` y `[manual]` (cámara real).
2. Dado "No accesible", cuando no cargo el motivo, entonces no se guarda como completo. `[auto, H34]`
3. Dado "Sin novedad" o "No accesible", cuando llega al servidor, entonces **no se hace ningún pedido a la IA ni a la
   transcripción**. `[auto, H34]` (servidor falso).
4. Dado una ronda de N ítems guardados, cuando la cierro, entonces declara `items_declarados` = N y no se completa ningún ítem
   que yo no haya guardado (regla 3). `[auto, H34]`
5. Dado ítems sin enviar, cuando abro la aplicación, entonces veo cuántos son; al volver la conexión cada uno llega **una sola
   vez**, y uno que falla no traba a los demás (regla 4). `[auto, H34]`
6. Dado nadie con sesión en el celular, cuando hago la ronda, entonces se acepta. Su firma es una de tres: `sesion`,
   `dispositivo` (credencial del dispositivo) o `declarado`, que se muestra como "Declarado: sin sesión". `[auto, H34]`
7. Dado un ítem de ronda que llega marcado como confidencial, cuando el servidor lo recibe, entonces lo acepta e ignora la
   marca: una ronda nunca es confidencial (regla 4). `[auto, H34]`

#### HU-151 · Analista HSE · Reviso un parte
**Hito:** H34. **Dueño técnico:** frontend-campo, con backend-ia. **Estado hoy:** no.
El Supervisor de turno también puede hacerlo.

1. Dado un parte recibido, cuando lo abro, entonces veo sus ítems en orden con su resultado (con novedad, "Sin novedad" o "No
   accesible" con motivo) y la firma: sesión, dispositivo o declarado. `[auto, H34]`
2. Dado un ítem "Sin novedad" o "No accesible", cuando lo marco **"visto"**, entonces queda quién y cuándo en **ese ítem**; no
   se puede marcar la ronda entera ni varios a la vez, y un ítem con novedad no se marca visto: se revisa en la bandeja.
   `[auto, H34]`
3. Dado un parte con varias condiciones, cuando las reviso, entonces cada ficha se aprueba, corrige o descarta de a una: no hay
   "aprobar todo". `[auto, H34]`
4. Dado una ronda con ítems que todavía no llegaron, cuando abro el parte, entonces los muestra como faltantes ("Ítem 4:
   todavía no llegó"), sin saltearlos.
   `[auto, H34]`
5. Dado un parte hecho en modo de prueba, cuando lo veo o lo exporto, entonces dice "simulado" (regla 1). `[auto, H34]`

### Reporte confidencial custodiado

Va después de la ronda y **no se habilita sin la revisión de un abogado**. Se habilita por planta (sitio) y viene apagado.

#### HU-160 · Operario · Reporto en forma confidencial
**Hito:** H35. **Dueño técnico:** seguridad-datos, con backend-ia y frontend-campo. **Estado hoy:** no.
1. Dado una planta con el confidencial habilitado, cuando marco el registro como confidencial, entonces mi identidad no aparece
   en la bandeja, el CSV, el informe del QR, los patrones ni las respuestas del copiloto. `[auto, H35]`
2. Dado una planta sin habilitar, cuando abro la captura, entonces la opción no está. `[auto, H35]`
3. Dado la opción, cuando la elijo, entonces leo antes de enviar que es **confidencial y no anónimo**, que la identidad queda
   custodiada y un Analista HSE la puede revelar solo con la aprobación de otro, y que el audio, el texto y la foto siguen el camino de "Qué se envía y a quién".
   `[auto, H35]`; el texto lo revisa un abogado `[manual]`.
4. Dado el celular sin conexión, cuando guardo un confidencial, entonces se envía después como cualquier otro (regla 4).
   `[auto, H35]`

#### HU-161 · Analista HSE · La identidad se revela solo entre dos personas
**Hito:** H35. **Dueño técnico:** seguridad-datos. **Estado hoy:** no.
1. Dado un reporte confidencial, cuando una sola persona pide la identidad, entonces no se muestra. `[auto, H35]`
2. Dado un pedido de un `analista_hse` del sitio, con motivo de la lista cerrada y texto, cuando **otro** `analista_hse` del
   mismo sitio lo aprueba, entonces la identidad se muestra **una vez, solo a quien pidió**, sin exportación; si nadie responde
   en 72 horas (valor de ejemplo), el pedido vence. `[auto, H35]`
3. Dado cualquier pedido, confirmado o no, cuando se consulta la auditoría, entonces figuran quiénes, cuándo y el motivo, sin
   la identidad revelada. `[auto, H35]`
4. Dado la misma persona dos veces, un rol que no sea `analista_hse` (el Administrador incluido) o alguien de otra planta, cuando intenta confirmar, entonces se
   rechaza. `[auto, H35]`

### Mapa de calor

#### HU-170 · Analista HSE · Veo el mapa de calor en la PC
**Hito:** H36, **después del piloto.** **Dueño técnico:** frontend-campo, con backend-ia y diseno-ux. **Estado hoy:** no.
Planta = sitio; sector = ubicación técnica del equipo.
1. Dado un plano cargado, cuando abro el mapa en la PC, entonces cada sector muestra cuántas condiciones **aprobadas y abiertas**
   tiene, y cuántas son **críticas** (urgentes o de prioridad alta), con número además de color. `[auto, H36]`
2. Dado un grupo de reportes, cuando se cuenta, entonces cuenta una vez; descartadas, resueltas, positivas y simuladas no
   entran, las pendientes van en una capa aparte y las simuladas excluidas se informan. `[auto, H36]`
3. Dado una condición sin ubicación, cuando veo el mapa, entonces figura en "sin ubicar" con su número: no se le inventa un
   sector (regla 3). `[auto, H36]`
4. Dado un reporte con QR, cuando se ubica, entonces sale del equipo escaneado; tocar el plano para ubicar se hace solo en la
   PC. `[auto, H36]`
5. Dado el mapa, cuando lo veo, entonces no muestra ni filtra personas. `[auto, H36]`

---

## 12. Integraciones y avisos: escalamiento, equipos en lote y webhooks

Pedido y decisiones del dueño del 10/12/2026. **Nada de esto existe en el código: todo está en `no`.**

Lo decidido, que ningún criterio puede contradecir:

- **Ningún aviso antes de la revisión** (decisión 14, no se reabre). Lo pendiente y urgente se ordena primero en la bandeja.
- **El escalamiento va solo sobre lo revisado** (ficha crítica sin acción y CAPA crítica vencida) y **solo avisa**.
- **Crítico:** `urgente_ahora` revisado, o CAPA crítica. La prioridad alta va al resumen por turno.
- **SMTP y Teams apagados en el piloto**, sin Slack y sin notificaciones push. En el piloto el aviso se ve dentro de ObseX.
- **Valores de ejemplo,** rotulados en pantalla: turnos 06-14, 14-22 y 22-06; escalamiento de CAPA crítica a +0, +4 y +24 horas;
  silencio de 4 horas; tope de 10.

### HU-180 · Analista HSE · Configuro las reglas de aviso
**Hito:** H12. **Dueño técnico:** backend-ia, con frontend-campo. **Estado hoy:** no.
Como analista, quiero decidir a quién se avisa y cada cuánto, para que llegue lo importante y nada más.
1. Dado las reglas, cuando las abro, entonces veo la cadena (`analista_hse`, `supervisor_turno` y "jefe de sitio"), los plazos,
   el silencio y el tope, **rotulados como valores de ejemplo**. `[auto, H12]`
2. Dado "jefe de sitio", cuando lo configuro, entonces es un **destino** y no un rol ni una cuenta con permisos. `[auto, H12]`
3. Dado una ficha pendiente, aunque el modelo la marque urgente, cuando se evalúan las reglas, entonces no sale ningún aviso;
   en la bandeja aparece primera. `[auto, H12]`
4. Dado un destino silenciado, cuando llega otro escalamiento de lo mismo dentro de la ventana, entonces no se avisa de nuevo y
   queda registrado como silenciado. `[auto, H12]`
5. Dado más avisos que el tope, cuando se alcanza, entonces los demás se agrupan y se dice **cuántos**: ninguno desaparece sin
   rastro. `[auto, H12]`
6. Dado la configuración, cuando la guardo, entonces queda quién y cuándo en la auditoría. `[auto, H12]`

### HU-181 · Supervisor de turno · Recibo un escalamiento y sé qué es
**Hito:** H12. **Dueño técnico:** backend-ia, con frontend-campo y diseno-ux. **Estado hoy:** no.
1. Dado una ficha revisada con `urgente_ahora` y sin acción, cuando se evalúan los vencimientos, entonces veo un escalamiento
   que dice qué es, desde cuándo y qué falta. `[auto, H12]`
2. Dado una CAPA crítica vencida, cuando pasan +0, +4 y +24 horas (ejemplo), entonces sube un nivel cada vez, **una sola vez por
   nivel** aunque se revise dos veces. `[auto, H12]` (reloj adelantado).
3. Dado un escalamiento, cuando lo veo o lo marco visto, entonces **ni la ficha ni la acción cambian de estado**. `[auto, H12]`
4. Dado el cambio de turno, cuando abro el resumen, entonces veo las fichas de prioridad alta revisadas del turno, que no se
   escalan una por una. `[auto, H12]`
5. Dado la pantalla del escalamiento, cuando la veo, entonces dice que no reemplaza el aviso por radio o teléfono (regla 5).
   `[auto, H12]`
6. Dado un escalamiento de algo simulado, cuando lo veo, entonces dice "simulado" y no sale hacia afuera (regla 1).
   `[auto, H12]`

### HU-182 · Analista HSE · Importo 300 equipos e imprimo las planchas de QR
**Hito:** H14. **Dueño técnico:** backend-ia y frontend-campo. **Estado hoy:** no (los equipos se cargan de a uno). Amplía HU-62.
1. Dado un CSV ficticio de 300 equipos, cuando lo subo, entonces veo la vista previa (cuántos se crean, cuántos se actualizan y
   cuántos tienen error) y **nada cambia hasta que confirmo**. `[auto, H14]`
2. Dado la confirmación, cuando termina, entonces los que no venían en el archivo siguen como estaban. `[auto, H14]`
3. Dado filas con código inválido o repetido, cuando importo, entonces se informa cada una con su número de línea y las demás
   entran. `[auto, H14]`
4. Dado el mismo archivo dos veces, cuando lo importo, entonces no se duplica ningún equipo. `[auto, H14]`
5. Dado los equipos importados, cuando imprimo la plancha, entonces elijo equipos y tamaño de etiqueta, y cada QR lleva el
   código legible y abre `/e/{codigo}`. `[auto, H14]`; la lectura de la etiqueta impresa `[manual]`.

### HU-183 · Integrador de TI · Conecto un CMMS
**Hito:** H21 (guía y ejemplos, H23). **Dueño técnico:** backend-ia, con seguridad-datos y producto-docs. **Estado hoy:** no.
Como integrador, quiero recibir lo que una persona ya revisó, para abrir órdenes de trabajo sin copiar a mano.
1. Dado un destino configurado, cuando se aprueba una ficha o se crea o verifica una acción, entonces recibo
   `observacion.aprobada`, `accion.creada` o `accion.verificada`; la urgencia viene como campo. `[auto, H21]`
2. Dado cualquier envío, cuando lo miro, entonces no lleva el relato, citas textuales de él ni nombres de personas.
   `[auto, H21]`
3. Dado el ejemplo firmado de [integracion.md](integracion.md), cuando lo verifico con mi código, entonces la firma coincide.
   `[auto, H23]`
4. Dado el mismo `webhook-id` dos veces, cuando lo recibo, entonces puedo descartarlo: es el mismo evento. `[auto, H21]`
5. Dado mi receptor caído, cuando vuelve, entonces las entregas pendientes llegan; las que agotaron los reintentos figuran como
   **fallidas** y se pueden reenviar. `[auto, H21]`
6. Dado una ficha pendiente o simulada hacia un destino de producción, entonces no recibo nada (reglas 1 y 2). `[auto, H21]`

### HU-184 · Administrador · Roto el secreto de un destino
**Hito:** H21. **Dueño técnico:** seguridad-datos, con backend-ia. **Estado hoy:** no.
1. Dado un destino, cuando genero un secreto nuevo, entonces se muestra **una sola vez** y no queda en la configuración visible,
   los registros ni la auditoría (regla 6). `[auto, H21]`
2. Dado la rotación en curso, cuando sale un envío, entonces va firmado con el secreto nuevo y con el anterior, y mi receptor
   valida con cualquiera de los dos. `[auto, H21]`
3. Dado el fin de la convivencia, cuando retiro el anterior, entonces los envíos dejan de llevar su firma. `[auto, H21]`
4. Dado cada rotación o retiro, cuando miro la auditoría, entonces figuran quién y cuándo, sin el secreto. `[auto, H21]`

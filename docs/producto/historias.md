# Historias de usuario y criterios de aceptación

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `18147db`. Dueño: producto-docs. **Propuesta sin aprobar.**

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
   **valores de ejemplo**; el Administrador **no aprueba** fichas; **ningún aviso automático** antes de la revisión mientras el
   dueño no lo decida (pregunta 9 del roadmap); credencial de dispositivo `opcional` y sin rechazar envíos.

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
pantalla pide entrar primero. **Depende de la decisión 7 del plan (abierta).**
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
Esta historia protege la decisión pendiente del dueño (pregunta 9): el aviso de urgencia antes de la revisión queda apagado.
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
**Hito:** H12. **Estado hoy:** no. **El canal por correo depende de la pregunta 5 del dueño (SMTP): hasta que lo decida, el
aviso es solo el contador dentro de la aplicación y el correo queda apagado.**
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

### HU-60 · Analista HSE · Veo si un equipo se repite
**Hito:** H14. **Estado hoy:** no.
1. Dado N observaciones aprobadas de un equipo en los últimos 30 días, cuando veo el equipo, entonces dice N y la ventana.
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
5. Si el Supervisor de turno puede aprobar está **abierto** (pregunta 2 del dueño): hasta que se decida, la matriz no se lo
   permite.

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

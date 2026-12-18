# Estado de ObseX

Actualizado el 18/12/2026 (rediseño, flota e informes; publicación en GitHub). Este archivo dice qué está hecho, qué está verificado de verdad
y qué falta. Si algo de acá cambia, actualizalo en el mismo cambio.

## De dónde sale esta carpeta

Es el proyecto completo tal como quedó después del hackathon: la versión 2.4 más los cambios del 9 y 10/12 (corrección de la
llamada a Claude, pruebas nuevas, este archivo, la hoja de ruta y el material del hackathon). Es de un equipo de tres:
Lautaro Kidyba, Juan Ignacio Alvarado y Santiago Cheuqueta.

**Copia de referencia:** `main` en https://github.com/JuaniAlvarado/ObseX. El trabajo local se fusionó ahí el 18/12/2026
(commit `ad9b1ce`), con los dos historiales.

## Versión

**2.4.1.** Es la 2.4 (diseño de vidrio sobre foto, que en lo que está sin publicar se reemplazó por los temas sólidos, inicio de sesión, foto de fondo elegible) más la corrección de la
llamada a Claude que se describe abajo. El número sale del archivo `VERSION` de la raíz; `fuentes_lanzador/lanzador.rc` ya
dice lo mismo y `fuentes_lanzador/comprobar_version.py` lo controla antes de compilar. Todo lo que cambió después de la 2.4.1
está en `CHANGELOG.md`, sección "Sin publicar": no hay una versión nueva publicada.

## Lo que hay

- **Celular (página, sin instalar):** captura por voz o texto con foto, cola sin conexión, envío automático y sin duplicados, respuesta a la repregunta, ficha del equipo por QR con informe e instructivo 3D. "Quitar de la lista" pide confirmación si algo no llegó al servidor, lo que quedó en error dice "Requiere atención" con su botón y un 404 al consultar el estado se reenvía una vez (hito H1, sin publicar; probado solo en Chromium con micrófono simulado).
- **Servidor:** voz a texto con ElevenLabs, estructura con Claude contra un esquema, validación, un reintento y pase a "completar a mano" si el modelo falla. Desde la bandeja, el revisor puede **Reintentar** un registro que quedó "a mano" por una falla del servicio (probado solo contra un servidor simulado y en modo de prueba; sin verificar con ElevenLabs ni Claude reales).
- **Base de datos:** SQLite con migraciones numeradas y copia previa en `datos/copias/` (hito H4, sin publicar).
- **Aplicación de PC:** barra lateral con Bandeja (aprobar, corregir, descartar, resolver, buscador e "Informe del caso"), Informes (período, activo, flota, equipos y caso, para imprimir o PDF, copiar o abrir en el correo), Equipos y hoja de QR, Flota (vehículos por patente con km, responsable, vencimientos de VTV/RTO, seguro y service, y fuera de servicio) y Conexión (QR del túnel, claves, foto de fondo), y apagado.
- **Inicio de sesión:** correo habilitado y contraseña, roles operador y revisor. Sin inicio de sesión, el panel del revisor
  se protege con un PIN (en la cabecera `X-Pin`, con bloqueo por intentos; hito H3, sin publicar).
- **Servidor solo (`iniciar.py`):** escucha únicamente en esta computadora; `--red` lo abre a la red local.
- **Paquete de Windows:** `ObseX.exe` con Python empaquetado (se publica como Release).

## Verificado con servicios y equipos reales (9/12/2026)

En una computadora con Windows del equipo:

- `ObseX.exe` arranca el servidor con el Python empaquetado y abre la ventana de Chrome en modo aplicación.
- `cloudflared` instalado: el túnel entrega una dirección https.
- Con las dos claves cargadas, la aplicación informa los dos servicios en modo real.
- **ElevenLabs (`scribe_v3`) devolvió la transcripción** de un relato grabado desde la computadora. Se lee coherente; no se comparó palabra por palabra con el audio.

## Lo que falló y cómo quedó

- **Claude (`claude-sonnet-5-5`) rechazó el pedido** con HTTP 400: `tool_choice: type "tool" and "any" are not supported for this model`. El registro pasó a "completar a mano", que es el camino de respaldo previsto.
- **Corrección (2.4.1, `app/ia.py`):** si el modelo rechaza la herramienta obligatoria, el pedido se repite sin obligarla, con la instrucción de usarla y más lugar para la respuesta (el modelo razona antes de contestar). Se recuerda por modelo mientras la aplicación está abierta. También se acepta la ficha si llega como texto.
- **Cómo se probó:** contra un servidor simulado que devuelve ese mismo error (`tests/prueba_modelo_sin_forzar.py`, 8 chequeos).
- **Sin confirmar con la API real.** Es lo primero que hay que hacer (ver Pendientes).

## Falla de seguridad corregida (10/12/2026, sin publicar todavía)

- **Qué pasaba (hasta 2.4.1):** el nombre de la foto se armaba con el `Content-Type` que manda el celular. En Windows, un envío
  (que no exige sesión) con `image/..\..\..\..\x.txt` escribía un archivo fuera de `datos/`. Además, audio y foto se servían
  con el tipo que había mandado el cliente: una "foto" `text/html` se abría como página.
- **Cómo quedó:** el tipo de la foto se decide por sus primeros bytes (JPG, PNG o WebP); el nombre es siempre `{id}.{ext}` de una
  lista fija; si no es imagen, el registro entra sin la foto. El audio usa un tipo de la lista fija. Al servir, ambos llevan
  `X-Content-Type-Options: nosniff` y se comprueba que el archivo esté dentro de su carpeta.
- **Cómo se probó:** `tests/prueba_api.py` envía ese `Content-Type` y revisa el disco y el nombre guardado en la base (con
  `OBSEX_DATOS`). Contra el código 2.4.1 en Windows la prueba falla y el archivo aparece en la carpeta que contiene a la de datos;
  con la corrección pasa entera.
- **Pendiente:** publicar una versión con la corrección y avisar a quien tenga la 2.4.x con el túnel abierto. Registros
  viejos con un nombre de foto fuera de la carpeta no se sirven (dan error), pero el archivo que se haya escrito afuera no se borra solo.

## Nada colgado ni pisado en el servidor (hito H0, 10/12/2026, sin publicar todavía)

- **Qué pasaba:** un tiempo agotado de lectura, una página HTML de un proxy o un JSON que no era un objeto escapaban del
  manejo de errores y el registro quedaba en "procesando" para siempre, sin fichas y por eso **invisible en la bandeja**. Un
  reproceso borraba todas las fichas, incluidas las que ya había revisado una persona, y se podía aprobar mientras tanto.
  Nada retomaba lo que quedó a medias al apagar el servidor. Una foto de más de 8 MB rechazaba el registro entero.
- **Cómo quedó:** esas fallas pasan a "a mano" con el motivo; el tiempo de espera se configura (`ANTHROPIC_TIMEOUT_S`,
  `ELEVENLABS_TIMEOUT_S`, 90 s por defecto); `procesar` y el reproceso corren dentro de un guardián; al arrancar se retoma lo
  que quedó en "recibido" o "procesando", de a uno por vez; solo se reemplazan fichas pendientes; aprobar o descartar en
  "procesando" da 409; dos respuestas simultáneas a la repregunta lanzan un solo reproceso; la foto de más de 8 MB se descarta
  y el registro entra; `/api/bandeja` trae `sin_ordenar`.
- **Cómo se probó:** solo contra servidores simulados y en modo de prueba (`tests/prueba_llamadas_externas.py`,
  `tests/prueba_api.py`; la suite entera, `python -m tests`, en verde en Windows). Sin verificar con ElevenLabs ni Claude reales.
- **Pendiente:** que la pantalla del revisor muestre `sin_ordenar` (frontend-campo). Que retomar de a uno no sature la API
  real con muchos pendientes se razonó, no se midió.

## Seguridad de la Etapa 0 (hito H3, 10/12/2026, sin publicar todavía)

- **S5, quién firma la revisión:** con sesión, el correo de la sesión; lo que diga el pedido no cuenta. Sin sesión, el
  nombre escrito queda como "Nombre (nombre declarado)". Antes se guardaba el nombre que mandaba el pedido, sin más.
- **S3, PIN del revisor:** solo se acepta en la cabecera `X-Pin`; en la dirección (`?pin=`) no sirve. Cinco PIN
  equivocados bloquean ese origen 30 segundos y el sexto ya no se compara. `POST /api/acceso/pin` cambia el PIN por un
  pase de 2 horas en una cookie `HttpOnly` (sin el PIN adentro) para abrir audio, foto y CSV; la bandeja ya no pone el PIN
  en ninguna dirección.
- **S9, nombres permitidos:** el servidor responde 400 a un Host que no sea esta computadora, una IP (la de la red local
  con `--red`), `*.trycloudflare.com` o el de `URL_PUBLICA`.
- **S11, CSV:** las celdas que empiezan con `=`, `+`, `-`, `@`, tabulación o retorno llevan un apóstrofo adelante.
- **Versión:** `/api/estado` devuelve la versión leída de `VERSION` (hoy 2.4.1). Publicar la 2.4.2 que pide el hito lo
  ordena una persona: no se hizo.
- **Cómo se probó:** chequeos nuevos en `tests/prueba_api.py`, `tests/prueba_acceso.py` y `tests/prueba_navegador.py`, en
  modo de prueba. **Sin verificar:** S9 con un túnel real de `cloudflared` (se admite `*.trycloudflare.com` porque el
  túnel reenvía el Host público).

## Lo que entró después de H3 (10/12/2026, sin publicar todavía)

- **H20a, configuración y datos fuera del programa:** `OBSEX_CONFIG` elige la carpeta del `.env`; `OBSEX_DATOS`, la de los
  datos y `obsex.log`; `iniciar.py --host` escucha en una dirección dada. Sin las variables, todo queda como antes. Probado en
  modo de prueba (`tests/prueba_config.py`), no como servicio ni con carpetas sin permiso de escritura. **Falta la parte b:**
  `/api/salud` y el servidor sin ventana.
- **H4, cerrado:** migraciones numeradas con copia previa (`app/bd/`, `tests/prueba_migraciones.py`) y `app/main.py` partido
  en capas (ADR 0009, pasos 0 a 9): las rutas en `app/rutas/`, la lógica en `app/servicios/` y el SQL en `app/bd/`, con
  `tests/prueba_rutas.py` cuidando que las rutas no cambien. Detalle más abajo.
- **H19, avisos de campo:** en el celular, sin sesión y sin conexión, no usar el celular en áreas clasificadas salvo equipo
  certificado, no grabar manejando, y que ObseX no reemplaza los avisos obligatorios.
- **T5, "Qué se envía y a quién":** aviso plegado en el celular, redactado contra el código a pedido del dueño. **Falta la
  revisión de un abogado.**
- **H8b, parte:** temas sol y noche en el CSS, marca petróleo, lo tocable a 56 px en el celular. Después entraron el control para
  elegir noche (guardado en el teléfono) y "Registrar sin entrar". **Sin probar en un celular real.**
- **H2b:** las pruebas ya no tienen puertos fijos. **ruff** en la CI, informativo: no frena.
- `.gitignore`: `datos/` anclado a la raíz, para que `tests/datos/` se versione.
- **IA proactiva (H28 a H31):** solo diseño. ADR 0020 a 0024, contratos, prototipos y conjunto de evaluación ficticio; las
  historias y métricas están en `docs/producto/`. **Nada de eso existe en el código.**

## Rediseño, flota e informes (18/12/2026, sin publicar todavía)

- **Ingreso:** sin reloj ni fecha; fondo fijo (`static/fondo-acceso.svg`, dibujo propio, con `portada.jpg` encima si existe) y la tarjeta de vidrio casi opaca, con alternativa sólida si el navegador no tiene `backdrop-filter`.
- **Aplicación de PC:** barra lateral oscura con grupos (Operación, Activos, Ajustes), íconos de línea, estado de la IA, la voz y el celular abajo. Cabeceras de las pantallas más bajas y con los controles en una fila. El rótulo "Simulado" quedó como una insignia sólida, igual de visible.
- **Flota:** migración `0002_flota` (solo agrega columnas a `equipos`: clase, marca, modelo, año, km, responsable, vencimientos de VTV/RTO, seguro y service, fuera de servicio). Los vehículos son filas de `equipos` con `clase='vehiculo'` y la patente como código, así reusan el QR, el informe público y `registros.equipo`. Rutas nuevas, solo para el revisor: `GET /api/activos` y `DELETE /api/equipos/{codigo}`. `/api/equipos` sigue público y no muestra responsable, km ni vencimientos. Tres vehículos de ejemplo con patentes ficticias (ZZ901AA a ZZ903AA). En el celular, los vehículos van en su propio grupo, el QR avisa si está fuera de servicio y el instructivo es una recorrida previa al uso.
- **Informes:** `static/informe.html` (período, activo, flota, equipos y caso), para imprimir o guardar en PDF, copiar o abrir en el correo. Sin envío por SMTP.
- **Cómo se probó:** `tests/prueba_migraciones.py` (con la sección 0002 y su `bajar()`), los chequeos de `herramientas/ci/`, los contratos, y a mano en el panel del navegador en modo de prueba: ingreso en los dos temas, bandeja, informe de un caso y de flota, alta de un vehículo y el QR de un vehículo en tamaño de celular.
- **Sin verificar:** impresión real en papel y el PDF en Safari; el `mailto:` con Outlook y Gmail web; la migración sobre una base real de un usuario.

## Base con versión y partición del servidor (hito H4, 10/12/2026, sin publicar todavía)

- **Qué pasaba:** la base no tenía número de versión; al arrancar se agregaban columnas "si faltaban", sin copia previa y sin forma de deshacer un cambio a medias. Todo el servidor estaba en un solo archivo, `app/main.py`.
- **Cómo quedó:** migraciones numeradas en `app/bd/` (ADR 0010): `PRAGMA user_version`, la tabla `migraciones`, una copia comprobada en `datos/copias/` antes de migrar una base con datos, cada migración entera o ninguna, y una base migrada por una versión más nueva que se abre solo si lo nuevo únicamente agrega. `app/db.py` ya no existe. **H4 está cerrado:** la partición de `app/main.py` siguió los diez pasos del ADR 0009 (0 a 9) y quedó en capas, `app/main.py` → `app/rutas/` → `app/servicios/` → `app/bd/`. `app/main.py` tiene 75 líneas y solo arma la aplicación (base, arranque, middlewares, los seis routers y el montaje de `static/` al final); las rutas están en `app/rutas/` (celular, acceso, equipos, revisión, PC y páginas), la lógica en `app/servicios/` y el SQL en `app/bd/`. `exigir_pin` se llama ahora `exigir_revisor`. Las rutas, las respuestas y lo que se escribe en la base no cambiaron. Se levantó el congelamiento del ADR 0008: las funciones nuevas entran en su módulo, no en `app/main.py`.
- **Cómo se probó:** `tests/prueba_migraciones.py` (bases ficticias 2.4.1, anterior a 2.4 y vacía, segundo arranque, migración que falla, `bajar()`, base más nueva) y `tests/prueba_rutas.py` (las rutas no cambian; `app/main.py` con menos de 80 líneas y sin rutas propias; `app/rutas/` no importa `app/bd/`), en modo de prueba, con Python 3.14 en Windows. En cada paso de la partición, la suite entera en verde y la misma carga de prueba contra el código de antes y el de después: las mismas respuestas byte a byte (unos 80 pedidos, con los errores), la misma base escrita y lo mismo al retomar al arrancar. Una base creada con la rama anterior pasó a la versión 1 con su copia y sus equipos.
- **Sin verificar:** con Python 3.10 y con el `runtime/` del paquete de Windows (`bajar()` usa `DROP COLUMN`, que pide SQLite 3.35 o más), y sobre una base real con datos de uso.

## Pruebas automáticas (10/12/2026)

- `python -m tests` corre los catorce conjuntos (`python -m tests --lista` los muestra), en modo de prueba y sin servicios reales. Comprueba que el servidor que contesta sea
  la instancia que levantó; lo repetido entre pruebas está en `tests/comun.py`.
- La integración continua está configurada para correr lo mismo en Linux y en Windows (`.github/workflows/pruebas.yml`) y guardar
  la salida (en `runner.temp/registros-pruebas`, fuera del proyecto) como artefacto si algo falla. El repositorio está publicado
  en https://github.com/JuaniAlvarado/ObseX. Última ejecución de Actions sobre `main` (commit `3c52c89`, 18/12/2026): suite completa en verde en Ubuntu y en Windows, y chequeos estáticos en verde.
- El 10/12/2026, sobre la rama `equipo-y-propuestas` (commit `b881cd6`), dieron 512 chequeos bien en las 12 pruebas, en
  Windows 11 con Python 3.14: llamadas externas 49, modelo sin forzar 8, modo de prueba 46, configuración 8, migraciones 44,
  rutas 7, conjunto de IA 66, API 88, navegador 104, cliente v0 13, acceso 59, escritorio 20. Es una corrida de
  esta rama de documentación sobre ese commit.
- Chequeos estáticos: `python herramientas/ci/todos.py` en la PC (el 10/12/2026: 9 bien, 0 con falla) y
  `.github/workflows/estatico.yml` en Linux y Windows con Python 3.10 y 3.14.
- Pasar no cambia nada de "Sin verificar": nada de esto toca ElevenLabs, Claude ni un celular real. Los casos para probar a
  mano están en `docs/PRUEBA_MANUAL.md`.

## Sin verificar

- La ficha ordenada por Claude con claves reales, y cuánto tarda con un modelo que razona.
- iPhone y Android reales: ingreso, grabación en Safari, desenfoque de los paneles, corte y vuelta de la señal.
- Un QR impreso leído con la cámara.
- El cliente de `integraciones/v0` dentro de un proyecto real de v0 o publicado.
- La versión 2.4.1 del paquete de Windows en un emulador o en Windows (la 2.4 sí pasó por un emulador; el cambio es de un archivo de Python).
- El aviso de "guardar contraseña" del navegador durante el ingreso.
- Los nombres permitidos (S9) con un túnel real de `cloudflared` y con `URL_PUBLICA`.
- Las migraciones sobre una base real de un usuario de la 2.4.1 (se probaron con una base ficticia armada con el mismo esquema).
- Los temas nuevos y el tamaño de 56 px en celulares reales, con sol, guantes y un teléfono viejo.
- El contenido de los avisos de campo, del límite legal y de "Qué se envía y a quién": no los revisó un abogado.
- Uso con ruido, guantes, jerga y señal real de campo: nada de eso se probó.

## Límites conocidos (decididos, no olvidados)

- **Una sola contraseña** para todos los correos habilitados. Para un piloto: credencial corporativa.
- **Las sesiones y los pases del PIN viven en memoria:** se pierden al cerrar la aplicación.
- **Enviar un registro no exige sesión,** a propósito, para no trabar la cola sin señal. Si hay sesión, el registro queda firmado con esa persona.
- **La dirección del celular cambia** cada vez que se abre la aplicación (túnel rápido de `cloudflared`): hay que volver a escanear el QR y a imprimir las etiquetas.
- **Los criterios de prioridad son ejemplos del equipo,** no una norma ni la matriz de riesgo de ninguna operadora.
- **Datos sin cifrar** en la carpeta `datos/`. El audio va a ElevenLabs y el texto y la foto a la API de Claude.
- **Marca:** la aplicación usa petróleo desde H8b (el rojo quedó reservado para peligro); la presentación del hackathon usa rojo. Falta unificar el material.

## Pendientes, en orden

1. **Confirmar la ficha de Claude con claves reales** (sigue pendiente): abrir la aplicación, grabar un relato por voz desde el celular y ver la ficha en la bandeja. Si cae en "completar a mano", el error completo queda en el registro (campo `error`). Medir el tiempo; si es mucho, probar `ANTHROPIC_MODEL=claude-haiku-5-5`.
2. **Botón "Reintentar":** hecho. Queda probarlo con claves reales cuando caiga un registro "a mano". El modelo alternativo automático va aparte (ítem 1.1 de `docs/propuestas/README.md`).
3. **Video con registro real** (sigue pendiente) para reemplazar el que se grabó en modo de prueba (`herramientas/video/README.md`).
4. Anotar acá cómo salió la demostración en vivo del 9/12 y qué preguntó el jurado (sigue pendiente).
5. Que la bandeja del revisor muestre los registros `sin_ordenar` que ya trae `/api/bandeja` (hito H0).

**Pendiente de personas** (no lo hace ningún agente):

- La revisión legal del aviso "Qué se envía y a quién" (T5), de los avisos de campo y del texto del límite legal.
- Las tareas T1 a T15 de `docs/propuestas/enterprise/roadmap.md` (sociedad, contratos con los proveedores, evaluación de impacto,
  seguros, firma de código, preguntas al cliente, pruebas en equipos reales, Comisión Mixta y clave real). Ninguna figura como hecha.
- Que el dueño decida los ADR 0020 a 0024 (en Propuesta) y las decisiones D1 a D9 de `docs/producto/metricas.md`.
6. Publicar una versión con lo de "Sin publicar" de `CHANGELOG.md`, incluida la corrección de seguridad, y avisar a quien
   tenga la 2.4.x con el túnel abierto.
7. Lo que sigue está en `docs/HOJA_DE_RUTA.md` y, para el salto a plataforma, en `docs/propuestas/enterprise/roadmap.md`.

Hechos desde el 10/12/2026: Reintentar (ítem 2), la corrección de seguridad S1 y S2, la versión única (`VERSION`), `iniciar.py`
solo local (S6), los hitos H0 (nada colgado en el servidor), H1 (nada perdido en el celular), H2 (orquestador que verifica su
servidor, sin puertos fijos, CI en Linux y Windows) y H3 (S3, S5, S9 y S11), H4 (base con versión y partición del servidor), H19 (avisos), la parte a de H20, parte de
H8b, el aviso de T5, el orquestador de pruebas y los chequeos estáticos.

## Organización (10/12/2026)

- Equipo de agentes, uno por área, en `.claude/agents/`. Las propuestas por área y el plan unificado están en
  `docs/propuestas/` y siguen **sin aprobar**, salvo lo que diga cada decisión.
- Decisiones (`docs/decisiones/`): 0001 a 0005, 0007 a 0010 y 0012 a 0019 aceptadas (0004, 0005 y 0007 en adelante el
  10/12/2026; en 0001 a 0003 falta que una persona confirme la redacción); 0006 y 0011 en Propuesta. De las aceptadas, 0008 está
  cumplida y 0009 implementada (H4 cerrado), 0010 está implementada en parte y 0012 a 0018 todavía no.
- **Los ADR 0020 a 0024 (IA proactiva) están en Propuesta, esperando al dueño.** Qué historia de usuario cubre cada contrato
  está en `docs/producto/trazabilidad.md`.
- La falla de seguridad crítica de `docs/propuestas/plataforma-y-seguridad.md`, sección 0, ya está corregida en el código
  (ver "Falla de seguridad corregida"), pero no publicada.

## Hacia una plataforma industrial (propuestas, 10/12/2026)

- `docs/propuestas/enterprise/diagnostico.md`: diagnóstico del código actual contra lo que pide una plataforma industrial.
- `docs/propuestas/enterprise/roadmap.md`: hitos H0 a H27 en sprints de 2 semanas. H0 a H4 y H19 ya están en el código, y H8b y H20 en parte (arriba);
  el resto es propuesta del área de arquitectura, con las decisiones que confirmó el dueño anotadas en el mismo archivo.
- `docs/investigacion/README.md`: investigación para llevar el producto a operadoras, plantas y yacimientos de Vaca Muerta
  (mercado, normativa, campo, integración, instalación y comercial). Es una propuesta sin aprobar; lo que figura "sin
  confirmar" ahí sigue sin confirmar.

## Material del hackathon

- `docs/hackathon/desafio-h02.md`: el desafío y cómo lo responde ObseX.
- `docs/hackathon/pitch.md`: speech de 2 y de 4 minutos, qué decir si algo falla y respuestas al jurado.
- `docs/hackathon/pdf-jurado/`: explicación de dos páginas para el jurado (fuente HTML y PDF).
- Video del 9/12: 74 segundos, grabado en modo de prueba y con el aviso en pantalla.
- Declarado en el PDF: las instrucciones para el modelo (`prompts/`) se prepararon antes de la jornada; la aplicación se construyó el 9/12 con asistencia de Claude y con v0 para el prototipo de la interfaz.

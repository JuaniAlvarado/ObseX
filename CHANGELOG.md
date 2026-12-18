# Cambios de ObseX

Acá se anota todo cambio que note quien usa o instala ObseX. El formato sigue
[Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y los números siguen el
[versionado semántico](https://semver.org/lang/es/): PARCHE para correcciones, MENOR para funciones nuevas compatibles,
MAYOR para cambios que rompen datos o la API que usa `integraciones/v0`.

Cada versión se divide en **Agregado**, **Cambiado**, **Corregido**, **Quitado** y **Seguridad**; se escriben solo los
apartados que tienen algo. Nada de lo que está acá se escribe de memoria: cada línea tiene que poder comprobarse en el
código, en `docs/ESTADO.md` o en el historial de git.

## Sin publicar

<!--
Cómo se carga esta sección:
- Cada pull request que cambia algo visible para quien usa o instala ObseX suma una línea acá, en el apartado que
  corresponde (Agregado, Cambiado, Corregido, Quitado o Seguridad). Si el cambio es solo interno (pruebas, refactor sin
  cambio de comportamiento), no hace falta.
- Una línea dice qué cambió para la persona, no cómo se programó, y nombra el archivo o la pantalla cuando ayuda.
- Lo que no se probó con servicios o equipos reales se dice ("probado solo contra un servidor simulado").
- Ninguna clave, contraseña ni dato de `datos/` (regla 6 de CLAUDE.md).
- Al publicar una versión, esta sección pasa a ser la versión nueva con su fecha y acá queda vacía.
-->

<!--
Fuera de esta lista por ser internos (sin cambio para quien usa o instala): los ADR de docs/decisiones/ (7d5dd40 y
siguientes), la prueba sin servidor del resumen simulado (tests/prueba_ia_simulada.py, f69bfe8), los ajustes de
tests/prueba_acceso.py (a4c6060) y de tests/prueba_navegador.py (ffe9a2e), la clase .texto-riesgo en el revisor y el número
del service worker (obsex-v5) de ed18886, y los documentos de docs/propuestas/enterprise/ y docs/investigacion/.
Tampoco van los ADR 0012 a 0019 ni docs/contratos/ (d76d5ec, 2185b7b, efa72d2: propuestas, nada implementado), el diseño de
la Ola 1 (b967726: tokens y prototipos, sin cambios en static/), docs/producto/ y el comentario de requirements-dev.txt.
Tampoco van la IA proactiva (ADR 0020 a 0024, contratos, prototipos y conjunto de evaluación: solo diseño, nada
implementado), app/db.py como capa de compatibilidad, ia.esquema(), .gitignore (/datos/) ni la prueba de escritorio.
-->

### Seguridad

- `iniciar.py` escucha solo en esta computadora (127.0.0.1); `--red` lo abre a la red local (0.0.0.0), como ya hacía
  `obsex_pc.py`, que no cambia. Antes, `iniciar.py` quedaba abierto a la red siempre, y sin `PIN_REVISOR` ni inicio de
  sesión la bandeja quedaba a la vista de cualquiera en esa red (`iniciar.py`, commit `91fff6a`).
- La foto y el audio que manda el celular ya no eligen su nombre ni su tipo. La foto se reconoce por sus primeros bytes
  (JPG, PNG o WebP) y se guarda como `{id}.{extensión}` de una lista fija; si no es una imagen, el registro entra sin la
  foto. El audio toma un tipo de una lista fija (si no, `audio/webm`). Guardar y servir comprueban que el archivo quede
  dentro de su carpeta, y los dos se sirven con `X-Content-Type-Options: nosniff`. Hasta la 2.4.1, en Windows, un envío
  sin sesión podía escribir un archivo fuera de `datos/`, y una "foto" de tipo `text/html` se abría como página
  (`app/main.py`; `docs/ESTADO.md`, "Falla de seguridad corregida"; commit `03c8b26`).
- Quién firma una revisión: con inicio de sesión, el correo de la sesión, aunque el pedido diga otro nombre. Sin inicio de
  sesión, el nombre escrito queda como "Nombre (nombre declarado)". Antes se guardaba el nombre que mandaba el pedido
  (`app/main.py`, commit `de2e6ac`).
- PIN del revisor: solo se acepta en la cabecera `X-Pin`; en la dirección (`?pin=`) ya no sirve. Cinco PIN equivocados
  bloquean ese origen 30 segundos. `POST /api/acceso/pin` cambia el PIN por un pase de 2 horas en una cookie `HttpOnly`
  que no lo contiene, y la bandeja abre audio, foto y CSV con ese pase, sin poner el PIN en ninguna dirección
  (`app/main.py`, `app/acceso.py`, `static/revisor.js`, commit `de2e6ac`).
- El servidor responde 400 a un pedido cuyo Host no sea esta computadora, una IP (la de la red local con `--red`),
  `*.trycloudflare.com` o el de `URL_PUBLICA`, contra el "DNS rebinding". Sin verificar con un túnel real (`app/main.py`,
  commit `de2e6ac`).
- Exportación CSV: una celda que empieza con `=`, `+`, `-`, `@`, tabulación o retorno lleva un apóstrofo adelante, para
  que la planilla no la tome como fórmula (`app/main.py`, commit `de2e6ac`).

### Agregado

- **Flota:** página `/flota.html` para vehículos por patente y modelo, con km, responsable, vencimientos de VTV/RTO, seguro y service, y "fuera de servicio"; el QR del vehículo abre el registro en el celular. Probado solo en modo de prueba.
- **Informes:** `/informe.html` arma informes del período, de un equipo o vehículo, de la flota, de los equipos y de un caso, para imprimir, guardar en PDF, copiar o abrir en el correo.
- Base de datos: migración `0002_flota` (solo agrega columnas a `equipos`; hace copia antes).

- "Registrar sin entrar" en el celular: con el inicio de sesión configurado, quien captura puede guardar y enviar sin
  entrar (regla 4); la bandeja sigue pidiendo sesión. Falta probarlo en un celular real (`static/acceso.js`, `static/app.js`).

- Aviso **"Qué se envía y a quién"** en el celular (tarea T5), visible sin sesión y sin conexión: el relato, la foto y el
  equipo van al servidor de la empresa; el audio a ElevenLabs; el texto, la foto y los datos del equipo a Anthropic; el
  nombre del reportante no sale del servidor; la dirección pública pasa por Cloudflare; en modo de prueba no sale nada.
  Escrito contra el código; falta la revisión de un abogado (`static/index.html`, `obsex-v7`).
- Configuración y datos fuera del programa: `OBSEX_CONFIG` elige la carpeta del `.env` (además de `OBSEX_DATOS`, la de los
  datos), y `obsex.log` va a la carpeta de datos. Sin las variables, todo queda como antes. Probado en modo de prueba, no
  como servicio (`app/config.py`, commit `54b5773`).
- `python iniciar.py --host DIRECCIÓN` para escuchar solo en esa dirección, por ejemplo detrás de un proxy inverso; no se
  combina con `--red` (`iniciar.py`, commit `54b5773`).
- Avisos fijos en el celular, sin sesión y sin conexión: no usar el celular en áreas clasificadas salvo que sea un equipo
  certificado, no grabar manejando, y que ObseX no reemplaza los avisos obligatorios (ART, SRT, Secretaría de Energía,
  autoridad provincial). Falta la revisión de un abogado (`static/index.html`, commit `3c3c4c7`).
- Migraciones numeradas de la base, con copia previa en `datos/copias/` y comprobación de la copia: cada migración se aplica
  entera o no se aplica, y si falla ObseX no arranca y la base queda como estaba (`app/bd/`, commit `2a0195e`).
- Botón **Reintentar** en la bandeja del revisor para un registro que quedó "a mano" por una falla del servicio: vuelve a
  procesar el relato y el audio guardados (`POST /api/registros/{id}/reintentar`, solo el revisor). Si una persona ya revisó
  la ficha responde 409 y no la pisa; dos clics lanzan un solo proceso; si sale, suma los intentos y deja escrito por qué
  había fallado. Probado solo contra un servidor simulado y en modo de prueba (`app/main.py`, `static/revisor.js`, commit
  `bf3c6fc`).
- Tiempo de espera configurable para Claude y ElevenLabs: `ANTHROPIC_TIMEOUT_S` y `ELEVENLABS_TIMEOUT_S`, 90 s por defecto
  (`app/config.py`, commit `60655cc`).
- `GET /api/bandeja` trae también `sin_ordenar`: los registros que todavía no tienen fichas y no terminaron. La pantalla del
  revisor todavía no la muestra (`app/main.py`, commit `60655cc`).
- Celular: un registro o una respuesta a la repregunta que quedó en error dice "Requiere atención." con su botón
  (Reintentar, Reintentar respuesta), en un rótulo neutro que no usa el rojo de riesgo (`static/app.js`,
  `static/estilos.css`, commits `ed18886` y `ef65f30`).
- Archivo `VERSION` en la raíz como fuente única de la versión (hoy 2.4.1). `fuentes_lanzador/construir.sh` corre
  `comprobar_version.py` y no compila `ObseX.exe` si `lanzador.rc` no coincide (commit `91fff6a`).
- Para quien desarrolla: pruebas nuevas de configuración, migraciones y rutas, y la validación de un conjunto ficticio de
  evaluación para la IA proactiva; las pruebas ya no usan puertos fijos; `ruff` corre en GitHub Actions como informe, sin
  frenar (commits `54b5773`, `2a0195e`, `b34d81d`, `d5db1c1`, `9921314` y `68b9ea4`).
- Para quien desarrolla: `python -m tests` corre las pruebas automáticas, cada una con su instancia recién creada, en
  modo de prueba y sin leer las claves de `.env`; nunca corre `tests/prueba_claves.py`. Y `docs/PRUEBA_MANUAL.md`, con los
  casos para probar a mano en dispositivos reales (commits `0d43d0b` y `28eb710`).
- Para quien desarrolla: el orquestador saltea puertos ocupados y comprueba que el servidor que contesta sea su propia
  instancia (si no, falla en claro); lo común de las pruebas está en `tests/comun.py`. La integración continua corre
  `python -m tests` en Linux y en Windows, y guarda la salida si algo falla (`tests/__main__.py`,
  `.github/workflows/pruebas.yml`, commit `b89f475`).
- Para quien desarrolla: chequeos estáticos que corren en segundos y sin instalar nada (compilación, `node --check`, JSON,
  versión única, reglas 11 y 12, secretos, dependencias y peso de `static/`): `python herramientas/ci/todos.py` en la PC y
  `.github/workflows/estatico.yml` en Linux y Windows (commit `efa72d2`).

### Cambiado

- Pantalla de ingreso sin reloj ni fecha, con fondo fijo y tarjeta de vidrio.
- Aplicación de PC: barra lateral y cabeceras rediseñadas, más compactas; la bandeja tiene buscador y el paso a paso del caso.

- Aspecto: dos temas sólidos (sol por defecto; noche con el botón de tema de la cabecera, guardado en el equipo y aplicado sin conexión, `static/tema.js`), marca
  petróleo en lugar de naranja, lo tocable en el celular mide 56 px, el rojo se usa solo para riesgo a personas y la
  prioridad tiene forma además de color. Las pantallas de trabajo ya no tienen vidrio ni foto de fondo; la foto elegida en
  la PC se ve solo en la pantalla de ingreso. Falta verlo en celulares reales, con sol y guantes (`static/estilos.css`,
  commit `1eac93e`).
- "Quitar de la lista" en el celular pide confirmación si el registro o su respuesta no llegaron al servidor, y quita
  también la respuesta. En el cliente de `integraciones/v0`, quitar algo sin enviar exige `{ confirmado: true }`; el
  cliente suma los campos `requiereAtencion` y `sinEnviar` (`static/app.js`, `integraciones/v0/obsex-cliente.js`, commit
  `ed18886`).
- Aprobar o descartar una ficha de un registro que se está procesando responde 409 ("se está volviendo a ordenar")
  (`app/main.py`, commit `60655cc`).
- `/api/estado` informa la versión leída del archivo `VERSION`, en lugar de un número escrito en `app/main.py`
  (commit `de2e6ac`).
- Celular sin transcripción (modo de prueba sin clave de voz): abre en la vista de texto, la bajada invita a escribir y
  grabar queda como opción secundaria con el aviso de que la voz no se pasa a texto. La repregunta se contesta
  escribiendo. El último modo conocido se recuerda para abrir igual sin señal (`static/app.js`, commit `2256192`).
- Bandeja del revisor: si la observación abierta ya no está en el filtro elegido, el detalle muestra un estado vacío en
  lugar de quedar colgado. No se vacía con cambios sin guardar ni justo después de aprobar o descartar
  (`static/revisor.js`, commit `2256192`).
- Foco visible en todos los controles: anillo de 3 px con filo oscuro (`static/estilos.css`, commit `02594c3`).
- `obsex_pc.py` corre con el mismo Python las rutas de `OBSEX_CLOUDFLARED` y `OBSEX_NAVEGADOR` que terminan en `.py`, para
  usar los falsos de prueba en Windows (`tests/falsos/cloudflared.py` y `navegador.py`). Con `cloudflared`, Chrome o Edge
  reales no cambia nada (commit `036e69c`).

### Corregido

- Reintentar: el estado final y la historia de la falla anterior se guardan juntos; antes se podía ver el registro terminado
  sin esa historia (`app/main.py`, commit `7613358`).
- Un tiempo agotado, una conexión cortada, una página HTML en lugar de JSON (un proxy) o un JSON que no es un objeto, en
  la llamada a ElevenLabs o a Claude, dejaban el registro en "procesando" para siempre, sin fichas y por eso invisible en la
  bandeja. Ahora pasa a "a mano" con el motivo, y el proceso corre dentro de un guardián que nunca lo deja en "procesando"
  (`app/ia.py`, `app/main.py`, commit `60655cc`).
- Al arrancar, el servidor retoma lo que quedó en "recibido" o "procesando" (un corte de luz, la ventana cerrada), de a
  uno por vez. Antes nada lo retomaba (commit `60655cc`).
- Volver a ordenar un registro borraba todas sus fichas, también las que ya había revisado una persona. Ahora solo se
  reemplazan las pendientes, y dos respuestas simultáneas a la repregunta lanzan un solo reproceso (commit `60655cc`).
- Una foto de más de 8 MB rechazaba el registro entero; ahora el registro entra sin la foto, con `foto_descartada`
  (commit `60655cc`).
- Celular: un 404 al consultar el estado dejaba "Se está ordenando…" para siempre; ahora el registro se reenvía una vez
  (el envío es idempotente) y, si sigue sin aparecer, queda en error a la vista. Una respuesta a la repregunta rechazada ya no
  dice "se envía cuando haya conexión" (`static/app.js`, commit `ed18886`).
- Celular: "Prefiero escribir" mientras se graba detiene el micrófono y conserva lo grabado (`static/app.js`, commit
  `ed18886`).
- Con `prefers-reduced-motion`, el botón que graba no late (`static/app.js`, `static/estilos.css`, commits `ed18886` y
  `ef65f30`).
- `fuentes_lanzador/lanzador.rc` declaraba la versión 2.3; ahora dice 2.4.1, como `app/main.py` (commit `91fff6a`).
- El resumen de la ficha en modo de prueba y el de "completar a mano" ya no se cortan a mitad de palabra: cortan en el
  último espacio y terminan en "…", dentro de los 90 caracteres del esquema. La primera oración ya no se parte en números
  como "2.5" ni en códigos como "P-101.A" (`app/ia.py`, commit `f69bfe8`).
- El paso activo del instructivo vuelve a verse sólido, con contraste 7,29:1 (antes 1,34:1) (`static/estilos.css`,
  commit `02594c3`).
- En la aplicación de PC, la barra Aprobar / Descartar / Imprimir es sólida (`static/estilos.css`, commit `02594c3`).
- La barra de peligro inmediato queda por encima de la pantalla de ingreso, y el ingreso empieza debajo de ella
  (`static/estilos.css`, commit `02594c3`).

## 2.4.1 - sin fecha de publicación registrada

La corrección se hizo después de la prueba con servicios reales del 9/12/2026 y entró al repositorio el 10/12/2026
(commit `b06a3ed`). Es la versión que declara `app/main.py` (`VERSION = "2.4.1"`).

### Corregido

- Estructura del relato con modelos de Claude que rechazan la herramienta obligatoria (`tool_choice`) con HTTP 400. Antes,
  el registro pasaba a "completar a mano"; ahora el pedido se repite sin obligar la herramienta, con la instrucción de
  usarla y más lugar para la respuesta. El servidor recuerda, por modelo y mientras está abierto, que no hay que obligarla,
  y acepta la ficha también si llega como texto (`app/ia.py`).

### Agregado

- Prueba automática de ese caso contra un servidor simulado que devuelve el mismo error
  (`tests/prueba_modelo_sin_forzar.py`).

**Sin verificar:** la corrección no se confirmó todavía con la API real de Claude, y el paquete de Windows con la 2.4.1 no
se probó en Windows (`docs/ESTADO.md`, "Lo que falló y cómo quedó" y "Sin verificar"). El lanzador de esta versión declaraba la 2.3
(`fuentes_lanzador/lanzador.rc`); se corrigió después (ver "Sin publicar").

## 2.4 - sin fecha registrada

Base de la 2.4.1. `docs/ESTADO.md` ("Versión") la resume así; no hay más detalle registrado de qué cambió respecto de
versiones anteriores, ni de esas versiones.

### Agregado

- Inicio de sesión con correo habilitado y contraseña ([guía, sección 14](docs/GUIA.md#14-inicio-de-sesión)).
- Foto de fondo elegible desde la aplicación de escritorio ([guía, sección 15](docs/GUIA.md#15-foto-de-fondo)).

### Cambiado

- Diseño de vidrio sobre foto.

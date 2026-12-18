# Guía técnica de ObseX

Esta guía cubre la instalación, la configuración, el uso de cada pantalla, el funcionamiento interno y los límites conocidos de ObseX. Para una presentación general del proyecto, ver el [README](../README.md).

## Contenido

1. [Requisitos e instalación](#1-requisitos-e-instalación)
2. [Configuración](#2-configuración)
3. [Uso desde el celular (https)](#3-uso-desde-el-celular-https)
4. [Códigos QR por equipo](#4-códigos-qr-por-equipo)
5. [Pantallas](#5-pantallas)
6. [Funcionamiento del servidor](#6-funcionamiento-del-servidor)
7. [Personalización](#7-personalización)
8. [Pruebas y estado de validación](#8-pruebas-y-estado-de-validación)
9. [Datos y privacidad](#9-datos-y-privacidad)
10. [Límites conocidos](#10-límites-conocidos)
11. [Solución de problemas](#11-solución-de-problemas)
12. [Aplicación de escritorio para Windows](#12-aplicación-de-escritorio-para-windows)
13. [Integración con interfaces externas (v0)](#13-integración-con-interfaces-externas-v0)
14. [Inicio de sesión](#14-inicio-de-sesión)
15. [Foto de fondo](#15-foto-de-fondo)

---

## 1. Requisitos e instalación

- Python 3.10 o superior.
- Navegador moderno en el celular (Chrome en Android, Safari en iPhone).

```bash
pip install -r requirements.txt
cp .env.example .env        # en Windows: copy .env.example .env
python iniciar.py
```

| Pantalla | Dirección |
|---|---|
| Registro (celular) | `http://localhost:8000` |
| Revisor | `http://localhost:8000/revisor.html` |
| Equipos y hoja de QR | `http://localhost:8000/equipos.html` |
| Flota (vehículos por patente) | `http://localhost:8000/flota.html` |
| Informes para imprimir o enviar | `http://localhost:8000/informe.html` |

Opciones de `iniciar.py`:

| Opción | Efecto |
|---|---|
| `--puerto N` | Puerto del servidor (por defecto, 8000). |
| `--red` | Acepta conexiones de la red local (escucha en 0.0.0.0). Sin esta opción, el servidor escucha solo en esta computadora (127.0.0.1). Sin `PIN_REVISOR` ni inicio de sesión, con `--red` la bandeja queda abierta para cualquiera en esa red: definí uno de los dos antes. |
| `--host DIRECCIÓN` | Escucha solo en esa dirección (por ejemplo, la que usa un proxy inverso). No se combina con `--red`. La opción es de `iniciar.py`; `obsex_pc.py` no la tiene. |
| `--limpiar` | Borra **toda la carpeta de datos** antes de arrancar: base, audios, fotos, equipos agregados, copias de la base, contraseña del inicio de sesión y foto de fondo. Útil para empezar una presentación desde cero. |

### Modo de prueba

Si no hay claves configuradas, la aplicación funciona en **modo de prueba** y lo indica en pantalla (aviso amarillo y etiqueta "simulado" en cada registro). En este modo:

- La estructuración del relato se hace con reglas por palabras clave, no con un modelo de lenguaje.
- El audio no se transcribe: la pantalla de captura abre en la vista de texto y grabar queda como opción secundaria, con el aviso de que la voz no se pasa a texto. La repregunta también se contesta escribiendo.

Sirve para recorrer el flujo completo sin depender de servicios externos.

## 2. Configuración

La configuración se lee de un archivo `.env` (modelo: `.env.example`). Por defecto está en la raíz del proyecto, y los datos van a `datos/`, también en la raíz. Dos variables del sistema, que se definen antes de arrancar (no dentro del `.env`), permiten sacarlos de la carpeta del programa:

| Variable del sistema | Qué elige |
|---|---|
| `OBSEX_CONFIG` | La carpeta donde está el `.env`. Si la aplicación de escritorio arranca y no lo encuentra, lo crea ahí copiando `.env.example`. |
| `OBSEX_DATOS` | La carpeta de la base, los audios, las fotos, las copias de la base y el registro `obsex.log`. |

```powershell
$env:OBSEX_CONFIG = "C:\ObseX-config"
$env:OBSEX_DATOS = "C:\ObseX-datos"
python iniciar.py
```

Sin esas variables todo queda como antes. Sirven, por ejemplo, para dejar el programa de solo lectura; ObseX todavía no trae un instalador ni un servicio que las fije. Probado en modo de prueba (`tests/prueba_config.py`), no como servicio de Windows o Linux ni con carpetas sin permiso de escritura.

| Variable | Obligatoria | Descripción |
|---|---|---|
| `ANTHROPIC_API_KEY` | Para IA real | Clave de la API de Anthropic (consola de Anthropic). Se factura aparte de Claude.ai. |
| `ANTHROPIC_MODEL` | No | Modelo a usar. Por defecto `claude-sonnet-5-5`. Si la latencia es alta, `claude-haiku-5-5` es más rápido. |
| `ELEVENLABS_API_KEY` | Para voz | Clave de ElevenLabs para transcripción de audio. |
| `ELEVENLABS_STT_MODEL` | No | Modelo de transcripción. Por defecto `scribe_v3`. |
| `ELEVENLABS_STT_LANG` | No | Idioma de transcripción. Por defecto `spa`. |
| `ANTHROPIC_TIMEOUT_S` | No | Segundos que se espera la respuesta de Claude antes de cortar (cada intento). Por defecto 90; vale un número entre 1 y 600, y cualquier otro valor deja los 90. |
| `ELEVENLABS_TIMEOUT_S` | No | Lo mismo para la transcripción. Por defecto 90. |
| `USUARIOS` | No | Correos habilitados para iniciar sesión, con el formato `correo\|Nombre\|rol` separados por coma. Roles: `operador` o `revisor`. Vacío: valen los dos de ejemplo (`martin@obsex.demo`, operador, y `hse@obsex.demo`, revisor). Ver sección 14. |
| `PIN_REVISOR` | No | PIN de acceso al panel del revisor y a la edición de equipos cuando no se usa el inicio de sesión. Desde la propia computadora no se pide. Si queda vacío, la aplicación de escritorio (`obsex_pc.py`) genera uno al arrancar (sección 12); con `iniciar.py` el panel queda abierto, y con `iniciar.py --red`, abierto para cualquiera en la red local. Desde otro equipo, el PIN viaja en la cabecera `X-Pin`, nunca en la dirección (sección 9). |
| `URL_PUBLICA` | No | Dirección https pública de la aplicación (por ejemplo, la de un túnel). La usa la hoja de QR, y su nombre es uno de los que acepta el servidor (sección 9). |
| `MODO` | No | `simulado` fuerza el modo de prueba aunque haya claves. |
| `ORIGENES_PERMITIDOS` | No | Direcciones autorizadas a llamar a la API desde otra página (CORS), separadas por coma. Vacío permite cualquiera; para un despliegue real conviene limitarlo. |

Las claves se guardan solo en el servidor. El celular nunca tiene acceso a ellas.

Para verificar las claves:

```bash
python tests/prueba_claves.py                    # prueba ambas claves e informa la latencia
python tests/prueba_claves.py grabacion.webm     # además transcribe un audio de ejemplo
```

### La base de datos y las actualizaciones

La base es `obsex.db`, en la carpeta de datos. Cada cambio de su estructura es una **migración numerada**, que se aplica sola al arrancar:

- Si la base ya tiene datos y hay una migración pendiente, antes se guarda una copia en `copias/`, dentro de la carpeta de datos (`obsex-AAAAMMDD-HHMMSS-vX-a-vY.db`), y se comprueba que la copia esté sana. La primera vez que se arranca esta versión sobre una base anterior (de la 2.4.1, o una que ya tenía la migración 1) se hace esa copia. La copia es **solo de la base**: los audios y las fotos no se copian.
- Cada migración se aplica entera o no se aplica: si falla, la base queda como estaba.
- Si la base la creó una versión más nueva de ObseX, se abre solo si los cambios que esta no conoce son agregados; si no, no arranca y pide instalar la versión que la creó.

**Si una migración falla, ObseX no arranca.** El error dice el número y el nombre de la migración: se ve en la consola o, si se abrió con `ObseX.exe`, en `obsex.log`. No borres nada ni uses `--limpiar` (borra también las copias): la base quedó como estaba. Si el error dice que no se pudo hacer la copia, revisá que haya espacio en disco y permiso para escribir en la carpeta de datos, y volvé a arrancar. Si no, guardá el mensaje y consultá a quien mantiene ObseX. Para volver a una copia: con ObseX cerrado, poné la copia en lugar de `obsex.db` y borrá `obsex.db-wal` y `obsex.db-shm` si existen.

## 3. Uso desde el celular (https)

Para grabar con el micrófono y funcionar sin conexión, el navegador exige que la página se abra por **https**.

**Túnel con `cloudflared` (recomendado; funciona en iPhone y Android).**

```bash
# Instalación: Windows → winget install --id Cloudflare.cloudflared · Mac → brew install cloudflared
cloudflared tunnel --url http://localhost:8000
```

Abrir en el celular la dirección `https://….trycloudflare.com` que muestra el comando.

**Android en la misma red, sin túnel.** En Chrome del celular, abrir `chrome://flags/#unsafely-treat-insecure-origin-as-secure`, agregar `http://IP-DE-LA-COMPUTADORA:8000`, activar la opción y reiniciar Chrome. El servidor tiene que arrancar con `python iniciar.py --red`, que además muestra esa IP; sin `--red` solo acepta conexiones de la propia computadora.

Para un despliegue estable conviene un servidor con dominio propio y certificado https.

## 4. Códigos QR por equipo

1. Abrir `/equipos.html` desde la dirección pública (o completar el campo de dirección de esa página, o `URL_PUBLICA` en `.env`). La página avisa si la dirección no es accesible desde un celular.
2. Usar **Imprimir hoja de QR**. Cada etiqueta lleva el código QR y el nombre del equipo.
3. Al escanear el QR con la cámara del celular se abre ObseX con el equipo ya seleccionado. No hace falta una aplicación lectora de QR.

> **Importante:** cada QR contiene la dirección pública de la aplicación. Con `cloudflared` en modo rápido, la dirección cambia cada vez que se reinicia el túnel y los QR impresos dejan de funcionar. Imprimir los QR una vez fijada la dirección definitiva.

**Uso sin señal.** Basta con abrir la aplicación una vez con conexión en cada celular: se guarda la lista de equipos y se instala el service worker. Desde ese momento, sin conexión, el QR abre la aplicación, reconoce el equipo y permite registrar.

**iPhone.** La aplicación instalada en la pantalla de inicio y Safari guardan sus datos por separado. Para escanear QR, usar siempre Safari.

Los equipos incluidos son datos de ejemplo. Se agregan o corrigen desde la misma página (pide el PIN si está configurado).

Los vehículos funcionan igual desde `/flota.html`: el código es la patente (se guarda sin espacios ni puntos, en mayúsculas) y el QR se pega en el vehículo, por ejemplo en el parabrisas o la puerta.

## 5. Pantallas

### Registro (`/` y `/e/CÓDIGO`)

- Grabación de voz (hasta 90 s), con alternativa de escritura si el micrófono no está disponible.
- Foto opcional, reducida a 1280 px antes de enviarse.
- Equipo y nombre de quien registra, ambos opcionales.
- Todo se guarda primero en el celular (IndexedDB) y se envía cuando hay conexión. Cada registro tiene un identificador único, por lo que los reintentos nunca generan duplicados. Se reintenta al volver la conexión, al abrir la aplicación, con el botón de envío y periódicamente.
- Tras el envío se muestra el estado, la prioridad sugerida, el aviso **Avisar ya** si hay peligro inmediato y la repregunta, que se responde por voz o por escrito (solo por escrito si no hay transcripción, como en el modo de prueba sin clave de voz).
- Un registro o una respuesta a la repregunta que quedó en error dice **Requiere atención.** con su botón (Reintentar, Reintentar respuesta).
- Si el servidor responde que no tiene un registro ya enviado (404), el celular lo reenvía una vez; si sigue sin aparecer, queda en error a la vista.
- **Quitar de la lista** pide confirmación si el registro o su respuesta todavía no llegaron al servidor, porque se perderían.
- **Prefiero escribir** mientras se graba detiene el micrófono y conserva lo grabado.
- Con la preferencia del sistema de reducir el movimiento (`prefers-reduced-motion`), el botón que graba no late.

La pantalla del celular muestra además, sin sesión y sin conexión:

- la barra de peligro inmediato y, junto a ella, que ObseX no reemplaza los avisos obligatorios (ART, SRT, Secretaría de Energía, autoridad provincial);
- dos avisos fijos: no usar el celular en áreas clasificadas salvo que sea un equipo certificado, y no grabar manejando;
- plegado, **"Qué se envía y a quién"** (sección 9).

Estos textos **todavía no los revisó un abogado** (tarea T5 y los avisos de campo).

Con un equipo seleccionado (por QR o desde la lista) hay tres pestañas:

| Pestaña | Contenido |
|---|---|
| **Registrar** | El registro queda asociado al equipo, y la ubicación se toma del equipo. Si el modelo deja el lugar vacío, el servidor lo completa. |
| **Informe** | Condiciones registradas en el equipo (abiertas, en revisión y resueltas), sin nombres de personas. Sin conexión, muestra la última versión consultada. |
| **Instructivo** | Modelo 3D tipo holograma de una bomba, con cinco puntos de inspección numerados y una explicación de su funcionamiento. Al tocar un punto se resalta la parte correspondiente. Los equipos que no son bombas muestran solo la lista de puntos de inspección. |

### Revisor (`/revisor.html`)

- Bandeja ordenada por urgencia y prioridad (urgentes, alta, media, baja), con el equipo de cada registro.
- Todos los campos son editables. Los marcados **inferido por la IA** no fueron dichos explícitamente sino deducidos; los faltantes se muestran en rojo.
- Aprobar sin cambios deja el registro como "aprobada"; con cambios, como "corregida". Un registro aprobado se puede **marcar como resuelto** y reabrir.
- **Quién firma la revisión:** con el inicio de sesión activado, el correo de la sesión; lo que diga el pedido no cuenta. Sin inicio de sesión, el nombre que se escribe en la bandeja queda guardado como "Nombre (nombre declarado)", porque nadie lo comprobó.
- Un registro que quedó **"a mano" por una falla del servicio** muestra el botón **Reintentar** en el "Aviso del sistema": vuelve a procesar el relato y el audio guardados. Mientras trabaja dice "Reintentando…" y no se puede volver a apretar; si sale, abre la ficha nueva; si vuelve a fallar, muestra el motivo y deja intentarlo de nuevo. El botón no aparece si una persona ya revisó esa ficha.
- Si la observación abierta deja de estar en el filtro elegido, el detalle se vacía y lo avisa. No se vacía si hay cambios sin guardar ni justo después de aprobar o descartar.
- Buscador por texto, lugar o equipo arriba de la lista.
- Exportación a CSV (separado por `;`) y **Informe del caso**, que abre la ficha en `/informe.html` para imprimirla, guardarla como PDF, copiarla o mandarla por correo (ver Informes). En el CSV, una celda que empieza con `=`, `+`, `-`, `@`, tabulación o retorno lleva un apóstrofo adelante, para que la planilla no la tome como una fórmula.

### Equipos (`/equipos.html`) y Flota (`/flota.html`)

Las dos páginas son la misma pantalla con otra clase de activo (`body[data-clase]`, `static/equipos.js`):

- Indicadores arriba: cantidad, con condiciones abiertas, fuera de servicio y, en flota, con vencimientos vencidos o próximos.
- Tabla con buscador. En flota: patente, vehículo, base, km, vencimientos (VTV/RTO, seguro y próximo service), situación y condiciones abiertas. Un vencimiento a menos de 30 días se marca "pronto"; uno pasado, "vencido".
- **Situación:** "Fuera de servicio" lo decide una persona en la ficha (el celular lo muestra al escanear el QR, pero igual deja registrar); "Con novedades" si hay condiciones abiertas o vencimientos; si no, "Operativo".
- Panel lateral para agregar, editar o **dar de baja** un activo. Dar de baja no borra los registros que lo nombran.
- Hoja de etiquetas QR al pie, siempre a la vista, y **Imprimir hoja de QR**.
- Sin sesión de revisor la página usa la lista pública (`/api/equipos`), sin responsable, km ni vencimientos.

### Informes (`/informe.html`)

Cada informe se arma en pantalla con formato de hoja A4: encabezado con número y fecha de emisión, datos, tabla, firmas y pie. Tipos:

| Tipo | Qué junta |
|---|---|
| Resumen del período | Condiciones entre dos fechas, por estado, con totales por prioridad y por tipo. |
| Equipo o vehículo | Datos del activo, vencimientos y su historial de condiciones. |
| Flota / Equipos | Situación de todos los activos de esa clase, vencimientos y fuera de servicio. |
| Un caso | La ficha completa de una observación: datos, relato, foto, revisión (qué corrigió la persona respecto de lo que propuso la IA) y firmas. Se abre con **Informe del caso** desde la bandeja. |

- **Imprimir o guardar PDF** abre el diálogo de impresión ("Guardar como PDF" para adjuntarlo).
- **Enviar por correo** abre el programa de correo de la computadora con el asunto y el texto del informe (recortado a 1500 caracteres por el límite de los enlaces `mailto:`). ObseX no envía correos por su cuenta.
- **Copiar texto** copia el informe como texto plano.
- Lo que salió del modo de prueba lleva el rótulo "Simulado" también en la hoja impresa (regla 1).

## 6. Funcionamiento del servidor

1. Recibe el registro y guarda audio y foto en `datos/`. El nombre de cada archivo es siempre `{id}.{extensión}`, con la extensión sacada de una lista fija: la foto se reconoce por sus primeros bytes (JPG, PNG o WebP) y el audio por su tipo, que si no figura en la lista queda como `audio/webm`. Si la foto no es una de esas tres o pasa de 8 MB, el registro entra igual sin la foto y la respuesta lo indica con `"foto_descartada": true` (rechazarlo haría que el celular lo descarte entero). Un audio de más de 25 MB sí da 413.
2. Transcribe el audio con ElevenLabs. Si el modelo de transcripción configurado responde HTTP 422, prueba una vez con `scribe_v2`.
3. Estructura el relato con Claude usando una herramienta definida por el esquema de `prompts/esquema_respuesta.json`, que se pide como obligatoria (`tool_choice`). Si el modelo rechaza la herramienta obligatoria con HTTP 400, el pedido se repite sin obligarla, con la instrucción de usarla y más lugar para la respuesta; el servidor lo recuerda por modelo mientras está abierto y acepta la ficha también si llega como texto. El código del equipo leído por QR se incluye al principio del mensaje.
4. Valida la respuesta contra el esquema. Si no cumple, reintenta una vez indicando el error.
5. Si la validación vuelve a fallar, o falla la transcripción, el registro queda marcado **"a mano"** con el motivo visible para el revisor. Nunca se inventa un resultado. Cuenta como falla todo lo que no sea una respuesta válida: error HTTP, sin conexión, tiempo agotado (`ANTHROPIC_TIMEOUT_S`, `ELEVENLABS_TIMEOUT_S`), conexión cortada, una página HTML en lugar de JSON (un proxy) o un JSON que no es un objeto. Además, el proceso corre dentro de un guardián: si algo falla fuera de lo previsto, el registro queda "a mano" con "Falla interna al procesar (…)" y nunca en "procesando". Si lo que falla es incorporar la respuesta a la repregunta, el registro vuelve a "listo" con sus fichas y el aviso, sin borrar nada.
6. **Reintentar** (`POST /api/registros/{id}/reintentar`, solo el revisor): vuelve a correr los pasos 2 a 5 con lo guardado. Solo actúa sobre un registro en "a mano" cuya observación nadie revisó; si una persona ya la aprobó, corrigió o descartó, responde 409 y no la pisa. Es idempotente: si el registro ya se está procesando o ya quedó listo, responde 200 con `"duplicado": true` y no lanza otro proceso. Si sale bien, conserva lo anterior: suma los intentos y deja en el aviso "Ordenada al reintentar. Antes había fallado: …". Sin clave de voz, un audio vuelve a quedar "a mano" con el mismo motivo.
7. **Al arrancar** se retoma lo que quedó en "recibido" o "procesando" (un corte de luz, la ventana cerrada a mitad de camino), **de a uno por vez** para no saturar los servicios. Si el registro tenía la respuesta a la repregunta, se incorpora esa respuesta; si no, se procesa entero.
8. **Lo que revisó una persona no se pisa** (regla 2): al volver a ordenar un registro solo se reemplazan las fichas pendientes; las aprobadas, corregidas o descartadas quedan. Mientras un registro se procesa, aprobar o descartar una de sus fichas responde 409 ("se está volviendo a ordenar"). La respuesta a la repregunta se reserva con una sola operación: de dos respuestas simultáneas, una lanza el reproceso y la otra recibe `"duplicado": true`.
9. **Nada invisible en la bandeja:** `GET /api/bandeja` trae, además de `items`, la lista `sin_ordenar` con los registros que todavía no tienen ninguna ficha y no terminaron (id, estado, hora, reportante, equipo, relato abreviado, error). Un relato sin novedad que terminó sin fichas no figura ahí. La pantalla del revisor todavía no la muestra (pendiente de frontend-campo).
10. **La base tiene versión** (migraciones numeradas, ADR 0010). Al arrancar, el servidor compara `PRAGMA user_version` con la lista de `app/bd/migraciones/` y aplica las que faltan, cada una entera o ninguna; la tabla `migraciones` anota cuál se aplicó y cuándo. Antes de migrar una base que ya tiene datos guarda una copia comprobada (`PRAGMA integrity_check`) en `datos/copias/obsex-AAAAMMDD-HHMMSS-vN-a-vM.db`; si la copia o una migración fallan, la base queda como estaba y el servidor no arranca, con el motivo en su salida. La primera vez que una instalación 2.4.x arranca con esta versión pasa de la versión 0 a la 2: hace la copia, la 1 crea la tabla `migraciones` y la 2 (`flota`) solo agrega columnas a `equipos` (clase, marca, modelo, año, km, responsable, vencimientos de VTV/RTO, seguro y service, y fuera de servicio), que admiten NULL; por eso una versión anterior puede seguir abriendo la base. Si la base la migró una versión más nueva de ObseX, arranca solo si lo que no conoce son migraciones que únicamente agregan (con un aviso); si no, no arranca y lo explica, sin tocar la base. Las copias no se borran solas.

Componentes en `app/`:

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Arma la aplicación: base, arranque (retomar lo pendiente), CORS, control del `Host`, caché, el manejador de `Rechazo`, los routers de `rutas/` y el servicio de archivos estáticos, en ese orden. No tiene rutas propias. |
| `rutas/` | Las rutas HTTP, una por área: `celular.py`, `acceso.py` (inicio de sesión), `equipos.py`, `revision.py` (bandeja, revisión, Reintentar, audio, foto y CSV), `pc.py` (aplicación de PC, solo desde esta computadora) y `paginas.py` (`/revisor`, `/e/{código}`, `/portada.jpg`). `dependencias.py` tiene lo que comparten: `Host`, origen del pedido, sesión, `exigir_revisor` y `solo_local`. Leen y escriben por `servicios/`, nunca por `bd/`. |
| `servicios/` | La lógica, sin FastAPI: `procesamiento.py` (transcribir, ordenar, "a mano", Reintentar, retomar), `registros.py`, `revision.py`, `equipos.py`, `exportar.py` (CSV), `archivos.py` (tipos y archivos en `datos/`, foto de fondo) y `errores.py` (`Rechazo`, que `main.py` convierte en la respuesta HTTP). |
| `ia.py` | Transcripción, llamada al modelo, reintentos y modo simulado. |
| `bd/` | Base SQLite: conexión (`conexion.py`), migraciones numeradas y copia previa (`esquema.py`, `migraciones/`) y las consultas de cada tabla (`registros.py`, `observaciones.py`, `equipos.py`, con los equipos de ejemplo). |
| `validar.py` | Validación de la salida del modelo contra el esquema JSON. |
| `config.py` | Lectura de `.env`, modos, tiempos de espera y carpetas de datos. |
| `acceso.py` | Correos habilitados, contraseña (PBKDF2), sesiones en memoria y bloqueo por intentos. |
| `pc.py` | Estado que comparte el servidor con la aplicación de escritorio (túnel, PIN generado). |

## 7. Personalización

- **Temas:** dos, sólidos y sin foto detrás de las pantallas de trabajo. **Sol** (claro de alto contraste) es el que abre por defecto. **Noche** (oscuro, `<html data-tema="noche">`) se elige con el botón de tema de la cabecera (celular, bandeja, equipos, flota e informes); la elección queda en ese equipo (`localStorage`, clave `obsex.tema`) y se aplica antes de pintar, también sin conexión (`static/tema.js`). La ventana de PC acompaña el tema elegido. Marca petróleo (`#0e5c68`; en noche, `#63b9c6`). En el celular, lo tocable mide 56 px; en la bandeja de escritorio, 48 px. El rojo se reserva para riesgo a personas y la prioridad tiene forma además de color.
- **Diseño:** tipografía Plus Jakarta Sans, incluida en `static/fonts/` para funcionar sin conexión. Colores y medidas en las variables del bloque `:root` de `static/estilos.css` (marca `--marca`, fondo `--fondo`, texto `--texto`). Íconos en `static/icons/` (`icon-192.png`, `icon-512.png` y `obsex.ico` para Windows); nombre y colores de la aplicación instalable en `static/manifest.webmanifest`. Los colores del holograma también salen de esas variables (`--holo-fondo`, `--holo-rotulo`, `--ambar-400`, `--ambar-950`, `--gris-0`), que `static/holograma.js` lee al dibujar.
- **Portada:** la pantalla de ingreso usa el dibujo `static/fondo-acceso.svg`. Para usar una foto propia, guardarla como `static/portada.jpg` (con derechos de uso) o elegirla en la aplicación de PC: queda como fondo fijo de la pantalla de ingreso, bajo un velo y detrás de la tarjeta de vidrio (sección 15).
- **Textos:** `static/index.html`, `static/app.js`, `static/revisor.js`, `static/equipos.html`, `static/flota.html`, `static/equipos.js` (equipos y flota), `static/informe.html`, `static/informe.js` y `static/pc.html` con `static/pc.js` (aplicación de PC).
- **Instructivo:** pasos, textos y modelo en `static/holograma.js` (`INSTRUCTIVOS`). El modelo se arma con cilindros, anillos y cajas; para otro tipo de equipo hay que escribir su función de modelo.
- **Comportamiento de la IA:** `prompts/sistema_estructurar.md` y `prompts/esquema_respuesta.json`. Si cambia el esquema, actualizar también `CAMPOS` en `static/revisor.js`, `COLUMNAS` y el armado del CSV en `app/servicios/exportar.py`, y `observacion_manual` en `app/ia.py`.

Los criterios de prioridad y el contenido del instructivo son ejemplos definidos por el equipo de ObseX. No constituyen una norma ni un procedimiento; en una implementación real los define cada operadora.

## 8. Pruebas y estado de validación

El proyecto incluye catorce conjuntos de pruebas automáticas (`python -m tests --lista` los muestra). Los catorce se ejecutan en GitHub Actions con cada cambio, en Linux y en Windows (`.github/workflows/pruebas.yml`, con `python -m tests --registros` apuntando a la carpeta temporal del runner: fuera del proyecto, porque `prueba_config` comprueba que la raíz no cambie). Si algo falla, esa salida queda guardada como artefacto de la ejecución. Todas corren en modo de prueba, sin llamar a los servicios reales.

La forma más simple de correrlas es el orquestador, que levanta cada prueba con su propia instancia recién creada, en puertos libres desde 8600, con datos temporales, `MODO=simulado` y las claves de `.env` neutralizadas, y apaga todo al terminar aunque algo falle. Los servidores falsos y las instancias que arrancan las pruebas toman puertos que elige el sistema. Saltea los puertos ocupados y comprueba, con una huella en la carpeta de datos, que el servidor que contesta sea la instancia que levantó; si no, la prueba falla diciendo que ese puerto lo atiende otro servidor (`--puerto-inicial` cambia desde dónde busca). Si el orquestador falla con una prueba, esa queda como ERROR y siguen las demás. Lo que se repite entre pruebas (chequeo con contador, esperas por sondeo, resumen final) está en `tests/comun.py`. Nunca corre `tests/prueba_claves.py`.

```bash
python -m tests                      # las catorce
python -m tests api navegador        # solo esas (python -m tests --lista muestra los nombres)
python -m tests --registros salida/  # deja ahí la salida de cada prueba y de cada servidor
```

Cada una también se puede correr sola:

```bash
python iniciar.py                                          # en otra terminal
python tests/prueba_api.py http://localhost:8000           # API (88 chequeos)
python tests/prueba_llamadas_externas.py                   # integraciones contra servidores simulados (49 chequeos)
python tests/prueba_modelo_sin_forzar.py                   # modelo que rechaza la herramienta obligatoria (8 chequeos)
python tests/prueba_ia_simulada.py                         # modo de prueba de app/ia.py, sin servidor (46 chequeos)
python tests/prueba_navegador.py http://localhost:8000     # interfaz en Chromium (118 chequeos)
python tests/prueba_config.py                              # dónde quedan .env, datos y registro, sin servidor (8 chequeos)
python tests/prueba_migraciones.py                         # migraciones y copia previa, sin servidor (43 chequeos)
python tests/prueba_rutas.py                               # las rutas de app/rutas y lo que arma app/main.py, sin servidor (13 chequeos)
python tests/datos/ia_proactiva/validar_conjunto.py        # conjunto de evaluación de la IA proactiva (66 chequeos)
python tests/datos/campo/validar_conjunto.py               # conjunto de la expansión de campo y casos del modo de prueba, sin servidor
python tests/falsos/probar_webhook.py                      # verificador de firma de referencia y receptor falso de webhooks, solo 127.0.0.1
```

La prueba de inicio de sesión necesita una instalación nueva, sin contraseña definida, abierta con la aplicación de escritorio:

```bash
python obsex_pc.py --sin-tunel                             # en otra terminal, con una carpeta de datos vacía
python tests/prueba_acceso.py http://127.0.0.1:8000        # inicio de sesión y PIN (73 chequeos)
```

La ventana de la aplicación de escritorio y el cliente para interfaces externas tienen cada uno su prueba, con su propia instancia (los comandos completos están en la cabecera de cada archivo):

```bash
python tests/prueba_escritorio.py http://127.0.0.1:8040                          # aplicación de escritorio (21 chequeos)
python tests/prueba_cliente_v0.py http://127.0.0.1:8050 http://127.0.0.1:8000    # cliente desde otro origen (13 chequeos)
```

Para las pruebas de interfaz: `pip install -r requirements-dev.txt` y `playwright install chromium`.

**Chequeos estáticos.** Antes de la suite hay chequeos que tardan segundos, sin servidores ni navegador: que el Python compile, que el JavaScript se pueda leer (`node --check`), que los JSON de `prompts/` y `docs/contratos/` sean válidos, que la versión sea una sola (`VERSION` y `lanzador.rc`), la regla 12 (lista y versión del service worker), la regla 11 (colores fuera de `:root`; hoy no queda ninguna excepción en `herramientas/ci/excepciones_regla_11.py`), secretos versionados, dependencias de ejecución (regla 8) y el peso de `static/`. En la PC se corren todos con:

```bash
python herramientas/ci/todos.py
```

En GitHub Actions los corre `.github/workflows/estatico.yml`, en Linux y Windows con Python 3.10 y 3.14. Solo usan la biblioteca estándar y el Node que trae el equipo de GitHub: no instalan nada. Además, en GitHub (no en `todos.py`) un trabajo aparte instala `ruff` y lista hallazgos de Python (reglas F y E722) sin frenar el resultado, hasta que termine la partición de `app/main.py`.

| Conjunto | Qué cubre |
|---|---|
| API | Alta sin duplicados, urgencias, audio sin clave, Reintentar (aceptado, idempotente, 404, vuelve a fallar sin clave), foto de 9 MB que entra sin la foto, dos respuestas simultáneas a la repregunta (una sola se acepta), y con una instancia propia: aprobar o descartar en 'procesando' da 409, registros 'sin ordenar' en la bandeja y retomar al reiniciar lo que quedó en 'recibido' o 'procesando' (también con la respuesta a la repregunta), bandeja, revisión, CSV, repregunta, equipos, informe por equipo, estado resuelto. Flota: la lista pública filtrada con `?clase=vehiculo` sin responsable, km ni vencimientos; alta de un vehículo con la patente normalizada, patente repetida que da 409, datos internos en `/api/activos?clase=vehiculo`, km con decimales o fecha que no es AAAA-MM-DD que dan 400, y baja con `DELETE /api/equipos/{código}` (404 si no existe). Versión en `/api/estado` igual a la de `VERSION` y del lanzador; un Host ajeno da 400 y se aceptan localhost, una IP y el túnel rápido; sin sesión, el revisor queda como "nombre declarado"; las celdas del CSV que parecen fórmulas llevan apóstrofo. |
| Integraciones | Pedidos a ElevenLabs y Claude contra servidores que imitan sus respuestas: cabeceras, multipart, herramienta obligatoria, envío de foto, equipo del QR, reintentos, pase a "a mano" y botón Reintentar: el servicio falla, vuelve y la ficha se recupera con un solo pedido; dos clics no duplican; una ficha ya revisada no se pisa. Respuestas raras (200 con HTML, JSON que es una lista, bloques que no son objetos, demora mayor que `ANTHROPIC_TIMEOUT_S` y lo mismo en la transcripción): el registro queda "a mano" con el motivo y Reintentar responde 202. Lectura de `ANTHROPIC_TIMEOUT_S` y `ELEVENLABS_TIMEOUT_S`. |
| Inicio de sesión | Definición de la contraseña solo desde la computadora, ingreso y rechazo, mensaje de error único, bloqueo por intentos, protección de la bandeja, Reintentar, audios, fotos, exportación y equipos, cierre de sesión y registro firmado con la persona de la sesión; la revisión queda firmada con el correo de la sesión aunque el pedido diga otro nombre. Sin inicio de sesión, el PIN: en la dirección (`?pin=`) no sirve, en la cabecera `X-Pin` sí; cinco equivocados dan 401 y el sexto queda bloqueado (429), solo para ese origen; el pase de la cookie no contiene el PIN y uno inventado no sirve; en la bandeja, la foto, el audio y el CSV abren con el pase, sin el PIN en la dirección. |
| Modo de prueba de `app/ia.py` | Resumen cortado por palabra sin pasar de 90 caracteres ni inventar texto (relatos cortos, largos, con una palabra muy larga y vacíos) y rótulo "simulado". |
| Modelo sin herramienta obligatoria | Modelo que responde HTTP 400 a `tool_choice`: segundo pedido sin obligar, recuerdo por modelo, ficha recibida como texto, respuesta cortada y modelo que sí la acepta. |
| Aplicación de escritorio | Con túnel y navegador de mentira (`tests/falsos/`: en bash para Linux y en Python, `cloudflared.py` y `navegador.py`, para Windows; `obsex_pc.py` corre con el mismo Python las rutas que terminan en `.py`): oferta de definir la contraseña, barra de estado, bandeja dentro de la ventana, hoja de QR con la dirección del túnel, sección Conexión, foto de fondo y apagado. |
| Cliente externo | `integraciones/v0/obsex-cliente.js` desde otro origen: CORS, cola sin conexión, envío único y repregunta. |
| Interfaz | Con micrófono simulado: corte de conexión, grabación, recarga sin conexión, QR sin conexión, reconexión con envío único, informe, holograma (dibujo, movimiento, resaltado y toque), hoja de QR verificada con un lector de QR real y botón Reintentar del revisor (visible solo en registros "a mano", estado de carga y error). Captura que abre en texto sin transcripción, detalle del revisor que se vacía al cambiar de filtro, "Quitar" con confirmación, "Requiere atención", reenvío ante un 404, micrófono que se apaga al pasar a escribir, botón sin latido con `prefers-reduced-motion`, y que el rótulo "simulado" y la barra de peligro siguen a la vista. Sin conexión ni sesión: los avisos de campo, el límite legal y "Qué se envía y a quién". |
| Configuración | Con `OBSEX_CONFIG` y `OBSEX_DATOS`, el `.env` se lee de una carpeta y la base y el registro quedan en la otra, sin crear archivos en la carpeta del programa; sin las variables, todo sigue en la raíz. |
| Migraciones | Numeradas, con copia previa, todo o nada, base creada por una versión más nueva y bajada de las que solo agregan. |
| Rutas | `app.routes`, los middlewares y su orden no cambian al partir `app/main.py`. |
| Conjunto de evaluación | El conjunto ficticio para la IA proactiva (que todavía no existe en el código) es consistente: ids, referencias, etiquetas, patrones y sin datos reales. |
| Conjunto de campo | El conjunto ficticio de la expansión de campo contra los contratos de `docs/contratos/` y contra sí mismo (servidor de referencia del ADR 0025), y los casos de `modo_prueba.json` contra `app/ia.py`: los marcados pendientes se muestran como PEND y no cuentan. |
| Webhook | El verificador de firma de referencia contra sus vectores y el receptor falso. No toca `app/` ni sale de 127.0.0.1. |

**Pendiente de validar en condiciones reales:**

- La ficha ordenada por Claude con claves reales. El 9/12/2026, en una instalación real, ElevenLabs devolvió la transcripción, pero Claude rechazó el pedido con herramienta obligatoria; la corrección (2.4.1) solo se probó contra un servidor simulado. Ver `docs/ESTADO.md`.
- Cumplimiento por parte del modelo de la regla del equipo leído por QR (si no la cumple, el servidor completa la ubicación igualmente).
- Dispositivos físicos (iPhone/Safari y Android), escaneo de QR impresos, `cloudflared`, redes inestables y uso concurrente.
- Rendimiento del holograma en celulares de gama baja.
- Aplicación de escritorio: el 9/12/2026 se verificó en un Windows real el arranque de `ObseX.exe`, la ventana y el túnel de `cloudflared`. Falta repetirlo con la versión 2.4.1 y revisar el aviso de Windows al abrir un programa sin firma.
- Interfaz de v0 dentro de un proyecto real de Next.js o publicada en Vercel (el cliente se probó desde otro origen contra el servidor).

## 9. Datos y privacidad

- **Datos que ingresan:** audio, foto, texto del relato, código del equipo y nombre opcional de quien registra.
- **Aviso en el celular:** el apartado "Qué se envía y a quién" dice lo que hace el código: el relato, la foto y el equipo van al servidor de la empresa; el audio, a ElevenLabs; el texto, la foto y los datos del equipo, a Anthropic; el nombre de quien registra no sale del servidor; si se usa la dirección pública, la conexión pasa por Cloudflare; en modo de prueba no sale nada. Falta la revisión de un abogado: si cambia lo que se envía, hay que cambiar el texto.
- **Terceros:** el audio se envía a ElevenLabs para su transcripción; el texto y la foto, a la API de Anthropic (Claude). Las condiciones de retención y uso de datos de cada proveedor deben revisarse y acordarse con la organización antes de un piloto.
- **Almacenamiento:** `datos/` (base SQLite, audios y fotos), sin cifrar.
- **Archivos recibidos:** el nombre y el tipo de la foto y del audio no salen de lo que manda el celular (ver sección 6), y el servidor comprueba que cada archivo quede dentro de `datos/fotos` o `datos/audios`. Al servirlos, la foto lleva el tipo que indican sus bytes, el audio uno de la lista fija, y ambos la cabecera `X-Content-Type-Options: nosniff`, para que el navegador no los interprete como otra cosa (por ejemplo, una página).
- **Acceso:** con el inicio de sesión activado (sección 14), la bandeja, los audios, las fotos, la exportación, el alta, la corrección y la baja de equipos y vehículos, y su estado completo (`/api/activos`: responsable, km y vencimientos) piden una sesión de revisor; sin activarlo, el panel se protege con `PIN_REVISOR`. El PIN se acepta solo en la cabecera `X-Pin`: en la dirección (`?pin=`) no sirve, para que no quede en el historial ni en los registros de un proxy. Cinco PIN equivocados seguidos bloquean ese origen 30 segundos (el sexto ya no se compara). Para abrir audio, foto y CSV, la bandeja cambia el PIN por un pase de 2 horas (`POST /api/acceso/pin`) que queda en una cookie `HttpOnly` y no contiene el PIN; los pases viven en memoria y se pierden al cerrar ObseX. La captura no requiere inicio de sesión, y el informe de un equipo es visible para quien tenga su QR o su dirección (muestra resumen, prioridad, estado y fecha; no muestra nombres, audio ni fotos).
- **Nombre del servidor (Host):** el servidor responde 400 a un pedido cuyo Host no sea esta computadora, una IP (como la de la red local con `--red`), `*.trycloudflare.com` (el túnel rápido) o el de `URL_PUBLICA`. Corta los ataques de "DNS rebinding" contra la computadora. Si se publica con otro nombre, hay que ponerlo en `URL_PUBLICA`. Con un túnel real todavía no se verificó.

Para un piloto en una organización se recomienda agregar autenticación por usuario o por dispositivo y cifrado de los datos almacenados.

## 10. Límites conocidos

- Se admite una sola respuesta a la repregunta por registro, y solo antes de que el revisor lo modifique.
- Un relato con más de 4 condiciones se limita a las primeras 4.
- El envío ocurre con la aplicación abierta (Safari no admite envío en segundo plano).
- Un QR con un código que no figura en la lista permite registrar igual; el revisor lo ve como "no figura en la lista de equipos".
- El escaneo se hace con la cámara del celular; la aplicación no incluye un lector de QR propio.
- El inicio de sesión usa una sola contraseña para todos los correos habilitados y no exige sesión para enviar un registro. El bloqueo por intentos fallidos se cuenta por origen y, con `--red`, un equipo de la misma red podría eludirlo. Para un piloto se recomienda la credencial corporativa de la organización.

## 11. Solución de problemas

| Síntoma | Causa probable y solución |
|---|---|
| El celular no permite grabar | La página no se abrió por https. Usar un túnel o la opción de Chrome (sección 3). Mientras tanto, usar "Prefiero escribir". |
| El QR no abre la aplicación | La dirección del QR es antigua (el túnel cambió) o es `localhost`. Volver a imprimir desde `/equipos.html`. |
| El QR abre pero indica "sin datos en este celular" | Ese celular nunca abrió la aplicación con conexión. Abrirla una vez con señal. |
| "Sin clave de transcripción" en un registro de voz | Falta `ELEVENLABS_API_KEY`. Escribir el relato, o configurar la clave y reiniciar. |
| Registros "a mano" con HTTP 401 | La clave de Anthropic es incorrecta o no tiene crédito. |
| Registros "a mano" con HTTP 404 o 400 | Revisar `ANTHROPIC_MODEL`. |
| Registros "a mano" por una caída momentánea del servicio (por ejemplo, HTTP 500) | Botón **Reintentar** en el detalle del revisor, cuando el servicio vuelva. |
| Respuesta lenta | Probar `ANTHROPIC_MODEL=claude-haiku-5-5`. El tiempo de proceso de cada registro figura al pie del detalle en el revisor. |
| Se ve una versión anterior de la página | Recargar una vez con conexión. |
| ObseX no arranca y el error dice "Falló la migración" | Ver "La base de datos y las actualizaciones" (sección 2). No borres la carpeta de datos. |
| La página responde "Host no permitido" | Se entró con un nombre que el servidor no acepta (sección 9). Entrar por `localhost`, la IP o la dirección del túnel, o poner ese nombre en `URL_PUBLICA`. |
| "Demasiados intentos" al poner el PIN | Hubo cinco PIN equivocados desde ese equipo. Esperar 30 segundos y probar de nuevo. |

## 12. Aplicación de escritorio para Windows

En la computadora del responsable, ObseX se usa como una aplicación de escritorio: se descomprime el paquete `ObseX-Windows.zip` (publicado en **Releases**) y se abre **`ObseX.exe`**. El paquete incluye su propio Python, por lo que no hace falta instalar nada. En el celular, ObseX sigue siendo una página web.

Al abrirse:

1. Arranca el servidor en la computadora.
2. Si está instalado `cloudflared`, abre un túnel https y muestra la dirección en la sección **Conexión**, junto con un QR para abrirla desde el teléfono. Si no está instalado, la misma sección indica cómo hacerlo (`winget install --id Cloudflare.cloudflared`).
3. Abre la ventana de la aplicación (con Chrome o, si no está, con Edge), con una barra lateral con las secciones **Bandeja** (con la cuenta de pendientes), **Informes**, **Equipos**, **Flota** y **Conexión**, y el botón **Apagar ObseX** al pie.

Para cerrar ObseX, se cierra la ventana o se usa el botón **Apagar ObseX**.

**Claves.** Se cargan desde la sección Conexión: "Abrir el archivo de claves", completar cada valor, guardar y "Ya las guardé: recargar". No hace falta reiniciar.

**Seguridad con el túnel abierto.** Con el túnel activo la aplicación es accesible desde internet. Por eso el panel del revisor abre sin PIN solo en la propia computadora; desde cualquier otro equipo pide un PIN (cinco equivocados bloquean ese origen 30 segundos). Si `PIN_REVISOR` no está configurado, se genera uno al arrancar y se muestra en la sección Conexión. Registrar, ver equipos y ver el informe de un equipo no requieren PIN. La información de estado de la aplicación (incluido el PIN) solo se entrega a pedidos de la misma computadora.

**Dirección para el celular.** Con un túnel rápido de `cloudflared`, la dirección cambia en cada apertura. Imprimir los QR de los equipos después de la última apertura.

**Archivos del paquete.**

| Archivo | Uso |
|---|---|
| `ObseX.exe` | Lanzador sin ventana de consola. Abre `obsex_pc.py` con el Python de `runtime/`. |
| `Abrir ObseX.bat` | Hace lo mismo mostrando el registro en una consola. Sirve para diagnosticar errores. Si no existe `runtime/`, usa el Python instalado e instala las dependencias la primera vez. |
| `Crear acceso directo en el escritorio.bat` | Crea un acceso directo "ObseX" en el escritorio. |
| `runtime/` | Python 3.12 (python-build-standalone) con FastAPI, Uvicorn y sus dependencias. No se versiona en el repositorio. |
| `datos/obsex.log` | Registro de la aplicación cuando se abre desde `ObseX.exe`. |

**Notas.**

- Hay que descomprimir la carpeta completa antes de abrir. Si se abre `ObseX.exe` desde adentro del `.zip`, avisa que faltan archivos.
- La primera vez, Windows puede mostrar "Windows protegió su PC" porque el ejecutable no tiene firma digital: se abre con **Más información → Ejecutar de todas formas**.
- En macOS o Linux: `pip install -r requirements.txt` y `python3 obsex_pc.py`. Opciones: `--puerto`, `--sin-tunel`, `--red` (acepta conexiones de la red local) y `--limpiar`.

**Versión.** El archivo `VERSION` de la raíz es la fuente única del número (hoy 2.4.1). `fuentes_lanzador/comprobar_version.py` comprueba que `lanzador.rc` coincida con él (`app/config.py` la lee de ese archivo); `construir.sh` lo corre y no compila si no coinciden.

**Compilar el lanzador.** El código fuente está en `fuentes_lanzador/` (`lanzador.c` y `lanzador.rc`). Desde Linux o macOS, con Zig instalado (`pip install ziglang`):

```bash
cd fuentes_lanzador
sh construir.sh        # genera ObseX.exe
```

**Armar el paquete.** Carpeta del repositorio + `ObseX.exe` + `runtime/` (Python 3.12 embebible para Windows x64 con las dependencias de `requirements.txt` instaladas en `runtime/Lib/site-packages`), comprimida como `ObseX-Windows.zip`.

## 13. Integración con interfaces externas (v0)

El servidor puede atender a una interfaz construida por separado, por ejemplo con v0 de Vercel, sin reprogramar la lógica: la interfaz se ocupa de la presentación y el servidor de ObseX, del procesamiento.

```
celular ──> interfaz externa (Vercel) ──> servidor ObseX (https) ──> ElevenLabs y Claude
```

En `integraciones/v0/`:

| Archivo | Contenido |
|---|---|
| `obsex-cliente.js` | Cliente JavaScript con la cola sin conexión (IndexedDB), los reintentos y todas las llamadas a la API. |
| `PROMPT_V0.md` | Instrucciones para generar la interfaz en v0 usando el cliente. |
| `ejemplo.html` | Interfaz mínima de prueba: `ejemplo.html?api=https://DIRECCION-DEL-SERVIDOR`. |
| `README.md` | Pasos de configuración y publicación. |

El servidor acepta pedidos desde otros orígenes (CORS); `ORIGENES_PERMITIDOS` limita cuáles. Las claves de los servicios quedan siempre en el servidor.

El cliente sigue las mismas reglas que el celular: marca con `requiereAtencion` lo que quedó en error y con `sinEnviar` lo que todavía no llegó al servidor, reenvía una vez ante un 404, y para quitar algo sin enviar exige `{ confirmado: true }`.

Frente a la interfaz propia, una interfaz externa sin service worker no abre sin conexión si no estaba abierta antes, y no incluye el instructivo 3D (se puede sumar cargando `static/holograma.js`).

## 14. Inicio de sesión

ObseX puede pedir **correo habilitado y contraseña**, con una pantalla de ingreso propia.

- **Activación:** la primera vez que se abre la aplicación de escritorio ofrece definir la contraseña (o más tarde, con "Activar inicio de sesión"). Solo se puede definir desde la propia computadora. Con "Ahora no", todo funciona como antes, con el PIN del revisor.
- **Quiénes entran:** los correos de `USUARIOS` en el archivo `.env`, con el formato `correo|Nombre|rol` separados por coma. El rol es `operador` o `revisor`. Si la variable está vacía, valen los dos correos de ejemplo: `martin@obsex.demo` (operador) y `hse@obsex.demo` (revisor).
- **Almacenamiento:** la contraseña nunca se guarda en texto. Se guarda un resumen PBKDF2-SHA256 con sal y 200.000 iteraciones en `datos/acceso.json`. Para empezar de nuevo, borrar ese archivo con ObseX cerrado.
- **Qué protege:** con el ingreso activado, la bandeja, los audios y fotos, la exportación, el alta, la corrección y la baja de equipos y vehículos, y su estado completo (`/api/activos`) requieren una sesión de revisor, incluso desde la propia computadora. La sesión dura 12 horas y termina al cerrar ObseX. Al aprobar, corregir o descartar, la revisión queda firmada con el correo de la sesión. Tras 5 intentos fallidos, ese origen queda bloqueado 30 segundos. El mensaje de error no indica si falló el correo o la contraseña.
- **Qué no protege en esta versión:** el envío de un registro no exige sesión, para que la cola sin conexión nunca quede trabada. Si hay sesión, el registro queda firmado con el nombre de esa persona y no con el que envía el celular.
- **Uso rápido:** el correo queda recordado; basta con escribir la contraseña y Enter. "Cerrar sesión" vuelve a la pantalla de ingreso.

## 15. Foto de fondo

En la aplicación de escritorio: **Conexión → Foto de fondo → "Elegir foto"**. Acepta JPG, PNG o WebP, la reduce a 1920 px y la guarda en `datos/portada.img`. Se ve solo en la pantalla de ingreso (con el inicio de sesión activado), como fondo fijo bajo un velo petróleo, con la tarjeta de ingreso de vidrio esmerilado encima, en la computadora y en el celular. "Volver al dibujo" la quita. Solo se puede cambiar desde la propia computadora.

También se puede guardar la imagen como `static/portada.jpg`. Si no hay ninguna foto, se usa el dibujo `static/fondo-acceso.svg`. Usar una foto propia o con licencia que permita su uso.

# ObseX

Registro de condiciones observadas en campo (HSE, ficha H02). La persona escanea el QR del equipo, cuenta lo que ve con la voz y una foto, desde el celular, aunque no haya señal. Se guarda en el celular y se envía solo cuando vuelve la conexión. Del lado del servidor, ElevenLabs pasa el audio a texto y Claude lo ordena en los campos del registro, marca lo que falta, hace una sola pregunta y sugiere una prioridad con su motivo. Un revisor aprueba, corrige o descarta, y después la marca resuelta. El mismo QR muestra el informe del equipo y un instructivo en 3D.

Es una sola aplicación: Python (FastAPI) + SQLite. Sirve la pantalla del celular, la del revisor, la de equipos y la API.

## Arranque

Hace falta Python 3.10 o más.

```
pip install -r requirements.txt
copy .env.example .env        (en Mac o Linux: cp .env.example .env)
python iniciar.py
```

- Celular: `http://localhost:8000`
- Revisor: `http://localhost:8000/revisor.html`
- Equipos y hoja de QR: `http://localhost:8000/equipos.html`
- `python iniciar.py --limpiar` borra lo guardado (registros, audios, fotos, equipos agregados) antes de arrancar. Úsenlo antes de la demo.

Sin claves anda en **modo de prueba** y lo dice en pantalla (aviso amarillo y la etiqueta "simulado" en cada registro). En ese modo la IA es un conjunto de reglas por palabras clave, no un modelo, y el audio no se transcribe: solo se puede probar escribiendo el relato. Sirve para ver el recorrido completo, no para mostrar inteligencia.

## Claves

1. Claude: clave de la consola de Anthropic en `ANTHROPIC_API_KEY`. La API se factura aparte de Claude.ai.
2. ElevenLabs: se canjea por Discord. La clave va en `ELEVENLABS_API_KEY`.
3. Prueben las dos enseguida: `python tests/prueba_claves.py` (y con un audio: `python tests/prueba_claves.py grabacion.webm`). Dice cuánto tarda y, si falla, por qué.
4. Si Claude va lento en la demo, prueben `ANTHROPIC_MODEL=claude-haiku-5-5` en `.env` y comparen la calidad.

Las claves quedan en el servidor. El celular nunca las ve.

## Probarlo en el celular

Para grabar con el micrófono y para que funcione sin conexión, el celular necesita abrir la página por **https**.

- **Túnel (recomendado, sirve en iPhone y en Android).** Con `cloudflared` instalado (Windows: `winget install --id Cloudflare.cloudflared`; Mac: `brew install cloudflared`):
  `cloudflared tunnel --url http://localhost:8000`
  Copien la dirección `https://….trycloudflare.com` y ábranla en el celular. No pude probar esto desde acá.
- **Android sin túnel.** Notebook y celular en la misma red. En Chrome del celular abran `chrome://flags/#unsafely-treat-insecure-origin-as-secure`, agreguen `http://IP-DE-LA-NOTEBOOK:8000` (la IP la muestra `iniciar.py`), activen y reinicien Chrome.

## QR por equipo

1. Abran `/equipos.html` **desde la dirección del túnel** (o peguen esa dirección en el casillero de arriba, o pónganla en `URL_PUBLICA` del `.env`). La página avisa si la dirección no le sirve a un celular.
2. "Imprimir hoja de QR". Cada etiqueta lleva el código y el nombre del equipo.
3. Con la cámara del celular se escanea el QR y se abre ObseX con ese equipo ya cargado. No hace falta ninguna aplicación de QR.
4. **Si la dirección del túnel cambia, los QR impresos dejan de servir.** `cloudflared` da una dirección nueva cada vez que se reinicia: impriman los QR después de levantar el túnel definitivo y no lo reinicien antes de la demo.

Con un equipo cargado (por QR o eligiéndolo en la lista de la pantalla) hay tres pestañas:

- **Registrar.** El registro queda ligado al equipo. La persona no tiene que decir dónde está: el lugar sale del QR. El modelo recibe ese dato al principio del mensaje y, si igual deja el lugar vacío, el servidor lo completa con el equipo.
- **Informe.** Las condiciones registradas en ese equipo: abiertas, en revisión y resueltas, sin nombres de personas. Sin conexión muestra lo último que se vio y avisa.
- **Instructivo.** Una bomba en 3D, estilo holograma, que gira, con cinco puntos numerados de "qué mirar" y una explicación de cómo funciona. Se toca un punto o un paso y se resalta la parte. Los equipos que no son bombas muestran solo la lista de qué mirar.

Para la demo sin señal: abran la aplicación una vez con conexión en ese celular (así guarda la lista de equipos y se instala el service worker). Después, en modo avión, el QR abre igual, reconoce el equipo y deja registrar.

En iPhone, la aplicación instalada en la pantalla de inicio y Safari guardan sus datos por separado. Si van a escanear QR, usen siempre Safari y no la versión instalada.

Los equipos de la lista son **ficticios**. Se agregan o corrigen en la misma página (pide el PIN si está configurado).

## Qué hace cada cosa

**Celular (`/` y `/e/CÓDIGO`)**: grabar (hasta 90 s), escribir si el micrófono no anda, foto opcional (se achica a 1280 px), equipo y nombre opcionales. Todo se guarda primero en IndexedDB y de ahí se envía. Cada registro tiene un identificador propio, así que reintentar nunca duplica. Se reintenta al volver la conexión, al abrir la aplicación, con el botón y cada pocos segundos. Después de enviar muestra el estado, la prioridad sugerida, el cartel **Avisar ya** si hay peligro inmediato y la repregunta, que se contesta con la voz o escribiendo.

**Servidor**: recibe, guarda audio y foto en `datos/`, transcribe, estructura con Claude (herramienta obligatoria con el esquema de `prompts/`), valida la salida y, si no cumple, reintenta una vez avisando el error. Si sigue fallando, o falla el audio, el registro queda **"a mano"** con el motivo a la vista; nunca se inventa un resultado.

**Revisor (`/revisor.html`)**: bandeja ordenada (urgentes, después alta, media y baja), con el equipo de cada registro. Cada campo se puede editar. Los marcados **inferido por la IA** son los que no se dijeron y se dedujeron. Los que faltan salen en rojo. Aprobar sin cambios queda "aprobada"; con cambios, "corregida". Una aprobada se puede **marcar resuelta** (y reabrir). Exporta CSV (separado por `;`) e imprime el detalle (en el diálogo de impresión, "Guardar como PDF").

## Dónde tocar

- **Diseño:** `static/estilos.css`. Los colores y medidas están en el bloque `:root` del principio. No usa fuentes externas porque tiene que andar sin conexión. Íconos en `static/icons/`, nombre y colores de la aplicación instalada en `static/manifest.webmanifest`. El holograma tiene sus colores propios al principio de la sección de dibujo de `static/holograma.js` (`CIAN`, `AMBAR`).
- **Textos:** `static/index.html`, `static/app.js`, `static/revisor.js`, `static/equipos.js`.
- **Instructivo:** los pasos, los textos y el modelo están en `static/holograma.js` (`INSTRUCTIVOS`). El modelo se arma con cilindros, anillos y cajas; para otro tipo de equipo hay que escribir su función de modelo.
- **Qué hace la IA:** `prompts/sistema_estructurar.md` y `prompts/esquema_respuesta.json`. Si cambian el esquema, hay que actualizar también `CAMPOS` en `static/revisor.js`, `COLUMNAS` y el armado del CSV en `app/main.py`, y `observacion_manual` en `app/ia.py`.
- Los criterios de prioridad y el contenido del instructivo son nuestros, para la demo. No son una norma ni un procedimiento.

## Qué se probó y qué no

Probado en este entorno, todo en modo de prueba (sin los servicios reales):
- Servidor: 41 chequeos (alta sin duplicados, urgencia, audio sin clave, bandeja, revisión, CSV, repregunta, equipos, informe por equipo, resuelta). `python tests/prueba_api.py http://localhost:8000`
- Pedidos a ElevenLabs y a Claude contra servidores **falsos** que imitan sus respuestas: 18 chequeos (cabeceras, multipart, herramienta obligatoria, foto como imagen, equipo del QR en el mensaje, reintentos, pase a "a mano"). `python tests/prueba_llamadas_externas.py`
- Pantallas en Chromium con micrófono falso: 52 chequeos. Incluye cortar la conexión, grabar, recargar sin conexión, abrir un QR sin conexión, volver la conexión y que llegue una sola vez; el informe; el holograma (que se dibuja, se mueve, resalta y responde al toque); y la hoja de QR, **leída con un lector de QR de verdad**. `python tests/prueba_navegador.py http://localhost:8000` (necesita `pip install playwright pillow zxing-cpp` y `playwright install chromium`)

**No probado:**
- Llamadas a ElevenLabs y a Claude **reales** (no hay claves en este entorno). Corran `tests/prueba_claves.py` apenas las tengan.
- Si el modelo real respeta la regla del equipo leído por QR. Si no la respeta y deja el lugar vacío, el servidor lo completa igual.
- iPhone y Safari, Android real, escanear un QR impreso con la cámara de un celular, `cloudflared`, redes inestables, varias personas a la vez.
- El rendimiento del holograma en un celular modesto.

## Datos

- Entran audio, foto, texto del relato, el código del equipo y un nombre opcional. En la demo todo es ficticio.
- **El audio sale hacia ElevenLabs y el texto (y la foto) hacia la API de Claude.** Hay que decirlo así si preguntan. Qué retención y qué condiciones de uso de datos tiene cada proveedor no está verificado acá: se define con la operadora para un piloto.
- Queda guardado en `datos/` (SQLite, audios y fotos) sin cifrar.
- El panel del revisor se protege con `PIN_REVISOR`. La captura no tiene login, y **el informe de un equipo lo ve cualquiera que tenga su QR o su dirección** (muestra resumen, prioridad, estado y fecha; no muestra nombres, audio ni fotos). Para un piloto habría que agregar acceso por usuario o por dispositivo.

## Límites conocidos

- La respuesta a la repregunta es una sola por registro y solo antes de que el revisor lo toque.
- Un relato con más de 4 condiciones se corta en 4.
- El envío ocurre con la aplicación abierta (Safari no tiene envío en segundo plano).
- Un QR con un código que no está en la lista igual deja registrar; el revisor lo ve como "no figura en la lista de equipos".
- El escaneo es con la cámara del celular; no hay lector de QR dentro de la aplicación.

## Si algo falla

| Pasa | Qué hacer |
|---|---|
| El celular no deja grabar | La dirección no es https. Usar el túnel o el flag de Chrome. Mientras, "Prefiero escribir". |
| El QR no abre nada | La dirección del QR es vieja (el túnel cambió) o es de localhost. Volver a imprimir desde `/equipos.html`. |
| El QR abre pero dice "sin datos en este celular" | Ese celular nunca abrió la aplicación con conexión. Abrirla una vez con señal. |
| "Sin clave de transcripción" en un registro de voz | Falta `ELEVENLABS_API_KEY`. Escribir el relato o cargar la clave y reiniciar. |
| Registros "a mano" con HTTP 401 | La clave de Claude está mal o sin crédito. |
| Registros "a mano" con HTTP 404 o 400 | Revisar `ANTHROPIC_MODEL`. |
| Tarda mucho | Probar `claude-haiku-5-5`. El tiempo de proceso de cada registro está en el pie del detalle del revisor. |
| Se ve una versión vieja de la página | Recargar una vez con conexión. |

## Carpetas

```
app/        servidor (main.py rutas, ia.py transcripción y modelo, db.py, validar.py, config.py)
static/     pantallas, estilos, service worker, íconos, holograma.js
static/vendor/qrcode.js   generador de QR de Kazuhiko Arase, licencia MIT (ver encabezado del archivo)
prompts/    instrucciones y esquema de la IA
tests/      pruebas
datos/      lo que se va guardando (no se versiona)
```

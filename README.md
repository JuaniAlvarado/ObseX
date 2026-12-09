# ObseX

Registro de condiciones observadas en campo (HSE, ficha H02), pensado para el celular y para funcionar sin señal.

La persona escanea el QR de un equipo y cuenta lo que ve con la voz (o escribiendo) y una foto. El registro se guarda en el celular y se envía cuando vuelve la conexión. En el servidor, ElevenLabs pasa el audio a texto y Claude lo ordena en los campos del registro, marca lo que falta, hace una repregunta y sugiere una prioridad. Un revisor aprueba, corrige o descarta cada registro y después lo marca resuelto. El mismo QR muestra el informe del equipo y un instructivo en 3D.

**Tecnología:** Python (FastAPI) + SQLite en el servidor; HTML, CSS y JavaScript sin frameworks en las pantallas (PWA con service worker e IndexedDB).

## Arranque rápido

Requiere Python 3.10 o más.

```bash
pip install -r requirements.txt
cp .env.example .env        # en Windows: copy .env.example .env
python iniciar.py
```

| Pantalla | Dirección |
|---|---|
| Celular (registro) | http://localhost:8000 |
| Revisor | http://localhost:8000/revisor.html |
| Equipos y hoja de QR | http://localhost:8000/equipos.html |

Sin claves en `.env` funciona en **modo de prueba** (la IA se simula con reglas y el audio no se transcribe) y lo avisa en pantalla. Para usar los servicios reales, completar `ANTHROPIC_API_KEY` y `ELEVENLABS_API_KEY`.

`python iniciar.py --limpiar` borra los datos guardados antes de arrancar.

## Estructura

```
app/        servidor: rutas (main.py), transcripción y modelo (ia.py), base de datos (db.py),
            validación (validar.py) y configuración (config.py)
static/     pantallas, estilos, service worker, íconos, holograma.js
  icons/    íconos de la aplicación instalable
  vendor/   qrcode.js (Kazuhiko Arase, licencia MIT)
prompts/    instrucciones y esquema de respuesta de la IA
tests/      pruebas automáticas
datos/      lo que se va guardando (se crea solo, no se versiona)
iniciar.py  arranque
```

## Pruebas

Con el servidor corriendo:

```bash
python tests/prueba_api.py http://localhost:8000              # servidor (41 chequeos)
python tests/prueba_llamadas_externas.py                      # ElevenLabs y Claude contra servidores falsos (18)
python tests/prueba_navegador.py http://localhost:8000        # pantallas en Chromium (52)
python tests/prueba_claves.py                                 # prueba las claves reales
```

`prueba_navegador.py` necesita `pip install playwright pillow zxing-cpp` y `playwright install chromium`.

## Documentación completa

Todo el detalle está en [LEEME.md](LEEME.md): cómo probarlo en el celular por https (túnel con `cloudflared`), QR por equipo, qué hace cada pantalla, dónde cambiar diseño, textos o comportamiento de la IA, qué datos se envían a cada proveedor, límites conocidos y solución de problemas.

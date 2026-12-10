# Video de demostración

Guiones para grabar un video corto (menos de 80 segundos, 1080p) con la aplicación real: portada, problema, los cuatro pasos
(graba sin señal, se envía solo, la IA lo ordena, decide una persona) y cierre. Se hicieron durante el hackathon.

| Archivo | Para qué |
|---|---|
| `escena.html` | La "escena" de 1920x1080: fondo, rótulos de cada paso, marco del celular y ventana de la PC. La aplicación va adentro, en dos marcos. |
| `grabar.py` | Maneja la aplicación con Playwright y guarda los cuadros de la pantalla con sus tiempos. |
| `armar.py` | Convierte los cuadros en un MP4 con ffmpeg y, si se le pasa, ubica el audio del relato. |
| `final.py` | Hace todo junto a partir de un registro real ya procesado. |
| `cuelga.py` | Servidor que recibe y no contesta, para que la instancia del celular no llame a nadie durante la toma. |

## Regla que no se negocia

Lo que el video muestra como hecho por la IA tiene que haber sido hecho por la IA. `final.py` no arma nada si el registro
no fue transcripto y ordenado por los servicios reales. Si se graba con una instancia en modo de prueba hay que pasar
`--modo-prueba` a `grabar.py`: el rótulo del paso 3 y el cierre lo dicen en pantalla.

## Video con un registro real

1. En una instalación con las dos claves, grabar el relato por voz desde el celular (con foto) y esperar la ficha.
2. Copiar la carpeta de datos de esa instalación (con ObseX cerrado).
3. Desde la raíz del repositorio:

```bash
pip install -r requirements-dev.txt && playwright install chromium      # una vez; además hace falta ffmpeg
chmod +x tests/falsos/*
python -m http.server 8300 --bind 127.0.0.1 &
python herramientas/video/cuelga.py 8310 &
python herramientas/video/final.py /ruta/a/la/copia/de/datos ID-DEL-REGISTRO "ObseX - Demo H02.mp4"
```

El celular y la PC son dos instancias distintas: la toma del celular muestra la captura, la cola y el envío; la de la PC
muestra el registro real en la bandeja. Es un montaje de dos tomas y conviene decirlo si alguien pregunta.

## Estado

- El video que se armó durante el hackathon se grabó en modo de prueba, con el aviso en pantalla.
- La versión con registro real quedó pendiente (ver `docs/ESTADO.md`).
- Probado en Linux con Chromium. La voz del relato se inyecta como micrófono simulado; el audio de la aplicación no se graba.
- El texto de los rótulos y del cierre está en `grabar.py` y en `escena.html`.

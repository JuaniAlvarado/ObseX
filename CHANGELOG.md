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
Fuera de esta lista por ser internos (sin cambio para quien usa o instala): los ADR 0004 a 0008 en estado Propuesta
(7d5dd40), la prueba sin servidor del resumen simulado (tests/prueba_ia_simulada.py, f69bfe8) y el ajuste de
tests/prueba_acceso.py a la captura que abre en texto (a4c6060).
-->

### Seguridad

- La foto y el audio que manda el celular ya no eligen su nombre ni su tipo. La foto se reconoce por sus primeros bytes
  (JPG, PNG o WebP) y se guarda como `{id}.{extensión}` de una lista fija; si no es una imagen, el registro entra sin la
  foto. El audio toma un tipo de una lista fija (si no, `audio/webm`). Guardar y servir comprueban que el archivo quede
  dentro de su carpeta, y los dos se sirven con `X-Content-Type-Options: nosniff`. Hasta la 2.4.1, en Windows, un envío
  sin sesión podía escribir un archivo fuera de `datos/`, y una "foto" de tipo `text/html` se abría como página
  (`app/main.py`; `docs/ESTADO.md`, "Falla de seguridad corregida"; commit `03c8b26`).

### Cambiado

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
se probó en Windows (`docs/ESTADO.md`, "Lo que falló y cómo quedó" y "Sin verificar"). El lanzador todavía declara la 2.3
(`fuentes_lanzador/lanzador.rc`).

## 2.4 - sin fecha registrada

Base de la 2.4.1. `docs/ESTADO.md` ("Versión") la resume así; no hay más detalle registrado de qué cambió respecto de
versiones anteriores, ni de esas versiones.

### Agregado

- Inicio de sesión con correo habilitado y contraseña ([guía, sección 14](docs/GUIA.md#14-inicio-de-sesión)).
- Foto de fondo elegible desde la aplicación de escritorio ([guía, sección 15](docs/GUIA.md#15-foto-de-fondo)).

### Cambiado

- Diseño de vidrio sobre foto.

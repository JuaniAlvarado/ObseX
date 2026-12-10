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

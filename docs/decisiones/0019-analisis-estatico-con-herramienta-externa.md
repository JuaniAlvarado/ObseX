# 0019. Análisis estático de Python con una herramienta externa (ruff) solo en la integración continua

- **Estado:** Aceptada (confirmada por el dueño el 10/12/2026)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo. Prepara la decisión plataforma-entrega; opinan calidad-pruebas y arquitectura
- **Origen:** Ola 1 del roadmap enterprise, chequeos estáticos (`.github/workflows/estatico.yml`, `herramientas/ci/`)

## Contexto

- La Ola 1 sumó chequeos estáticos que usan solo la biblioteca estándar de Python y el Node del runner (regla 8):
  `compileall`, `node --check`, JSON válido, versión única, reglas 11 y 12, secretos, dependencias y peso de `static/`.
  Corren en unos 12 segundos en una PC con Windows (`python herramientas/ci/todos.py`).
- `python -m compileall` solo controla la sintaxis. Un nombre sin definir, un `import` que falta o que sobra, una variable
  que se pisa o un `except` que tapa todo no se ven hasta que se ejecuta esa línea. En este proyecto eso pasa en caminos que
  la suite casi no recorre: los errores de la IA real (`app/ia.py`), el arranque sin consola de `obsex_pc.py` (que escribe en
  `datos/obsex.log`) o las ramas de `iniciar.py` que dependen de la red.
- La regla 8 limita las dependencias **de ejecución** (`fastapi`, `uvicorn`, `python-multipart`). Las de desarrollo están en
  `requirements-dev.txt` (`playwright`, `pillow`, `zxing-cpp`) y se suman con acuerdo del equipo. La decisión confirmada para
  la Ola 1 fue no sumar ninguna, ni de ejecución ni de desarrollo, sin una ADR aceptada. Esta es esa ADR.

## Opciones

1. **Quedarse con la biblioteca estándar.** No cuesta nada. Los errores de nombres siguen apareciendo recién al ejecutar.
2. **ruff, solo en la integración continua y a pedido en la PC (recomendada).** Es un solo paquete de pip sin dependencias de
   Python, corre en segundos sobre todo el repositorio y en Linux y Windows. Se empezaría con un conjunto chico de reglas:
   nombres sin definir, imports sin usar o repetidos, variables redefinidas y `except` vacíos (las reglas `F` de pyflakes y
   unas pocas `E`), sin reglas de estilo. No se usa para formatear: reformatear todo el código ensuciaría la historia y
   chocaría con las ramas abiertas de los otros agentes.
   - **Costo:** una dependencia de desarrollo nueva con versión fija (en un `requirements-ci.txt` aparte o en
     `requirements-dev.txt`), unos segundos más en cada corrida y una primera pasada para arreglar o justificar lo que
     encuentre. Cada hallazgo en un archivo va a su dueño, como en la Ola 1. No llega al paquete de Windows ni al servidor.
3. **Un chequeo propio de nombres sin definir con `ast` y `symtable`.** Sin dependencias, pero cubre una parte de lo que hace
   ruff y queda a cargo del equipo mantenerlo. No se recomienda: es código propio para un problema ya resuelto.
4. **mypy.** No se recomienda por ahora. El código casi no tiene anotaciones de tipo, así que daría poco sin un trabajo
   previo de anotar `app/`. Conviene volver a mirarlo después de partir `app/main.py` (ADR 0009).

Para JavaScript no se propone nada nuevo. ESLint necesita npm y un `package.json`, y `node --check` ya ataja los errores
de sintaxis sin instalar nada.

## Decisión

Pendiente. La propuesta es la opción 2: ruff solo en la integración continua, con versión fija, el conjunto chico de
reglas de arriba y sin formatear.

## Consecuencias

- Si se acepta: un paso más en `.github/workflows/estatico.yml` (`pip install` de la versión fija y `ruff check`), un
  archivo de configuración con las reglas elegidas y una primera lista de hallazgos repartida por dueño.
- Si se rechaza: sigue todo como está. Se puede volver a proponer si un error de nombre llega a una versión publicada.

## Dónde se ve en el código

Hoy en ninguno. Si se acepta: `.github/workflows/estatico.yml`, `herramientas/ci/todos.py` y el archivo de dependencias
que se elija.

## Cómo se verifica

El paso de ruff de la integración continua falla con un nombre sin definir plantado a propósito y pasa sobre el árbol
limpio, igual que los otros chequeos de `herramientas/ci/`.

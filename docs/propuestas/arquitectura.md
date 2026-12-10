# Propuesta de arquitectura

Área: arquitectura (liderazgo técnico). Rama: `equipo-y-propuestas`. Fecha: 10/12/2026.
Base: ObseX 2.4.1 tal como está en el commit `b06a3ed`.

Este documento tiene cinco partes: diagnóstico, estructura objetivo, pruebas, plan de migración y registro de decisiones.
Cada afirmación sobre el código cita archivo y línea según el estado de hoy. Lo que es opinión o propuesta está marcado como tal.

> **Nada de esto cambia el comportamiento por sí solo.** Es una propuesta para que el equipo la discuta. Los pasos del plan
> son pull requests chicos; los que cambian el comportamiento están separados y dicen qué documentación hay que actualizar.

---

## 1. Diagnóstico

### 1.1 Lo que está bien y hay que conservar (verificado)

| Qué | Dónde | Por qué importa |
|---|---|---|
| Pocas dependencias de ejecución: `fastapi`, `uvicorn`, `python-multipart` | `requirements.txt` | El paquete de Windows lleva su propio Python; cada dependencia nueva es peso, actualización y superficie de ataque. |
| Llamadas externas con `urllib`, sin SDK | `app/ia.py:92-104` | Permite apuntar a servidores simulados con `ANTHROPIC_URL` (`app/ia.py:121`) y probar sin claves. |
| Validador de esquema propio, chico y suficiente | `app/validar.py:1-2` | Evita sumar `jsonschema`. |
| Envío idempotente: el identificador lo genera el celular y es la clave primaria | `static/app.js:221`, `app/db.py:11`, `app/main.py:300-320` | Reintentar nunca duplica. Incluye la carrera entre dos envíos simultáneos (`sqlite3.IntegrityError`, `app/main.py:319`). |
| Cola del celular que se recupera sola | `static/app.js:269-298` y `static/app.js:573-574` | Lo que quedó "enviando" al cerrar la página vuelve a la cola. |
| Se guarda lo que propuso la IA y lo que quedó | `app/db.py:35-36`, `app/main.py:601` | Base de la trazabilidad (ver ADR 0002). |
| Puntos de inyección para pruebas | `OBSEX_DATOS` (`app/config.py:38`), `ANTHROPIC_URL`, `OBSEX_CLOUDFLARED` y `OBSEX_NAVEGADOR` (`obsex_pc.py:63`, `obsex_pc.py:86`) | Todas las pruebas corren sin servicios reales. |
| Pruebas honestas: varias dicen en la cabecera qué **no** prueban | `tests/prueba_escritorio.py`, `tests/prueba_llamadas_externas.py`, `tests/prueba_cliente_v0.py` (las otras cuatro no lo dicen) | Evita prometer cobertura que no hay. |
| Integración continua en GitHub Actions | `.github/workflows/pruebas.yml` | Ya existe; hay que simplificarla, no rehacerla. |

### 1.2 Lo que no escala (verificado)

**Servidor**

1. **`app/main.py` concentra todo: 795 líneas.** Hay nueve secciones con
   responsabilidades distintas en el mismo módulo: utilidades de seguridad (`61-101`), procesamiento en segundo plano (`141-256`),
   API del celular (`261-389`), inicio de sesión (`394-455`), equipos (`460-512`), revisor y exportación (`517-660`),
   aplicación de PC (`665-719`), foto de fondo (`724-779`) y páginas (`784-795`). Cualquier cambio de la hoja de ruta
   (asignar seguimiento, resumen de turno, indicadores) cae en este archivo y choca con los demás.
2. **SQL repartido por las rutas.** Hay consultas escritas a mano en casi todos los manejadores (por ejemplo `app/main.py:182`,
   `315-318`, `481-483`, `533-537`, `604`, `640-642`). No hay una capa que diga "así se lee una observación": el mismo
   `json.loads(...["datos_final"])` se repite en `app/main.py:330`, `502`, `518`, `563`, `594` y `649`. Cambiar un campo de la ficha
   obliga a tocar seis lugares.
3. **Lógica de negocio dentro de las rutas.** Las reglas de revisión (aprobar, corregir, descartar, resolver, reabrir) están en el
   manejador HTTP (`app/main.py:575-606`); el armado del CSV también (`app/main.py:629-660`). No se pueden probar sin levantar el
   servidor.
4. **Efectos al importar.** `app/main.py:39` crea y migra la base al importar el módulo, y `app/config.py:30` lee `.env` al
   importar. Funciona, pero obliga a fijar variables antes del `import` (lo dice el comentario de `obsex_pc.py:176`) y complica
   cualquier prueba unitaria.
5. **Uso de funciones privadas entre módulos.** `app/main.py:582` llama a `ia._prompt_y_esquema()`. Además, esa función lee el
   prompt y el esquema del disco en cada llamada (`app/ia.py:23-26`), también en cada revisión.
6. **Migraciones a mano, sin versión de esquema.** `app/db.py:86-90` agrega columnas si faltan. Sirve para dos columnas; no
   sirve para las tablas nuevas que pide la hoja de ruta (responsable, fecha y estado del seguimiento; plantillas de la operadora).
7. **Procesamiento sin recuperación.** El registro se procesa con `BackgroundTasks` en el mismo proceso (`app/main.py:321` y
   `388`). Si la aplicación se cierra mientras procesa, el registro queda en `recibido` o `procesando` para siempre: no hay
   ningún código que lo retome al arrancar (`app/db.py:83-93` solo crea tablas y equipos). El registro **no se pierde** (está
   en la base y el audio en disco), pero nadie lo vuelve a ordenar. Es la contracara en el servidor de "sin señal primero".
8. **La identidad del revisor la escribe el cliente.** Al revisar, el servidor guarda `cuerpo.get("revisor")` (`app/main.py:605`),
   que es un campo de texto libre de la pantalla (`static/revisor.js:251`, guardado en `localStorage` en `static/revisor.js:264-265`).
   Pasa lo mismo aunque haya una sesión de revisor iniciada. Para un producto que se vende como trazable, "quién aprobó" tiene que
   salir de la sesión, no de un campo editable.
9. **Estado global en memoria de un solo proceso.** Sesiones e intentos fallidos (`app/acceso.py:27-28`), estado de la aplicación
   de PC (`app/pc.py:4-10`) y modelos que no aceptan la herramienta obligatoria (`app/ia.py:87`). Hoy es correcto porque corre un
   solo proceso de `uvicorn`; deja de serlo el día que se corra con más de un proceso o detrás de un balanceador. Hay que
   escribirlo como restricción (ADR futuro), no descubrirlo en producción.
10. **Nombres que ya no dicen lo que hacen.** `exigir_pin` (`app/main.py:88-101`) en realidad exige sesión de revisor cuando el
    inicio de sesión está configurado, y PIN solo si no.
11. **El PIN viaja también en la dirección** (`app/main.py:99`, `request.query_params.get("pin")`; lo arma `conPin` en
    `static/revisor.js:56` para los enlaces de audio, foto y CSV).
    Las direcciones quedan en historiales y registros de proxys. Menor, pero hay que sacarlo antes de un piloto.
12. **Versión en un solo lugar, pero sin registro de cambios.** `VERSION = "2.4.1"` está en `app/main.py:27`; el service worker
    tiene su propio número (`static/sw.js:4`, `obsex-v4`); no hay `CHANGELOG`.

**Interfaz (`static/`)**

13. **Funciones copiadas entre pantallas.** `$` y `el` están definidas en `static/app.js:9,19`, `static/equipos.js:5-6`,
    `static/pc.js:4-5` y `static/revisor.js:6,29`; `toast` en `app.js:32`, `pc.js:16` y `revisor.js:40`; `svgQR` en
    `equipos.js:20` y `pc.js:30`; `reducirFoto` en `app.js:130` y `pc.js:117`. Un arreglo en una copia no llega a las otras.
14. **Sin módulos.** Cada página carga varios `<script>` clásicos que comparten el espacio global (`static/index.html:109-111`,
    `static/revisor.html:45-46`, `static/equipos.html:50-52`, `static/pc.html:65-67`); `acceso.js` se comunica con los demás por
    `window.ObsexAcceso` (`static/revisor.js:52`).
15. **`static/app.js` (585 líneas) mezcla** cola en IndexedDB (`40-62`), grabación (`91-128`), envío (`238-298`) y pintado de
    pantalla. La cola es la pieza más crítica del producto (regla 4) y no está aislada.
16. **Lista manual del service worker** (`static/sw.js:5-6`). La regla 12 de `CLAUDE.md` existe porque es fácil olvidarse.

**Pruebas**

17. **Siete copias de la misma función `chequeo`** (todas las pruebas salvo `tests/prueba_claves.py`), cada una con su contador
    global y su `sys.exit`.
18. **No hay un punto de entrada.** Cinco conjuntos necesitan un servidor levantado a mano; tres de ellos (acceso, escritorio y
    cliente v0) necesitan cada uno una instancia nueva según `CLAUDE.md`; la orquestación vive en bash dentro de `.github/workflows/pruebas.yml:41-89` (bucles con `curl`, `&`, `chmod`).
    En Windows, que es donde se usa la aplicación de escritorio, no hay forma documentada de correr todo.
19. **`tests/falsos/cloudflared` y `tests/falsos/navegador` son guiones de bash.** `obsex_pc.py:112` y `obsex_pc.py:213` los ejecutan con
    `subprocess.Popen`; en Windows eso falla porque no son ejecutables de Windows. Resultado: `tests/prueba_escritorio.py` solo
    corre en Linux o Mac.
20. **Una herramienta depende de una prueba.** `scripts/capturas.py` importa `Cliente` de `tests/prueba_api.py`.

**Repositorio**

21. **`scripts/` y `herramientas/` cumplen el mismo papel** (utilidades de desarrollo): `scripts/` tiene un solo archivo.
22. **Dos `.bat` en la raíz** (`Abrir ObseX.bat`, `Crear acceso directo en el escritorio.bat`) que son del paquete de Windows.
    No se pueden mover sin más: el paquete los necesita al lado de `ObseX.exe`, y `fuentes_lanzador/lanzador.c:37` busca
    `obsex_pc.py` en la misma carpeta que el `.exe`.
23. **El paquete de Windows se arma a mano** (receta en `docs/GUIA.md:291`). No es reproducible desde el repositorio.
24. **Sin configuración de calidad de código.** La integración continua solo compila (`compileall`, `pruebas.yml:31`). No hay
    formateador ni linter acordados.

---

## 2. Estructura objetivo

### 2.1 Principios (propuesta)

- **Las direcciones públicas no cambian.** Los QR impresos apuntan a `/e/CÓDIGO` (`app/main.py:789`) y la gente guarda
  `/revisor.html`. Cualquier reorganización de archivos mantiene esas direcciones.
- **`app.main:app` sigue siendo el punto de arranque.** Lo usan `iniciar.py:48`, `obsex_pc.py:176`,
  `tests/prueba_llamadas_externas.py:99` y la documentación.
- **`iniciar.py` y `obsex_pc.py` se quedan en la raíz** (el lanzador compilado busca `obsex_pc.py` ahí).
- **Sin paso de compilación en la interfaz.** Se usan módulos nativos del navegador (`<script type="module">`), que todos los
  navegadores actuales soportan sin herramientas [3][4]. Si algún día se quiere TypeScript o un empaquetador, es una decisión
  del equipo con su ADR.
- **Dependencias en una sola dirección:** rutas → servicios → datos / IA. Las rutas no escriben SQL; los servicios no conocen HTTP.

### 2.2 Repositorio, carpeta por carpeta

```
ObseX/
├── app/                      servidor (paquete Python, ver 2.3)
├── static/                   interfaz sin compilación (ver 2.4)
├── prompts/                  instrucciones del modelo y esquema de la ficha (fuente de verdad de los campos)
├── tests/                    pruebas automáticas (ver sección 3)
│   ├── __main__.py           punto de entrada único: python -m tests
│   ├── comun.py              chequeo, esperar, cliente HTTP con multipart, instancias
│   ├── falsos/               cloudflared.py y navegador.py, en Python
│   └── prueba_*.py           los conjuntos de hoy, sin cambios de contenido
├── herramientas/             utilidades de desarrollo (no van en el paquete)
│   ├── capturas.py           antes scripts/capturas.py
│   ├── video/                guiones del video de demostración
│   └── empaquetar.py         (paso futuro) arma ObseX-Windows.zip de forma reproducible
├── distribucion/windows/     (paso futuro, decisión del equipo) lanzador en C y los .bat del paquete
├── integraciones/v0/         cliente para interfaces externas
├── docs/
│   ├── GUIA.md · ESTADO.md · HOJA_DE_RUTA.md
│   ├── decisiones/           registro de decisiones de arquitectura (ADR)
│   ├── propuestas/           propuestas en discusión (este archivo)
│   ├── capturas/  hackathon/
├── .github/workflows/        integración continua (una sola llamada a python -m tests)
├── iniciar.py · obsex_pc.py  arranques (se quedan en la raíz)
├── requirements.txt · requirements-dev.txt
├── VERSION                   (nuevo) número de versión, fuente única (lo leen app/main.py y fuentes_lanzador/construir.sh)
├── CHANGELOG.md              (nuevo) cambios por versión
└── CLAUDE.md · README.md · LICENSE
```

Qué cambia respecto de hoy: `scripts/` se integra en `herramientas/`; aparecen `docs/decisiones/`, `docs/propuestas/`,
`tests/comun.py`, `tests/__main__.py`, `VERSION` y `CHANGELOG.md`; los falsos pasan a Python. `fuentes_lanzador/` y los `.bat` se mueven a
`distribucion/windows/` **solo** cuando exista `herramientas/empaquetar.py` que los copie al lugar correcto del `.zip`; hasta
entonces se quedan donde están, porque `Abrir ObseX.bat` también se usa desde el código fuente (`README.md`, sección Windows).

### 2.3 `app/` en módulos

Ojo con un nombre: `.gitignore` ignora cualquier carpeta llamada `datos/` (sin barra inicial), así que la capa de datos **no**
puede llamarse `app/datos/`. Se propone `app/bd/`.

```
app/
├── main.py                 crea FastAPI, middlewares (CORS, sin caché), incluye los routers y monta static/. Objetivo: < 80 líneas.
│                           Lee el número de versión del archivo VERSION de la raíz (fuente única, ver paso 4).
├── config.py               .env, modos y carpetas (sin cambios de comportamiento; la carga explícita queda para más adelante)
├── rutas/                  solo HTTP: validan la entrada, llaman a un servicio y arman la respuesta
│   ├── dependencias.py     es_local, token, sesion_actual, exigir_revisor, solo_local (como Depends de FastAPI [2])
│   ├── celular.py          /api/estado, /api/registros, /api/registros/{id}, /respuesta
│   ├── acceso.py           /api/acceso/*
│   ├── equipos.py          /api/equipos, /api/equipos/{codigo}/informe
│   ├── revision.py         /api/bandeja, /api/observaciones/*, audio, foto, /api/export.csv
│   ├── pc.py               /api/pc/* y foto de fondo
│   └── paginas.py          /revisor, /e/{codigo}, /portada.jpg
├── servicios/              reglas del producto, sin HTTP
│   ├── procesamiento.py    procesar, reprocesar_con_respuesta, dejar_a_mano (hoy app/main.py:141-256)
│   ├── revision.py         transiciones de estado de una observación (hoy app/main.py:575-606)
│   ├── exportar.py         CSV (hoy app/main.py:629-660)
│   ├── archivos.py         guardar audio y foto, tipo de imagen por cabecera (hoy app/main.py:104-110, 727-734)
│   └── acceso.py           contraseña, sesiones y bloqueo (hoy app/acceso.py, sin cambios)
├── bd/                     SQLite: la única capa que escribe SQL
│   ├── conexion.py         conexion(), ahora(), jd/jl (hoy app/db.py:63-101)
│   ├── esquema.py          tablas y migraciones numeradas con PRAGMA user_version
│   ├── registros.py        consultas de registros
│   ├── observaciones.py    consultas de observaciones; devuelve la ficha ya decodificada
│   └── equipos.py          consultas de equipos y EQUIPOS_DEMO
├── ia/                     voz a texto y estructura (hoy app/ia.py, 323 líneas)
│   ├── __init__.py         API pública: transcribir, estructurar, observacion_manual, ErrorIA, esquema()
│   ├── transcripcion.py    ElevenLabs
│   ├── claude.py           pedido, camino sin herramienta obligatoria (regla 9: se mueve tal cual, con sus pruebas)
│   ├── simulado.py         reglas del modo de prueba
│   ├── esquema.py          lectura de prompts/ con caché; reemplaza el uso de ia._prompt_y_esquema
│   └── validar.py          hoy app/validar.py
└── escritorio.py           estado compartido con obsex_pc.py (hoy app/pc.py)
```

Reglas de la estructura (propuesta):

- `rutas/*` importa de `servicios/`, `bd/` (solo lectura simple) e `ia/` (solo `ia.esquema()`); nunca al revés.
- `servicios/*` no importa `fastapi`. Levanta excepciones propias (`NoExiste`, `Conflicto`, `Invalido`) que `rutas/` traduce a 404,
  409 y 422 en un solo lugar.
- `bd/*` no conoce la ficha más allá de guardarla y devolverla como `dict`.
- Ningún módulo usa funciones con guion bajo de otro módulo.

Se mantiene el estilo actual (funciones y diccionarios, sin clases ni ORM). No se suma Pydantic explícito más allá del que ya
trae FastAPI, ni SQLAlchemy: la base es chica y el SQL a mano dentro de `bd/` alcanza.

### 2.4 `static/` sin compilación

```
static/
├── index.html · revisor.html · equipos.html · pc.html   (mismas direcciones)
├── sw.js                    se queda en la raíz: su alcance depende de dónde está
├── manifest.webmanifest · portada.svg
├── js/
│   ├── comun/
│   │   ├── dom.js           $, el, toast
│   │   ├── api.js           fetch con sesión o PIN por cabecera, errores uniformes
│   │   ├── acceso.js        hoy static/acceso.js, exporta funciones en vez de window.ObsexAcceso
│   │   ├── qr.js            svgQR (usa vendor/qrcode.js)
│   │   └── imagen.js        reducirFoto
│   ├── celular/
│   │   ├── cola.js          IndexedDB y sincronizar (la pieza crítica, aislada y probada aparte)
│   │   ├── grabador.js
│   │   ├── holograma.js
│   │   └── app.js           solo pantalla
│   ├── revisor.js · equipos.js · pc.js
├── estilos.css              se queda donde está: el área de diseño lo rehace en el lugar (docs/propuestas/diseno.md, sección 5)
├── fonts/ · icons/ · vendor/
```

Cada página pasa a cargar un solo `<script type="module" src="/js/....js">`. Los módulos de navegador necesitan que el servidor
los entregue como JavaScript [3]; `StaticFiles` deduce el tipo por extensión con `mimetypes`. Sin verificar: en Windows,
`mimetypes` también lee el registro del sistema, y hay máquinas donde `.js` figura como `text/plain`, lo que hace que el navegador
rechace el módulo. Antes del paso 12 hay que comprobarlo en el paquete de Windows o fijar el tipo de `.js` en el servidor. El service worker sigue siendo clásico (los service
workers de tipo módulo no están en todos los navegadores [4]). Cada vez que se mueve un archivo, se actualiza la lista de
`static/sw.js` y se sube `obsex-vN` (regla 12); la prueba de interfaz ya recarga sin conexión y lo detectaría.

Propuesta adicional (decisión del equipo): que una prueba compare la lista de `sw.js` con los archivos que cargan
`index.html` y sus módulos, para que la regla 12 deje de depender de la memoria.

---

## 3. Pruebas: un solo punto de entrada

### 3.1 Propuesta: `python -m tests`

Un orquestador en Python puro (biblioteca estándar), en `tests/__main__.py`, que funcione igual en Windows, Linux y Mac:

```
python -m tests                 # todo lo que no necesita navegador (API, integraciones, modelo sin forzar)
python -m tests --todas         # además interfaz, acceso, escritorio y cliente v0 (necesita Playwright)
python -m tests api navegador   # solo esos conjuntos
python -m tests --conservar     # no borra las carpetas de datos temporales (para mirar qué pasó)
```

Qué hace, por conjunto:

1. Crea una carpeta de datos nueva con `tempfile.mkdtemp()` (así cada conjunto tiene su "instancia recién creada").
2. Elige un puerto libre (`socket.bind(("127.0.0.1", 0))`).
3. Arranca la instancia con `sys.executable` (`iniciar.py`, `obsex_pc.py --sin-tunel` u `obsex_pc.py` con los falsos, según el conjunto), con
   `MODO=simulado` y `OBSEX_DATOS` apuntando a la carpeta temporal, así nunca toca `datos/` y las claves que haya en `.env`
   no se usan (`app/config.py:44-54`). Ojo: `.env` igual se lee para el resto de las variables (`app/config.py:12-27`), y un
   `PIN_REVISOR`, `USUARIOS` o `URL_PUBLICA` local cambiaría el resultado de las pruebas. Como la carga usa `setdefault`
   (`app/config.py:27`), el orquestador las define vacías en el entorno del subproceso y quedan neutralizadas.
4. Espera a que responda `/api/estado` con `urllib` (reemplaza los bucles de `curl` del flujo de CI).
5. Corre la prueba como subproceso, con la dirección como argumento (los archivos `prueba_*.py` no cambian su interfaz).
6. Apaga la instancia (`terminate()` y luego `kill()` si no responde) aunque la prueba falle o se interrumpa.
7. Al final imprime una tabla: conjunto, chequeos bien, con falla, segundos; y sale con código distinto de cero si algo falló.

`tests/prueba_claves.py` **no** forma parte de ningún grupo: el orquestador se niega a correrla (lista de exclusión explícita).

La integración continua queda en dos pasos: instalar dependencias y `python -m tests --todas`. Se puede sumar una segunda fila
de la matriz con `windows-latest` para cubrir el sistema donde se usa la aplicación de escritorio.

`tests/comun.py` reúne lo repetido: `chequeo` con su contador (hoy siete copias), `esperar`, el cliente HTTP con multipart
(hoy `Cliente` en `tests/prueba_api.py`, que también usa `scripts/capturas.py`) y la función que arranca una instancia.

### 3.2 ¿Pytest? (decisión del equipo)

Pytest sería una dependencia **solo de desarrollo**, no de ejecución, así que no choca con la regla 8. Aun así:

| Opción | Costo | Ventaja |
|---|---|---|
| A. Orquestador propio (`python -m tests`) | ~150 líneas, cero dependencias nuevas | Los `prueba_*.py` quedan iguales; se puede hacer ya. |
| B. Pytest con fixtures que levantan instancias | Una dependencia de desarrollo; reescribir 7 archivos (186 chequeos según `docs/GUIA.md:174`) a `assert` | Informe estándar, filtros, paralelismo con plugins. |

Recomendación: A ahora; B solo si aparecen pruebas unitarias de `servicios/` y `bd/` (que la sección 2 hace posibles) y el
equipo lo acuerda con un ADR.

### 3.3 Qué hacer con `tests/falsos/`

Hoy son bash (`#!/bin/bash`, `sleep`, `exec sleep 600`) y `obsex_pc.py:112` y `obsex_pc.py:213` los ejecutan directamente, cosa que Windows no puede.

**Opción recomendada: falsos en Python y un punto de prueba explícito en `obsex_pc.py`.**
Reescribir `tests/falsos/cloudflared.py` y `tests/falsos/navegador.py` (mismo comportamiento: imprimir las líneas del túnel por
`stderr` y quedarse esperando). En `obsex_pc.py`, si `OBSEX_CLOUDFLARED` u `OBSEX_NAVEGADOR` terminan en `.py`, ejecutarlos como
`[sys.executable, ruta, ...]`. Son unas cinco líneas, solo se activan con esas variables (que ya existen y solo usan las pruebas)
y desaparece el `chmod` de la integración continua.

**Alternativa sin tocar `obsex_pc.py`:** que el orquestador genere en una carpeta temporal un envoltorio `.cmd` en Windows y uno
`sh` en Linux y Mac, que llamen al falso en Python. Funciona porque Windows ejecuta un `.cmd` a través de `cmd.exe` [5], pero al
apagar, `terminate()` cierra `cmd.exe` y no el Python que lanzó: quedan procesos huérfanos durante la espera del falso. Por eso
se recomienda la primera.

---

## 4. Plan de migración

Cada paso es un pull request a `main` que deja las pruebas en verde. Los pasos 1 a 8 **no cambian el comportamiento** (solo
mueven código; los mismos 186 chequeos tienen que seguir pasando con el mismo número). Los que sí lo cambian están marcados y
actualizan `docs/GUIA.md` y `docs/ESTADO.md` en el mismo pull request.

| # | Pull request | Qué hace | Cómo se sabe que está bien |
|---|---|---|---|
| 0 | Documentación de arquitectura | Este archivo y `docs/decisiones/` (ADR 0001 a 0003). | Revisión del equipo. |
| 1 | `tests/comun.py` | Saca `chequeo`, `esperar` y `Cliente` a un módulo común; `scripts/capturas.py` importa de ahí. | Mismos chequeos, mismo resultado. |
| 2 | Falsos en Python | `tests/falsos/*.py` y el punto de prueba en `obsex_pc.py` (3.3); se borran los de bash y el `chmod`. | `prueba_escritorio.py` pasa en Linux y en Windows. |
| 3 | `python -m tests` | Orquestador (3.1); el flujo de CI pasa a una llamada; se actualizan `CLAUDE.md` (Pruebas), `README.md` y `docs/GUIA.md` sección 8. | CI verde; corre igual en una PC con Windows del equipo. |
| 4 | `VERSION` y `CHANGELOG.md` | Archivo `VERSION` en la raíz como única fuente (lo leen `app/main.py` y `fuentes_lanzador/construir.sh`; corrige el `2,3,0,0` de `fuentes_lanzador/lanzador.rc:3-4`); registro de cambios desde 2.4.1. Lo hacen plataforma-entrega (número) y producto-docs (texto), como acordaron `docs/propuestas/equipo-y-proceso.md` (sección 7) y `docs/propuestas/plataforma-y-seguridad.md` (sección 5). | `/api/estado` devuelve el número del archivo. |
| 5 | `app/bd/` | Mueve `app/db.py` y el SQL de `app/main.py` a funciones de `bd/`. Migraciones numeradas con `PRAGMA user_version`, empezando por reproducir exactamente `app/db.py:86-90`. | Una base creada con 2.4.1 abre sin cambios (prueba nueva con una base vieja de ejemplo, con datos ficticios). |
| 6 | `app/ia/` | Divide `app/ia.py` en el paquete; `from app import ia` sigue funcionando; `ia.esquema()` reemplaza a `ia._prompt_y_esquema`. | `prueba_llamadas_externas.py` y `prueba_modelo_sin_forzar.py` sin cambios (regla 9). |
| 7 | `app/servicios/` | Procesamiento, revisión, exportación y archivos salen de `main.py`. | Mismos chequeos de API e interfaz. |
| 8 | `app/rutas/` | Un `APIRouter` por área [2], `dependencias.py` con `Depends`. Puede ir en dos pull requests (celular, acceso y equipos; revisión, PC y páginas). `main.py` queda en < 80 líneas. | Mismos chequeos; las direcciones de la API no cambian. |
| 9 | **Cambia comportamiento (adelantado a la Etapa 0):** revisor desde la sesión | Si hay sesión, `revisor` sale de la sesión y se ignora el campo del cuerpo; sin sesión, se mantiene lo de hoy. | Prueba nueva en `prueba_acceso.py`. Actualizar GUIA y ESTADO. |
| 10 | **Cambia comportamiento (adelantado a la Etapa 0):** retomar lo pendiente al arrancar | Al iniciar, los registros en `recibido` o `procesando` vuelven a procesarse (o pasan a "a mano" con el motivo). | Prueba que corta la instancia a mitad de un procesamiento lento contra el servidor simulado. Actualizar GUIA y ESTADO. |
| 11 | **Cambia comportamiento (adelantado a la Etapa 0):** PIN solo por cabecera | Se deja de aceptar `?pin=` (`app/main.py:99`). `api()` ya manda `X-Pin` (`static/revisor.js:59`), pero los enlaces de audio, foto y CSV no pueden mandar cabeceras y hoy usan `conPin` (`static/revisor.js:56`, `77`, `92`, `213`, `266`): hay que bajarlos con `fetch` y abrirlos como `blob:`, o reemplazar el PIN por una cookie de corta duración. | `prueba_api.py --pin` y la prueba de interfaz con audio y CSV siguen pasando. |
| 12 | `static/js/comun/` | Módulos nativos; una pantalla por pull request, empezando por `equipos` (la más chica) y dejando el celular para el final. `sw.js` actualizado y versión subida en cada uno. | `prueba_navegador.py` (incluida la recarga sin conexión) y `prueba_cliente_v0.py`. |
| 13 | `static/js/celular/cola.js` | Aísla la cola sin señal. | Mismos chequeos de corte y vuelta de conexión. |
| 14 | `herramientas/` | `scripts/capturas.py` pasa a `herramientas/capturas.py`; se borra `scripts/`. | `compileall` en CI con las rutas nuevas. |
| 15 | Paquete reproducible (decisión) | `herramientas/empaquetar.py` arma el `.zip`; recién entonces `fuentes_lanzador/` y los `.bat` pasan a `distribucion/windows/`. | El `.zip` armado por el script abre en una Windows real (lo que hoy está sin verificar para 2.4.1). |

**Ajuste del director (10/12/2026), para que este plan coincida con `docs/propuestas/plataforma-y-seguridad.md`:** antes del
paso 1 va la versión 2.4.2 de seguridad (hallazgos S1 y S2 de ese documento: nombre y tipo de la foto armados con datos del
cliente en `app/main.py:310-312`). Los pasos 9, 10 y 11 coinciden con S5, S10 y S3 y también se adelantan a la Etapa 0: se
hacen sobre `app/main.py` tal como está, uno detrás del otro, cada uno con su prueba, y recién después empiezan los pasos 5 a 8.
Mover código ya corregido es más seguro que dejar una falla abierta durante la reorganización. El plan unificado está en
`docs/propuestas/README.md`.

Quién hace cada paso (según la tabla de dueños de `docs/propuestas/equipo-y-proceso.md`, sección 3): 1 y 3, calidad-pruebas;
2, plataforma-entrega (los falsos y `obsex_pc.py` son suyos); 4, plataforma-entrega y producto-docs; 5 y 6, backend-ia con
revisión de arquitectura; 7 y 8, arquitectura; 9 y 11, seguridad-datos; 10, backend-ia; 12 y 13, frontend-campo; 14,
calidad-pruebas; 15, plataforma-entrega.

Orden sugerido y por qué: primero las pruebas (1-3), porque son la red que hace seguros los movimientos siguientes; después de
abajo hacia arriba en el servidor (datos, IA, servicios, rutas), porque cada capa nueva tiene dónde apoyarse; los cambios de
comportamiento recién cuando el código está ordenado y cada uno con su prueba; la interfaz al final, porque toca el service worker
y la cola, que son lo más delicado.

Coordinación con otras áreas: los pasos 5 a 8 conviene hacerlos **antes** de empezar "Asignar el seguimiento" y "Resumen de
cambio de turno" de la hoja de ruta, para que esas funciones nazcan en `servicios/` y `bd/` y no engorden `main.py`. El paso 12
va después de la fase 0 de `docs/propuestas/diseno.md` (correcciones chicas en `static/revisor.js` y `static/app.js`) y
antes de su fase 4 (componentes nuevos), para no mover dos veces los mismos archivos. `static/estilos.css` no se mueve.

---

## 5. Registro de decisiones de arquitectura (ADR)

### Formato propuesto

Se adapta el formato de Michael Nygard (contexto, decisión, consecuencias), que es el más difundido y se guarda en Markdown en el
mismo repositorio que el código [1][6]. Se agregan dos secciones que este proyecto necesita: **dónde se ve en el código** y
**cómo se verifica**, para que cada decisión se pueda comprobar y no quede como declaración.

- Carpeta: `docs/decisiones/`. Un archivo por decisión: `NNNN-titulo-en-minusculas.md`.
- Estados: `Propuesta`, `Aceptada`, `Reemplazada por NNNN`, `Descartada`. Una decisión aceptada no se edita: se escribe otra
  que la reemplaza.
- Cuándo escribir uno: cuando el cambio afecta a más de un módulo, suma o saca una dependencia, cambia el formato de datos o una
  regla de `CLAUDE.md`, o cuando alguien va a preguntar "¿por qué está hecho así?".
- Plantilla e índice: `docs/decisiones/README.md`.

### Primeros ADR (recogen decisiones que ya existen)

- [0001 Pocas dependencias y llamadas externas con la biblioteca estándar](../decisiones/0001-pocas-dependencias.md)
- [0002 La IA propone, decide una persona](../decisiones/0002-ia-propone-persona-decide.md)
- [0003 Sin señal primero](../decisiones/0003-sin-senal-primero.md)

ADR que convendría escribir a continuación (decisiones que ya están tomadas en el código pero no escritas):
un solo proceso de servidor con estado en memoria (punto 9 del diagnóstico); SQLite como base; interfaz sin compilación;
modo de prueba siempre rotulado; enviar un registro no exige sesión (es parte de 0003, pero merece el suyo cuando se discuta
la credencial corporativa).

---

## 6. Decisiones que tiene que tomar el equipo

1. **Aprobar la estructura de `app/` y el orden del plan**, y congelar funciones nuevas grandes en `app/main.py` mientras duren los
   pasos 5 a 8 (estimación propia, sin medir: una semana de una persona, en pull requests de menos de un día cada uno).
2. **Pruebas:** orquestador propio ahora (recomendado) o pytest como dependencia de desarrollo; y si se acepta el punto de prueba
   de cinco líneas en `obsex_pc.py` para correr los falsos en Windows.
3. **Prioridad de los tres cambios de comportamiento** (revisor desde la sesión, retomar lo pendiente al arrancar, PIN solo por
   cabecera). Los dos primeros son condiciones para vender trazabilidad y "sin señal primero" sin letra chica.

Otras, de menor urgencia: módulos nativos en la interfaz (sí o no a un paso de compilación en el futuro); mover el paquete de
Windows a `distribucion/` con un script de empaquetado; adoptar un linter y formateador como dependencia de desarrollo.

---

## Fuentes

Verificado en el código: todo lo citado con archivo y línea, leído en el commit `b06a3ed` el 10/12/2026.
Investigación externa:

1. Martin Fowler, "Architecture Decision Record": https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html
2. FastAPI, "Bigger Applications - Multiple Files": https://fastapi.tiangolo.com/tutorial/bigger-applications/
3. MDN, "JavaScript modules": https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules
4. Web features explorer, "JavaScript modules in service workers": https://web-platform-dx.github.io/web-features-explorer/features/js-modules-service-workers
5. CPython, issue 114539 (Popen y archivos `.bat`/`.cmd` en Windows): https://github.com/python/cpython/issues/114539
6. Plantilla de ADR de MediaWiki (basada en Nygard): https://www.mediawiki.org/wiki/Architecture_decision_record_template

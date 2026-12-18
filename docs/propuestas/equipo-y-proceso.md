# Equipo y proceso de ingeniería

Propuesta del área de proceso, 10/12/2026, rama `equipo-y-propuestas`. Dice quién es dueño de qué, cómo se pasa y se revisa
el trabajo y cómo se versiona, para que ObseX se desarrolle como un producto comercial y no como el prototipo de una jornada.

Las secciones marcadas **[verificado]** describen el repositorio tal como está hoy (con archivo y línea). Las marcadas
**[propuesta]** son decisiones que el equipo tiene que aceptar, cambiar o rechazar. Nada de esto está vigente hasta que el
equipo lo apruebe y quede registrado en `docs/decisiones/`.

---

## 1. Punto de partida [verificado]

- Un solo commit en el historial (`b06a3ed`, "Importar ObseX 2.4.1…"). En `main` no hay `CHANGELOG`, ni registro de decisiones,
  ni plantilla de pull request, ni `CODEOWNERS`. En esta rama se agregan `docs/decisiones/` (área de arquitectura), la plantilla
  de pull request y `docs/CONTRIBUIR.md` (esta área).
- La versión está escrita a mano en dos lugares que no coinciden: `app/main.py:27` dice `VERSION = "2.4.1"` y
  `fuentes_lanzador/lanzador.rc:3-4` dice `FILEVERSION 2,3,0,0` / `PRODUCTVERSION 2,3,0,0`. El caché del service worker
  tiene su propio número (`static/sw.js:4`, `obsex-v4`), que es independiente de la versión del producto y está bien que lo sea.
- `app/main.py` tiene 795 líneas y mezcla todas las áreas, separadas por comentarios: utilidades (56), procesamiento
  con la IA (139), API del celular (259), inicio de sesión (392), equipos y QR (458), revisor (515), aplicación de PC (663),
  foto de fondo (722) y páginas (782). Es el archivo donde más fácil se pisan dos personas o dos agentes.
- La integración continua (`.github/workflows/pruebas.yml`) corre en cada pull request los siete conjuntos de pruebas en
  modo de prueba (`MODO: simulado`, línea 15) sobre Ubuntu. No corre nada en Windows, aunque el producto de escritorio es para Windows.
- Los dobles de prueba de la aplicación de escritorio (`tests/falsos/cloudflared` y `tests/falsos/navegador`) son scripts de
  bash (`#!/bin/bash`). `obsex_pc.py` toma su ruta de `OBSEX_NAVEGADOR` y `OBSEX_CLOUDFLARED` (líneas 63 y 86) y los ejecuta
  directamente con `subprocess.Popen` (líneas 112 y 213), así que no está comprobado que `tests/prueba_escritorio.py`
  funcione en Windows nativo; hoy se corre en Linux, en WSL o en la integración continua.
- `app/config.py:13-27` carga `.env` sin pisar las variables ya definidas, y `app/config.py:44-54` fuerza el modo de prueba
  con `MODO=simulado`. Por eso **todas las pruebas locales se corren con `MODO=simulado` definido**: si en la carpeta hay un
  `.env` con claves reales, sin esa variable el servidor de prueba llamaría a los servicios reales.
- `docs/ESTADO.md` ya deja abierta una decisión de proceso: cuál es la copia de referencia del proyecto.

## 2. Organigrama [propuesta]

Tres personas y ocho agentes de Claude Code. **Los agentes proponen y ejecutan; las personas deciden y aprueban.** Es la
misma regla del producto ("la IA propone, decide una persona") aplicada al desarrollo: ningún agente aprueba ni fusiona un
pull request.

```
                         Equipo (3 personas): deciden, aprueban PR, priorizan
                                         │
                       ┌─────────────────┴─────────────────┐
                 arquitectura (líder técnico)        producto-docs
            estructura, dependencias, desempate     qué se hace, estado, versión publicada
                       │
   ┌──────────┬────────┴───────┬──────────────┬───────────────┬──────────────────┐
backend-ia  frontend-campo  diseno-ux   seguridad-datos  calidad-pruebas  plataforma-entrega
```

### Personas

Los roles de las personas salen del README (sección "Equipo"); la asignación de agentes a cada persona es una propuesta a confirmar.

| Persona | Rol en el README | Agentes que supervisa (propuesta) | Además |
|---|---|---|---|
| Juan Ignacio Alvarado | Desarrollador Backend | arquitectura, backend-ia, seguridad-datos | Aprueba cambios en `app/` y `prompts/`. |
| Santiago Cheuqueta | Diseñador Gráfico | diseno-ux, frontend-campo | Aprueba cambios visuales y de `static/`. |
| Lautaro Kidyba | Analista de Datos | producto-docs, calidad-pruebas, plataforma-entrega | Prioriza la hoja de ruta y publica las versiones. |

"Supervisa" quiere decir: abre los chats de esos agentes, les da el trabajo y revisa lo que entregan. Como quien dirigió al
agente cuenta como autor del pull request, la aprobación final la da otra persona del equipo (sección 5).

### Agentes (un chat por rol)

Cada rol es un subagente definido en `.claude/agents/<rol>.md`. Se usa de dos formas:

- **Como chat propio:** `claude --agent backend-ia` abre una sesión entera con ese rol. Es la forma de tener "un chat por área".
  Conviene abrirlo dentro de un worktree propio (sección 4): `claude --worktree <nombre> --agent <rol>`.
- **Como ayudante dentro de otro chat:** "usá el subagente calidad-pruebas para revisar este cambio" o `@"calidad-pruebas (agent)"`.

| Rol | Misión en una línea |
|---|---|
| `arquitectura` | Líder técnico: estructura del código, dependencias, decisiones de arquitectura, desempates, revisión de cambios que cruzan áreas. |
| `backend-ia` | Servidor: transcripción, estructura con Claude, validación, base de datos y migraciones, esquema de la ficha. |
| `frontend-campo` | Pantallas web y su lógica: celular, cola sin señal, service worker, bandeja del revisor, equipos, cliente v0. |
| `diseno-ux` | Sistema visual y experiencia: variables de `:root`, componentes, tipografía, íconos, accesibilidad, criterios de campo. |
| `seguridad-datos` | Acceso, sesiones, PIN, secretos, privacidad, datos guardados y lo que se envía a terceros. |
| `calidad-pruebas` | Pruebas automáticas, integración continua, plan de prueba manual en dispositivos reales. |
| `producto-docs` | README, estado, hoja de ruta, guía, CHANGELOG, material comercial y del hackathon, video. |
| `plataforma-entrega` | Aplicación de PC, lanzador, paquete de Windows, túnel, arranque, versión y publicación. |

## 3. Dueños de archivos [propuesta]

Regla: **cada archivo tiene un solo dueño.** El dueño es quien lo cambia normalmente y quien tiene que revisar cualquier
cambio que otro rol haga en él. Otro rol puede tocar un archivo ajeno solo dentro de un pull request que lo pida el trabajo
y con la revisión del dueño.

| Ruta | Dueño | Revisa también |
|---|---|---|
| `CLAUDE.md`, `.claude/agents/**`, `docs/decisiones/**`, `docs/propuestas/**`, `.github/pull_request_template.md`, `docs/CONTRIBUIR.md` | arquitectura | producto-docs |
| `requirements.txt` | arquitectura (regla 8: sumar un paquete es una decisión del equipo) | seguridad-datos |
| `app/main.py` (solo arma la aplicación, ver 3.1), `app/__init__.py`, `app/rutas/__init__.py`, `app/servicios/__init__.py`, `app/rutas/paginas.py` | arquitectura | el dueño del área tocada |
| `app/config.py` | arquitectura | seguridad-datos |
| `app/ia.py`, `app/validar.py`, `app/bd/**`, `app/servicios/**`, `app/rutas/celular.py`, `app/rutas/equipos.py`, `app/rutas/revision.py`, `prompts/**`; con H12 y H21, `app/rutas/avisos.py` e `integracion.py` (ADR 0027) | backend-ia | arquitectura; calidad-pruebas si cambia el esquema; seguridad-datos y plataforma-entrega en `app/servicios/archivos.py` (tipos de archivo y foto de fondo) |
| `static/index.html`, `static/app.js`, `static/sw.js`, `static/acceso.js`, `static/holograma.js`, `static/revisor.*`, `static/equipos.*`, `static/manifest.webmanifest`, `static/vendor/**`, `integraciones/v0/**` | frontend-campo | diseno-ux si cambia lo que se ve; seguridad-datos para `acceso.js` |
| `static/estilos.css`, `static/fonts/**`, `static/icons/**`, `static/portada.svg`, `docs/diseno/**` (si se crea) | diseno-ux | frontend-campo |
| `docs/propuestas/diseno/**` (guía visual y capturas de la propuesta) | diseno-ux mientras sea propuesta; el resto de `docs/propuestas/` es de arquitectura | arquitectura |
| `app/acceso.py`, `app/rutas/acceso.py`, `app/rutas/dependencias.py`, `.env.example`, `.gitignore` | seguridad-datos | arquitectura; backend-ia en `dependencias.py`, que usan todas las rutas |
| `tests/**` (salvo `tests/falsos/**`), `.github/workflows/**`, `requirements-dev.txt`, `scripts/capturas.py` | calidad-pruebas | el dueño del código probado |
| `obsex_pc.py`, `iniciar.py`, `app/pc.py`, `app/rutas/pc.py`, `static/pc.*`, `fuentes_lanzador/**`, `*.bat`, `.gitattributes`, `tests/falsos/**` | plataforma-entrega | calidad-pruebas |
| `README.md`, `docs/ESTADO.md`, `docs/HOJA_DE_RUTA.md`, `docs/GUIA.md`, `CHANGELOG.md`, `docs/hackathon/**`, `docs/capturas/**`, `herramientas/video/**` | producto-docs | el dueño de lo que se documenta |
| `LICENSE` | el equipo (decisión comercial y legal, no de un agente) | — |

### 3.1 Superposiciones y quién decide

- **`static/estilos.css` (diseno-ux y frontend-campo).** Decide **diseno-ux**: variables de `:root`, colores, tipografía,
  medidas y aspecto de los componentes. frontend-campo puede agregar las clases de un componente nuevo en su pull request,
  usando solo variables existentes (regla 11), y diseno-ux lo revisa. Si una decisión visual afecta el uso en campo (tamaño de
  toque, contraste con sol, lectura del aviso de peligro, funcionamiento sin señal), frontend-campo puede objetarla y desempata
  arquitectura con el criterio "primero que funcione en campo".
- **Pantallas (`static/*.html` y `*.js`).** La estructura y el comportamiento son de frontend-campo; los textos de interfaz los
  propone diseno-ux (tono, trato de vos) y los aprueba frontend-campo. El aviso de peligro inmediato (regla 5) no lo puede quitar
  ninguno de los dos.
- **`app/` (partido en H4, ADR 0009).** Cada módulo tiene un solo dueño (tabla de arriba). `app/main.py` solo arma la
  aplicación y es de arquitectura; el CORS y el control del `Host` viven ahí, con revisión de seguridad-datos. Una ruta nueva va
  en el módulo de `app/rutas/` de su área y su lógica en `app/servicios/`, nunca en `app/main.py`; `tests/prueba_rutas.py`
  suma la ruta a su lista en el mismo pull request. Las capas van en un solo sentido: `main.py` → `rutas/` → `servicios/` →
  `bd/` (`servicios/` no importa FastAPI y `rutas/` no importa `bd/`). Si una ruta cruza áreas, decide arquitectura.
- **`docs/GUIA.md`.** Es de producto-docs, pero cada sección técnica la escribe el dueño del área en el mismo pull request del
  cambio (CLAUDE.md: "Si cambia el comportamiento, actualizá `docs/GUIA.md` y `docs/ESTADO.md`"). producto-docs revisa forma y coherencia.
- **Esquema de la ficha (`prompts/esquema_respuesta.json`).** Es de backend-ia, pero un cambio arrastra `CAMPOS` en
  `static/revisor.js`, `COLUMNAS` y el CSV en `app/servicios/exportar.py` y `observacion_manual` en `app/ia.py` (GUIA, sección 7). Se hace en
  un solo pull request coordinado por backend-ia, con revisión de frontend-campo y calidad-pruebas.
- **Versión.** El número lo sube plataforma-entrega al publicar; el texto del CHANGELOG lo cuida producto-docs (sección 7).
- **Conflicto sin dueño claro:** decide arquitectura y, si no hay acuerdo, el equipo en la reunión semanal. Queda en `docs/decisiones/`.

### 3.2 CODEOWNERS (pendiente)

GitHub puede pedir automáticamente la revisión del dueño con un archivo `.github/CODEOWNERS`. No se crea en esta propuesta
porque necesita los usuarios reales de GitHub de cada persona, y no se inventan. Cuando el equipo los confirme, se arma a
partir de la tabla de la sección 3 y de la asignación de personas de la sección 2.

## 4. Cómo no pisarse [propuesta]

1. **Una rama por cambio, un cambio por rama.** Nada de trabajar directo en `main`.
2. **Un worktree por agente activo.** Dos chats de Claude Code en la misma carpeta comparten archivos y se pisan. Cada chat
   trabaja en su propio worktree:
   ```bash
   git worktree add ../obsex-backend-ia -b backend-ia/reintentar main
   cd ../obsex-backend-ia && claude --agent backend-ia
   ```
   o con `claude --worktree <nombre> --agent <rol>`, que crea el worktree bajo `.claude/worktrees/<nombre>/` en una rama
   `worktree-<nombre>`: antes del pull request, renombrala a `<rol>/<tema>` con `git branch -m`. La aplicación de escritorio de
   Claude también permite abrir una sesión en su propio worktree. **Pendiente para seguridad-datos:** sumar `.claude/worktrees/` a `.gitignore`.
   Cada worktree necesita su `.env` si va a correr con claves; para probar no hace falta (modo de prueba).
3. **Datos separados.** Cada worktree corre con su `OBSEX_DATOS` y su puerto (por ejemplo 8001, 8002…), para no compartir la
   base SQLite ni el puerto 8000.
4. **Tablero de trabajo en curso.** Antes de empezar, el pedido se anota como issue de GitHub (o, si no hay remoto todavía, en
   una lista en la reunión semanal) con: rol, rama y archivos que va a tocar. Si dos trabajos tocan el mismo archivo, se hacen
   uno detrás del otro, no en paralelo, salvo acuerdo con el dueño.
5. **Cambios chicos.** Un pull request que toca más de un área o más de unas 400 líneas se parte, salvo que sea un movimiento
   de código sin cambio de comportamiento.
6. **Rebase antes de pedir revisión:** `git fetch && git rebase origin/main`, y volver a correr las pruebas.

## 5. Flujo de trabajo [propuesta]

```
pedido (issue) → rama desde main → agente del rol trabaja en su worktree → pruebas locales en modo de prueba
   → pull request con la plantilla → integración continua verde → revisión del dueño (agente revisor + persona)
   → una persona aprueba y fusiona (squash) → producto-docs actualiza ESTADO/CHANGELOG si corresponde
```

### Ramas

- `main`: siempre funciona y pasa la integración continua. Protegida en GitHub: sin push directo, con pull request,
  integración continua verde y una aprobación de una persona.
- Ramas de trabajo: `<rol>/<tema-corto>` en minúsculas con guiones, por ejemplo `backend-ia/reintentar-a-mano`,
  `diseno-ux/variables-de-color`, `plataforma-entrega/version-unica`. Para trabajo de una persona sin agente: `<tema-corto>`.
- Sin ramas de larga vida: una rama vive días, no semanas.

### Pase de trabajo entre roles

Un agente no le escribe a otro: el pase lo hace una persona. El que termina deja en la descripción del pull request (o en el
issue) una sección **"Para el siguiente rol"** con qué queda pendiente, para quién, y en qué archivos. Ejemplos típicos:

- backend-ia cambia el esquema → pide a frontend-campo la bandeja y a calidad-pruebas los chequeos.
- diseno-ux define variables nuevas → pide a frontend-campo aplicarlas en las pantallas.
- cualquier rol que cambie comportamiento → pide a producto-docs revisar GUIA, ESTADO y CHANGELOG.

### Revisión

Cada pull request pasa por dos revisiones:

1. **Agente revisor:** el subagente dueño del área tocada (y `seguridad-datos` si toca acceso, secretos, datos o envíos a
   terceros; `calidad-pruebas` si cambian pruebas). Deja hallazgos concretos con archivo y línea.
2. **Persona:** aprueba una persona del equipo distinta de la que escribió el cambio o dirigió al agente que lo hizo. Si esa
   persona es la que supervisa el área, aprueba otra de las tres.

El revisor mira, en este orden: las reglas de CLAUDE.md (nada simulado como real, no inventar datos, sin señal primero, aviso de
peligro, secretos), que el cambio haga lo que dice, que haya prueba, que la documentación acompañe.

### Definición de terminado

Un cambio está terminado cuando:

- [ ] Hace lo que pide el issue, y el criterio de "hecho cuando" de la hoja de ruta, si lo tiene.
- [ ] Las pruebas que corresponden pasan localmente en modo de prueba y la integración continua está verde.
- [ ] Si cambió comportamiento, hay un chequeo nuevo o modificado que lo cubre.
- [ ] Respeta las 12 reglas de CLAUDE.md; ninguna se relajó para que algo "funcione".
- [ ] Si cambió comportamiento: `docs/GUIA.md` y `docs/ESTADO.md` actualizados en el mismo pull request.
- [ ] Si suma o renombra archivos de `static/`: lista de `static/sw.js` actualizada y `obsex-vN` subido (regla 12).
- [ ] Entrada en la sección "Sin publicar" del `CHANGELOG.md`.
- [ ] Lo verificado está separado de lo no verificado en la descripción del pull request (nada se da por probado con servicios
      o dispositivos reales si no se probó).
- [ ] Revisado por el dueño y aprobado por una persona.

## 6. Commits [propuesta, basada en la regla vigente]

CLAUDE.md ya fija: mensajes en español, en infinitivo ("Agregar…", "Corregir…"). Se suma:

- Primera línea de hasta 72 caracteres, sin punto final. Después, una línea en blanco y el porqué si no es obvio.
- Un commit hace una cosa. Al fusionar se usa *squash*, así que en `main` queda un commit por pull request con el título del
  pull request.
- Nunca claves, contraseñas, datos de `datos/` ni `.env` (regla 6).

## 7. Versionado y CHANGELOG [propuesta]

- **Versionado semántico** (MAYOR.MENOR.PARCHE): PARCHE para correcciones, MENOR para funciones nuevas compatibles, MAYOR
  para cambios que rompen datos o la API que usa el cliente de `integraciones/v0`. Un cambio en la base que necesite migración
  sin vuelta atrás también es MAYOR.
- **Una sola fuente del número.** Hoy son dos y no coinciden (`app/main.py:27` y `fuentes_lanzador/lanzador.rc:3-4`, ver
  sección 1). Propuesta: un archivo `VERSION` en la raíz que lean `app/main.py` y `fuentes_lanzador/construir.sh`. Lo hace
  plataforma-entrega en su propio pull request.
- **`CHANGELOG.md`** en la raíz, con el formato de Keep a Changelog en español: una sección "Sin publicar" arriba y, por versión,
  los apartados Agregado, Cambiado, Corregido, Quitado y Seguridad. La primera entrada documenta 2.4.1 a partir de `docs/ESTADO.md`.
- **Publicar una versión** (plataforma-entrega, con aprobación de una persona): pasar "Sin publicar" a la versión nueva con
  fecha, subir el número, etiqueta `vX.Y.Z` en `main`, armar `ObseX-Windows.zip` y subirlo como Release con el texto del CHANGELOG.
  Un paquete no se publica si no pasó la integración continua y la prueba manual mínima en Windows que defina calidad-pruebas.

## 8. Registro de decisiones (`docs/decisiones/`)

**[verificado]** La carpeta ya existe, armada por el área de arquitectura en esta misma rama: `docs/decisiones/README.md` fija
el formato (contexto, decisión, consecuencias, dónde se ve en el código, cómo se verifica), los estados (Propuesta, Aceptada,
Reemplazada por NNNN, Descartada), la plantilla y el índice, y registra 0001 (pocas dependencias), 0002 (la IA propone,
decide una persona) y 0003 (sin señal primero). Este documento no define otro formato: se usa ese.

**[propuesta]** Cómo entra una decisión al proceso:

- La escribe el rol que la propone, en estado "Propuesta", en su propio pull request (o en el del cambio que la necesita).
- Se discute en la reunión semanal (sección 9). Solo una persona del equipo la pasa a "Aceptada" o "Descartada".
- Un agente nunca marca una decisión como aceptada.
- Una decisión aceptada no se reescribe: se escribe otra que la reemplaza.

Decisiones de proceso que conviene registrar primero (el número final lo da el índice al momento de escribirlas):

| Tema | Propone |
|---|---|
| Adoptar este proceso: roles, dueños de archivos, flujo de ramas y revisión | arquitectura |
| Partir `app/main.py` en módulos por área (ver `docs/propuestas/arquitectura.md`, plan de migración) | arquitectura |
| Copia de referencia del proyecto y dónde se publica el repositorio (pendiente en `docs/ESTADO.md`) | producto-docs |
| Fuente única de la versión y formato del CHANGELOG | plataforma-entrega |
| Marca: rojo de la presentación contra naranja de la aplicación (pendiente en `docs/ESTADO.md`) | diseno-ux |
| Correr la integración continua también en Windows | calidad-pruebas |

Las reglas 1 a 12 de CLAUDE.md funcionan como decisiones ya aceptadas; cambiarlas requiere un registro nuevo. Por eso 0001 a
0003 figuran como "Aceptada": registran reglas vigentes, no decisiones nuevas tomadas por un agente. Igual conviene que una
persona del equipo las confirme al revisar esta rama.

## 9. Ritual semanal mínimo [propuesta]

Una reunión de 30 minutos por semana, con las tres personas. Orden fijo:

1. **Qué se fusionó** (5 min): lo dice el CHANGELOG "Sin publicar", no la memoria.
2. **Estado real** (5 min): ¿cambió algo de lo verificado o no verificado en `docs/ESTADO.md`?
3. **Decisiones** (10 min): registros en estado "propuesta" en `docs/decisiones/`. Se aceptan, se rechazan o se piden datos.
4. **Prioridades** (10 min): de `docs/HOJA_DE_RUTA.md`, qué se hace esta semana, qué rol lo toma y qué archivos toca (para
   detectar choques antes de empezar, sección 4).

Fuera de la reunión: cada pull request abierto más de tres días se revisa o se cierra. Una vez por mes, calidad-pruebas corre el
plan de prueba manual en dispositivos reales y producto-docs actualiza `docs/ESTADO.md` con el resultado.

## 10. Lo que este proceso no hace

- No le da a ningún agente permiso para fusionar, publicar, subir a un remoto, llamar a servicios reales con claves ni leer `.env`.
- No reemplaza la prueba en campo: un cambio verde en la integración continua sigue "sin verificar" en dispositivos reales
  hasta que alguien lo pruebe y lo anote en `docs/ESTADO.md`.
- No suma dependencias ni herramientas pagas. Todo lo propuesto usa git, GitHub (pull requests, Actions, Releases, issues) y Claude Code.

## Primeros pasos sugeridos

1. El equipo lee esta propuesta y la acepta, la cambia o la rechaza (se registra en `docs/decisiones/`).
2. Confirmar la asignación de personas de la sección 2 y los usuarios de GitHub, para armar `CODEOWNERS` y proteger `main`.
3. Antes que nada, la versión 2.4.2 de seguridad (`docs/propuestas/plataforma-y-seguridad.md`, sección 0).
4. Mientras tanto pueden trabajar en paralelo los roles cuyos primeros pasos no tocan `app/main.py` (lista de archivos por
   agente en `docs/propuestas/README.md`). Después, pruebas unificadas y partir `app/main.py` (pasos 1 a 8 de
   `docs/propuestas/arquitectura.md`) antes de las funciones nuevas grandes de la hoja de ruta.
5. plataforma-entrega unifica la versión (archivo `VERSION`) y producto-docs crea `CHANGELOG.md`.

## Fuentes

- Subagentes de Claude Code (formato, campos, `claude --agent`, `isolation: worktree`): https://code.claude.com/docs/en/sub-agents
- Sesiones en paralelo con worktrees en Claude Code: https://code.claude.com/docs/en/worktrees
- Keep a Changelog, en español: https://keepachangelog.com/es-ES/1.1.0/
- Versionado semántico, en español: https://semver.org/lang/es/
- Registros de decisiones de arquitectura (ADR): https://adr.github.io/
- Propietarios de código en GitHub (CODEOWNERS): https://docs.github.com/es/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners
- Git worktree: https://git-scm.com/docs/git-worktree

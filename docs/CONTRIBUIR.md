# Cómo contribuir a ObseX

Guía para cualquier persona o agente de Claude Code que vaya a cambiar el proyecto. Las reglas del producto están en
[`CLAUDE.md`](../CLAUDE.md) y son obligatorias. Quién es dueño de cada archivo y cómo se revisa está en
[`docs/propuestas/equipo-y-proceso.md`](propuestas/equipo-y-proceso.md).

## 1. Antes de empezar

1. Leé `docs/ESTADO.md` (qué está verificado y qué no) y `docs/HOJA_DE_RUTA.md` (qué sigue).
2. Fijate qué archivos vas a tocar y quién es su dueño. Si otro trabajo abierto toca los mismos, coordiná antes.
3. Creá una rama desde `main` actualizado (sección 4). Si vas a trabajar con un agente, usá un worktree propio.

## 2. Preparar el entorno

Requiere Python 3.10 o más y git.

**Linux o macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt     # incluye requirements.txt
playwright install chromium
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
playwright install chromium
```

Si PowerShell no deja activar el entorno, `Set-ExecutionPolicy -Scope Process RemoteSigned` lo permite solo para esa ventana.

No hace falta `.env` para desarrollar ni para probar: sin claves, ObseX corre en **modo de prueba** y lo dice en pantalla. Si
tenés un `.env` con claves en la carpeta, igual definí `MODO=simulado` para todo lo que sea desarrollo y pruebas:
`app/config.py` lee `.env` y, sin esa variable, el servidor usaría las claves reales.

## 3. Correr las pruebas

Todo de una vez, en cualquier sistema: `python -m tests` (los catorce conjuntos; `python -m tests --lista` los muestra y
`python -m tests api navegador` corre solo algunos). Arma cada instancia con sus datos temporales y su puerto. Abajo, cómo
correrlas a mano.

Todas corren en modo de prueba, sin servicios reales. Usá siempre una carpeta de datos propia y vacía (`OBSEX_DATOS`), nunca
`datos/`. **No corras `tests/prueba_claves.py`**: es la única que llama a ElevenLabs y a la API de Claude, y solo se usa si el
equipo lo pide.

### Linux o macOS

```bash
python -m compileall -q app obsex_pc.py iniciar.py tests scripts herramientas
python tests/prueba_llamadas_externas.py
python tests/prueba_modelo_sin_forzar.py

MODO=simulado OBSEX_DATOS=/tmp/obsex-a python iniciar.py --puerto 8000 &
python tests/prueba_api.py http://127.0.0.1:8000
python tests/prueba_navegador.py http://127.0.0.1:8000
```

### Windows (PowerShell)

Abrí dos ventanas. En la primera, el servidor:

```powershell
$env:MODO = "simulado"
$env:OBSEX_DATOS = "$env:TEMP\obsex-a"
python iniciar.py --puerto 8000
```

En la segunda, las pruebas:

```powershell
python -m compileall -q app obsex_pc.py iniciar.py tests scripts herramientas
python tests/prueba_llamadas_externas.py
python tests/prueba_modelo_sin_forzar.py
python tests/prueba_api.py http://127.0.0.1:8000
python tests/prueba_navegador.py http://127.0.0.1:8000
```

Para empezar de cero, cerrá el servidor y borrá la carpeta de `OBSEX_DATOS` (o usá otra).

### Pruebas con instancia propia

`tests/prueba_acceso.py`, `tests/prueba_escritorio.py` y `tests/prueba_cliente_v0.py` necesitan cada una una instancia recién
creada, con su carpeta de datos vacía y su puerto. El comando exacto está en la cabecera de cada archivo. Lo más simple es
`python -m tests acceso` (o el nombre que corresponda), que arma la instancia sola. Ejemplo a mano para el inicio de sesión, en Linux:

```bash
MODO=simulado OBSEX_DATOS=/tmp/obsex-acceso python obsex_pc.py --sin-tunel --puerto 8030 &
python tests/prueba_acceso.py http://127.0.0.1:8030
```

`tests/prueba_escritorio.py` usa los dobles de `tests/falsos/`: en Python (`cloudflared.py`, `navegador.py`, que `obsex_pc.py`
corre con el mismo Python) y en bash. `python -m tests escritorio` elige los de Python y corre también en Windows.

### Integración continua

`.github/workflows/pruebas.yml` corre `python -m tests` (los catorce conjuntos) en cada pull request y en cada push a `main`,
en Ubuntu y en Windows; si algo falla, sube los registros como artefacto. Un pull
request no se fusiona con la integración continua en rojo.

## 4. Ramas

- `main` siempre funciona. No se trabaja directo en `main`.
- Una rama por cambio, desde `main` actualizado: `git switch main && git pull && git switch -c <rama>`.
- Nombre: `<rol>/<tema-corto>` en minúsculas con guiones, por ejemplo `backend-ia/reintentar-a-mano` o
  `diseno-ux/variables-de-color`. Sin agente: `<tema-corto>`.
- Antes de pedir revisión: `git fetch` y `git rebase origin/main`, y volver a correr las pruebas.

**Trabajo en paralelo.** Dos chats de Claude Code en la misma carpeta se pisan. Cada uno en su worktree:

```bash
git worktree add ../obsex-<rol> -b <rol>/<tema> main
cd ../obsex-<rol>
claude --agent <rol>
```

Cada worktree con su `OBSEX_DATOS` y su puerto. Al terminar: `git worktree remove ../obsex-<rol>`.

## 5. Commits

- En español y en infinitivo: "Agregar botón Reintentar", "Corregir envío doble al reconectar".
- Primera línea de hasta 72 caracteres, sin punto final. Si el porqué no es obvio, una línea en blanco y la explicación.
- Un commit hace una cosa. Al fusionar se usa *squash*: en `main` queda un commit por pull request.
- Nunca claves, contraseñas, `.env` ni archivos de `datos/`. Revisá `git diff --staged` antes de cada commit.

## 6. Pull requests

1. Abrilo contra `main` y completá la plantilla (`.github/pull_request_template.md`).
2. Separá lo verificado de lo no verificado: lo que solo pasó en modo de prueba no se presenta como probado en real.
3. Revisión: el dueño del área (persona y, si se usa, su agente) y `seguridad-datos` si toca acceso, secretos, datos o envíos a terceros.
4. Lo aprueba y lo fusiona una persona del equipo que no sea quien lo escribió ni quien dirigió al agente que lo hizo. Ningún
   agente fusiona.

Un pull request está listo cuando cumple la definición de terminado de `docs/propuestas/equipo-y-proceso.md`, sección 5.

## 7. Documentación y versión

- Si cambia el comportamiento, en el mismo pull request: `docs/GUIA.md` y `docs/ESTADO.md`.
- Cada cambio suma una línea en la sección "Sin publicar" de `CHANGELOG.md`.
- Las decisiones que cuestan revertir van en `docs/decisiones/` con la plantilla de `docs/decisiones/README.md`.
- Si agregás o renombrás archivos de `static/`, sumalos a la lista de `static/sw.js` y subí el número de `obsex-vN`.

## 8. Lo que nunca se hace

- Presentar como real algo que salió del modo de prueba, o recortar el rótulo "simulado".
- Aprobar registros automáticamente o completar campos que el relato no trae.
- Exigir conexión o sesión para capturar o enviar.
- Quitar el aviso de que la aplicación no reemplaza el aviso por radio o teléfono.
- Sumar paquetes o frameworks sin una decisión del equipo.
- Usar personas, empresas o yacimientos reales en los ejemplos.

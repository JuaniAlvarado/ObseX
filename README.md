<h1 align="center">ObseX</h1>

<p align="center">
  <strong>Registro de condiciones de seguridad en campo, por voz, desde el celular y sin necesidad de señal.</strong>
</p>

<p align="center">
  Desarrollado en el hackathon <strong>Vaca Muerta Build</strong> (Neuquén, diciembre de 2026) · Vertical HSE · Desafío H02
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PWA-funciona%20sin%20conexi%C3%B3n-5A0FC8" alt="PWA sin conexión">
  <img src="https://img.shields.io/badge/licencia-derechos%20reservados-lightgrey" alt="Licencia">
</p>

---

## El problema

En plantas industriales, las condiciones inseguras (fugas, guardas sueltas, tableros abiertos) se registran en planillas o fichas que se completan tarde, de forma incompleta o directamente no se completan. En campo, quien detecta la condición suele tener las manos ocupadas, no tiene señal y no tiene tiempo de llenar un formulario.

## La solución

ObseX permite registrar una condición observada **en pocos pasos y con la voz**:

1. La persona escanea el **código QR del equipo** con la cámara del celular.
2. **Cuenta lo que ve con la voz** (o lo escribe) y, si quiere, agrega una foto.
3. El registro se guarda en el celular y **se envía solo cuando vuelve la conexión**.
4. En el servidor, la **IA transcribe el audio y ordena el relato** en los campos de la ficha HSE (H02): tipo de condición, lugar, descripción, prioridad sugerida y su motivo. Además marca los datos faltantes y hace una sola repregunta para completarlos.
5. Un **revisor** aprueba, corrige o descarta cada registro y luego lo marca como resuelto.

El mismo QR da acceso al **informe del equipo** (condiciones abiertas y resueltas) y a un **instructivo 3D** con los puntos de inspección.

## Capturas

| Registro por voz | Informe del equipo | Instructivo 3D |
|:---:|:---:|:---:|
| <img src="docs/capturas/registro-celular.png" width="240" alt="Pantalla de registro en el celular"> | <img src="docs/capturas/informe-equipo.png" width="240" alt="Informe de condiciones del equipo"> | <img src="docs/capturas/instructivo-holograma.png" width="240" alt="Instructivo 3D tipo holograma"> |

**Aplicación de escritorio: bandeja del revisor**

<img src="docs/capturas/aplicacion-pc.png" alt="Aplicación de escritorio con la bandeja del revisor, prioridades y campos editables">

**Inicio de sesión**

<img src="docs/capturas/inicio-sesion.png" alt="Pantalla de inicio de sesión de la aplicación de escritorio">

**Equipos y hoja de QR imprimible**

<img src="docs/capturas/equipos-qr.png" alt="Gestión de equipos y hoja de códigos QR">

<sub>Capturas tomadas en modo de prueba, con datos y equipos de ejemplo. En este modo la estructuración del relato usa reglas simples en lugar del modelo de lenguaje.</sub>

## Funcionalidades

- **Captura por voz o texto**, con foto opcional, pensada para usar con una mano y en pocos segundos.
- **Funciona sin conexión** (PWA con service worker e IndexedDB). Los envíos se reintentan automáticamente y nunca se duplican.
- **QR por equipo**: identifica el equipo y su ubicación sin que la persona tenga que describirlos.
- **Estructuración con IA**: transcripción con ElevenLabs y estructuración con Claude (Anthropic), con salida validada contra un esquema JSON y un reintento automático. Si la IA falla, el registro pasa a carga manual con el motivo visible; **nunca se inventan datos**.
- **Prioridad sugerida y alerta de peligro inmediato**, siempre con su justificación.
- **Revisión humana**: bandeja priorizada, campos editables, distinción entre lo dicho y lo inferido por la IA, estados aprobada, corregida, descartada y resuelta.
- **Exportación** a CSV e impresión o PDF de cada registro.
- **Instructivo 3D interactivo** con puntos de inspección numerados.
- **Aplicación de escritorio para Windows** (`ObseX.exe`): arranca el servidor, abre un túnel https para los celulares y muestra la bandeja, los equipos y el QR de conexión en una ventana propia. No requiere instalar Python.
- **Inicio de sesión** con correos habilitados y roles (operador y revisor), contraseña guardada con PBKDF2 y bloqueo ante intentos fallidos.
- **Interfaz desacoplada**: un cliente JavaScript listo para conectar interfaces externas (por ejemplo, una hecha con v0 de Vercel) al mismo servidor.

## Arquitectura

```mermaid
flowchart LR
    subgraph Celular["Celular (PWA)"]
        QR[Escaneo de QR] --> Captura[Voz, texto y foto]
        Captura --> IDB[(IndexedDB<br/>cola sin conexión)]
    end
    IDB -- "envío al reconectar" --> API
    subgraph Servidor["Servidor (FastAPI)"]
        API[API REST] --> STT[ElevenLabs<br/>voz a texto]
        STT --> LLM[Claude<br/>estructuración]
        LLM --> Val[Validación<br/>con esquema JSON]
        Val --> DB[(SQLite)]
    end
    DB --> Revisor[Panel del revisor]
    DB --> Informe[Informe por equipo]
```

| Capa | Tecnología |
|---|---|
| Servidor | Python 3.10+, FastAPI, Uvicorn, SQLite |
| Interfaz | HTML, CSS y JavaScript sin frameworks, Canvas 2D para el modelo 3D, PWA, tipografía Plus Jakarta Sans incluida |
| Escritorio | Lanzador en C (compilado con Zig) y Python 3.12 embebido; túnel con Cloudflare Tunnel |
| IA | Anthropic Claude (estructuración), ElevenLabs Scribe (transcripción) |
| Calidad | Doce conjuntos de pruebas automáticas (API, integraciones, modo de prueba, configuración, migraciones, rutas, interfaz, inicio de sesión, aplicación de escritorio, cliente externo y otros, con Playwright); los doce corren en GitHub Actions, en Linux y Windows, junto con chequeos estáticos |

## Inicio rápido

### Windows (sin instalar nada)

1. Descargar el paquete `ObseX-Windows.zip` desde la sección **Releases** del repositorio.
2. Descomprimir la carpeta completa y abrir **`ObseX.exe`**.
3. Opcional: `Crear acceso directo en el escritorio.bat` deja un ícono de ObseX en el escritorio.

La primera vez, Windows puede mostrar "Windows protegió su PC" porque el ejecutable no tiene firma digital: se abre con **Más información → Ejecutar de todas formas**. Desde el código fuente, en Windows, `Abrir ObseX.bat` hace lo mismo usando el Python instalado.

### Desde el código fuente (Windows, macOS o Linux)

Requiere Python 3.10 o superior.

```bash
# desde la carpeta del proyecto
pip install -r requirements.txt
cp .env.example .env        # en Windows: copy .env.example .env
python iniciar.py
```

| Pantalla | Dirección |
|---|---|
| Registro (celular) | http://localhost:8000 |
| Revisor | http://localhost:8000/revisor.html |
| Equipos y hoja de QR | http://localhost:8000/equipos.html |

`iniciar.py` escucha solo en esta computadora; para abrirlo a la red local, `python iniciar.py --red`, o `--host DIRECCIÓN` para una sola dirección (definí antes `PIN_REVISOR` o el inicio de sesión, o la bandeja queda abierta para esa red). Para la versión de escritorio, con túnel y ventana propia: `python obsex_pc.py`.

Sin claves configuradas, la aplicación funciona en **modo de prueba** y lo indica en pantalla. Para usar la IA real, completar `ANTHROPIC_API_KEY` y `ELEVENLABS_API_KEY` en `.env`. El `.env` y los datos se pueden sacar de la carpeta del programa con `OBSEX_CONFIG` y `OBSEX_DATOS` (ver la [guía técnica](docs/GUIA.md#2-configuración)). Para usarla desde un celular hace falta https; ver la [guía técnica](docs/GUIA.md#3-uso-desde-el-celular-https).

## Estructura del proyecto

```
app/              servidor: rutas, IA, base de datos, validación y configuración
static/           interfaz: pantallas, estilos, tipografía, service worker, íconos y modelo 3D
prompts/          instrucciones y esquema de respuesta de la IA
integraciones/v0/ cliente JavaScript y guía para conectar una interfaz hecha en v0
fuentes_lanzador/ código fuente del lanzador ObseX.exe
tests/            pruebas automáticas
scripts/          utilidades (generación de capturas)
herramientas/     guiones para grabar el video de demostración
docs/             guía técnica, estado, hoja de ruta, decisiones (ADR), propuestas, cómo contribuir, material del hackathon y capturas
.claude/agents/   definiciones del equipo de agentes de Claude Code, uno por área
CLAUDE.md         contexto e instrucciones para trabajar el proyecto con Claude Code
iniciar.py        arranque del servidor
obsex_pc.py       arranque de la aplicación de escritorio (servidor, túnel y ventana)
```

## Pruebas

```bash
pip install -r requirements-dev.txt && playwright install chromium
python -m tests                                            # las doce pruebas
python -m tests api navegador                              # solo esas
python herramientas/ci/todos.py                            # chequeos estáticos, en segundos
```

Todas corren en modo de prueba, sin llamar a ElevenLabs ni a Claude. Cada prueba también se puede correr sola; el comando está en la cabecera de su archivo y en la [guía técnica](docs/GUIA.md#8-pruebas-y-estado-de-validación).

El detalle de qué cubre cada conjunto y qué falta validar en condiciones reales está en la [guía técnica](docs/GUIA.md#8-pruebas-y-estado-de-validación).

## Documentación

El [estado del proyecto](docs/ESTADO.md) dice qué está verificado con servicios reales y qué no, y la [hoja de ruta](docs/HOJA_DE_RUTA.md), qué sigue.

La [guía técnica](docs/GUIA.md) cubre la configuración, la aplicación de escritorio, el uso desde el celular, los códigos QR, cada pantalla, el funcionamiento del servidor, la integración con interfaces externas, el inicio de sesión, la personalización, la privacidad de los datos, los límites conocidos y la solución de problemas.

## Equipo

| Integrante | Rol |
|---|---|
| **Juan Alvarado** | Desarrollador Backend |
| **Lautaro Kidyba** | Analista de Datos |
| **Santiago Cheuqueta** | Diseñador Gráfico |

## Licencia

© 2026 Juan Alvarado, Lautaro Kidyba y Santiago Cheuqueta. Todos los derechos reservados. Ver [LICENSE](LICENSE).

Incluye [QR Code Generator for JavaScript](static/vendor/qrcode.js) de Kazuhiko Arase (licencia MIT) y la tipografía [Plus Jakarta Sans](static/fonts/OFL.txt) (SIL Open Font License 1.1).

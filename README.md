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

Además de equipos, ObseX lleva la **flota**: cada vehículo tiene su QR por patente, sus vencimientos (VTV/RTO, seguro y service) y su historial de fallas. Cada caso, equipo, vehículo o período se puede **imprimir, guardar en PDF o mandar por correo** como informe.

## Capturas

| Registro por voz | Informe del equipo | Instructivo 3D | Vehículo por QR |
|:---:|:---:|:---:|:---:|
| <img src="docs/capturas/registro-celular.png" width="200" alt="Pantalla de registro en el celular"> | <img src="docs/capturas/informe-equipo.png" width="200" alt="Informe de condiciones del equipo"> | <img src="docs/capturas/instructivo-holograma.png" width="200" alt="Instructivo 3D tipo holograma"> | <img src="docs/capturas/vehiculo-celular.png" width="200" alt="Vehículo fuera de servicio leído por QR"> |

**Aplicación de escritorio: bandeja de revisión**

<img src="docs/capturas/aplicacion-pc.png" alt="Bandeja de revisión con el paso a paso del caso, prioridades y campos editables">

**Flota: vehículos por patente, vencimientos y QR**

<img src="docs/capturas/flota.png" alt="Flota con patentes, kilometraje, vencimientos de VTV, seguro y service, situación y etiquetas QR">

**Informes para imprimir, guardar en PDF o enviar**

<img src="docs/capturas/informe-flota.png" alt="Informe de flota con vencimientos y vehículos fuera de servicio">

**Inicio de sesión**

<img src="docs/capturas/inicio-sesion.png" alt="Pantalla de inicio de sesión con fondo fijo y tarjeta de vidrio">

**Equipos y hoja de QR imprimible**

<img src="docs/capturas/equipos-qr.png" alt="Equipos con responsable, próximo service y hoja de códigos QR">

<sub>Capturas tomadas en modo de prueba, con datos, personas, equipos y patentes ficticios (`python scripts/capturas.py`). En este modo la estructuración del relato usa reglas simples en lugar del modelo de lenguaje, y la pantalla lo indica con el rótulo "simulado".</sub>

## Funcionalidades

- **Captura por voz o texto**, con foto opcional, pensada para usar con una mano y en pocos segundos.
- **Funciona sin conexión** (PWA con service worker e IndexedDB). Los envíos se reintentan automáticamente y nunca se duplican.
- **QR por equipo**: identifica el equipo y su ubicación sin que la persona tenga que describirlos.
- **Estructuración con IA**: transcripción con ElevenLabs y estructuración con Claude (Anthropic), con salida validada contra un esquema JSON y un reintento automático. Si la IA falla, el registro pasa a carga manual con el motivo visible; **nunca se inventan datos**.
- **Prioridad sugerida y alerta de peligro inmediato**, siempre con su justificación.
- **Revisión humana**: bandeja priorizada con buscador, campos editables, distinción entre lo dicho y lo inferido por la IA, estados aprobada, corregida, descartada y resuelta.
- **Flota**: vehículos por patente y modelo, con kilometraje, responsable, vencimientos de VTV/RTO, seguro y service (avisa lo vencido y lo que vence en 30 días) y estado fuera de servicio, que el celular muestra al escanear el QR.
- **Informes** del período, de un equipo o vehículo, de la flota, de los equipos y de cada caso, con firmas: se imprimen, se guardan en PDF, se copian o se abren en el correo. Exportación a CSV.
- **Instructivo 3D interactivo** con puntos de inspección numerados.
- **Aplicación de escritorio para Windows** (`ObseX.exe`): arranca el servidor, abre un túnel https para los celulares y, en una ventana propia con barra lateral, muestra la bandeja, los informes, los equipos, la flota y la conexión (con el QR para el celular). No requiere instalar Python.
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
    DB --> Informe[Informes: período, activo, flota, equipos y caso]
    DB --> Flota[Equipos y flota]
```

| Capa | Tecnología |
|---|---|
| Servidor | Python 3.10+, FastAPI, Uvicorn, SQLite |
| Interfaz | HTML, CSS y JavaScript sin frameworks, Canvas 2D para el modelo 3D, PWA, tipografía Plus Jakarta Sans incluida |
| Escritorio | Lanzador en C (compilado con Zig) y Python 3.12 embebido; túnel con Cloudflare Tunnel |
| IA | Anthropic Claude (estructuración), ElevenLabs Scribe (transcripción) |
| Calidad | Catorce conjuntos de pruebas automáticas (llamadas a ElevenLabs y Claude contra servidores simulados, modelo que rechaza la herramienta obligatoria, modo de prueba, configuración, migraciones, rutas, conjuntos de datos de IA y de campo, webhook, API, interfaz con Playwright, cliente externo, inicio de sesión y aplicación de escritorio); los catorce corren en GitHub Actions, en Linux y Windows, y aparte los chequeos estáticos (Python 3.10 y 3.14) |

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
| Flota | http://localhost:8000/flota.html |
| Informes | http://localhost:8000/informe.html |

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
herramientas/     ci/: chequeos estáticos (python herramientas/ci/todos.py); video/: guiones para grabar el video de demostración
docs/             guía técnica, estado, hoja de ruta, decisiones (ADR), propuestas, cómo contribuir, material del hackathon y capturas
.claude/agents/   definiciones del equipo de agentes de Claude Code, uno por área
CLAUDE.md         contexto e instrucciones para trabajar el proyecto con Claude Code
iniciar.py        arranque del servidor
obsex_pc.py       arranque de la aplicación de escritorio (servidor, túnel y ventana)
```

## Pruebas

```bash
pip install -r requirements-dev.txt && playwright install chromium
python -m tests                                            # las catorce pruebas (--lista muestra los nombres)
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

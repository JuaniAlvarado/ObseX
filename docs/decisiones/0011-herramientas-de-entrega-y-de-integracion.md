# 0011. Herramientas de entrega y de integración

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño, herramienta por herramienta (no hace falta aceptarlas juntas). Prepara la decisión arquitectura;
  opinan plataforma-entrega (instalador, servicio, contenedor), calidad-pruebas (SBOM), seguridad-datos (criptografía, SFTP) y
  backend-ia (IA local)
- **Origen:** investigación de Vaca Muerta (`docs/investigacion/README.md`, sección 6, cambios 16, 17, 23, 25, 27, 30, 31 y 32,
  marcados **[Excepción]**; detalle en `docs/investigacion/instalacion.md` e `integracion.md`), aprobada para sumar al plan el
  10/12/2026; hitos H8, H22, H23 y H24 a H27 de `docs/propuestas/enterprise/roadmap.md`
- **Relacionado:** ADR 0001 (pocas dependencias), ADR 0005 (dónde corre), ADR 0006 (OIDC), ADR 0007 (pruebas y CI en Windows);
  decisión confirmada 8 del roadmap ("ninguna excepción a la regla 8 en este plan")

## Contexto

- La regla 8 de `CLAUDE.md` habla de lo que corre **en ejecución**: `fastapi`, `uvicorn` y `python-multipart`
  (`requirements.txt:2-4`), y llamadas externas con `urllib`. El dueño confirmó que en este plan no entra ninguna excepción.
- La investigación propone ocho herramientas que no están hoy en el proyecto. No son todas del mismo tipo:
  - **De construcción o desarrollo:** corren en la máquina del equipo o en la CI y producen un archivo; no viajan dentro del
    producto ni corren en la PC o el servidor del cliente. La regla 8 no las alcanza, pero la misma regla pide "no sumes
    paquetes … sin acordarlo", y ADR 0001 pide registrar el porqué.
  - **De ejecución:** se instalan junto al producto o corren al lado de él en la casa del cliente. Una de ellas cambia
    `requirements.txt` (criptografía para OIDC, SFTP); otras son binarios o procesos aparte (WinSW, contenedor, IA local, TWA).
- Ya hay un precedente de herramienta de construcción: `fuentes_lanzador/construir.sh:1-2` compila `ObseX.exe` con `zig`
  (`pip install ziglang`), que no viaja en el producto.
- `requirements.txt` fija solo las tres dependencias directas; las que ellas traen (por ejemplo las de `fastapi`) no están
  fijadas ni listadas. Esto importa para el SBOM (más abajo).
- La CI corre hoy solo en `ubuntu-latest` (`.github/workflows/pruebas.yml:12`); ADR 0007 (aceptado) suma la fila de Windows.
- Los costos citados salen de la investigación, con sus marcas: lo que dice **sin confirmar** sigue sin confirmar acá.

## Opciones, por herramienta

Para cada una: qué es, la alternativa sin herramienta nueva, costo, riesgo y la recomendación.

### Grupo 1. Construcción o desarrollo (no se ejecutan en el producto)

#### 1.1 Inno Setup (instalador para Windows, hito H22, cambio 16)

| | Inno Setup | Alternativa sin herramienta nueva | WiX |
|---|---|---|---|
| **Qué** | Compilador de instaladores `.exe`; corre en la CI de Windows | El zip de hoy (Release con `runtime/` y `ObseX.exe`) más un script de PowerShell firmado que copia a Program Files, crea `%ProgramData%\ObseX` y registra la tarea programada | Instalador `.msi` |
| **Costo** | Uso comercial permitido por la licencia; la página de compra pide licencia a usuarios comerciales con más de USD 5.000 de ingresos, "no estrictamente obligatoria" (investigación, instalacion.md:39-43). Precio **sin confirmar** | Horas del equipo; desinstalar y la instalación silenciosa hay que escribirlos | Desde la v6, patrocinio obligatorio para organizaciones con más de USD 10.000 de ingresos, monto sin publicar; desde la v7, aceptar una EULA (instalacion.md:36-38) |
| **Riesgo** | Bajo: no toca el producto; si se deja, se vuelve al zip | TI de una operadora suele pedir un instalador con instalación silenciosa estándar; un script tiene más chance de ser rechazado por directivas de ejecución de PowerShell [inferencia] | Curva más larga |
| **Dependencias** | Ninguna en ejecución | Ninguna | Ninguna en ejecución |

**Recomendación: aceptar Inno Setup** como herramienta de construcción para H22, con la licencia comercial a cargo de una
persona cuando la sociedad facture (tarea T1). La firma (`signtool` del SDK de Windows, que ya trae `windows-latest` [no
verificado en esta sesión]) va en el mismo paso y necesita el certificado OV de la tarea T8; sin certificado el instalador sale
rotulado "sin firmar".

#### 1.2 SBOM y análisis de vulnerabilidades en la CI (hito H23, cambio 23)

| | Herramientas de terceros en la CI | Alternativa sin herramienta nueva |
|---|---|---|
| **Qué** | Un generador de SBOM CycloneDX para Python y un analizador de vulnerabilidades de dependencias, instalados solo en el paso de la CI | Script propio `herramientas/sbom.py` con la biblioteca estándar: recorre `importlib.metadata` desde las tres dependencias de `requirements.txt` siguiendo `Requires-Dist`, escribe `sbom.cdx.json` (nombre, versión, licencia declarada, hash del paquete instalado) y consulta la API pública de OSV con `urllib` para las vulnerabilidades |
| **Costo** | Gratis [licencias a verificar antes de aceptar]; un paso más en la CI | Un día de trabajo [estimación]; mantener el formato CycloneDX a mano |
| **Riesgo** | Bajo: si la herramienta cambia, se fija la versión; no viaja en el producto | Que el SBOM propio no cumpla los "2026 Minimum Elements" (qué elementos agrega **sin verificar** en la investigación, instalacion.md:215-218) |
| **Dependencias** | Solo en `requirements-dev.txt` o en el paso de la CI | Ninguna; la consulta a OSV sale desde la CI, no desde el producto |

**Recomendación: empezar por el script propio** (encaja con el estilo del proyecto y con ADR 0007: orquestador propio, falsos
en Python) y aceptar la herramienta de terceros solo si un cliente rechaza el SBOM propio. En los dos casos el SBOM tiene que
listar **también las dependencias transitivas** que viajan en `runtime/`, no solo las tres de `requirements.txt`. Por eso
corrijo el "hecho cuando" de H23 en el roadmap: la prueba compara el SBOM contra lo instalado en el entorno de la versión.

### Grupo 2. Ejecución (corren en la casa del cliente)

Ninguna de estas se acepta en este plan (decisión confirmada 8). Lo que sigue deja escrito qué se haría en vez de ellas y qué
tendría que pasar para reabrirlas.

#### 2.1 WinSW (servicio de Windows, hitos H8 y H22, cambio 17)

| | WinSW 2.x | Alternativa sin herramienta nueva |
|---|---|---|
| **Qué** | Un `.exe` con un XML que registra un servicio de Windows; necesita .NET Framework 4.6.2 o posterior (instalacion.md:51-55) | **Programador de tareas de Windows**: tarea "al iniciar el sistema", con una cuenta de permisos mínimos sobre la carpeta de datos, "reiniciar si falla" y sin sesión iniciada. Se registra con `schtasks` o PowerShell desde el instalador |
| **Costo** | Gratis [licencia a verificar]; un binario de terceros que se distribuye y se actualiza | Ninguno |
| **Riesgo** | Binario de terceros con su propia superficie de ataque; .NET Framework en la PC del cliente | Algunas áreas de TI miran la lista de servicios y no la de tareas; el reinicio ante fallas es menos fino que el de un servicio [inferencia] |

**Recomendación: no aceptar ahora.** H8 usa el Programador de tareas. Reabrir si TI de un cliente exige un servicio de Windows
"de verdad" por escrito.

#### 2.2 Docker o Podman (modalidad B, hito H24, cambio 25)

| | Imagen de contenedor | Alternativa sin herramienta nueva |
|---|---|---|
| **Qué** | Imagen con Python, las tres dependencias y la aplicación | Paquete para Linux con un entorno de Python, `pip install -r requirements.txt` y una unidad de systemd (está en H24) |
| **Costo** | Mantener la imagen y su base; el motor lo pone el cliente | Guía y unidad de systemd; probarla en la CI de Ubuntu |
| **Riesgo** | Imagen base con vulnerabilidades que hay que seguir; datos en un volumen que hay que documentar | Más pasos manuales para TI |
| **Dependencias** | Ninguna nueva en `requirements.txt`; el motor de contenedores en el servidor del cliente | Ninguna |

**Recomendación: no aceptar ahora; aceptar como herramienta de despliegue el día que un cliente de la modalidad B la pida.**
No cambia `requirements.txt`, así que es la primera candidata a aceptarse cuando llegue ese pedido.

#### 2.3 Criptografía para OIDC (cambio 27)

Ya está planteada en el [ADR 0006](0006-excepcion-regla-8-ingreso-corporativo.md). Este ADR no la decide: la alternativa sin
dependencia es la opción b' de ese ADR (`id_token` recibido directo del proveedor, sin verificar la firma, con emisor,
audiencia, vencimiento y `nonce`). La investigación dice haberla validado contra la especificación (README, sección 3). La
dependencia criptográfica solo haría falta para **recibir tokens de otros sistemas**, que no está en el plan.
**Recomendación: no aceptar; seguir con b' cuando se haga el punto 2.1.**

#### 2.4 IA local (hito H26, cambio 30)

| | IA local como proceso aparte | Alternativa sin herramienta nueva |
|---|---|---|
| **Qué** | Voz a texto local (faster-whisper) y un modelo servido por Ollama, en un proceso separado al que `app/ia.py` llama por HTTP con `urllib`; `requirements.txt` no cambia | Modo **"sin IA externa"** (H24): el relato llega escrito y la ficha se completa a mano, rotulada "sin IA" |
| **Costo** | GPU y VRAM **sin confirmar**; modelos de 5 a 19 GB (instalacion.md:127); medir la calidad en español rioplatense, que no está medida | Ninguno |
| **Riesgo** | Fichas peores que con Claude, con la regla 3 (no inventar) en juego; dos procesos para instalar y actualizar | El operador escribe en vez de hablar |

**Recomendación: no aceptar ahora; ofrecer el modo "sin IA externa".** Reabrir solo con un cliente que la pague y con una
medición de calidad contra la ficha de Claude sobre relatos reales del cliente.

#### 2.5 SFTP (hito H25, cambio 31)

| | Biblioteca SFTP (por ejemplo `paramiko`) | Alternativas sin herramienta nueva |
|---|---|---|
| **Qué** | Dependencia nueva en `requirements.txt` | 1) FTPS con `ftplib.FTP_TLS` y `prot_p()` (biblioteca estándar, integracion.md:222); 2) carpeta de red en la planta; 3) CSV por HTTPS con clave de integración (H16); 4) el cliente `sftp` de OpenSSH que trae Windows 10 y 11 y casi todo Linux, llamado con `subprocess` en modo por lotes con clave [no verificado en esta sesión] |
| **Costo** | Dependencia con sus propias dependencias criptográficas | 1-3: ninguno; 4: depende de un programa del sistema operativo |
| **Riesgo** | Rompe la regla 8 | 4: los mensajes de error de un programa externo son más difíciles de probar |

**Recomendación: no aceptar.** Ofrecer primero 3 y 1; si un cliente exige SFTP, probar 4 con un servidor simulado en `tests/`
antes de pensar en la dependencia.

#### 2.6 Envoltorio TWA para Android (hito H27, cambio 32)

| | TWA armado con Bubblewrap | Alternativa sin herramienta nueva |
|---|---|---|
| **Qué** | Una aplicación de Android que abre la página instalable; la arma Bubblewrap (construcción) pero el `.apk` corre en los celulares (ejecución) | La página instalable de hoy, distribuida como web link de Managed Google Play o web clip por MDM |
| **Costo** | Cuenta de desarrollador (USD 25 una vez, fuente vista por búsqueda); dominio fijo con Digital Asset Links; verificación de desarrolladores de Android, con alcance para apps privadas **sin confirmar** (instalacion.md:194-212) | Ninguno |
| **Riesgo** | Otro canal de entrega que mantener y firmar; la verificación de Android puede cambiar | Que un MDM no deje instalar páginas o que el micrófono falle en celulares de gama baja (no medido) |

**Recomendación: no aceptar ahora.** Reabrir solo si la prueba manual en celulares reales (tarea T11) muestra que la página
instalable no alcanza.

## Recomendación

- **Aceptar ahora, como herramientas de construcción:** Inno Setup (H22). El SBOM, con script propio.
- **No aceptar ahora, con su alternativa ya planificada:** WinSW (Programador de tareas, H8), contenedor (systemd, H24),
  criptografía (b' del ADR 0006), IA local (modo "sin IA externa", H24), SFTP (CSV por HTTPS y FTPS, H16 y H25) y TWA (página
  instalable con MDM).
- Cada herramienta que se acepte más adelante se registra con una línea en este ADR (fecha, quién y qué cliente la pidió) o con
  un ADR que lo reemplace si cambia la regla 8.

## Consecuencias

- **Se gana:** H22 tiene camino sin esperar a nadie más que la compra del certificado; ningún hito del piloto depende de una
  herramienta de ejecución nueva; cada pedido de un cliente tiene una respuesta escrita ("esto lo hacemos así, sin agregar nada").
- **Se pierde:** el arranque con tarea programada puede no conformar a TI de una operadora; el SBOM propio hay que mantenerlo;
  sin IA local no se puede vender a una red completamente cerrada con voz.
- **Queda pendiente:** verificar las licencias marcadas antes de aceptar; precio de la licencia de Inno Setup; que `signtool`
  esté en `windows-latest`; que el cliente `sftp` del sistema sirva en modo por lotes en Windows.

## Qué la haría cambiar

- Un cliente que exige por escrito un servicio de Windows, un contenedor, SFTP o IA local, y lo paga.
- Que la prueba en celulares reales muestre que la página instalable no graba o no mantiene la cola.
- Que un cliente rechace el SBOM propio.
- Que la licencia de Inno Setup cambie a obligatoria con un costo que no cierre: volver al zip con script de PowerShell.

## Dónde se ve en el código

Hoy en ningún lado: no hay instalador, ni SBOM, ni servicio. Lugares previstos:

- Instalador: carpeta nueva `instalador/` (guion de Inno Setup) y un trabajo de la CI en Windows (`.github/workflows/pruebas.yml`),
  junto a `fuentes_lanzador/`.
- SBOM: `herramientas/sbom.py` y su paso en la CI.
- Tarea programada: la registra el instalador; la lógica de arranque sigue en `obsex_pc.py` e `iniciar.py`.
- `requirements.txt` no cambia con nada de este ADR.

## Cómo se verifica

- Una prueba de la CI falla si `requirements.txt` tiene algo más que `fastapi`, `uvicorn` y `python-multipart` (la propone
  calidad-pruebas junto con H23; hoy no existe).
- El "hecho cuando" de H22 (instalar en silencio, desinstalar conserva los datos, firma verificada o rotulada "sin firmar") y el de
  H23 (el SBOM lista lo instalado en el entorno de la versión, con las dependencias transitivas).
- Revisión: todo pull request que agregue un binario, una imagen o un paquete cita este ADR y la línea de aceptación.

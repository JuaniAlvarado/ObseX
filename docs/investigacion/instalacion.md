# Instalación y despliegue: como cualquier programa y en servidores del cliente

Fecha: 10/12/2026. Informe del equipo de investigación, guardado tal cual se verificó. Índice y conclusiones en `README.md`.

Consultado el 10/12/2026 y verificado contra las fuentes el mismo día. Leí `README.md`, `docs/ESTADO.md`, `docs/propuestas/producto.md`, `docs/propuestas/plataforma-y-seguridad.md`, `fuentes_lanzador/lanzador.c`, `fuentes_lanzador/construir.sh`, `obsex_pc.py`, `app/config.py`, `iniciar.py` y partes de `static/app.js` y `app/ia.py`. No escribí archivos en el repositorio.

Convenciones:
- **"Sin confirmar"**: no encontré una fuente primaria que lo diga.
- **[Inferencia]**: razonamiento del área, no un dato.
- **[Corregido]**: el dato o la fuente cambió en la verificación.

## Hallazgos (con fuentes)

### 0. Lo que muestra el código para este tema (verificado por lectura; no se volvió a revisar en esta pasada)

- **Lanzador actual.** `ObseX.exe` (`fuentes_lanzador/lanzador.c`) es un ejecutable en C compilado con zig.
  - Permite una sola instancia (mutex `Local\ObseX_PC_instancia_unica`).
  - Corre `runtime\pythonw.exe -I obsex_pc.py`.
  - Se distribuye como `.zip` sin firmar. El README le pide al usuario "Más información, Ejecutar de todas formas".
  - No tiene instalador, desinstalación, entrada en el menú Inicio, actualización ni modo silencioso.
- **Todo en un proceso.** `obsex_pc.py` arranca tres cosas: uvicorn en un hilo, el túnel rápido `cloudflared` (con una dirección `*.trycloudflare.com` que cambia en cada arranque) y la ventana de Chrome o Edge. Al cerrar la ventana se apaga el servidor (`obsex_pc.py:204-236`). Un servicio de Windows necesita lo contrario: un servidor sin ventana que siga andando aunque nadie haya iniciado sesión.
- **Datos y configuración junto al programa.**
  - `datos_dir()` usa `RAIZ/datos`, salvo que exista `OBSEX_DATOS` (`app/config.py:37-41`).
  - `.env` se lee de `RAIZ/.env` (`app/config.py:15`), y `obsex_pc.py:33-34` lo crea ahí.
  - Un usuario común no puede escribir en `C:\Program Files`. Si se instala ahí, la aplicación falla o Windows virtualiza las escrituras. Además, desinstalar borraría los datos.
- **Red.** `iniciar.py:48` escucha en `0.0.0.0` (hallazgo S6, ya documentado).
- **Hace falta https para grabar.** `static/app.js:112` lo exige: "Para grabar hace falta abrir la aplicación con https." Cualquier instalación en planta sin TLS deja al celular sin voz.
- **Almacenamiento persistente.** `static/app.js:596` ya pide `navigator.storage.persist()`. El manifiesto PWA existe (`static/manifest.webmanifest`, `display: standalone`).
- **Proxy.** Las llamadas a ElevenLabs y Claude usan `urllib.request.urlopen` con la configuración por defecto (`app/ia.py:61,99`).

### 1. Windows: instalador, servicio, firma, distribución corporativa

**Instaladores**

- **WiX Toolset** genera MSI.
  - Desde la v6 rige la "Open Source Maintenance Fee": las organizaciones con más de USD 10.000 de ingresos anuales tienen que patrocinar a `wixtoolset` en GitHub. La página no dice el monto.
  - Desde la v7 además hay que aceptar la EULA con el identificador `wix7`, de una de estas formas: `AcceptEula` en el `.wixproj`, `-acceptEula wix7` en `wix build`, o `wix eula accept wix7`.
  - https://docs.firegiant.com/wix/osmf/
- **Inno Setup** genera EXE. **[Corregido]**
  - Su licencia permite el uso "for any purpose, including commercial applications", siempre que se conserven los avisos de copyright. https://spdx.org/licenses/InnoSetup.html
  - La página de compra pide que "all commercial users" compren licencia "regardless of the version being used", y aclara que no es "strictly required". Cuenta como usuario comercial una organización con fines de lucro, o una persona que trabaja con fines de lucro, con ingresos anuales de más de USD 5.000. https://jrsoftware.org/isorder.php
  - Las licencias comerciales se introdujeron con la 6.5.0 (12/08/2025), según el anuncio de esa versión (https://groups.google.com/g/innosetup-announce/c/xFoxpW036-w). Esta fuente la encontré por búsqueda; no abrí el anuncio.
- **MSIX con servicios**
  - Requiere Windows 10 versión 2004 o posterior, y permisos de administrador para instalar.
  - Para declarar el servicio en el manifiesto hace falta una "restricted capability".
  - No admite servicios con dependencias fuera del paquete.
  - https://learn.microsoft.com/en-us/windows/msix/packaging-tool/convert-an-installer-with-services

**Envoltorios de servicio**

- **WinSW:**
  - La rama 2.x sigue activa: la v2.14.2 es del 29/11/2026. La 3.x sigue en alfa (3.0.0-alpha.11, del 29 de enero; la página no muestra el año).
  - **[Corregido]** La 2.x ofrece ejecutables para .NET Framework 4.6.2 o posterior y para .NET 8, este último en desuso (https://github.com/winsw/winsw/tree/v2).
  - La 3.x trae ejecutables nativos de 64 y 32 bits basados en .NET 7, para equipos sin .NET Framework.
  - https://github.com/winsw/winsw/releases, https://winsw.github.io/v3/
- **NSSM:** la última versión estable es la 2.24, del 31/08/2014. La última prueba destacada (2.24-101-g897c7ad) es del 26/04/2017. https://nssm.cc/download
- **pywin32** (servicio en Python puro): no lo verifiqué en una fuente. Sería una dependencia nueva de ejecución, contra la regla 8.

**Firma de código** (página de Microsoft actualizada el 10/11/2026: https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options)

- **Azure Artifact Signing** (antes Trusted Signing) cuesta unos USD 9,99 por mes. **No está disponible para organizaciones argentinas.**
  - **[Corregido]** Las dos páginas de Microsoft dan listas distintas de países.
  - La página de opciones de firma dice: organizaciones en EE.UU., Canadá, UE y Reino Unido; personas solo en EE.UU. y Canadá.
  - La guía de inicio (actualizada el 20/11/2026) amplía Public Trust para organizaciones a Australia, Nueva Zelanda, Japón, Corea del Sur, Singapur, Suiza, Noruega e Israel. Las restricciones geográficas no rigen para Private Trust.
  - Argentina no figura en ninguna de las dos. https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart
- **Certificado OV:** de USD 150 a 300 por año. Desde junio de 2023 la clave privada tiene que estar en un HSM o en un token de hardware (por exigencia del CA/Browser Forum, según Microsoft).
- **EV:** USD 400 o más por año. Desde 2024 ya no saltea SmartScreen: la reputación se construye igual que con OV.
- **Vigencia máxima:** desde el 1/3/2026, 460 días para todo certificado público de firma de código. Antes eran 39 meses. Lo fijó la votación CSC-31, adoptada el 17/11/2025. https://cabforum.org/2025/11/17/ballot-csc-31-maximum-validity-reduction
- **Certificado autofirmado:** sirve para distribución interna si TI lo instala como raíz de confianza por Intune o por directiva de grupo (GPO).

**Intune (Win32)** (página actualizada el 12/11/2026)

- La instalación tiene que ser silenciosa: "Microsoft Intune does not support interactive application installations".
- El paquete se arma en formato `.intunewin` con Microsoft Win32 Content Prep Tool, con reglas de detección. El tope es de 30 GB por aplicación.
- Puede usar un script de PowerShell como instalador, de hasta 50 KB.
- Si el equipo se da de baja de Intune, la aplicación no se desinstala sola.
- La página menciona Microsoft Configuration Manager (SCCM) como alternativa para clientes conectados a la nube. No verifiqué requisitos propios de SCCM.
- https://learn.microsoft.com/en-us/intune/intune-service/apps/apps-win32-app-management

**Antivirus y EDR corporativo:** no encontré requisitos públicos confirmados. Lo único firme es que, sin firma, "enterprises may block entirely" (página de firma de Microsoft).

### 2. Servidor del cliente (on-premise) y redes cerradas

**Túnel con nombre de Cloudflare**

- Se instala como servicio con `cloudflared.exe service install`, desde una consola de administrador.
- Necesita un `config.yml` con el UUID del túnel y la ruta del archivo de credenciales `.json`, copiado a `systemprofile\.cloudflared`. https://developers.cloudflare.com/tunnel/advanced/local-management/as-a-service/windows/
- Solo usa conexiones salientes, pero al **puerto 7844**: UDP para QUIC y TCP para HTTP/2. Los nombres son `region1.v2.argotunnel.com` y `region2.v2.argotunnel.com`, entre otros. Un firewall que filtre por SNI necesita además `cftunnel.com`, `h2.cftunnel.com` y `quic.cftunnel.com`. https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/tunnel-with-firewall/
- **[Corregido, fuente]** Con `--protocol auto` (el valor por defecto), `cloudflared` intenta QUIC y, si no logra abrir UDP, pasa a HTTP/2 por TCP. Con `--protocol http2` se fuerza TCP. Esto está en la página de parámetros, no en la de firewall: https://developers.cloudflare.com/tunnel/advanced/run-parameters/
- **[Inferencia]** En la red de una operadora, ese puerto casi seguro requiere una excepción en el firewall. Si el firewall corta también el TCP 7844, el túnel no funciona.
- Si el túnel es gratis: **sin confirmar**. La documentación dice "Available on all plans", sin precio. https://developers.cloudflare.com/tunnel/

**Certificado público sin exponer el servidor**

- Let's Encrypt con el desafío DNS-01 valida dominios "whose webservers aren't exposed to the public internet" y emite comodines.
- El riesgo es guardar credenciales de la API del DNS en el servidor: "Keeping API credentials on your web server is risky."
- https://letsencrypt.org/docs/challenge-types/

**CA interna en los celulares**

- **iOS:** el certificado del servidor tiene que cumplir esto, o la conexión falla:
  - clave RSA de 2048 bits o más;
  - firma SHA-2;
  - el nombre DNS en el SAN;
  - EKU `id-kp-serverAuth`;
  - **825 días como máximo** de vigencia (para certificados emitidos después del 1/7/2019).
  - La página habla de "all TLS server certificates" y no distingue CA pública de privada. https://support.apple.com/en-us/103769
- **Android 11 o posterior:** ninguna aplicación puede pedirle al usuario que instale una CA. https://httptoolkit.com/blog/android-11-trust-ca-certificates/
  - **[Corregido, fuente]** Para el MDM, un ingeniero de Google indicó usar `DevicePolicyManager.installCaCertificate`: https://issuetracker.google.com/issues/151858120. El enlace anterior, issuetracker 168169729, no muestra contenido sin iniciar sesión.
  - httptoolkit agrega que la instalación por API de administración requiere que la aplicación sea el propietario del dispositivo ("device owner").
- **Chrome en Android con una CA agregada por el usuario o por el MDM: sin confirmar.** La guía de Chromium dice que el verificador "considers local trust decisions" en conexiones TCP, pero solo detalla Windows y macOS, no Android. https://chromium.googlesource.com/chromium/src/+/HEAD/net/data/ssl/chrome_root_store/faq.md

**Proxy corporativo**

- `urllib` busca primero las variables `<esquema>_proxy`, sin distinguir mayúsculas. Si no las encuentra, en Windows lee la sección Internet Settings del registro. `no_proxy` es una lista de sufijos separados por comas. https://docs.python.org/3/library/urllib.request.html
- **[Inferencia]** Un servicio que corre como LocalService o NetworkService no ve el proxy configurado para el usuario: hay que fijar las variables en el servicio.
- **[Corregido: antes "sin confirmar"]** `urllib` **no** maneja estos casos:
  - archivos PAC: la documentación dice que "cannot use a proxy auto-config (PAC) file";
  - autenticación NTLM o Kerberos: solo trae manejadores Basic y Digest.

**IA sin internet**

- **Voz a texto local con faster-whisper** (licencia MIT). Medición sobre un audio de 13 minutos, con beam 5:
  - modelo small en CPU i7-12700K, int8, 8 hilos: 1 min 42 s y unos 1,5 GB de RAM (1477 MB);
  - modelo large-v2 en una GPU RTX 3070 Ti de 8 GB, int8: 59 s y unos 2,9 GB de VRAM (2926 MB).
  - Dependencias: CTranslate2 y PyAV. Con GPU, CUDA 12 y cuDNN 9. https://github.com/SYSTRAN/faster-whisper
- **Modelo de lenguaje local:** Qwen3 en Ollama pesa 5,2 GB (8B), 9,3 GB (14B) y 19 GB (30B), y tiene la etiqueta "tools". https://ollama.com/library/qwen3
  - **[Corregido: antes "sin confirmar"]** El blog oficial publica 8B y 14B con licencia Apache 2.0. Para 30B-A3B la página no lo dice explícitamente. https://qwenlm.github.io/blog/qwen3/
- La VRAM real necesaria y el precio de la GPU: **sin confirmar**.
- La calidad en español rioplatense con jerga de campo no está medida.

**Antecedente de una operadora: YPF, "Norma de Ciberseguridad"** (https://sustentabilidad.ypf.com/assets/docs/es/norma-de-ciberseguridad-uv.pdf)

- **[Corregido]** El 21/05/2024 es la fecha del archivo (metadatos), no una fecha que figure en el texto.
- Cubre IT y OT. Exige el compromiso de confidencialidad de "todo el personal y terceros".
- Tiene una sección 4.10.1, "Seguridad para la Adquisición o Desarrollo de Software".
- Pide:
  - separación de ambientes (4.8.1);
  - antimalware en "todos los equipos de clientes y servidores" (4.8.2);
  - revisión de logs (4.8.3);
  - escaneo de vulnerabilidades "sobre de activos tecnológicos de la Compañía y de terceros" (4.8.4);
  - gestión de cambios (4.8.6);
  - relación con proveedores con "niveles de seguridad" acordados (4.12.4).
- Tiene una sección de nube (4.16, que distingue IaaS, PaaS y SaaS) y menciona los datos personales según la Ley 25.326.
- No publica un cuestionario: los requisitos concretos se piden en cada contrato.

**IEC 62443**

- La parte 2-4 fija los requisitos de los procesos de seguridad que un proveedor de servicios de automatización (IACS) puede ofrecer al dueño de los activos, en la integración y el mantenimiento. Se usa en la negociación entre ambos. La edición vigente es la de 2023.
- La parte 3-2 (2020) divide el sistema en zonas y conductos y fija el nivel de seguridad objetivo de cada uno.
- **[Corregido, fuente]** El enlace de ISAGCA redirige y devuelve 403. Las fuentes que usé son https://webstore.iec.ch/en/publication/67631 y https://webstore.iec.ch/en/publication/30727; las dos son descripciones del catálogo, porque el texto completo es pago.
- **[Inferencia]** Un servidor de ObseX dentro de una planta va en la zona IT o en una DMZ, no en la red de control.

### 3. Nube y región

- **AWS:**
  - La región Chile está en acceso anticipado desde el 11/11/2026, con disponibilidad general prevista para fines de 2026. El anuncio nombra a Argentina entre los mercados que tendrán menor latencia. https://www.aboutamazon.com/news/aws/aws-south-america-chile-region-launch
  - **[Corregido: antes "sin confirmar"]** Hay una zona local en Buenos Aires: `us-east-1-bue-1a`, con región madre `us-east-1`. https://docs.aws.amazon.com/local-zones/latest/ug/available-local-zones.html
  - Es una zona local, no una región: ofrece pocos servicios y no incluye Lightsail ni Bedrock. **[Inferencia]**
- **Google Cloud:**
  - **[Corregido, fuente]** El enlace anterior (itsitio, 2020) habla de la apertura de la región Santiago, no de Argentina.
  - Según una nota de prensa del 29/08/2026, Google Cloud "no tiene previsto construir un datacenter en Argentina en el corto plazo". https://www.canal12misiones.com/economia-del-conocimiento/google-centro-de-datos-argentina
  - Es una fuente secundaria. Las regiones más cercanas son Santiago y São Paulo.
- **Azure:** Chile Central tiene disponibilidad general desde junio de 2025, según la actualización de Azure AZ496642 (vista en un espejo, https://mc.merill.net/message/AZ496642). La página datacenters.microsoft.com/regions/latam no mostró contenido. No encontré una región en Argentina.
- **Costos de Lightsail** (precio de referencia en EE.UU.):
  - USD 12 por mes (2 vCPU y 2 GB; las instancias creadas hasta el 29/06/2023 tienen 1 vCPU);
  - USD 24 por mes (2 vCPU y 4 GB);
  - USD 44 por mes (2 vCPU y 8 GB).
  - En São Paulo la transferencia incluida es la mitad.
  - Instantáneas: USD 0,05 por GB y por mes.
  - El precio de la instancia en São Paulo: **sin confirmar**.
  - https://aws.amazon.com/lightsail/pricing/
- **Claude en Bedrock desde sa-east-1:**
  - En sa-east-1 se pueden crear perfiles de inferencia de aplicación.
  - AWS indica que, si hay requisitos de residencia de datos, hay que llamar a `GetInferenceProfile` desde cada región de origen y revisar las regiones de destino. El prefijo del perfil no alcanza.
  - Que Claude se procese dentro de Brasil: **sin confirmar**.
  - https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html

### 4. Celular

- **PWA y almacenamiento (WebKit):**
  - El borrado de datos es por origen y sigue una política "least-recently-used".
  - `persist()` se concede "based on heuristics like whether the website is opened as a Home Screen Web App".
  - https://webkit.org/blog/14403/updates-to-storage-policy/
- **iOS con MDM (Intune):**
  - El web clip con "Full screen" en "Yes" abre la aplicación "without a browser", sin barra de dirección.
  - Si se exige un navegador protegido, abre en Edge.
  - https://learn.microsoft.com/en-us/intune/app-management/deployment/add-web (la dirección canónica de la página citada antes en he-il). La guía de Apple (https://support.apple.com/en-ae/guide/deployment/depbc7c7808/web) no la abrí en esta verificación.
- **Android Enterprise:** las web apps se distribuyen como "Managed Google Play web links". https://developers.google.com/android/management/web-apps, https://learn.microsoft.com/en-us/intune/app-management/deployment/add-managed-google-play
  - Modos de pantalla: Minimal UI, Standalone y Fullscreen. Standalone y Fullscreen exigen https y Chrome en el equipo.
  - La página /work de Google Play quedó en desuso. Se anunció el 27/03/2026, con fecha final el 15/05/2026.
  - El método "Approval" se apagó el 30/09/2025.
  - Que lo reemplazó "Select" lo dice solo un comentario de la comunidad. https://www.androidenterprise.community/service-announcements-37/google-play-store-work-page-to-be-deprecated-2441
- **Trusted Web Activity (TWA):**
  - Exige Digital Asset Links entre la aplicación y el dominio.
  - El sitio tiene que cumplir los criterios de PWA instalable.
  - Requiere Chrome para Android 72 o posterior.
  - Se arma con Bubblewrap.
  - https://developer.chrome.com/docs/android/trusted-web-activity/overview
- **Capacitor 9:** licencia MIT, iOS 16 o posterior, Android 8 (API 26) o posterior. https://capacitorjs.com/docs/main/reference/support-policy
- **Aplicación privada en Managed Google Play:**
  - Se carga el Organization ID de cada cliente, hasta 1000 organizaciones por aplicación.
  - La misma aplicación no puede ser pública a la vez: hace falta otro nombre de paquete. https://support.google.com/googleplay/work/answer/6145139
  - **[Corregido, fuente]** El registro de desarrollador de USD 25, por única vez, no figura en esa página. Sí en https://support.google.com/googleplay/android-developer/answer/6112435 (visto por búsqueda).
- **Verificación de desarrolladores de Android:**
  - El calendario original la hacía obligatoria desde el 30/09/2026 en Brasil, Indonesia, Singapur y Tailandia, y global en 2027.
  - **[Corregido]** Una actualización del mismo artículo dice que empieza "in select regions", sin nombrarlas.
  - Si alcanza a las aplicaciones privadas de Managed Play: **sin confirmar**.
  - https://android-developers.googleblog.com/2026/03/android-developer-verification-rolling-out-to-all-developers.html

### 5. Qué pide TI para aprobar un software

- **CAIQ v4 de CSA:** la versión 4.1 es del 27/01/2026 y se descarga sin cuenta. **[Corregido]** El costo del registro STAR nivel 1 **no está confirmado**. Una búsqueda indica USD 595 por el camino "Valid-AI-ted"; enviar el CAIQ directo figura como opción, sin precio en la página. https://cloudsecurityalliance.org/artifacts/star-level-1-security-questionnaire-caiq-v4/, https://cloudsecurityalliance.org/star/levels/
- **SIG (Shared Assessments):** se usa con suscripción o membresía. Según la búsqueda, la licencia corporativa cuesta USD 7.000 por año. La página oficial no cargó: **sin confirmar en fuente primaria**. Quien solo responde el SIG de un comprador no necesita licencia (fuente secundaria).
- **SBOM:** **[Corregido]** El enlace citado es el *borrador* de 2025: tuvo comentarios públicos del 22/08 al 03/10/2025, y la página no detalla los elementos nuevos.
  - La versión final, "2026 Minimum Elements for a Software Bill of Materials", salió el 29/07/2026 y reemplaza a la de 2021 de la NTIA. La firmaron CISA, la NSA, el FBI y socios internacionales. https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4558391/, https://www.cyber.gov.au/publication/2026-minimum-elements-for-a-software-bill-of-materials-sbom
  - Que agrega hash de componentes, licencia y firma digital lo dicen fuentes secundarias; no lo verifiqué en el documento.
  - No es obligatoria por sí misma.
- **Pentest, acuerdo de soporte y SLA:** no encontré una exigencia pública de una operadora de Vaca Muerta. YPF lo deja en "niveles de seguridad" acordados por contrato (§4.12.4). **Sin confirmar** en detalle.

## Qué implica para el producto (concreto)

1. **Separar servidor y ventana.** Hace falta un modo "servidor" sin ventana. Puede ser `iniciar.py` endurecido, escuchando en 127.0.0.1 detrás de un proxy inverso o con `--red` explícito. La aplicación de PC pasa a ser un acceso directo que abre `pc.html`. Sin esto no hay servicio de Windows ni instalación en un servidor.
2. **Mover datos y configuración fuera del programa.**
   - En Windows: `%ProgramData%\ObseX\` para `datos/`, `.env` y el log.
   - En Linux: `/var/lib/obsex` y `/etc/obsex`.
   - Se resuelve en `app/config.py`, con un valor por defecto según el sistema y `OBSEX_DATOS` y `OBSEX_CONFIG` para cambiarlo.
   - Es la condición para instalar en Program Files y para desinstalar sin perder registros.
3. **El TLS deja de ser opcional en cualquier modalidad,** porque sin https no se graba. Hay tres caminos:
   - túnel con nombre;
   - certificado público por DNS-01, con un DNS interno que apunte a la IP de la planta;
   - CA interna instalada por MDM en los celulares (en Android, como propietario del dispositivo). Con este camino está el riesgo de que Chrome en Android no la acepte (sin confirmar). En iOS, el certificado debe durar 825 días como máximo.
4. **Sin señal primero sigue valiendo, pero cambia adónde se conecta el celular.**
   - Con servidor en planta, un celular en el campo con datos móviles no llega a la red interna.
   - Opciones: que la cola guarde hasta volver al Wi-Fi de la planta, una VPN del MDM, o publicar el servidor en una DMZ.
   - Es una pregunta para TI del cliente, no un desarrollo nuestro.
5. **Proxy corporativo.**
   - `urllib` respeta un proxy simple si se fijan `HTTPS_PROXY` y `NO_PROXY` en el servicio. Hay que documentarlo y mostrar en `/api/salud` si se llega a cada proveedor.
   - **[Corregido]** Si el proxy usa PAC o exige NTLM o Kerberos, `urllib` no alcanza. Las salidas son pedir a TI una excepción o un proxy con Basic, o poner un proxy local intermedio. Lo que no sirve es sumar dependencias de ejecución (regla 8).
6. **Red cerrada.** ElevenLabs y Claude quedan afuera.
   - La salida honesta es un modo "sin IA externa": el texto llega dictado con el teclado del teléfono, la ficha se completa a mano y queda rotulada. La regla 1 prohíbe hacerla pasar por una ficha de IA.
   - La IA local (faster-whisper más un modelo servido por Ollama) suma dependencias pesadas y hardware. Si se hace, que sea un proceso aparte al que `app/ia.py` llama por HTTP con `urllib`, sin tocar `requirements.txt`. Sigue siendo una decisión del equipo con costo, no un hecho.
7. **Firma.** Artifact Signing no nos sirve desde Argentina. Las opciones son dos:
   - un certificado OV de USD 150 a 300 por año, con token o HSM en la nube, renovado cada 460 días o menos;
   - para un cliente con TI propio, que el cliente firme o confíe en nuestro certificado por Intune o GPO.
   - EV no compensa.
8. **Celular.**
   - La PWA alcanza para el piloto.
   - El paso de bajo costo es que TI la distribuya como web clip en iOS y como web link en Android. Eso además ayuda a que se conceda `persist()` y protege la cola.
   - TWA y Capacitor requieren dominio fijo (Digital Asset Links), cuenta de desarrollador y, según el calendario anunciado, verificación del desarrollador desde 2027.
9. **Túnel rápido.** No sirve para nada que no sea demostración (`plataforma-y-seguridad.md` §4 ya lo dice). Corrección a esa sección: "túnel con nombre, días de esfuerzo" tiene que sumar la excepción de firewall del puerto 7844 (UDP, o al menos TCP con `--protocol http2`) en la red del cliente.

## Recomendaciones (priorizadas)

1. **(Ya, horas a días)** Rutas de datos y configuración por sistema operativo (implicancia 2), servidor sin ventana con `--host` explícito, y `/api/salud`. Desbloquea las tres modalidades.
2. **(Ya)** Pedir cotización de un certificado OV con token o HSM en la nube a dos CA, y definir quién custodia la clave. No guardarla en el repositorio ni en el CI sin un almacén de secretos.
3. **(Piloto)** Instalador con **Inno Setup** antes que WiX: menor costo legal y curva corta.
   - La licencia permite el uso comercial. Para usuarios comerciales con más de USD 5.000 de ingresos anuales, la compra se pide pero no se exige estrictamente.
   - Pasar a MSI con WiX si un cliente exige MSI o GPO. Si superamos USD 10.000 de ingresos anuales, pagar la cuota OSMF (monto sin confirmar).
   - El instalador hace cuatro cosas: copia `runtime/` y la aplicación a Program Files, crea `%ProgramData%\ObseX`, registra el servicio y crea el acceso directo.
   - Instalación silenciosa: Inno admite `/VERYSILENT`, `/SUPPRESSMSGBOXES` y `/DIR=` (https://jrsoftware.org/ishelp/topic_setupcmdline.htm). Los parámetros propios, por ejemplo para el puerto, se leerían con `{param:...}` (sin verificar acá).
   - La desinstalación conserva los datos, salvo que se pida lo contrario.
4. **(Piloto)** Servicio con **WinSW 2.x**: estable y activo, un `.exe` con XML, cuenta de servicio configurable.
   - Requiere .NET Framework 4.6.2 o posterior: hay que verificar que esté en el Windows del cliente.
   - La 3.x trae ejecutables sin .NET Framework, pero sigue en alfa.
   - NSSM no se actualiza desde 2017, y pywin32 suma una dependencia de ejecución.
5. **(Piloto)** `cloudflared` como servicio, con túnel con nombre y dominio propio. Antes de instalar, pedir a TI del cliente salida al 7844 por UDP y TCP.
6. **(Producto)** Imagen de contenedor (Docker o Podman) con:
   - una unidad systemd de ejemplo, volumen de datos y variables de proxy;
   - una guía de TLS con CA interna o DNS-01.
   - Docker es una herramienta de despliegue, no una dependencia de ejecución. Se decide en equipo.
7. **(Producto)** Paquete para TI:
   - CAIQ v4.1 respondido;
   - SBOM CycloneDX por versión, generado en el CI y alineado con los "2026 Minimum Elements";
   - diagrama de arquitectura y flujos de datos: qué sale hacia ElevenLabs, Anthropic y Cloudflare;
   - matriz de puertos;
   - procedimiento de actualización y vuelta atrás, política de vulnerabilidades y borrador de SLA con niveles de severidad.
8. **(A pedido)** Modo "sin IA externa" para redes cerradas. Investigar la IA local solo con un cliente que lo pague, midiendo la calidad con relatos reales.
9. **(Si las pruebas de campo lo piden)** TWA en Android como aplicación privada de Managed Play. Antes de una aplicación nativa, probar si la PWA graba bien en celulares de gama baja.

### Las tres modalidades propuestas

| | A. PC de piloto, instalada | B. Servidor en la planta (VM del cliente) | C. Nube administrada |
|---|---|---|---|
| Para quién | Un sitio o un contratista, de 1 a 3 meses | Una operadora que no acepta nube | Contratistas medianos y varios sitios |
| Requisitos | Windows 10 u 11 Pro siempre encendida, BitLocker, salida a 443 (IA) y 7844 UDP/TCP (túnel) | VM Linux de 2 vCPU y 4 a 8 GB (estimación del área), DNS interno, certificado (CA interna o DNS-01), proxy sin PAC ni NTLM o con excepción, Wi-Fi o VPN para los celulares | Cuenta en la nube, dominio, región en São Paulo o Chile, copias |
| Instalación | 1) instalador firmado (Inno), en silencio o con asistente; 2) servicio WinSW; 3) clave de IA en `%ProgramData%`; 4) túnel con nombre como servicio; 5) imprimir QR con la dirección fija | 1) contenedor o paquete con systemd; 2) proxy inverso con TLS del cliente; 3) `HTTPS_PROXY` y `NO_PROXY`; 4) registro DNS; 5) web clip o web link por MDM; 6) acta de pruebas con TI | 1) instancia por cliente; 2) TLS automático; 3) copias diarias e instantáneas; 4) monitoreo; 5) web clip o web link por MDM |
| Costo orientativo | Certificado OV de USD 150 a 300 por año; dominio (sin confirmar); túnel (precio sin confirmar) | Hardware a cargo del cliente; con IA local, GPU (precio sin confirmar) | USD 24 a 44 por mes por instancia, como referencia de Lightsail en EE.UU. (São Paulo sin confirmar), más la IA |
| Esfuerzo nuestro | Días (implicancia 2, instalador, servicio) | Semanas por cliente la primera vez (TLS, red, cuestionario de seguridad) | Semanas (operación, varios clientes, observabilidad) |
| Riesgo principal | Una sola máquina | Cada red es distinta; hay que actualizar instalación por instalación | Datos fuera del país (Ley 25.326, art. 12) |

## Riesgos y preguntas abiertas

- **Sin confirmar:**
  - si Chrome en Android acepta una CA privada instalada por MDM;
  - si la verificación de desarrolladores alcanza a las aplicaciones privadas de Managed Play;
  - si Claude en Bedrock se procesa dentro de sa-east-1;
  - el precio de Cloudflare Tunnel y el de Lightsail en São Paulo;
  - la VRAM y el costo de la IA local;
  - el costo de STAR nivel 1 y el del SIG.
- **Riesgo regulatorio:** AWS, Google y Azure no tienen una región pública en Argentina; AWS tiene solo una zona local en Buenos Aires, con servicios limitados. Para que los datos queden en el país hacen falta la modalidad B, una zona local de AWS (con EC2 propio, sin Lightsail ni Bedrock) o un proveedor local (no investigado).
- **Riesgo de seguridad:** un servicio que corre como LocalSystem amplía el daño de cualquier falla como S1. Usar una cuenta de servicio con permisos mínimos sobre `%ProgramData%\ObseX`.
- **Riesgo de proceso:** firmar exige custodiar una clave en hardware y renovar cada 460 días o menos. Olvidarlo rompe las actualizaciones.
- **Decisiones del equipo:**
  - Inno o WiX;
  - Docker como herramienta oficial de despliegue;
  - si se ofrece IA local;
  - si la PC de piloto se vende o queda solo como demostración;
  - quién da soporte de primer nivel a TI del cliente, y con qué SLA.
- **Preguntas para el primer cliente:**
  - ¿Los celulares de campo están en un MDM (Intune, Android Enterprise) y como propietario del dispositivo?
  - ¿Hay Wi-Fi o VPN hacia la red de la planta?
  - ¿El proxy usa PAC o NTLM?
  - ¿Se acepta la salida a ElevenLabs, a Anthropic y al puerto 7844?

## Fuentes (consultadas o verificadas el 10/12/2026)

- https://docs.firegiant.com/wix/osmf/
- https://jrsoftware.org/isorder.php
- https://spdx.org/licenses/InnoSetup.html
- https://groups.google.com/g/innosetup-announce/c/xFoxpW036-w (vista por búsqueda)
- https://jrsoftware.org/ishelp/topic_setupcmdline.htm
- https://learn.microsoft.com/en-us/windows/msix/packaging-tool/convert-an-installer-with-services
- https://github.com/winsw/winsw/releases
- https://github.com/winsw/winsw/tree/v2
- https://winsw.github.io/v3/
- https://nssm.cc/download
- https://learn.microsoft.com/windows/apps/package-and-deploy/code-signing-options
- https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart
- https://cabforum.org/2025/11/17/ballot-csc-31-maximum-validity-reduction
- https://learn.microsoft.com/en-us/intune/intune-service/apps/apps-win32-app-management
- https://developers.cloudflare.com/tunnel/advanced/local-management/as-a-service/windows/
- https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/tunnel-with-firewall/
- https://developers.cloudflare.com/tunnel/advanced/run-parameters/
- https://developers.cloudflare.com/tunnel/
- https://letsencrypt.org/docs/challenge-types/
- https://support.apple.com/en-us/103769
- https://httptoolkit.com/blog/android-11-trust-ca-certificates/
- https://issuetracker.google.com/issues/151858120 (vista por búsqueda)
- https://chromium.googlesource.com/chromium/src/+/HEAD/net/data/ssl/chrome_root_store/faq.md
- https://docs.python.org/3/library/urllib.request.html
- https://github.com/SYSTRAN/faster-whisper
- https://ollama.com/library/qwen3
- https://qwenlm.github.io/blog/qwen3/
- https://sustentabilidad.ypf.com/assets/docs/es/norma-de-ciberseguridad-uv.pdf
- https://webstore.iec.ch/en/publication/67631
- https://webstore.iec.ch/en/publication/30727
- https://www.aboutamazon.com/news/aws/aws-south-america-chile-region-launch
- https://docs.aws.amazon.com/local-zones/latest/ug/available-local-zones.html
- https://www.canal12misiones.com/economia-del-conocimiento/google-centro-de-datos-argentina
- https://mc.merill.net/message/AZ496642
- https://aws.amazon.com/lightsail/pricing/
- https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html
- https://webkit.org/blog/14403/updates-to-storage-policy/
- https://learn.microsoft.com/en-us/intune/app-management/deployment/add-web
- https://developers.google.com/android/management/web-apps
- https://learn.microsoft.com/en-us/intune/app-management/deployment/add-managed-google-play
- https://www.androidenterprise.community/service-announcements-37/google-play-store-work-page-to-be-deprecated-2441
- https://developer.chrome.com/docs/android/trusted-web-activity/overview
- https://capacitorjs.com/docs/main/reference/support-policy
- https://support.google.com/googleplay/work/answer/6145139
- https://support.google.com/googleplay/android-developer/answer/6112435
- https://android-developers.googleblog.com/2026/03/android-developer-verification-rolling-out-to-all-developers.html
- https://cloudsecurityalliance.org/artifacts/star-level-1-security-questionnaire-caiq-v4/
- https://cloudsecurityalliance.org/star/levels/
- https://www.cisa.gov/resources-tools/resources/2025-minimum-elements-software-bill-materials-sbom (borrador de 2025)
- https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4558391/
- https://www.cyber.gov.au/publication/2026-minimum-elements-for-a-software-bill-of-materials-sbom

Fuentes retiradas:
- https://www.itsitio.com/?p=129184: es de 2020 y no dice lo citado.
- https://gca.isa.org/hubfs/ISAGCA%20Quick%20Start%20Guide%20FINAL.pdf: devuelve 403.
- https://datacenters.microsoft.com/regions/latam: no muestra contenido.
- https://issuetracker.google.com/168169729: requiere iniciar sesión.
- https://aws.amazon.com/blogs/publicsector/aws-announces-local-zones-latin-america: el cuerpo no cargó; la reemplaza la documentación de AWS.

## Verificación

- **Datos revisados:** 84, sin contar la sección 0, que sale de la lectura del código y no se volvió a revisar.
- **Confirmados tal como estaban:** 58. Entre ellos: WiX OSMF y v7; MSIX; WinSW 2.14.2 y 3.0.0-alpha.11; NSSM 2.24 y 2017; precio de Artifact Signing y que Argentina no está; OV, EV, HSM y 460 días; autofirmado por Intune o GPO; Intune (instalación silenciosa, .intunewin, 30 GB, script de 50 KB, sin desinstalación al dar de baja); `cloudflared service install` y el puerto 7844; DNS-01; requisitos de iOS y 825 días; Android 11 sin pedido de CA; variables de proxy y registro en `urllib`; cifras de faster-whisper; tamaños y "tools" de Qwen3; todo el contenido de la norma de YPF; región de AWS en Chile; precios de Lightsail y de las instantáneas; perfiles de Bedrock en sa-east-1 y la advertencia de residencia; WebKit; web clip de pantalla completa; web links; TWA; Capacitor 9; 1000 organizaciones y Organization ID; CAIQ 4.1 del 27/01/2026; IEC 62443-2-4 y 3-2.
- **Corregidos:** 17, de dato o de fuente:
  1. Inno: cómo es la licencia comercial, el umbral de USD 5.000 y "regardless of version".
  2. WinSW 2.x: requiere .NET Framework 4.6.2 o posterior, o .NET 8; la 3.x usa .NET 7 nativo.
  3. Artifact Signing: las dos páginas de Microsoft listan países distintos.
  4. Paso de QUIC a HTTP/2: la fuente correcta es la de parámetros de ejecución.
  5. `installCaCertificate`: otra fuente, y el requisito de propietario del dispositivo.
  6. `urllib` con PAC y NTLM: pasó de "sin confirmar" a "no soportado".
  7. Licencia de Qwen3: Apache 2.0 para 8B y 14B.
  8. Google Cloud: la fuente era incorrecta; se reemplazó.
  9. Zona local de AWS en Buenos Aires: pasó a confirmada en fuente primaria, y se ajustó el riesgo regulatorio.
  10. SBOM: el enlace era el borrador de 2025; la versión final de 2026 salió el 29/07/2026.
  11. STAR nivel 1: "sin costo" pasó a sin confirmar.
  12. SIG: precio citado de fuente secundaria.
  13. Verificación de desarrolladores de Android: la actualización dice "select regions".
  14. Fecha de la norma de YPF: es de los metadatos del archivo.
  15. Fuente de IEC 62443.
  16. Fuente de Azure Chile Central.
  17. USD 25 de Google Play: otra fuente; además, el 2 vCPU del plan de USD 12 solo vale para instancias nuevas.
- **Sin confirmar:** 9:
  1. si Chrome en Android acepta una CA del MDM;
  2. el precio de Cloudflare Tunnel;
  3. el precio de Lightsail en São Paulo;
  4. la VRAM y el costo de la GPU para IA local;
  5. el procesamiento de Claude dentro de Brasil en Bedrock;
  6. si la verificación de desarrolladores de Android alcanza a las aplicaciones privadas;
  7. el costo de STAR nivel 1 y el del SIG en fuente primaria;
  8. la licencia de Qwen3 30B;
  9. los requisitos públicos de antivirus o EDR, y de pentest o SLA, de las operadoras.
- **Sin revisar en esta pasada:** la guía de Apple sobre web clips, la página de precios de Artifact Signing y el parámetro `{param:}` de Inno.

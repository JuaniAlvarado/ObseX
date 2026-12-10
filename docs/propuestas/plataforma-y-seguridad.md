# Plataforma, seguridad y datos: diagnóstico y propuesta

Área: plataforma, seguridad y datos. Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, versión 2.4.1 (`app/main.py:27`).

Este documento tiene tres tipos de contenido y los separa siempre:

- **Verificado:** leído en el código con archivo y línea, o reproducido en una prueba local en modo de prueba.
- **Investigación:** sale de fuentes públicas citadas al final, con su URL.
- **Propuesta u opinión:** recomendación del área; la decisión es del equipo.

No se llamó a ElevenLabs ni a la API de Claude, no se leyó `.env` y no se corrió `tests/prueba_claves.py`.

---

## 0. Antes que nada: un hallazgo crítico

**Escritura de archivos fuera de `datos/` sin autenticación (Windows).** Verificado con una prueba.

- **Dónde:** `app/main.py:310-312`. El nombre de la foto se arma con el `Content-Type` que manda el cliente:
  `f_nombre = f"{id}.{f_tipo.split('/')[-1]}"` y se escribe en `datos/fotos/` (`app/main.py:108-110`).
  `split('/')` saca las barras comunes pero no la barra invertida, que en Windows separa carpetas.
- **Cómo se explota:** un `POST /api/registros` (no exige sesión, `app/main.py:284-322`) con una foto cuyo
  `Content-Type` sea `image/..\..\..\..\<ruta>` escribe el contenido del archivo donde el atacante elija, relativo a
  `datos/fotos/`. Windows resuelve los `..` aunque la carpeta intermedia no exista.
- **Reproducción (10/12/2026):** servidor en modo de prueba con `OBSEX_DATOS` en una carpeta temporal fuera del repositorio,
  un pedido con `Content-Type: image/..\..\..\..\poc_traversal.txt`: el servidor respondió `201` y el archivo apareció
  en la carpeta **padre** de la carpeta de datos. No se probó pisar código.
- **Alcance:** con la instalación por defecto `datos/` está dentro de la carpeta de ObseX (`app/config.py:37-38`), así que
  dos niveles arriba de `datos/fotos/` está la raíz del programa: se puede pisar `static/app.js` (código que corre en
  todos los celulares y en la bandeja) o un `.py` de `app/` (código que corre en el servidor al próximo arranque).
  Con el túnel abierto la dirección es pública y además está impresa en los QR de los equipos.
- **Severidad: crítica.** Sin sesión, desde internet, con ejecución de código como resultado posible.
- **Arreglo (horas):** no usar nunca datos del cliente para armar rutas. Detectar el tipo por los primeros bytes (la
  función `_tipo_foto` ya existe en `app/main.py:727-734`), aceptar solo JPEG, PNG y WebP, nombrar el archivo
  `{id}.{ext}` desde una tabla fija (como ya se hace con el audio en `app/main.py:307`), y como segunda barrera
  comprobar que `ruta.resolve()` quede dentro de `datos/fotos`. Sumar una prueba en `tests/prueba_api.py` con este
  `Content-Type` (en el CI de Linux la barra invertida no separa carpetas: la prueba tiene que verificar el nombre
  guardado en la base, no solo dónde quedó el archivo).

**Recomendación del área:** corregirlo en una rama propia y publicar una 2.4.2 antes de cualquier otra tarea, y avisar a
quien tenga instalada la 2.4.x con el túnel abierto.

---

## 1. Diagnóstico de seguridad actual

Severidad: **crítica** (explotable desde afuera, sin sesión, con daño grave), **alta** (explotable desde afuera con poco
esfuerzo o rompe una regla del proyecto), **media** (necesita condiciones o un paso del usuario), **baja** (endurecimiento).

Todos los hallazgos son verificados por lectura del código salvo donde dice otra cosa.

### 1.1 Tabla resumen

| # | Hallazgo | Dónde | Severidad |
|---|---|---|---|
| S1 | Escritura de archivos fuera de `datos/` (sección 0) | `app/main.py:310-312` | Crítica (reproducido) |
| S2 | Tipo de archivo del cliente servido tal cual: HTML que corre con la sesión del revisor | `app/main.py:306,310,616,626` | Alta |
| S3 | PIN del revisor de 6 dígitos sin límite de intentos, y viaja en la URL | `app/main.py:96-101`, `obsex_pc.py:172`, `static/revisor.js:56,77,213` | Alta |
| S4 | Una contraseña para todos: un operador puede entrar como revisor | `app/acceso.py:5,87-94` | Alta |
| S5 | El nombre del revisor que queda en la ficha lo escribe el cliente | `app/main.py:605`, `static/revisor.js:251` | Alta (rompe la regla 2) |
| S6 | `iniciar.py` escucha en toda la red y sin PIN deja la bandeja abierta | `iniciar.py:48`, `app/main.py:96-98` | Alta en red compartida |
| S7 | Envío de registros sin límite: llenar disco y gastar las cuentas de IA | `app/main.py:284-322` | Media |
| S8 | El bloqueo por intentos se evade cambiando una cabecera | `app/main.py:394-395` | Media |
| S9 | No se valida la cabecera `Host`: lectura de datos por *DNS rebinding* | `app/main.py:61-73,670-681` | Media (no reproducido) |
| S10 | Registros trabados en "procesando" si se cierra la aplicación | `app/main.py:175-205,321` | Media (confiabilidad) |
| S11 | Inyección de fórmulas en el CSV | `app/main.py:636-660` | Media |
| S12 | Sin historial de cambios: se pisa `datos_final` | `app/main.py:604-605`, `app/db.py:32-43` | Media (auditoría) |
| S13 | Sin cabeceras de seguridad (CSP, `nosniff`, `frame-ancestors`) | `app/main.py:48-53` | Baja |
| S14 | CORS abierto a cualquier origen por defecto | `app/main.py:44-45` | Baja |
| S15 | PBKDF2 con 200.000 iteraciones y contraseña mínima de 6 caracteres | `app/acceso.py:23`, `app/main.py:426` | Baja |
| S16 | Datos en claro en disco | `app/db.py:69`, `app/main.py:108-110` | Media (ya documentado) |
| S17 | Lectura completa del archivo antes de controlar el tamaño | `app/main.py:293-299` | Baja |

### 1.2 Detalle

**S2. Tipo de archivo del cliente servido tal cual (alta).** El tipo del audio y de la foto se guarda como lo manda el
celular (`app/main.py:306,310`) y se devuelve igual al servirlos (`app/main.py:616,626`). Quien envía un registro sin
sesión puede subir una "foto" con tipo `text/html`. Si el revisor abre esa dirección (`/api/registros/<id>/foto`) en un
navegador con su sesión, el HTML corre en el mismo origen que la bandeja y puede aprobar, descartar o exportar con su
sesión. La cookie es `SameSite=Lax` (`app/main.py:401`), que sí viaja al abrir un enlace. Mitiga que la ventana de la
aplicación de PC usa un perfil propio (`obsex_pc.py:212-213`) y que la bandeja muestra la foto con `<img>`
(`static/revisor.js:226`), donde el HTML no se ejecuta. **Arreglo:** el mismo de S1 (tipo detectado por bytes, lista
cerrada) y servir siempre con `X-Content-Type-Options: nosniff`.

**S3. PIN sin límite de intentos (alta).** Cuando el inicio de sesión no está configurado, que es el estado de cualquier
instalación nueva, `obsex_pc.py:171-173` genera un PIN de 6 dígitos y el túnel deja la aplicación en internet.
`exigir_pin` (`app/main.py:96-101`) compara el PIN sin contar fallos: son 900.000 combinaciones y, por ejemplo, a 100
pedidos por segundo (estimación del área, no medida) se recorren en unas dos horas y media. Con el
PIN se lee la bandeja, los audios, las fotos y el CSV. Además el PIN se acepta por la URL (`app/main.py:99`) y la
bandeja lo pone en el enlace de exportación y en las direcciones del audio y de la foto (`static/revisor.js:56,77,213`):
queda en el historial y en registros de proxies.
**Arreglo:** contar fallos por origen como ya hace `acceso.bloqueado` (`app/acceso.py:73-78`), sacar el PIN de la URL
(descargas, audio y foto con `fetch` y la cabecera `X-Pin`) y, mejor, eliminar el PIN y exigir que el primer arranque configure el
inicio de sesión antes de abrir el túnel.

**S4. Una contraseña para todos (alta).** La contraseña es una sola para todos los correos habilitados
(`app/acceso.py:5,59-70`) y el rol lo da el correo (`app/acceso.py:42`). Un operador conoce la contraseña y, si conoce el
correo de un revisor, entra como revisor. Los roles hoy separan pantallas, no personas. Además, si `USUARIOS` no está
en `.env`, valen los correos de demostración (`app/acceso.py:25,32`), uno de ellos con rol revisor y a la vista en el
código: con la contraseña compartida alcanza para entrar como revisor. Está documentado como límite
(`docs/ESTADO.md`), pero para vender es bloqueante. **Arreglo:** ver sección 2.1 (identidad).

**S5. El revisor que firma lo escribe el cliente (alta, rompe la regla 2 de `CLAUDE.md`).** Al aprobar, el servidor
guarda `cuerpo.get("revisor")` (`app/main.py:605`), que la bandeja toma de un campo de texto libre
(`static/revisor.js:251`), aunque haya sesión iniciada. Quien aprobó una ficha no queda probado. **Arreglo (horas):** con
sesión, guardar el correo de la sesión e ignorar el campo; sin sesión, rotularlo como "nombre declarado".

**S6. `iniciar.py` abierto a la red (alta en una red compartida).** `iniciar.py:48` escucha en `0.0.0.0` y, sin
`PIN_REVISOR` ni inicio de sesión, `exigir_pin` deja pasar a cualquiera (`app/main.py:96-98`); la consola lo avisa como
"panel abierto" (`iniciar.py:45`). En la red de una planta cualquiera en la misma red lee todo. **Arreglo:** escuchar en
`127.0.0.1` por defecto y pedir `--red` explícito, como ya hace `obsex_pc.py:178`.

**S7. Envío sin límite (media).** `POST /api/registros` no exige sesión a propósito (regla 4) y acepta hasta 25 MB de
audio y 8 MB de foto por registro (`app/main.py:32-33`). No hay límite por origen ni por día. Con la dirección pública
alcanza un bucle para llenar el disco y, en modo real, generar consumo en ElevenLabs y en la API de Claude (cada
registro dispara `procesar`, `app/main.py:321`). **Arreglo sin romper la regla 4:** una "credencial de dispositivo" que
el celular recibe una vez (al escanear un QR de alta o al iniciar sesión) y guarda en IndexedDB; los envíos la llevan
pero no necesitan una sesión viva. Más un límite por dispositivo y por día, y una cuota de disco con aviso.

**S8. Bloqueo evadible (media).** El origen para contar intentos sale de `cf-connecting-ip` si viene
(`app/main.py:395`). Por el túnel esa cabecera la pone Cloudflare, pero en conexión directa (`--red` o `iniciar.py`) la
pone el atacante: cambiándola en cada intento no se bloquea nunca. **Arreglo:** confiar en esa cabecera solo si el
pedido llega desde `127.0.0.1` (que es por donde entra `cloudflared`), y sumar un límite global por cuenta.

**S9. Sin validación de `Host` (media, no reproducido).** `_es_local` (`app/main.py:61-73`) confía en pedidos que llegan
de `127.0.0.1` sin cabeceras de proxy y sin `Origin` ajeno. Un `GET` del mismo origen no manda `Origin`. Una página
maliciosa abierta en la PC que use *DNS rebinding* (un nombre que primero apunta a internet y después a `127.0.0.1`)
podría leer `/api/pc/estado`, que devuelve el PIN (`app/main.py:677`), y, sin inicio de sesión, la bandeja. Los
navegadores basados en Chromium vienen sumando protecciones contra el acceso de páginas públicas a la red privada, pero
no conviene depender de eso. **Arreglo (minutos):** `TrustedHostMiddleware`, que viene con Starlette (ya instalada con
FastAPI, sin dependencia nueva), con `localhost`, `127.0.0.1` y el dominio propio; y no devolver el PIN por la API.
Ojo (sin verificar): mientras se use el túnel rápido, los pedidos pueden llegar con el `Host` del subdominio de
`trycloudflare.com`, que cambia en cada arranque (`obsex_pc.py:47`); la lista tiene que admitir `*.trycloudflare.com` o el
nombre que informe el túnel, y la prueba de escritorio tiene que cubrirlo antes de publicar.

**S10. Registros trabados (media, confiabilidad).** El procesamiento corre en `BackgroundTasks` dentro del mismo proceso
(`app/main.py:321,388`). Si la aplicación se cierra mientras un registro está en `recibido` o `procesando`, nadie lo
retoma: no hay recuperación al arrancar (`app/db.py:83-93`, `app/main.py:38-39`). El celular cree que el registro
llegó y el revisor no lo ve nunca como ficha: la bandeja solo lo cuenta como "procesando" (`app/main.py:537`). Para HSE es grave: una condición reportada que se pierde en silencio.
**Arreglo (horas):** al arrancar, volver a encolar lo que esté en esos estados; con más volumen, una cola persistente en
la misma base (tabla de trabajos) y un hilo trabajador.

**S11. Fórmulas en el CSV (media).** El CSV (`app/main.py:636-660`) vuelca texto que viene del relato y del modelo. Un
campo que empiece con `=`, `+`, `-` o `@` se ejecuta como fórmula al abrirlo en una planilla de cálculo. **Arreglo:**
anteponer un apóstrofo a esos campos.

**S12. Sin historial (media).** Aprobar o corregir pisa `datos_final`, `estado`, `revisado_en` y `revisor`
(`app/main.py:604-605`); resolver y reabrir pisan `resuelta_en` (`app/main.py:591-592`). Se guarda lo que propuso la IA
y el estado final (regla 2), pero no quién cambió qué y cuándo en el medio. Ver 2.5.

**S13. Cabeceras (baja).** El único middleware propio agrega `Cache-Control` (`app/main.py:48-53`). Faltan
`Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `frame-ancestors 'none'` (contra *clickjacking* de la
bandeja), `Referrer-Policy` y, con dominio fijo, `Strict-Transport-Security`.

**S14. CORS (baja).** Sin `ORIGENES_PERMITIDOS` se acepta cualquier origen (`app/main.py:44`). No se habilitan
credenciales, así que la cookie no viaja, y lo que queda expuesto ya es público. Igual conviene que el valor por defecto
sea "ninguno" y que la interfaz de v0 se habilite a mano.

**S15. Contraseña (baja).** PBKDF2-SHA256 con 200.000 iteraciones (`app/acceso.py:23`) y mínimo de 6 caracteres
(`app/main.py:426`). La recomendación actual de OWASP para PBKDF2-HMAC-SHA256 es 600.000 iteraciones, y NIST SP 800-63B-4
pide mínimo 15 caracteres cuando la contraseña es el único factor (el caso de ObseX hoy) y 8 cuando es parte de un
ingreso con más de un factor. Con SSO deja de importar para los usuarios corporativos.

**S16. Datos en claro (media, ya documentado en `docs/ESTADO.md`).** Base, audios y fotos sin cifrar en `datos/`
(`app/db.py:69`). Quien se lleva la PC o una copia de la carpeta se lleva todo. Ver 2.6.

**S17. Tamaño (baja).** `await audio.read()` carga el archivo entero antes de controlar el máximo
(`app/main.py:293-299`). Leer por partes y cortar al pasar el límite.

### 1.3 Lo que está bien (verificado)

- Contraseña con sal y PBKDF2, comparación en tiempo constante (`app/acceso.py:55-70`). PIN comparado con
  `hmac.compare_digest` (`app/main.py:100`).
- Tokens de sesión con `secrets.token_urlsafe(32)` (`app/acceso.py:82`), cookie `HttpOnly` y `Secure` cuando hay https
  (`app/main.py:400-401`). El token no se guarda en `localStorage`: solo correo, nombre y rol (`static/acceso.js:22`).
- Todas las consultas SQL usan parámetros; la única interpolación es el nombre de tabla fijo de `_columnas`
  (`app/db.py:80`).
- Identificadores de registro y códigos de equipo validados con expresiones regulares (`app/main.py:29-30`); envíos
  idempotentes (`app/main.py:300-303,319-320`).
- Las rutas de la aplicación de PC exigen pedido local (`app/main.py:665-667`); el túnel se reconoce por sus cabeceras.
- `.env` y `datos/` fuera del repositorio (`.gitignore`). El lanzador corre Python con `-I` (`fuentes_lanzador/lanzador.c:47`),
  que ignora variables de entorno y la carpeta del usuario al buscar módulos.
- El informe público del equipo no muestra nombres de personas (`app/main.py:488-512`). Ojo: el `resumen` viene del
  relato y podría nombrar a alguien; es una decisión de producto (ver 3.1).

---

## 2. Qué falta para vender a una operadora

Propuesta del área, en orden de lo que una operadora pregunta primero.

### 2.1 Identidad: SSO con OIDC

- **Hoy:** lista de correos en `.env` (`app/acceso.py:31-44`) y una contraseña compartida.
- **Propuesta:** inicio de sesión con la cuenta corporativa por OpenID Connect, con el flujo de código de autorización y
  PKCE, que Microsoft recomienda para todo tipo de aplicación. Microsoft Entra ID primero (es lo más común en operadoras
  grandes), Google Workspace después; ambos hablan OIDC, así que es un solo desarrollo con dos configuraciones.
- **Contratistas sin cuenta corporativa:** cuenta local con contraseña individual, alta por invitación con vencimiento.
- **Dependencias (decisión del equipo):** OIDC se puede implementar con `urllib` y la biblioteca estándar para el
  intercambio de código, pero validar la firma RS256 del `id_token` necesita criptografía que Python no trae. Opciones:
  (a) sumar `PyJWT[crypto]` o `authlib` (una dependencia mantenida y auditada; costo: rompe la regla 8 y suma
  `cryptography`, que es pesada en el paquete de Windows); (b) no validar la firma y pedir el perfil al endpoint
  `userinfo` del proveedor con el token de acceso, que es seguro solo si el token se obtuvo por el canal servidor a servidor por TLS
  (sin dependencia, más pedidos, menos estándar). **Recomendación del área: (a)**, documentada como excepción a la regla 8.
- **Celular sin señal:** el SSO solo se usa para dar de alta el dispositivo (credencial de dispositivo de S7). La captura
  y el envío siguen sin exigir sesión viva (regla 4).

### 2.2 Roles y permisos

- **Hoy:** dos roles fijos (`operador`, `revisor`), verificados en `exigir_pin` (`app/main.py:88-95`) y al cambiar la
  contraseña (`app/main.py:420-423`).
- **Propuesta:** roles `operador`, `revisor`, `supervisor` (asigna seguimiento, ve indicadores), `administrador del
  cliente` (usuarios, equipos, plantilla de ficha) y `soporte` del proveedor (solo lectura de estado técnico, sin datos de
  fichas salvo pedido del cliente). Permisos por sitio: un revisor de un yacimiento no ve otro.
- Una función única de autorización por ruta, con pruebas que recorran la matriz rol por ruta.

### 2.3 Multi-cliente y multi-sitio

- **Hoy:** una base por instalación, sin concepto de cliente ni de sitio (`app/db.py:9-51`).
- **Propuesta:** columnas `cliente_id` y `sitio_id` en `registros`, `equipos` y usuarios, y filtro obligatorio en cada
  consulta. Para los primeros clientes, **una base por cliente** (un archivo SQLite o un esquema por cliente) es más
  simple y aísla mejor que mezclar clientes en una sola base; una operadora suele exigir que sus datos no compartan base
  con los de otra.
- **Decisión del equipo:** SQLite alcanza para decenas de usuarios concurrentes por cliente con WAL (ya activado en
  `app/db.py:71`). PostgreSQL da copias en caliente, réplicas y cifrado administrado, pero suma un servidor y un driver
  (`psycopg`, dependencia nueva). Recomendación: seguir con SQLite por cliente hasta el primer cliente que pida
  alta disponibilidad; dejar la capa de datos lista para cambiar.

### 2.4 Sesiones persistentes

- **Hoy:** en memoria (`app/acceso.py:27`), se pierden al reiniciar; el bloqueo por intentos también.
- **Propuesta:** tabla `sesiones` en la base con el **hash** del token (no el token), vencimiento absoluto y por
  inactividad, dispositivo, y cierre de sesión remoto desde la administración. Tabla de intentos fallidos persistente.

### 2.5 Registro de auditoría

- **Propuesta:** tabla `auditoria` de solo agregado: quién (usuario de la sesión, nunca un campo libre), cuándo, desde
  dónde, qué acción, sobre qué entidad, valor anterior y nuevo (diferencia de la ficha). Cubre: aprobar, corregir,
  descartar, resolver, reabrir, alta y cambio de equipos, cambios de usuarios y permisos, exportaciones, ingresos y
  fallos de ingreso, cambio de claves.
- Encadenar cada fila con el hash de la anterior para detectar borrados. Exportable para el auditor del cliente.
- Responde a la regla 2 ("decide una persona") con prueba de quién fue, y a lo que piden ISO 45001 e ISO 27001 sobre
  información documentada y registros (ver 3).

### 2.6 Cifrado

- **En tránsito:** hoy https solo por el túnel rápido; en la red local es http (`iniciar.py:47`). Propuesta: https
  siempre, con dominio propio, HSTS, y TLS 1.2 o superior.
- **En reposo:** opciones por despliegue. En nube administrada, cifrado del disco y de las copias por el proveedor
  (costo cero de desarrollo). En servidor de planta o PC: BitLocker en Windows como requisito de instalación
  (sin desarrollo, verificable). Cifrar la base desde la aplicación (SQLCipher) suma una dependencia nativa: no lo
  recomendamos como primer paso.
- Claves de los proveedores de IA: hoy en `.env` en claro. En nube, el gestor de secretos del proveedor; en planta,
  el almacén de credenciales de Windows (DPAPI) o variables del servicio con permisos restringidos.

### 2.7 Copias de seguridad

- **Hoy:** no hay. `--limpiar` borra todo sin pedir confirmación (`obsex_pc.py:162-164`, `iniciar.py:33-36`).
- **Propuesta:** copia diaria con la API de copia en caliente de SQLite (`sqlite3.Connection.backup`, biblioteca
  estándar) más los archivos de audio y foto; retención 7 diarias, 4 semanales, 12 mensuales; copia fuera del equipo
  (otro disco o almacenamiento de objetos); **prueba de restauración trimestral documentada**. `--limpiar` debería
  pedir confirmación y hacer una copia antes de borrar.

### 2.8 Retención y borrado

- **Propuesta:** política configurable por cliente, por ejemplo: audio y foto originales 90 días después de aprobada la
  ficha (la ficha y la transcripción quedan), fichas durante el plazo que pida el sistema de gestión del cliente,
  auditoría al menos lo mismo que las fichas. Borrado real de archivos y `VACUUM` de la base. Procedimiento para pedidos
  de acceso, rectificación y supresión de datos personales (ver 3.1) y borrado completo al terminar el contrato, con
  constancia.

---

## 3. Cumplimiento

Investigación con fuentes al final. **No es asesoramiento legal:** antes del primer contrato hace falta revisión de un
abogado especializado en datos personales.

### 3.1 Ley 25.326 y AAIP

- **Vigencia (investigación):** la Ley 25.326 sigue vigente. En julio de 2026 se presentó en Diputados un proyecto de ley
  nuevo de protección de datos (expediente 3397-D-2026) que reproduce, con algunos cambios, el proyecto que el Poder
  Ejecutivo envió en 2023 (preparado por la AAIP) y derogaría la 25.326; mientras no se apruebe no genera obligaciones. Conviene diseñar hoy pensando en ese proyecto, que se acerca al
  estándar europeo (RGPD).
- **Qué datos personales trata ObseX (verificado en el código):** nombre del reportante (`app/db.py:14`), correo y nombre
  de usuarios (`app/acceso.py:39-43`), la **voz** de la persona (`datos/audios`), fotos que pueden mostrar personas, y el
  texto del relato, que puede nombrar a terceros o describir lesiones (dato de salud, que la ley trata como sensible).
- **Rol de cada parte (propuesta):** la operadora o contratista es **responsable** de la base; nosotros somos
  **encargado de tratamiento** (prestamos el servicio). ElevenLabs y Anthropic son subencargados. Esto va en un acuerdo de
  tratamiento de datos (DPA) anexo al contrato.
- **Seguridad (investigación):** la Resolución AAIP 47/2018 aprueba medidas de seguridad **recomendadas** para datos en
  medios informatizados (gestión de la seguridad, control de accesos, copias, gestión de incidentes, entre otras). Es la
  vara con la que conviene medirse; las secciones 1 y 2 de este documento cubren buena parte.
- **Registro (investigación):** el responsable de una base privada se inscribe en el Registro Nacional de Bases de Datos
  por el trámite a distancia (TAD). Le toca al cliente como responsable; nosotros tenemos que darle la descripción del
  tratamiento. Si ObseX guarda datos propios (por ejemplo, usuarios de prueba o soporte), revisar si nos toca inscribir.
- **Informe público del equipo:** el QR muestra resúmenes sin sesión (`app/main.py:488-512`). Si un resumen nombra a una
  persona, ese dato queda a la vista de cualquiera con el QR. **Decisión del equipo:** exigir sesión o credencial de
  dispositivo para ver el informe, o mostrar solo conteos y estados sin texto.

### 3.2 Transferencia internacional a los proveedores de IA

- **Qué sale del país hoy (verificado):** el audio va a ElevenLabs y el texto del relato y la foto a la API de Anthropic
  (`docs/ESTADO.md`, `app/ia.py`). Ambos procesan fuera de Argentina.
- **Marco (investigación):** la transferencia a países sin nivel adecuado requiere un mecanismo del artículo 12 de la
  ley; la AAIP aprobó cláusulas contractuales modelo (Disposición 60-E/2016, con anexos para cesión y para prestación de
  servicios) y en 2023 adoptó además las cláusulas modelo de la Red Iberoamericana (Resolución 198/2023), sin derogar
  las anteriores. La lista de países adecuados está en la Disposición 60/2016 y la Resolución AAIP 34/2019. Hay que
  verificar en qué país procesa cada proveedor y si está en esa lista; si no, firmar cláusulas modelo o apoyarse en el
  consentimiento informado, que en un contexto laboral es débil.
- **Retención en los proveedores (investigación):** Anthropic ofrece retención cero (ZDR) para la API, por organización y
  previa aprobación; algunos modelos nuevos exigen 30 días de retención y no entran en ZDR. ElevenLabs ofrece un "Zero
  Retention Mode" para clientes empresariales, por pedido (`enable_logging=false`), con residencia de datos solo en UE,
  India y Singapur; su documentación no es del todo consistente sobre si cubre voz a texto: hay que confirmarlo por
  escrito.
- **Propuesta:** (1) declarar en el contrato y en la pantalla qué se envía a quién; (2) pedir ZDR a ambos proveedores
  antes del primer cliente pago; (3) ofrecer a los clientes un modo "sin audio afuera": el celular manda texto (dictado
  del propio teléfono) y solo el texto sale del país; (4) a mediano plazo, evaluar voz a texto local en el servidor de
  planta (decisión del equipo: suma dependencias pesadas y hardware).

### 3.3 ISO 45001 (lo que pide el comprador de HSE)

- **Investigación:** ISO 45001:2018 es la norma de sistemas de gestión de seguridad y salud en el trabajo. Las cláusulas
  que ObseX toca son 5.4 (consulta y participación de los trabajadores, con atención a los no gerenciales), 6.1.2
  (identificación de peligros y evaluación de riesgos) e información documentada (7.5), además de seguimiento y medición
  (9.1) e incidentes y acciones correctivas (10.2).
- **Opinión del área:** ObseX no "certifica" nada; es evidencia para el sistema de gestión del cliente. Lo que un
  auditor de 45001 va a mirar: que cada observación tenga trazabilidad (quién reportó, quién revisó, qué se cambió:
  sección 2.5), que se pueda mostrar el cierre (resuelta, con responsable y fecha: ya está en la hoja de ruta), que los
  registros se conserven y no se alteren, y que la herramienta facilite la participación (captura sin señal y por voz).
  Un anexo de una página "cómo ObseX aporta evidencia a 5.4, 6.1.2, 7.5, 9.1 y 10.2" ayuda a vender.

### 3.4 ISO 27001 (lo que pide el área de seguridad del comprador)

- **Investigación:** la versión vigente es ISO/IEC 27001:2022, con 93 controles en el Anexo A agrupados en cuatro temas
  (organizacionales, de personas, físicos y tecnológicos); la transición desde la 2013 cerró el 31/10/2025.
- **Opinión del área:** certificar 27001 lleva meses y costo de auditoría; para los primeros clientes alcanza con
  responder bien el cuestionario de seguridad del proveedor (que suele estar armado sobre 27001) y tener por escrito:
  política de seguridad, control de accesos, gestión de incidentes con plazos de aviso, copias y restauración probada,
  gestión de proveedores (ElevenLabs, Anthropic, Cloudflare, nube), desarrollo seguro (revisión de código, pruebas,
  análisis de dependencias) y continuidad. Si se elige nube administrada, heredamos los controles físicos del proveedor.
  Certificar cuando un cliente lo exija en el contrato.

---

## 4. Despliegue

**Hoy (verificado):** una PC con Windows, el servidor en un hilo del mismo proceso que abre la ventana (`obsex_pc.py:178-180`), túnel
rápido de Cloudflare (`obsex_pc.py:104-151`) cuya dirección cambia en cada arranque (`docs/ESTADO.md`) y que Cloudflare
documenta como solo para pruebas, sin garantía de disponibilidad y con un tope de 200 pedidos concurrentes. Si la PC se
apaga, se cae el servicio para todos los celulares; los QR impresos quedan apuntando a una dirección muerta.

Los costos son **órdenes de magnitud estimados por el área para cotizar**, no presupuestos. Hay que pedir precios
actuales antes de ofrecerlos.

| Opción | Qué es | Costo de infraestructura | Esfuerzo nuestro | Riesgos |
|---|---|---|---|---|
| A. PC mejorada (puente) | Lo de hoy, pero como servicio de Windows que arranca solo, túnel con nombre en un dominio propio, copias automáticas, BitLocker | Dominio (decenas de USD por año); túnel con nombre sin costo en el plan gratuito | Días | Una sola máquina; depende de que nadie la apague; soporte remoto difícil |
| B. Servidor en la planta | Una VM o equipo del cliente en su red, con https por certificado del cliente o túnel con nombre | Lo pone el cliente | Semanas (instalador, actualizaciones, monitoreo remoto) | Cada instalación es distinta; actualizar muchas instalaciones; el celular en campo igual necesita llegar al servidor |
| C. Nube administrada (SaaS) | Un servicio nuestro, un subdominio por cliente, base por cliente, copias y cifrado del proveedor | Estimado: decenas a pocos cientos de USD por mes para los primeros clientes, más los consumos de IA | Semanas | Datos fuera de la planta (y posiblemente del país): hay que explicarlo y contratarlo; dependencia del proveedor |
| D. Híbrido | Nube como opción por defecto; servidor en planta para el cliente que lo exija, con el mismo paquete | Suma de C y B | El de C más empaquetar B | Dos variantes para mantener |

- **Investigación sobre región:** no encontramos una región de nube pública de los tres grandes proveedores dentro de
  Argentina; hay accesos directos desde Buenos Aires a regiones de otros países. Hay que confirmarlo con cada proveedor.
  Si un cliente exige datos en el país, la respuesta es B (en su planta) o un proveedor local.
- **Recomendación del área:** **A ya** (es lo que permite un piloto sin QR que se rompen), **C como producto** para
  contratistas medianos, y **B a pedido** para la operadora grande que no acepte nube. Empaquetar en contenedor sirve para
  B y C a la vez (decisión del equipo: suma Docker como herramienta de despliegue, no como dependencia de ejecución).
- **Sin señal primero sigue valiendo en todas:** la cola del celular no cambia; solo cambia adónde envía.

---

## 5. Operación

- **Versionado semántico.** Hoy la versión está escrita en el código (`app/main.py:27`) y en el caché del service worker
  (`static/sw.js`, `obsex-vN`). Propuesta: un archivo `VERSION` como fuente única, `MAYOR.MENOR.PARCHE`; cambio de
  esquema de base o de API pública sube MAYOR; el número del service worker (`obsex-vN`) sigue siendo independiente, como pide la regla 12
  y acuerda `docs/propuestas/equipo-y-proceso.md` (sección 1); derivarlo de la versión es una opción a decidir más adelante.
- **CHANGELOG.** `CHANGELOG.md` en español, formato "Keep a Changelog" (Agregado, Cambiado, Corregido, Seguridad),
  actualizado en cada pull request. La entrada de seguridad de la 2.4.2 es la primera.
- **Releases.** Etiqueta de git por versión; el flujo de GitHub Actions que ya existe (`.github/workflows/pruebas.yml`)
  puede armar el paquete de Windows y adjuntarlo al Release con su hash SHA-256. **Firma de código del `.exe`**: hoy no
  está firmado; Windows SmartScreen lo va a frenar en las PC de un cliente. Decisión del equipo: certificado de firma de
  código (costo anual, del orden de cientos de USD).
- **Migraciones.** Hoy son `if columna no existe: ALTER` (`app/db.py:87-90`). Propuesta: tabla `version_esquema` y
  migraciones numeradas, con copia automática antes de migrar.
- **Observabilidad.** Hoy un archivo `datos/obsex.log` sin rotación (`obsex_pc.py:42`) y uvicorn en `warning`
  (`obsex_pc.py:178`). Propuesta sin dependencias nuevas: registros en JSON por línea con `logging` de la biblioteca
  estándar y rotación (`RotatingFileHandler`), un identificador por pedido, sin contenido de relatos ni audios en el log;
  `/api/salud` con el estado de la base, del disco y de la última llamada exitosa a cada proveedor; métricas de cola
  (registros en `procesando` hace más de N minutos, que hoy pasaría por S10) y de errores de IA. En nube, el monitoreo
  del proveedor; en planta, un pulso saliente opcional hacia nosotros.
- **Seguridad continua.** Análisis de dependencias en el CI (por ejemplo `pip-audit`, como herramienta de desarrollo),
  prueba de las rutas del revisor sin sesión, y una revisión de seguridad por versión MAYOR.
- **Soporte.** Niveles de severidad con tiempos de respuesta (por ejemplo: caída total, falla de IA con pase a mano,
  consulta), canal único, guía de diagnóstico para el cliente (dónde está el log, cómo exportar), y procedimiento de
  incidente de seguridad con aviso al cliente responsable de la base.

---

## 6. Plan en etapas

Prioridad 1 es lo que bloquea vender o lo que expone datos hoy.

**Etapa 0: urgente (esta semana).** Versión 2.4.2. Los puntos 3 y 6 coinciden con los pasos 9 y 10 del plan de
`docs/propuestas/arquitectura.md`, que se adelantan a esta etapa; el orden unificado y quién hace cada uno está en
`docs/propuestas/README.md`. S1 va solo y primero, en su propia rama.
1. S1 y S2: nombre y tipo de archivo desde una lista fija, detección por bytes, `nosniff`. Prueba de API.
2. S3: límite de intentos al PIN y PIN fuera de la URL.
3. S5: el revisor sale de la sesión.
4. S6: `iniciar.py` en `127.0.0.1` por defecto.
5. S9: `TrustedHostMiddleware` y no devolver el PIN por la API.
6. S10: retomar registros trabados al arrancar.
7. S11: escapar fórmulas en el CSV.
8. `CHANGELOG.md` con la entrada de seguridad.

**Etapa 1: piloto con un cliente (4 a 6 semanas).**
1. Despliegue A: servicio de Windows, túnel con nombre y dominio propio (QR estables).
2. Usuarios individuales con contraseña propia, sesiones en base, bloqueo persistente (S4, 2.4).
3. Registro de auditoría (2.5) y migraciones numeradas.
4. Credencial de dispositivo y límite de envíos (S7), sin exigir sesión viva.
5. Copias diarias con prueba de restauración (2.7). BitLocker como requisito.
6. Cabeceras de seguridad (S13), CORS cerrado por defecto (S14), parámetros de contraseña (S15).
7. DPA modelo, texto de información al trabajador y pedido de ZDR a los proveedores (3.2).

**Etapa 2: producto vendible (2 a 4 meses).**
1. SSO con Entra ID y Google (2.1).
2. Roles ampliados y permisos por sitio (2.2); multi-cliente con base por cliente (2.3).
3. Despliegue C en nube administrada, con observabilidad y `/api/salud` (5).
4. Retención y borrado configurables (2.8).
5. Releases automatizados, `.exe` firmado, versionado desde un único archivo.
6. Paquete de seguridad para compradores: respuestas al cuestionario tipo 27001 y anexo ISO 45001.

**Etapa 3: escala (6 meses o más, según clientes).**
1. Despliegue B empaquetado para operadoras que no acepten nube.
2. Evaluar PostgreSQL si un cliente exige alta disponibilidad.
3. Certificación ISO 27001 si un contrato la exige.
4. Evaluar voz a texto local para no sacar audio del país.

---

## Decisiones que el equipo tiene que tomar

1. **Corregir S1 ya y cómo avisar a quien tenga la 2.4.x instalada con el túnel abierto.**
2. **Modelo de despliegue para el primer cliente pago:** nube administrada, servidor en planta o híbrido (sección 4).
   Define dónde quedan los datos y gran parte del trabajo de las etapas 1 y 2.
3. **Excepción a la regla 8 para identidad:** sumar una biblioteca de JWT/OIDC (y `cryptography`) para SSO, o
   implementar sin validar firmas por el camino `userinfo` (sección 2.1).
4. **Datos que salen del país:** pedir ZDR, firmar cláusulas modelo y ofrecer un modo "solo texto"; y si el informe
   público del QR sigue sin sesión (secciones 3.1 y 3.2).

---

## Fuentes

- Disposición DNPDP 60-E/2016 (transferencias internacionales, cláusulas modelo): https://www.argentina.gob.ar/normativa/nacional/267922/texto
- AAIP, transferencias internacionales: https://www.argentina.gob.ar/aaip/datospersonales/transferencias-internacionales
- Resolución AAIP 198/2023 (cláusulas modelo de la RIPD): https://www.argentina.gob.ar/normativa/nacional/norma-391538/texto
- Marval O'Farrell Mairal, "Transferencia internacional de datos: nuevas cláusulas modelo": https://www.marval.com/publicacion/transferencia-internacional-de-datos-nuevas-clausulas-modelo-15673
- IAPP, "Argentina implementa nuevas cláusulas contractuales modelo": https://iapp.org/news/a/argentina-implementa-nuevas-clausulas-contractuales-modelo-para-la-transferencia-internacional-de-datos
- Resolución AAIP 47/2018 (medidas de seguridad recomendadas): https://www.argentina.gob.ar/normativa/nacional/resolución-47-2018-312662/texto
- Marval, "Nueva resolución sobre medidas de seguridad y datos personales": https://www.marval.com/publicacion/nueva-resolucion-sobre-medidas-de-seguridad-y-datos-personales-13216
- AAIP, proyecto de ley de datos personales: https://www.argentina.gob.ar/aaip/datospersonales/proyecto-ley-datos-personales
- LexLatin, nuevo proyecto de ley de datos personales: https://lexlatin.com/entrevistas/ley-datos-personales-argentina-nuevo-proyecto-ley-estandar-rgpd
- Marval, "Nuevo proyecto de ley de protección de datos": https://www.marval.com/publicacion/nuevo-proyecto-de-ley-de-proteccion-de-datos-17691
- Digital Policy Alert, proyecto 3397-D-2026: https://digitalpolicyalert.org/event/42320-chamber-of-deputies-introduced-personal-data-protection-law-bill-no-3397-d-2026-including-data-protection-regulation
- AAIP, instructivo de inscripción de bases privadas por TAD: https://www.argentina.gob.ar/sites/default/files/instructivo_tad_inscripcionymodificacion_basesprivadas_3.pdf
- BSI, guía de autoevaluación ISO 45001: https://www.bsigroup.com/globalassets/localfiles/en-au/45001/iso45001_self-assessment_guide_bsi0259_2202.pdf
- BSI, herramienta de correspondencia ISO 45001: https://www.bsigroup.com/globalassets/localfiles/en-au/45001/bsi0108---1805_au_iso-45001-mapping-tool-final.pdf
- ANAB, comparación ISO/IEC 27001:2013 y 2022: https://blog.ansi.org/anab/iso-iec-27001-2013-2022-comparison/
- ISACA, transición a ISO/IEC 27001:2022: https://www.isaca.org/resources/isaca-journal/issues/2024/volume-3/navigating-the-iso-iec-27001-2022-transition-a-90-day-challenge
- A-LIGN, transición ISO 27001: https://www.a-lign.com/resources/blog/iso-27001-transition
- Anthropic, API y retención de datos: https://platform.claude.com/docs/en/build-with-claude/api-and-data-retention
- Anthropic, retención cero: https://privacy.claude.com/en/articles/8956058-zero-data-retention
- ElevenLabs, Zero Retention Mode: https://elevenlabs.io/docs/developers/resources/zero-retention-mode
- ElevenLabs, residencia de datos: https://elevenlabs.io/docs/overview/administration/data-residency
- Cloudflare, Quick Tunnels: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
- Cloudflare, conceptos de Tunnel: https://developers.cloudflare.com/tunnel/concepts/
- Microsoft, flujo de código de autorización (Entra ID): https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow
- Microsoft, OpenID Connect en la plataforma de identidad: https://learn.microsoft.com/azure/active-directory/develop/v2-protocols-oidc
- Inflect, centros de datos en Buenos Aires: https://inflect.com/datacenters/latam/argentina/buenos-aires
- BNamericas, regiones de nube en América Latina: https://www.bnamericas.com/en/features/where-are-the-cloud-regions-in-latin-america--and-where-could-they-be-next
- OWASP, Password Storage Cheat Sheet (iteraciones de PBKDF2): https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- NIST SP 800-63B-4 (longitud mínima de contraseñas): https://pages.nist.gov/800-63-4/sp800-63b.html
- NIST SP 800-63B-4, contraseñas: https://pages.nist.gov/800-63-4/sp800-63b/passwords

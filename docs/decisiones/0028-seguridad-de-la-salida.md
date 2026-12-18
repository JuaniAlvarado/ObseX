# 0028. Seguridad de la salida: webhooks firmados, claves de integración, cliente contra SSRF, avisos e importación

- **Estado:** Propuesta
- **Fecha:** 10/12/2026
- **Quién decide:** el dueño del producto; seguridad-datos implementa el cliente saliente, las firmas y las claves
- **Origen:** Ola 1 de integraciones y avisos (10/12/2026). El dueño pidió webhooks firmados con HMAC hacia CMMS y ERP, rotación
  de claves, protección contra SSRF en las URL de webhook, límites de pedidos, notificaciones con escalamiento e importación
  masiva de equipos. Decisiones aprobadas el mismo día (abajo).
- **Se apoya en:** ADR 0015 (`/api/v1` y claves de integración), 0016 (roles y sitios), 0017 (auditoría y `config.cambiada`),
  0018 (límites de pedidos, sección 3), 0026 (reporte confidencial); H21 en `docs/propuestas/enterprise/roadmap.md:452-454`
  (Standard Webhooks); migración 0014 `claves_integracion` (ADR 0013, dueña seguridad-datos); reglas 1, 2, 4, 5, 6 y 8 de
  `CLAUDE.md`
- **En paralelo:** ADR 0027 de arquitectura (motor de avisos, contratos de evento, destino y entrega). Este ADR fija los
  controles, los nombres de acciones y eventos de auditoría y qué puede salir; las tablas, las rutas y los contratos funcionales
  son del 0027. Las rutas de la matriz son provisorias hasta que el 0027 las fije.
- **Contrato:** `docs/contratos/seguridad/politica_salida.json` (valores de la política, con su esquema),
  `salida_mensaje.schema.json` (qué puede llevar un mensaje que sale), `matriz_permisos.json` (acciones nuevas),
  `evento_auditoria.schema.json` (eventos nuevos), `casos-negativos.md` (grupo 8, W1 en adelante)

## Contexto

Decisiones del dueño (10/12/2026), que este ADR no reabre:

1. **Ningún aviso antes de la revisión** (decisión 14). El aviso de urgencia previo a la revisión de H21
   (`registro.urgencia_propuesta`) no se construye.
2. **Crítico** = `urgente_ahora` verdadero en `datos_final` (lo que quedó después de la revisión), o una CAPA crítica. Nunca lo
   que propuso el modelo (`datos_ia`).
3. Los eventos se nombran en español; no hay un evento `critical`. Lo crítico es un dato del mensaje, no un tipo de evento.
4. **Regla 8 sin excepción:** no se suman librerías de cifrado. Todo con `hmac`, `hashlib`, `secrets`, `base64`, `ssl`,
   `socket`, `ipaddress`, `http.client` y `smtplib`.
5. **Mensaje mínimo**, sin relato ni nombres. Un destino con `incluye_texto` solo se habilita con una segunda persona y queda
   en la auditoría. Los confidenciales siguen el ADR 0026.
6. El secreto `whsec_` y la URL de Teams van en `.env`, fuera de `datos/`. El registro de entregas guarda solo metadatos y el
   hash del cuerpo.
7. El aviso T5 de `static/index.html` se actualiza **antes** de encender cualquier destino.
8. Permisos: `integracion.configurar` solo el Administrador, solo desde la propia computadora; `integracion.log_ver`
   (metadatos) el Administrador y el Analista de su sitio; `alertas.configurar` el Analista HSE de su sitio; `equipo.importar`
   el Analista HSE de su sitio y el Administrador.
9. Los destinos en red privada están bloqueados de entrada; la excepción es una lista de CIDR en `.env`, y cambiarla deja
   `config.cambiada`.
10. SMTP y Teams apagados de entrada en el piloto. Sin Slack.

Lo que hay hoy, verificado contra el código de `equipo-y-propuestas` (ff45fb9):

| Hecho | Dónde | Por qué importa |
|---|---|---|
| Las llamadas salientes usan `urllib.request.urlopen` con el abridor por defecto | `app/ia.py:29` | Ese abridor **sigue redirecciones** (hasta 10, `HTTPRedirectHandler`) y **toma `HTTP_PROXY` y `HTTPS_PROXY` del entorno** (`ProxyHandler`). Para una URL que escribe una persona (un webhook), las dos cosas abren SSRF: un 302 hacia `http://169.254.169.254/` o un proxy que resuelve por su cuenta. |
| No hay ninguna salida hacia sistemas del cliente | `app/` | Todo lo de este ADR es nuevo: no hay nada que migrar. |
| El aviso "Qué se envía y a quién" (T5) lista ElevenLabs, Anthropic y Cloudflare | `static/index.html:29-41` | Un destino nuevo cambia a quién se envía: el texto tiene que cambiar antes (decisión 7). |
| El aviso de peligro inmediato dice "Esta aplicación no avisa sola" | `static/index.html:15` | Sigue siendo cierto: ningún aviso sale antes de la revisión (decisión 1). |
| H21 ya eligió Standard Webhooks, `webhook-id` estable y varias firmas para rotar | `roadmap.md:452-454` | Este ADR fija los detalles de seguridad y lo que hace el receptor. |
| La migración 0014 `claves_integracion` es de seguridad-datos | ADR 0013, tabla de migraciones | La sección 2 fija su forma. |
| Límite de pedidos para las rutas públicas | ADR 0018, sección 3 | La sección 3 suma la API de integraciones y las salidas. |

## Decisión

### 1. Firma de los webhooks (Standard Webhooks)

**Lo que firma ObseX.** Cada pedido lleva tres cabeceras:

- `webhook-id`: `msg_` + el id del envío. Es el **mismo en todos los reintentos** y es la clave de idempotencia del receptor.
- `webhook-timestamp`: segundos Unix del intento (cambia en cada reintento; la firma se calcula de nuevo).
- `webhook-signature`: `v1,<base64 del HMAC-SHA256>` sobre los bytes exactos de `{webhook-id}.{webhook-timestamp}.{cuerpo}`.
  Durante una rotación lleva **dos** firmas separadas por un espacio (`v1,<con el nuevo> v1,<con el anterior>`); nunca más de
  dos.

El cuerpo se serializa una sola vez (`json.dumps(..., separators=(",", ":"), ensure_ascii=False).encode("utf-8")`) y se firman y
se mandan esos mismos bytes: el receptor nunca tiene que volver a serializar para verificar.

**El secreto** es `whsec_` + base64 de 32 bytes de `secrets.token_bytes` (Standard Webhooks admite de 24 a 64). La clave del HMAC
son los bytes decodificados, no el texto. Hay un secreto por destino: un CMMS comprometido no puede firmar como si fuera el ERP.

**Lo que tiene que hacer el receptor** (va en la guía del integrador, H23, con un ejemplo en Python de biblioteca estándar):

1. Rechazar si falta alguna de las tres cabeceras.
2. Rechazar si `webhook-timestamp` difiere en más de **300 segundos** de su reloj, hacia atrás o hacia adelante (ventana contra
   reenvíos).
3. Calcular el HMAC con cada secreto vigente y comparar con `hmac.compare_digest` contra **cada** firma de la cabecera; vale si
   coincide una. Nunca comparar con `==`.
4. **Deduplicar por `webhook-id`**: guardar los ids procesados por lo menos **7 días**. El calendario de reintentos de H21 dura
   unas 76 horas; 7 días cubre un reintento manual. Un id repetido responde 200 sin volver a procesar.
5. Responder 2xx rápido y procesar después. ObseX no lee el cuerpo de la respuesta.

**Firma y Teams o correo.** Teams por Workflows no verifica firmas: la protección es que la URL es secreta (lleva `sig=` en la
consulta). El correo no se firma. Por eso a Teams y al correo les vale lo mismo que a un webhook sobre el contenido (sección 5),
y nunca llevan más que un webhook.

### 2. Claves: secretos de webhook, URL de Teams y claves de integración

**Dónde vive cada secreto.** Sin librerías de cifrado (decisión 4) no hay cifrado en reposo propio, así que se separa:

| Secreto | Dónde | Qué guarda la base | Qué se audita |
|---|---|---|---|
| Secreto de un destino webhook | `.env`: `OBSEX_DESTINO_<ID>_SECRETO` y, durante una rotación, `OBSEX_DESTINO_<ID>_SECRETO_ANTERIOR` | El nombre de la variable y la **huella**: los primeros 16 caracteres hexadecimales del SHA-256 del secreto | La huella antes y después |
| URL del flujo de Teams | `.env`: `OBSEX_TEAMS_URL` (la URL es una credencial) | Nada de la URL; solo que el canal está encendido | El host, sin ruta ni consulta, y la huella |
| Usuario y clave de SMTP | `.env`: `SMTP_HOST`, `SMTP_USUARIO`, `SMTP_CLAVE` | Nada | Los **nombres** de las variables que cambiaron (A9) |
| Clave de integración (API) | Solo la tiene el integrador; se muestra **una vez** al crearla | El SHA-256 de la clave entera, su prefijo, alcances, sitio, vencimiento, quién la creó, último uso | Prefijo, alcances, sitio, vencimiento |
| Excepción de red privada | `.env`: `OBSEX_SALIDA_REDES_PERMITIDAS` | Nada | `config.cambiada` con el nombre de la variable (decisión 9) |

- `.env` ya está fuera del repositorio y de `datos/` (regla 6). La copia de `datos/` no lleva ningún secreto de salida: quien
  tiene una copia de la base no puede firmar ni llamar a Teams.
- El archivo `.env` queda solo legible por la cuenta que corre ObseX (permisos del sistema; lo documenta plataforma-entrega).
  Sin cifrado propio, ese es el límite: quien controla la cuenta del servidor tiene los secretos. Se dice así en la guía.
- La pantalla de la PC **nunca vuelve a mostrar** un secreto ya guardado: muestra su huella. Un secreto nuevo se muestra una vez,
  para copiarlo en el receptor.
- Un hash de 256 bits de una clave aleatoria de 256 bits no necesita PBKDF2: no se puede adivinar por fuerza bruta. PBKDF2 sigue
  siendo para contraseñas de personas (`app/acceso.py`).

**Rotación de un secreto de webhook** (Administrador, desde la PC):

1. La PC genera el secreto nuevo, lo escribe en `.env` como `_SECRETO`, pasa el que estaba a `_SECRETO_ANTERIOR` y muestra el
   nuevo una vez. Evento `integracion.secreto_rotado` con las dos huellas y la ventana.
2. Durante la **ventana** (24 horas de entrada, 7 días como máximo) cada pedido lleva las dos firmas. El receptor carga el
   secreto nuevo cuando puede.
3. Al vencer la ventana, el servidor borra `_SECRETO_ANTERIOR` de `.env` y firma solo con el nuevo.

**Revocación de un destino:** inmediata. Se borran las dos variables y el destino pasa a `suspendido`: sus envíos pendientes
quedan sin mandar (no se pierden) hasta que se configure un secreto nuevo.

**Claves de integración (migración 0014):**

- Forma: `obsk_` + 32 bytes de `secrets.token_urlsafe`. El prefijo (`obsk_` y los 6 caracteres siguientes) identifica la clave en
  pantallas y en la auditoría; nunca la clave entera.
- Alcances: `leer` (observaciones revisadas del sitio, ADR 0015), `leer_pendientes` (confirma el pendiente del ADR 0015:
  tableros internos; nunca dispara un webhook, cada observación lleva `estado = "pendiente"` y nunca un confidencial) y
  `equipos:escribir` (importación por la API, sección 7). Una clave es de **un sitio**.
- Vence a los 90 días de entrada y como máximo a los 365. Rotar es crear una nueva y revocar la vieja; pueden convivir hasta 7
  días.
- **Revocación inmediata:** cada pedido busca el hash en la base, sin caché, así que una clave revocada falla en el pedido
  siguiente. El último uso se actualiza como mucho una vez por minuto.
- Una clave inválida, revocada o vencida responde 401 sin decir cuál de las tres; cuenta para el límite por IP de la sección 3.
- Crear, rotar y revocar es `integracion.configurar` (Administrador, solo local). Las claves no son un rol de la matriz: son
  credenciales de un sistema, con alcances fijos.

### 3. Límites de pedidos

Mismo mecanismo que el ADR 0018 (balde de fichas en memoria; 429 con `Retry-After`). Los valores están en
`politica_salida.json` y se ajustan en el piloto.

| Qué | Límite | Si se pasa |
|---|---|---|
| API de lectura `/api/v1/` por clave | ráfaga 120, 60 por minuto, 10 000 por día | 429 con `Retry-After` |
| Pedidos con clave inválida, por IP | 10 por minuto | 429; nunca se dice si la clave existe |
| Importación de equipos (por persona o por clave) | 6 por hora; hasta 5 000 filas y 2 MB por archivo | 429, o 413 con el archivo entero rechazado |
| Envíos a un mismo destino | **uno en vuelo** a la vez, en orden | Los siguientes esperan en la tabla de salida |
| Teams | 4 por segundo (límite de Workflows) | Espera |
| Correo | 30 por hora en total | Espera; el exceso queda en la tabla de salida, no se descarta |
| Avisos por observación | 3 (el primero y dos escalamientos) | No se manda más; queda en el registro de entregas |
| Fallas seguidas de un destino | 10 | El destino pasa a `suspendido` (`integracion.destino_suspendido`, actor sistema) y la PC lo muestra |

Además, cada envío tiene tiempos fijos: 5 segundos para conectar y 15 en total. De la respuesta se leen como mucho 64 KB, que se
descartan: se guardan el código HTTP, la duración y el tamaño. Así un destino lento o malicioso no frena el servidor ni llena el
disco, y ObseX no sirve para amplificar pedidos contra un tercero.

### 4. Cliente saliente contra SSRF

Un módulo propio de seguridad-datos (`app/servicios/salida_segura.py`, nombre final con el 0027) es el **único** camino para
mandar algo a una URL que escribió una persona. No usa `urllib.request`: usa `http.client` y `ssl` directamente.

1. **Solo `https`.** Se rechaza cualquier otro esquema, una URL con usuario o clave (`https://u:c@host`) y un puerto distinto
   de 443.
2. **Sin redirecciones.** `http.client` no las sigue. Un 3xx es una falla del envío (`redireccion`), no se sigue y no se
   reintenta como si fuera transitoria.
3. **Sin proxy.** `http.client` no lee `HTTP_PROXY` ni `HTTPS_PROXY`. Si un cliente exige salir por un proxy, hace falta otro
   ADR: a través de un proxy no se puede validar la IP de destino.
4. **IP validada en cada envío.** Antes de cada intento:
   - se resuelve el nombre con `socket.getaddrinfo`;
   - se revisan **todas** las direcciones que devuelve. Si **una sola** está bloqueada, se rechaza el envío; no se elige otra.
     Así un DNS que mezcla una IP pública con una interna no pasa;
   - está bloqueada toda dirección para la que `ipaddress.ip_address(x).is_global` es falso, y además las multicast. Eso cubre
     loopback (127.0.0.0/8, ::1), RFC 1918 (10/8, 172.16/12, 192.168/16), enlace local (169.254/16, con la IP de metadatos de
     las nubes, y fe80::/10), CGNAT (100.64/10), ULA (fc00::/7), 0.0.0.0/8 y los rangos de documentación y reservados. La
     lista completa, en `politica_salida.json`;
   - en IPv6 también se revisa la IPv4 que lleva adentro una dirección mapeada (`::ffff:0:0/96`), 6to4 (`2002::/16`), Teredo
     (`2001::/32`) o NAT64 (`64:ff9b::/96`).
5. **Contra el DNS rebinding:** se conecta a **la misma IP que se validó**, sin volver a resolver. Una subclase de
   `http.client.HTTPSConnection` abre el socket con `socket.create_connection((ip_validada, 443))` y lo envuelve con
   `ssl.SSLContext.wrap_socket(..., server_hostname=host)`. El certificado se verifica contra el **nombre** (SNI y
   `check_hostname`), y la conexión va a la IP revisada: un DNS que cambia entre la validación y la conexión no tiene efecto.
6. **TLS:** `ssl.create_default_context()`, TLS 1.2 como mínimo, verificación siempre encendida. No hay opción para apagarla.
7. **Al guardar y al mandar.** La URL se valida cuando el Administrador la guarda (con un mensaje claro de por qué se rechaza) y
   otra vez en cada envío, porque el DNS puede cambiar después. Un rechazo deja `integracion.salida_bloqueada` con el host (sin
   ruta ni consulta) y el motivo.
8. **Excepción de red privada** (decisión 9). Un CMMS dentro de la red de la empresa necesita salir a una IP privada. Se admite
   solo con `OBSEX_SALIDA_REDES_PERMITIDAS` en `.env` (por ejemplo `10.20.0.0/16`). Cada rango tiene que estar **dentro** de
   10/8, 172.16/12, 192.168/16, 100.64/10 o fc00::/7: nunca loopback, enlace local (metadatos), 0/8, multicast ni un rango
   público. `comprobar.py` lo revisa en la política. Cambiar la variable deja `config.cambiada`.
9. **Lista de permitidos para las pruebas.** `OBSEX_SALIDA_PRUEBAS` (por ejemplo `127.0.0.1:8291`) deja mandar a un receptor
   falso local, por `http`, en `tests/prueba_integracion.py`. **Solo vale con `MODO=simulado`.** Si el servidor arranca en modo
   real con esa variable puesta, el motor de salida **no arranca**: no manda nada a ningún destino, la PC muestra el error y queda
   `integracion.salida_bloqueada` con el motivo `lista_pruebas_en_real`. Solo admite `127.0.0.1`, `::1` o `localhost` con puerto.
10. **SMTP:** el servidor de correo sale de `.env` (no de la pantalla) y pasa por la misma revisión de IP; como suele estar en la
    red interna, normalmente necesita la excepción del punto 8. Se exige `STARTTLS` (o TLS directo) con verificación del
    certificado; nunca se manda la clave sin TLS.
11. **Las llamadas a ElevenLabs y Anthropic** (`app/ia.py:29`) van a hosts fijos, no a URL de personas: no pasan por este
    cliente. Igual se pide a backend-ia un abridor sin redirecciones y sin el proxy del entorno (salvo que `.env` lo pida
    explícitamente), para que una variable de entorno no desvíe el audio y los relatos.

### 5. Qué puede salir

**Siempre:** solo lo revisado por una persona (decisión 1 y regla 2) y solo lo real: un mensaje de una ficha simulada no sale
hacia un destino que no la acepta (H21, `acepta_simulado`) y, si sale, lleva `modo = "simulado"` (regla 1).

**Mensaje mínimo** (lista cerrada, `politica_salida.json` → `cuerpo.campos_permitidos`): tipo y versión del mensaje, evento, id
de la observación, `registro_id` e `idx`, sitio, `equipo` (código, código externo y sistema externo), estado, `critico` y su motivo
(`urgente_ahora` o `capa_critica`), prioridad, tipo de condición, `urgente_ahora`, `revisado_en`, `modo`, `confidencial` y
`enlace` a la ficha (que pide sesión para verla). El sistema del cliente trae el detalle por la API con su clave si lo necesita.

**Nunca:** relato, transcripción, audio, foto, nombre de quien reportó o revisó, `usuario_id`, `dispositivo_id`, correo,
`exposicion_personas` (puede nombrar personas) ni la ficha completa. `comprobar.py` rechaza un mensaje de ejemplo con cualquiera
de esas claves, en cualquier nivel.

**`incluye_texto`.** Un destino puede llevar además `resumen` y `descripcion` de `datos_final` (lo revisado, nunca `datos_ia`),
solo si:

1. el Administrador lo pide al configurar el destino (`integracion.texto_pedido`), y
2. un Analista HSE del sitio, **otra persona**, lo aprueba (`integracion.texto_aprobado`, con `solicitante`). El Administrador
   nunca aprueba (no lee relatos, ADR 0016).

Apagarlo no pide a nadie más. Un cambio de la URL o del secreto del destino no lo apaga; un cambio de sitio, sí.

**Teams y correo** llevan lo mismo que un webhook, en una tarjeta o un texto corto, con el rótulo "Observación revisada en
ObseX". Una ficha simulada dice "Modo de prueba" (regla 1). Un aviso crítico agrega "Si hay peligro inmediato, avisá por radio
o teléfono": el aviso llega después de la revisión, nunca reemplaza la radio (regla 5).

**Notificaciones y escalamiento** (`alertas.configurar`, Analista HSE de su sitio). El Analista decide **qué y cuándo**:

- elige entre los destinos que **ya creó el Administrador**; nunca escribe una URL;
- elige destinatarios de correo entre los **usuarios de ObseX con rol en su sitio**; nunca un correo suelto. Así una cuenta de
  Analista comprometida no puede mandar datos a una dirección de afuera;
- el escalamiento (si nadie abre la ficha en N minutos, avisar al nivel siguiente) usa los mismos destinos y el mismo contenido,
  y no pasa de 3 avisos por observación.

El Administrador decide **a dónde** (URL y secretos, solo local) y nunca qué observaciones se avisan.

**Registro de entregas** (`integracion.log_ver`): por cada intento guarda el id del envío, el destino, el número de intento, la
hora, el código HTTP, la duración, el tamaño, el resultado y el **SHA-256 del cuerpo**. No guarda el cuerpo, la respuesta, las
cabeceras ni la URL. Se conserva 90 días. El cuerpo de un envío pendiente vive en la tabla de salida solo mientras está pendiente
(como mucho, la ventana de reintentos); al entregarse o abandonarse, se borra.

### 6. Reporte confidencial (ADR 0026) en la salida

Lo que el ADR 0026 fija para la bandeja vale también hacia afuera:

| Canal | Una observación confidencial |
|---|---|
| Webhook | Sale con `confidencial = true`, equipo, prioridad y crítico (hace falta para actuar). **Sin texto**, aunque el destino tenga `incluye_texto`. Las horas, solo con el día (`AAAA-MM-DD`), como en la bandeja (0026, 1.4) |
| Teams y correo | Igual que el webhook, con el rótulo "Reporte confidencial". Nunca el seudónimo |
| API de lectura | Igual que el webhook; nunca con `leer_pendientes` |
| Registro de entregas | Metadatos, como todos; el hash del cuerpo no permite recuperar nada |
| Auditoría de la salida | Sin cambios: ningún evento de salida lleva identidad |

Ningún canal manda el seudónimo, el actor `custodiado` ni nada de la custodia. Una revelación (0026) no dispara ningún aviso.

### 7. Importación masiva de equipos

- `equipo.importar`: Analista HSE de su sitio y Administrador, con sesión; o una clave con alcance `equipos:escribir`, que
  importa solo en su sitio.
- El archivo (CSV, ADR 0013 y H14) pasa por los controles de entrada del ADR 0018: tamaño antes de leer, UTF-8 estricto, tope
  de filas.
- **Fórmulas:** un valor que empieza con `=`, `+`, `-`, `@`, tabulación o retorno de carro se rechaza en la importación y se
  neutraliza en cualquier CSV que ObseX genere después (inyección de fórmulas en planillas).
- Todo o nada: el archivo entero se valida antes de escribir; una fila de otro sitio rechaza el archivo entero.
- Importar no borra equipos: los que no vienen en el archivo quedan como están.
- Evento `equipo.importacion` con filas, creados, actualizados, rechazados y el SHA-256 del archivo; nunca el contenido.

### 8. Matriz y eventos

| Acción nueva | Anónimo | Operario | Supervisor | Analista | Administrador | Fijo en el esquema |
|---|---|---|---|---|---|---|
| `integracion.configurar` | no | no | no | no | solo_local | solo el Administrador, y solo `solo_local` o `no` |
| `integracion.log_ver` | no | no | no | sitio | todos | Analista hasta `sitio`; el resto `no` |
| `integracion.aprobar_texto` | no | no | no | sitio | no | Analista hasta `sitio`; el resto `no` (segunda persona) |
| `alertas.configurar` | no | no | no | sitio | no | Analista hasta `sitio`; el resto `no` |
| `equipo.importar` | no | no | no | sitio | todos | Analista hasta `sitio`; Administrador; el resto `no` |

`integracion.aprobar_texto` no estaba en la lista del dueño: es la "segunda persona" de la decisión 5 hecha acción.

Reglas en `comprobar.py`: una ruta con `integracion.configurar` es `solo_local`. En los eventos, configurar destinos, rotar
secretos y crear o revocar claves solo lo hace el Administrador; `integracion.texto_aprobado` lo hace un Analista distinto del
que lo pidió; `integracion.salida_bloqueada` y `integracion.entrega_abandonada` son del sistema; ningún dato de un evento lleva
algo con forma de secreto (`whsec_`, una clave `obsk_` entera, `sig=`) ni un host con ruta o consulta (casos A8).

Eventos nuevos (objeto entre paréntesis):

- `integracion.destino_guardado`, `integracion.destino_suspendido` (`destino`; `canal`, `host`, `huella_secreto`,
  `incluye_texto`);
- `integracion.secreto_rotado` (`destino`; `huella_secreto`, `huella_anterior`, `ventana_h`);
- `integracion.clave_creada`, `integracion.clave_revocada` (`clave_integracion`; `prefijo_clave`, `alcances`, `vence_en`);
- `integracion.texto_pedido`, `integracion.texto_aprobado` (`destino`; `solicitante`);
- `integracion.salida_bloqueada` (`destino`; `canal`, `host`, `motivo_bloqueo`);
- `integracion.entrega_abandonada` (`destino`; `intentos`, `estado_http`, `hash_archivo` con el hash del cuerpo);
- `alertas.reglas_cambiadas` (`regla_alerta`; `campos`);
- `equipo.importacion` (`importacion`; `filas`, `creados`, `actualizados`, `rechazados`, `hash_archivo`).

Actor nuevo: `integracion` (una clave; `id` es su prefijo). Cada entrega exitosa **no** va a la auditoría: va al registro de
entregas, que tiene su propia retención. A la auditoría van los cambios de configuración, los bloqueos y los abandonos.

### 9. Texto propuesto para el aviso T5

Lo aplica frontend-campo en `static/index.html` **antes** de encender el primer destino (decisión 7), en el mismo commit que lo
enciende. Hasta entonces el texto de hoy sigue siendo cierto. Se agregan estos ítems a la lista "Qué se envía y a quién", después
del de Cloudflare:

> - Cuando alguien de HSE revisa tu registro, el servidor puede avisar a otros sistemas de tu empresa (por ejemplo, el de
>   mantenimiento) o mandar un aviso por Teams o por correo. Nada sale antes de esa revisión.
> - Ese aviso lleva el equipo, la prioridad y un enlace a la ficha. No lleva tu nombre, tu voz, tu foto ni lo que contaste.
> - El texto de la ficha solo viaja si tu empresa lo habilitó con la aprobación de dos personas.
> - Si marcaste el reporte como confidencial, el aviso no lleva texto ni la hora exacta.

Y el comentario de la tarea T5 suma: "Actualizado por el ADR 0028: salida a sistemas de la empresa".

El aviso de peligro inmediato (`static/index.html:15`) no cambia: la aplicación sigue sin avisar sola.

## Revisión contra las reglas

| Regla | Cómo la cumple |
|---|---|
| 1. Nada simulado como real | Un destino no recibe simulados si no los acepta; si los acepta, el mensaje lleva `modo = "simulado"` y Teams y el correo dicen "Modo de prueba". La lista de pruebas no funciona en modo real. |
| 2. La IA propone, decide una persona | Solo sale lo revisado; lo crítico sale de `datos_final`, nunca de `datos_ia`. |
| 4. Sin señal primero | Nada de esto toca la captura: la salida se dispara al revisar, en el servidor. Un destino caído no frena nada; los envíos esperan en la tabla de salida. |
| 5. Peligro inmediato | Ningún aviso antes de la revisión. El aviso crítico repite que no reemplaza la radio; el aviso de `index.html:15` no cambia. |
| 6. Secretos | Secretos y URL de Teams en `.env`; la base y la auditoría guardan huellas y prefijos; `comprobar.py` rechaza un evento con algo con forma de secreto. |
| 8. Pocas dependencias | Todo con la biblioteca estándar; sin librerías de cifrado, como decidió el dueño. |

## Consecuencias

- **Se gana:** la salida no se puede usar para llegar a la red interna ni a los metadatos de una nube; cada destino tiene su
  secreto y se rota sin cortar; lo que sale es mínimo y siempre revisado; quien configura a dónde no decide qué se avisa, y al
  revés.
- **Cuesta:** un cliente HTTPS propio de unas 150 líneas, con sus pruebas (DNS falso, receptor falso, certificado de prueba); el
  integrador tiene que verificar firmas y deduplicar; el CMMS tiene que pedir el detalle por la API si lo necesita.
- **Riesgos:**
  - Sin cifrado en reposo, quien tiene la cuenta del servidor tiene los secretos. Es el mismo límite que hoy tienen las claves de
    ElevenLabs y Anthropic.
  - La decisión 4 también alcanza a `identidad_cifrada` del ADR 0026 (1.1), que hoy dice "se cifra" sin decir con qué. Sin
    librerías de cifrado no hay un cifrado simétrico confiable en la biblioteca estándar. Hay que resolverlo antes de la
    migración 0018: no armar un cifrado propio.
  - Con un proxy corporativo obligatorio, la salida no funciona hasta un ADR nuevo.

## Qué necesita de otros

- **arquitectura (ADR 0027):** usar en sus contratos el mensaje mínimo de la sección 5. El cuerpo del webhook **no** es el
  contrato completo `obsex.observacion.v1`, como decía H21: ese lleva reportante, revisor y la ficha entera. Tabla de salida con
  el cuerpo solo mientras está pendiente; registro de entregas sin cuerpo; `destinos` con el nombre de la variable y la huella,
  nunca el secreto; las rutas finales de la matriz.
- **backend-ia:** un abridor sin redirecciones y sin el proxy del entorno para `app/ia.py:29`; lo crítico desde `datos_final`.
- **frontend-campo:** el texto T5 de la sección 9, en el commit que encienda el primer destino.
- **plataforma-entrega:** permisos de `.env` solo para la cuenta del servicio; `.env.example` con los nombres nuevos y sin
  valores; la pantalla de la PC para destinos, rotación y claves, sin volver a mostrar un secreto.
- **producto-docs:** la guía del integrador (H23) con la verificación de la firma y la deduplicación.
- **El dueño:** confirmar `integracion.aprobar_texto` y cómo se resuelve el cifrado del 0026.

## Cómo se verifica

- `python docs/contratos/seguridad/comprobar.py`:
  - la política de salida valida y cumple sus reglas;
  - los mensajes de ejemplo solo llevan campos permitidos;
  - las acciones nuevas cumplen sus reglas fijas;
  - los eventos nuevos (válidos e inválidos) cumplen la semántica.
- El grupo 8 de `docs/contratos/seguridad/casos-negativos.md` (W1 en adelante), en la Ola 3, con `tests/prueba_salida.py`
  (cliente contra SSRF, con un DNS falso) y `tests/prueba_integracion.py` (receptor falso, firmas y rotación).

## Qué la haría cambiar

- Un cliente que exija proxy para salir, o mTLS en vez de HMAC: un ADR nuevo.
- Que el dueño acepte una librería de cifrado: los secretos podrían ir cifrados en la base.
- Que el piloto muestre que un CMMS no puede pedir el detalle por la API: se revisa qué más lleva el mensaje, siempre sin nombres.

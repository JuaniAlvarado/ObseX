# ObseX hacia una plataforma industrial: plan por hitos

Fecha: 10/12/2026. Base: commit `ffe9a2e`; actualizado sobre `3bbf34c` con la investigación de Vaca Muerta
([../../investigacion/README.md](../../investigacion/README.md), sección 6), que el dueño aprobó sumar el 10/12/2026. El
diagnóstico que justifica el plan está en [diagnostico.md](diagnostico.md). La ubicación de cada cambio en los hitos es
propuesta del área de arquitectura. Los tamaños y sprints son estimaciones sin medir [O]: **S** = días, **M** = 1 a 3 semanas,
**L** = más de un mes, para el equipo actual. (La investigación usa otra escala: S = horas a un día, M = días, L = semanas;
acá se pasó a la de este plan.)

## Cómo encaja con el plan existente

Este plan **no reemplaza** las Etapas 0 a 3 de [../README.md](../README.md): las ordena en sprints de 2 semanas para tres
personas con agentes y les suma lo que pide el salto a plataforma. Los números entre paréntesis (0.5, 1.3, 2.5…) son los ítems
del plan existente. Cambios de lugar, explícitos:

- **Etapa 0 se agranda** con arreglos de pérdida de datos que no estaban: excepciones de IA sin capturar, cola trabada,
  "Quitar" sin confirmar, foto de más de 8 MB, micrófono oculto, aprobar durante un reproceso.
- **1.1 (modelo alternativo)** se une a una cola de IA con espera según el error (H9).
- **1.3 se parte en dos:** "Asignar seguimiento" pasa a ser el núcleo de CAPA (H11) y "Resumen de turno" su propio hito (H13).
- **Roles de cuatro perfiles** pasan de 2.2 a la Etapa 1 (H6), junto con 1.5. Multi-sitio sigue en 2.2.
- **2.4 (exportes)** y **2.5 (matriz)** se adelantan al final de la Etapa 1, como pide la decisión 15 (matriz cargada a mano).
- Las funciones nuevas (CAPA, turno, matriz, multimodal, indicadores) nacen en la estructura nueva de `app/` (decisión 12,
  ADR 0008). Si hay demostración con fecha, rige la decisión 16.

Organigrama (ADR 0004, aceptado el 10/12/2026): **Juani** supervisa arquitectura, backend-ia y seguridad-datos; **Santiago**,
diseno-ux y frontend-campo; **Lautaro**, producto-docs, calidad-pruebas y plataforma-entrega. Cada agente trabaja en su
worktree con su `OBSEX_DATOS` y su puerto; una persona aprueba y fusiona.

### Carriles que no se pisan

| Carril | Archivos | Persona |
|---|---|---|
| Servidor | `app/`, `prompts/` | Juani |
| Interfaz | `static/`, `integraciones/v0/` | Santiago |
| Calidad y entrega | `tests/`, `.github/`, `obsex_pc.py`, `fuentes_lanzador/`, `docs/` | Lautaro |

Dos hitos del mismo carril **no** corren a la vez; hitos de carriles distintos sí, salvo donde se indica. `app/main.py` se toca
de a un cambio por vez hasta 0.10. Toda prueba nueva se suma a `python -m tests` (`tests/__main__.py`).

### Cambios de la investigación de Vaca Muerta: dónde quedó cada uno

Los 32 cambios de [la sección 6 de la investigación](../../investigacion/README.md). "Inv." es su número allá. Ninguno abre
una excepción a la regla 8 (decisión confirmada 8): lo que la investigación marca como **[Excepción]** quedó en el Bloque D y
en el [ADR 0011](../../decisiones/0011-herramientas-de-entrega-y-de-integracion.md), en estado Propuesta. Lo que es trabajo de
personas (AAIP, sociedad, contratos, Comisión Mixta) está en la sección "Tareas del equipo humano".

| Inv. | Prioridad | Cambio | Hito |
|---|---|---|---|
| 1 | P0 | Hora de la observación separada de la hora de registro | H10 (ficha y revisor) y H15 (lo declara el operador al capturar) |
| 2 | P0 | Avisos fijos: área clasificada y no grabar manejando | **H19** (nuevo, Bloque A) |
| 3 | P0 | "Posible incidente reportable", propuesta que confirma una persona; ObseX no reemplaza los avisos legales | Texto fijo en **H19**; propuesta del modelo y confirmación en H10 |
| 4 | P0 | Informe del QR sin quién reportó | **Ya se cumple** en la API (`app/main.py:539-562` no devuelve `reportante`; lo verifica `tests/prueba_api.py:305`). En **H19**, el mismo chequeo en la pantalla; en H10, que la ficha no atribuya culpas |
| 5 | P0 | Background Sync con respaldo y aviso "N relatos sin enviar" | H5 |
| 6 | P0 | Modo campo | H15 (más los 56 px y el contraste de H8b) |
| 7 | P0 | Keyterms de ElevenLabs con camino de respaldo (regla 9) | H9 |
| 8 | P0 | Usuarios individuales, sesiones en base, revisor de la sesión, auditoría | Ya planificado: H3 (S5), H6 y H7 |
| 9 | P0 | Rutas de datos y configuración por sistema operativo | **H20** (nuevo), parte a |
| 10 | P0 | Servidor sin ventana con `--host` y `/api/salud` | **H20**, partes a y b |
| 11 | P0 | Contrato `obsex.observacion.v1` y `modificado_en` | **H21** (nuevo) |
| 12 | P0 | Outbox, `vinculos_externos`, webhooks firmados, bloqueo de lo simulado | **H21** |
| 13 | P0 | API de lectura `/api/v1/` con claves por integración; cerrar `/docs` | **H21** |
| 14 | P0 | Conector Teams por Workflows (o correo) | **H21** |
| 15 | P0 | Panel de indicadores del piloto | **H16a** (se adelanta del H16 lo del piloto) |
| 16 | P1 | Instalador (Inno Setup) | **H22** (nuevo), según ADR 0011 |
| 17 | P1 | Servicio de Windows (WinSW) | H8 con el Programador de tareas de Windows; WinSW según ADR 0011 en **H22** |
| 18 | P1 | Túnel con nombre como servicio y dominio propio | Ya en H8 |
| 19 | P1 | Firma de código con certificado OV | **H22** (la compra la hace una persona) |
| 20 | P1 | Maestro de equipos ampliado e importación por CSV | H14 |
| 21 | P1 | CSV por HTTPS con clave y endpoint para Power BI | H21 (el endpoint es `/api/v1/`) y H16 (exportes) |
| 22 | P1 | Catálogo de categorías configurable por cliente | H10 |
| 23 | P1 | Paquete para TI: CAIQ, SBOM en el CI, diagrama, matriz de puertos | **H23** (nuevo); el SBOM según ADR 0011 |
| 24 | P1 | Kit de desafío, página de integración, matriz de cumplimiento | **H23** |
| 25 | P2 | Contenedor y guía de TLS para la modalidad B | **H24** (Bloque D), según ADR 0011 |
| 26 | P2 | Modo "sin IA externa" para redes cerradas | **H24** |
| 27 | P2 | Ingreso corporativo OIDC | Plan 2.1 y ADR 0006 (sin cambios acá) |
| 28 | P2 | Conector SAP PM contra simulado | **H25** (Bloque D) |
| 29 | P2 | SCIM y conectores Maximo, Intelex, SAP EHS | **H25** |
| 30 | P2 | IA local como proceso aparte | **H26** (Bloque D), según ADR 0011 |
| 31 | P2 | SFTP | **H25**, según ADR 0011 |
| 32 | P2 | Envoltorio TWA | **H27** (Bloque D), según ADR 0011 |

Efecto en el calendario: con los P0 antes del piloto, **el piloto pasa del sprint 10 al 11** y H12, el borrador de H13 y H14
quedan para después de empezado el piloto (ver "Calendario sugerido").

---

## Bloque A: no perder datos y cerrar lo expuesto (Etapa 0; sprints 1 y 2)

### H0. Nada colgado ni pisado en el servidor
- **Objetivo:** que ningún registro quede invisible ni ninguna revisión se pierda.
- **Entregables:** `_pedir_claude` y `_stt_una_vez` convierten timeout, `OSError`, `ValueError` y respuesta no dict en
  `ErrorIA`; guardián común para `procesar` y `reprocesar_con_respuesta` (el del reproceso no borra observaciones); retomar al
  arrancar lo que quedó en `recibido`/`procesando` (0.5, S10), con `respondido=1` yendo a `reprocesar_con_respuesta`;
  `revisar` responde 409 en `procesando`; los DELETE de `app/main.py:220,231,292` solo borran `estado='pendiente'`; respuesta
  con `UPDATE … WHERE respondido=0` y control de `rowcount`; foto de más de 8 MB aceptada sin foto y con `foto_descartada`;
  bandeja que muestra registros sin observaciones como "sin ordenar".
- **Dueño:** backend-ia (revisa seguridad-datos). **Tamaño:** S–M. **Depende de:** nada (arreglo de falla, permitido por ADR 0008).
- **Migraciones:** ninguna.
- **Hecho cuando:** en `tests/prueba_llamadas_externas.py`, con el falso respondiendo 200 no JSON, una lista o un corte por
  timeout (timeout configurable con su prueba, regla 9), el registro queda `a_mano` con el error y Reintentar responde 202; en
  `tests/prueba_api.py`, un registro dejado en `procesando` vuelve a procesarse al reiniciar la instancia, aprobar en
  `procesando` da 409, dos respuestas simultáneas lanzan un solo reproceso y una foto de 9 MB deja el registro con
  `foto_descartada`; la suite entera sigue en verde.
- **Riesgos:** retomar al arrancar con muchos pendientes puede saturar la API real: limitar a uno por vez.

### H1. Que el celular no pierda ni trabe nada
- **Entregables:** confirmación al "Quitar" un ítem no sincronizado; la respuesta a la repregunta en error se ve como
  "Requiere atención" con su botón; un 404 de `consultarEstados` deja de quedar en "Se está ordenando…"; el micrófono se
  detiene al pasar a texto; el latido respeta `prefers-reduced-motion`; paso 7 de diseño (`.texto-riesgo` en
  `static/revisor.js:242`, sin quitar "Peligro inmediato."); `sw.js` a `obsex-v5` (regla 12). Lo mismo en
  `integraciones/v0/obsex-cliente.js` donde aplique.
- **Dueño:** frontend-campo; diseno-ux para `estilos.css`. **Tamaño:** S. **Depende de:** nada. **En paralelo con H0 y H2.**
- **Hecho cuando** `tests/prueba_navegador.py` verifica: cancelar "Quitar" conserva el ítem; con el servidor devolviendo 409
  a la respuesta aparece "Requiere atención"; `grabador.activo()` es falso después de "Prefiero escribir"; `animationName`
  es `none` con `reduced_motion="reduce"`; no queda `color:var(--alta)` en línea en el detalle; el chip `simulado` y la barra
  de peligro siguen visibles.

### H2. Suite confiable y CI que es la suite
- **Entregables:** el orquestador verifica que el servidor que contesta es el suyo; puertos de los falsos dados por el
  orquestador (fin de 8111, 8112, 8961); sondeo en lugar de `sleep` en `prueba_llamadas_externas.py:103`,
  `prueba_acceso.py:181`, `prueba_navegador.py:209`; carreras de `prueba_navegador.py:197-199,211` y `prueba_cliente_v0.py:59`;
  `tests/comun.py`; `pruebas.yml` con `python -m tests` en `ubuntu-latest` y, según ADR 0007, `windows-latest`; documentación a
  286 chequeos (ADR 0007, plan 0.9, `docs/GUIA.md`, `CLAUDE.md`).
- **Dueño:** calidad-pruebas y plataforma-entrega. **Tamaño:** S. **Depende de:** aprobar ADR 0007 para la fila de Windows.
- **Hecho cuando:** con otro servidor ocupando el puerto, el orquestador falla en claro; 10 corridas seguidas de
  `python -m tests navegador cliente_v0` en verde; `grep` no encuentra puertos fijos en `tests/`; la CI corre los 286 o más
  chequeos, incluida `ia_simulada`, y sube los registros como artefacto ante una falla.

### H3. Seguridad de la Etapa 0 (0.4, 0.6, 0.7) y versión 2.4.2 (0.2)
- **Entregables:** S5 (revisor desde la sesión), S3 (PIN con límite y fuera de la URL), S6 (`iniciar.py` en `127.0.0.1`),
  S9 (`TrustedHostMiddleware` que admita el túnel), S11 (celdas con `= + - @` y tab llevan `'`); archivo `VERSION` y
  publicación de 2.4.2 **ordenada por una persona**.
- **Dueño:** seguridad-datos (servidor), frontend-campo (pantalla), plataforma-entrega (versión). **Tamaño:** S–M.
- **Depende de:** H0 fusionado (mismo `app/main.py`, de a uno).
- **Hecho cuando:** `prueba_acceso.py` guarda el correo de la sesión aunque el cuerpo diga otro; `?pin=` rechazado y el sexto
  PIN fallido bloqueado; audio, foto y CSV siguen andando en `prueba_navegador.py`; una celda `=1+2` sale `'=1+2`; un `Host`
  ajeno da 400; `VERSION`, `/api/estado` y `lanzador.rc` coinciden.
- **Riesgos:** S9 con el túnel rápido no está verificado (`../README.md`, sección 5).

### H19. Avisos de campo y límites legales en pantalla (Inv. 2, 3 y 4)
Va en el Bloque A porque no es una función nueva: son avisos de seguridad, como el de la regla 5, y son condición para cualquier
prueba en campo.
- **Entregables:** avisos fijos en la pantalla del celular, visibles sin sesión y sin conexión: "No uses el celular en áreas
  clasificadas salvo que sea un equipo certificado" y "No grabes manejando: detenete o contalo después"; texto fijo junto al aviso
  de peligro inmediato: "ObseX no reemplaza los avisos obligatorios (ART, SRT, Secretaría de Energía, autoridad provincial)";
  aviso breve de qué se envía a quién (texto que redacta una persona con el abogado, tarea T5); en el informe del QR, el mismo
  criterio que ya cumple la API: ningún nombre de persona en la pantalla. `sw.js` con `obsex-vN` subido si cambia algún archivo
  (regla 12). Textos de diseno-ux; nada en rojo salvo riesgo a personas (decisión 6, si se toma).
- **Dueño:** frontend-campo; diseno-ux para textos y estilos. **Tamaño:** S. **Depende de:** H1 (fusionado). **Migraciones:** ninguna.
- **Hecho cuando** `tests/prueba_navegador.py`, con la red cortada en Playwright: los dos avisos y el texto de "no reemplaza los
  avisos obligatorios" están visibles en la captura sin sesión; la barra de peligro inmediato sigue visible y con su texto
  (regla 5); en la pestaña del informe del QR no aparece el nombre del reportante que usó la prueba al registrar; en 390x844
  ningún aviso tapa el botón de grabar.

**Pendiente de una persona, en paralelo:** 0.3, confirmar la ficha con claves reales (`docs/ESTADO.md`, Pendiente 1).

---

## Bloque B: la base (Etapa 0 final y comienzo de la Etapa 1; sprints 3 a 5)

### H4. Partir `app/main.py` y migraciones numeradas (0.10)
- **Entregables:** `app/rutas/`, `app/servicios/`, `app/bd/` según `arquitectura.md` §2.3; `app/bd/esquema.py` con
  `PRAGMA user_version` y tabla `migraciones(numero, nombre, aplicada_en, sha256, copia)`; copia con
  `sqlite3.Connection.backup()` a `datos/copias/` antes de migrar; cada migración en una transacción con `BEGIN` explícito
  (sin `executescript`); `bajar()` para las que solo agregan; migración 0001 = esquema actual de `app/db.py:85-93`.
- **Dueño:** arquitectura y backend-ia. **Tamaño:** M. **Depende de:** H0 y H3 fusionados (todo el servidor congelado mientras
  dura). **Migraciones:** 0001.
- **Hecho cuando:** `app/main.py` con menos de 80 líneas; mismas rutas (prueba que compara `app.routes` antes y después) y los
  mismos chequeos en verde; `tests/prueba_migraciones.py` (sin servidor): una base 2.4.1 ficticia abre con `user_version=1` sin
  perder filas y con la copia creada; una migración que falla a propósito deja base y `user_version` intactos; `bajar()`
  devuelve el esquema anterior.
- **Riesgos:** conflicto con cualquier rama abierta sobre `app/main.py`: cerrar o rebasar todas antes de empezar.
- **Detalle:** [ADR 0009](../../decisiones/0009-estructura-de-app-por-modulos.md) (mapa de cada función y plan en 10 pull
  requests) y [ADR 0010](../../decisiones/0010-migraciones-numeradas-sqlite.md) (la tabla `migraciones` suma `solo_agrega`).
- **En paralelo:** H5 y la parte de H8 que no toca `app/` (túnel y copias). H7 no: depende de H4 y es del mismo carril
  (corregido; antes decía "H5, H7 y H8"). H20a se fusiona **antes** de empezar H4.
- **Orden acordado (10/12/2026):** primero H20a (plataforma-entrega); después la partición de `app/main.py` (backend-ia, plan
  del ADR 0009). Las migraciones del ADR 0010 arrancan ya, en paralelo, con los números del orden único del
  [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md).

### H5. Cola v2 del celular (F3.1, F3.3)
- **Diseño (Ola 1, Propuesta):** [ADR 0012](../../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) (metadatos y adjuntos separados, máquina de estados, respuestas HTTP); contratos [cola](../../contratos/cola.schema.json) y [transiciones](../../contratos/cola_transiciones.json); tablas `subidas` y `aclaraciones` en [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md).
- **Entregables:** IndexedDB v2 con `proximo_intento`, `ultimo_status`, `bytes`, `version_app`, `onblocked` y
  `onversionchange`; espera por ítem `min(300 s, 5 s·2^intentos)` con variación al azar y sin bloqueo de cabeza (un 5xx espera
  ese ítem y sigue con el siguiente); tiempo límite `20 s + bytes / 2 KB/s` (tope 10 min) con progreso; audio a 32 kbps;
  respaldo de achicado con `<img>` y canvas; estados "Guardado en el teléfono / Subiendo / Sincronizado / Requiere atención"
  (nombres a cerrar con diseno-ux; nunca en rojo, regla 11); service worker con tope de 3 s para navegar y aviso de versión
  nueva sin `skipWaiting` automático.
  **Background Sync (Inv. 5):** al guardar, si existe `SyncManager`, se registra una sincronización y el evento `sync` de
  `static/sw.js` vacía la cola con la página cerrada. Para eso la lógica de envío de la cola tiene que poder correr en el service
  worker (que es clásico: se carga con `importScripts`, no como módulo). Sin `SyncManager` (por lo que se sabe, Safari y Firefox
  no lo tienen; no verificado en esta revisión) queda el comportamiento de hoy: sincronizar al abrir y con el evento `online`
  (`static/app.js:72`). Al abrir, aviso "N relatos sin enviar" si hay pendientes. Sumar a la lista de `sw.js` y subir `obsex-vN`.
- **Dueño:** frontend-campo; diseno-ux para los estados. **Tamaño:** M. **Depende de:** H1. **Migraciones:** IndexedDB v1→v2.
- **Hecho cuando** `prueba_navegador.py`: con el primero respondiendo 500 el segundo llega en menos de 15 s; con la variación
  apagada por parámetro cada espera es al menos 1,5 veces la anterior; 200 KB a 2 KB/s llegan sin abortar; una base v1 con
  `pendiente`, `enviando` y `error` abre como v2 sin perder nada; 10 s de grabación pesan menos de 60 KB; con 10 s de latencia
  la captura se ve en menos de 4 s; la recarga sin conexión sigue en verde. Background Sync: con un ítem pendiente y **la
  página cerrada**, disparar el evento con el protocolo de depuración de Chromium (`ServiceWorker.dispatchSyncEvent`) hace que
  el registro llegue al servidor una sola vez; con `SyncManager` borrado antes de cargar la página, el ítem se envía al volver a
  abrir, como hoy; con dos pendientes, al abrir se ve "2 relatos sin enviar".
- **Riesgos:** calidad de transcripción a 32 kbps sin medir con ElevenLabs real (lo confirma una persona). Background Sync
  necesita una prueba en un Android real (tarea T11): el navegador decide cuándo dispara el evento.

### H6. Usuarios, cuatro roles y credencial de dispositivo (1.5, parte de 2.2, F3.5)
- **Entregables:** migración `usuarios` (rol `operario | supervisor_turno | analista_hse | administrador`, contraseña propia),
  `sesiones` en base, `intentos_fallidos`; `operador→operario`, `revisor→analista_hse`; `app/permisos.py` con matriz
  declarativa; `dispositivos`, `codigos_alta`, `uso_diario`, `registros.cuarentena`; cabecera `X-Obsex-Dispositivo`; modo
  `CREDENCIAL_DISPOSITIVO=no|opcional|obligatoria`; S8 (confiar en `cf-connecting-ip` solo desde `127.0.0.1`).
- **Dueño:** seguridad-datos; frontend-campo para pantallas. **Tamaño:** M–L. **Depende de:** H4. **Migraciones:** 0004, 0005 (ADR 0013).
- **Hecho cuando** `tests/prueba_rbac.py` recorre **todas** las rutas de `app.routes` contra la matriz (falla si aparece una
  ruta sin fila), con 200 sin sesión en las rutas de captura (regla 4); las sesiones sobreviven a un reinicio; el bloqueo se
  mantiene aunque cambie `cf-connecting-ip`; en modo obligatoria sin credencial el alta da 202 en cuarentena y el falso de IA no
  recibe ningún pedido; un dispositivo revocado deja el ítem en "Requiere atención" sin borrarlo.
- **Riesgos:** solapa con 2.1 (ingreso corporativo, decisión 8): no implementar OIDC acá.

### H7. Versiones de ficha, auditoría y transiciones estrictas (1.2)
- **Entregables:** tabla `versiones_ficha` (solo agregado, una fila por propuesta o cambio: `ia`, `ia_repregunta`,
  `ia_reintento`, `manual`, `revisor`, con pregunta y respuesta); tabla `auditoria` encadenada por hash con triggers que abortan
  UPDATE y DELETE; `GET /api/auditoria/verificar`; tabla de transiciones en `app/servicios/revision.py` (409 a lo no
  permitido; revertir pide motivo); el reproceso agrega una versión en vez de borrar.
- **Dueño:** backend-ia y seguridad-datos. **Tamaño:** M. **Depende de:** H4; H6 para el `usuario_id` (puede ir antes con
  `usuario_id` nulo). **Migraciones:** 0006, 0007 (ADR 0013; con carga inicial desde `datos_ia`/`datos_final`; lo ya perdido no se recupera).
- **Hecho cuando** `prueba_api.py`: tras responder la repregunta existen v1 (con `faltantes=["lugar"]` y la pregunta) y v2;
  reabrir conserva la fecha anterior en la auditoría; `UPDATE auditoria` da error; alterar una fila hace que `verificar`
  informe la primera rota; descartar una resuelta y re-aprobar una descartada sin motivo dan 409.
- **Riesgos:** los triggers no protegen contra quien tiene el archivo: se promete **detección**, no inmutabilidad.

### H8. Despliegue A y endurecimiento HTTP (1.6, F3.6, F3.9, F3.10)
- **Entregables:** túnel con nombre y dominio propio (requisito para campo por A10; TI del cliente tiene que habilitar la
  salida al puerto 7844 por UDP y TCP, según la investigación), arranque sin sesión iniciada con el **Programador de tareas de
  Windows** (viene con Windows, cuenta con permisos mínimos sobre la carpeta de datos, reinicio si se cae; WinSW solo si el
  ADR 0011 lo acepta y un cliente exige un servicio de verdad), copias diarias con
  prueba de restauración, aviso si BitLocker no se puede confirmar; CSP con `frame-ancestors 'self'`, `nosniff` global,
  `Referrer-Policy`, `Permissions-Policy`, CORS cerrado con `ORIGENES_PERMITIDOS` (sumado a `prueba_cliente_v0.py` y a la CI).
- **Dueño:** plataforma-entrega; seguridad-datos para cabeceras. **Tamaño:** S–M. **Depende de:** ADR 0005; cuenta y dominio
  que decidan personas (tarea T9); H20a (el arranque sin ventana y la carpeta de datos fuera del programa); la parte HTTP, de H4
  (middleware en la estructura nueva).
- **Hecho cuando:** `prueba_escritorio.py` con `cloudflared` simulado mantiene la dirección entre reinicios y la bandeja sigue
  dentro del `<iframe>`; ningún HTML sin CSP; 0 violaciones de CSP en la consola en `prueba_navegador.py`; un `Origin` ajeno no
  recibe `Access-Control-Allow-Origin`; una restauración probada queda anotada en `docs/ESTADO.md`; la tarea programada se
  crea y se borra con un guion que la prueba de escritorio corre en la fila `windows-latest` de la CI (el servidor responde
  después de reiniciar el proceso sin abrir ninguna ventana).

### H20. Instalable y observable: datos fuera del programa, servidor sin ventana y `/api/salud` (Inv. 9 y 10)
- **Entregables, parte a:** `app/config.py` acepta `OBSEX_CONFIG` (carpeta del `.env`) además de `OBSEX_DATOS`; el registro
  va a la carpeta de datos; **el valor por defecto no cambia** para quien corre desde el código fuente (sigue `datos/` y `.env`
  en la raíz): `%ProgramData%\ObseX` en Windows y `/var/lib/obsex` y `/etc/obsex` en Linux los fija el instalador o el servicio
  con esas variables. Las dos lecturas de `config.RAIZ / ".env"` de la aplicación de PC (`app/main.py:774` y `784`) pasan a una
  función de `config`. `iniciar.py` suma `--host` explícito (hoy solo `--red`, `iniciar.py:34` y `55`) para escuchar en una
  dirección dada detrás de un proxy inverso.
- **Entregables, parte b:** `GET /api/salud` (en `app/rutas/salud.py`): base abierta y `user_version`, espacio libre en disco,
  último pedido bien y mal a cada proveedor, si hay `HTTPS_PROXY` y `NO_PROXY` definidos, versión. Sin claves, sin relatos y sin
  rutas completas de archivos en la respuesta. Para acceso desde afuera, la misma regla que el resto de la API del revisor.
- **Dueño:** plataforma-entrega; arquitectura para `app/config.py` (es su archivo). **Tamaño:** S (a) + S (b).
- **Depende de:** a: H3 fusionado y se fusiona antes de empezar H4 (toca `config.py` y dos líneas de `main.py`); b: H4 (ruta
  nueva en la estructura nueva), en el mismo sprint que la parte HTTP de H8. **Migraciones:** ninguna.
- **Hecho cuando:** `tests/prueba_escritorio.py` y una prueba sin servidor de `config`: con `OBSEX_DATOS` y `OBSEX_CONFIG`
  apuntando a carpetas temporales, el `.env` se lee de `OBSEX_CONFIG`, la base y el registro quedan en `OBSEX_DATOS` y en la raíz
  del proyecto no aparece ningún archivo nuevo; sin esas variables todo queda donde está hoy; `iniciar.py --host 127.0.0.2`
  escucha solo ahí. `prueba_api.py`: `/api/salud` da 200 con `base: ok`, con un proveedor simulado caído informa el error sin
  cambiar el código de respuesta, y su cuerpo no contiene `API_KEY`, `sk-` ni el texto de ningún relato.

### H8b. Diseño fase 1 y 2: variables, temas y 56 px (0.11, 1.7)
- **Entregables:** un solo `:root`, ningún color literal fuera de él (regla 11); tema claro de alto contraste y oscuro sólido
  (decisión 5); `--toque: 56px`; "Registrar sin entrar" (A13, decisión 7).
- **Dueño:** diseno-ux y frontend-campo. **Tamaño:** M. **Depende de:** H1; decisiones 5, 6 y 7. **En paralelo con H4 a H7.**
- **Hecho cuando:** una prueba cuenta 0 colores literales fuera de `:root`; la comparación de capturas de la fase 1 da menos de
  1 % de píxeles distintos; en 390x844 todo objetivo del celular mide 56 px o más (salvo enlaces en línea); contraste en
  percentil 5 medido sobre píxeles ≥ 4,5:1; con ingreso configurado se puede guardar un registro sin entrar.

---

## Bloque C: funciones nuevas (Etapas 1 y 2; sprints 6 a 12)

### H9. IA robusta: cola con espera, modelo de respaldo, defensa contra inyección (1.1, F3.8)
- **Entregables:** tabla `trabajos_ia` (tipo, intento, `proximo_en`, `clase_error`) recorrida por un hilo; espera con
  `Retry-After` para 429 y 5xx; sin reintento en 400/401 (salvo el 400 de `tool_choice`, que tiene su camino); 
  `ANTHROPIC_MODEL_RESPALDO` por el mismo camino sin forzar; el relato en `<relato id="NONCE">`, la respuesta en
  `<respuesta_operador>`, el QR en un bloque aparte, y marcadores falsos neutralizados (el crudo se guarda sin tocar); `app/peligro.py`
  con "piso de urgencia" que avisa sin cambiar el valor del modelo.
  **Keyterms de ElevenLabs (Inv. 7, la regla 9 aplicada a la voz a texto):** `prompts/diccionario_planta.json` con la semilla de
  términos de la investigación (rotulada "ejemplo del equipo") más los códigos de `equipos`; el pedido a ElevenLabs los manda como
  `keyterms`; si la respuesta es un 400 o 422 que nombra ese parámetro, se repite **una vez** sin él, se recuerda mientras la
  aplicación esté abierta (como `_SIN_FORZAR`, `app/ia.py`) y el registro queda con `stt_keyterms = 0`. Sin el diccionario, el
  pedido es el de hoy. El costo adicional por minuto se mide en el piloto (no se conoce).
- **Dueño:** backend-ia; calidad-pruebas para el falso. **Tamaño:** M. **Depende de:** H4. **Migraciones:** 0008 (ADR 0013; más la columna
  `registros.stt_keyterms`).
- **Hecho cuando** `prueba_llamadas_externas.py` y `prueba_modelo_sin_forzar.py`: con 429 y `Retry-After: 1` la espera se
  respeta; un 401 no se reintenta; principal en 500 y respaldo bien → ficha con `modelo` registrado; `tests/prueba_inyeccion.py`:
  un "[Equipo identificado por QR…" escrito en el relato llega neutralizado dentro de `<relato>`; si el falso devuelve
  `urgente_ahora=false` para "olor a gas y gente trabajando" la ficha lleva "confirmar urgencia" con el valor sin cambiar.
  Keyterms: el falso de ElevenLabs recibe los términos del diccionario y los códigos de equipo; un falso que rechaza el parámetro
  con 400 recibe un segundo pedido sin él, la transcripción sale y el registro queda con `stt_keyterms = 0`; el tercer registro ya
  va sin el parámetro (un solo pedido); un 401 no se repite.

### H10. Esquema v2, origen por campo, clasificación y matriz (2.5 adelantado, decisión 15)
- **Diseño (Ola 1, Propuesta):** [ADR 0014](../../decisiones/0014-contrato-del-pipeline-de-ia.md) y [ficha v2](../../contratos/ficha_v2.schema.json). Reemplaza `origen_campos` por `fuente` y `estado` en cada campo.
- **Entregables:** `prompts/esquema_respuesta.json` v2 con `categoria_peligro`, `acto_o_condicion`, `riesgo_sugerido`
  (`probabilidad`, `severidad` 1-5 o null, `justificacion`), `origen_campos` (`dicho | deducido | foto | qr | chip`), `faltantes`
  solo con nombres de campo; lectura compatible de fichas viejas **sin reescribir `datos_ia`**; `app/validar.py` con minimum,
  maximum, pattern, minItems y const; chequeo de coherencia (todo obligatorio en null figura en faltantes);
  `prompts/matriz_riesgo.json` rotulada "ejemplo del equipo"; `app/servicios/riesgo.py` calcula el nivel.
  De la investigación:
  - **Hora de la observación (Inv. 1):** campo `hora_observacion` en la ficha, con origen `declarada` (la dio el operador en la
    captura, H15), `dicho` (sale del relato) o `deducido`; si no hay ninguna, queda en `faltantes` (regla 3). Nunca se completa
    con la hora de captura del celular (`creado_cliente`) ni con la de recepción (`recibido`), que se siguen guardando aparte. El
    revisor la ve junto a las otras dos y la puede corregir. En el CSV y en el contrato v1 (H21), tres columnas distintas.
  - **Posible incidente reportable (Inv. 3):** el modelo propone `posible_incidente {valor, motivo}` (lesión, derrame, emisión,
    daño mayor). En la bandeja se ve como "Posible incidente: revisá si corresponde notificar", con los canales oficiales como
    texto (lista que revisa el abogado, tarea T5). Lo confirma o lo descarta una persona en la revisión (regla 2); el sistema no
    notifica a nadie ni genera ningún evento externo por esto.
  - **Sin culpas (Inv. 4):** `prompts/sistema_estructurar.md` pide describir la condición sin atribuir culpas a personas.
  - **Catálogo de categorías por cliente (Inv. 22):** `categoria_peligro` toma sus valores de `prompts/catalogo_categorias.json`
    (rotulado "ejemplo del equipo"; alineable a Reglas de Oro e IOGP cuando el cliente dé el suyo); lo que no encaja queda en
    `otra` y en faltantes, sin inventar (regla 3).
- **Dueño:** backend-ia; pantalla frontend-campo. **Tamaño:** M–L. **Depende de:** H9, H7; decisión 15.
- **Hecho cuando:** casos de validador para cada palabra nueva; una salida con un campo null fuera de faltantes dispara el
  reintento; los registros viejos se leen igual y su `datos_ia` no cambia; P o S en null dan nivel null y figuran en faltantes;
  la prueba recorre toda la tabla de la matriz; reemplazar el JSON cambia el resultado sin tocar código; `prueba_navegador.py`
  ve "matriz de ejemplo del equipo" y el origen del campo. Además: con un relato sin hora, `hora_observacion` es null y figura
  en faltantes aunque `creado_cliente` tenga valor; con "lo vi a las 7" sale `dicho`; con la hora declarada en el alta sale
  `declarada` y el modelo no la pisa; el CSV trae las tres horas en columnas separadas. Con el falso devolviendo
  `posible_incidente.valor = true`, la bandeja muestra el aviso y los canales y,
  después de que la persona lo descarta, `datos_final` lo dice y `datos_ia` no cambia. Reemplazar `catalogo_categorias.json`
  cambia las opciones de la pantalla sin tocar código. (La parte de webhooks se prueba cuando exista H21: su falso no recibe
  ningún evento por un posible incidente.)

### H11. CAPA: acciones, evidencia y verificación (reemplaza y amplía 1.3, "Asignar seguimiento")
- **Diseño (Ola 1, Propuesta):** migración `capa` del [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md) y contrato [capa](../../contratos/capa.schema.json).
- **Entregables:** `plazos_riesgo` (valores de ejemplo editables), `acciones` (estados `abierta | en_curso | cierre_propuesto |
  verificada | rechazada | anulada`, `CHECK verificado_por <> cerrado_por`), `evidencias` (antes/después, tipo por bytes,
  sha256), rutas `POST /api/observaciones/{rid}/{idx}/acciones`, `GET /api/acciones`, `PUT /api/acciones/{id}`,
  `POST /api/acciones/{id}/evidencias`; pantalla de acciones (sumar a `sw.js`).
- **Dueño:** backend-ia; frontend-campo. **Tamaño:** M–L. **Depende de:** H6, H7. **Migraciones:** 0009 (ADR 0013).
- **Hecho cuando:** crear una acción sobre una ficha pendiente da 409; `vence_en` = creación + horas del nivel **elegido por la
  persona**; proponer cierre sin foto "después" da 422; un HTML renombrado a `.jpg` se rechaza; quien cerró no puede verificar
  (409 y `CHECK`); con el reloj simulado adelantado nada pasa a `verificada` sin un `PUT` de una persona; todo queda en la
  auditoría; el informe del equipo y el CSV muestran responsable y estado.

### H12. Alertas y escalamiento (incluye 1.12 "aviso al supervisor")
- **Diseño (Ola 1, Propuesta):** [ADR 0027](../../decisiones/0027-integraciones-y-avisos.md) (reglas de aviso sobre lo
  revisado, escalones analista, supervisora y jefe de sitio, silencio, tope y agrupación) y contratos
  [regla_aviso](../../contratos/regla_aviso.schema.json) y [destino](../../contratos/destino.schema.json).
- **Entregables:** `revisar_vencimientos()` al arrancar, cada 5 min y en cada bandeja, idempotente; contador en la aplicación;
  correo opcional con `smtplib` sin el relato; la pantalla sigue diciendo que no reemplaza la radio.
- **Dueño:** backend-ia. **Tamaño:** M. **Depende de:** H11. **Migraciones:** 0010 (`avisos`, antes `escalamientos`; SQL en el ADR 0027).
- **Hecho cuando:** con el reloj adelantado se crea exactamente un escalamiento por nivel aunque se corra dos veces; sin SMTP
  no falla; contra un SMTP falso en Python llega un correo sin relato; el estado de la acción no cambia.

### H13. Traspaso de turno (1.3, segunda mitad)
- **Diseño (Ola 1, Propuesta):** migración `traspasos` del [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md) y contrato [traspaso](../../contratos/traspaso.schema.json).
- **Entregables:** lista determinística imprimible (HTML) de lo aprobado sin resolver por lugar o equipo; borrador opcional
  con IA rotulado con modo y modelo, que cita ids, y se confirma.
- **Dueño:** backend-ia y frontend-campo. **Tamaño:** S (lista) + M (borrador). **Depende de:** lista: H4; borrador: H7, H9.
  **Migraciones:** 0011 (`traspasos`, ADR 0013).
- **Hecho cuando:** lo resuelto no aparece; en simulado el borrador dice "simulado"; contra el falso que rechaza `tool_choice`
  sale el borrador; un id inventado en el borrador se descarta; sin confirmar queda `borrador`.

### H14. Activos y recurrencia (1.11)
- **Diseño (Ola 1, Propuesta):** migración `activos_y_recurrencia` del [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md); la columna `sitio` va antes, en la migración `sitio` del mismo ADR.
- **Entregables:** estado del equipo (`activo | fuera_servicio | baja`), historial por la auditoría, riesgo calculado,
  recurrencia en 30 días con N y ventana (una sola definición, ADR 0013 "Recurrencia: una sola definición": condiciones con la
  misma clave sitio + objeto + falla en una ventana cerrada; un grupo cuenta una vez; mismo equipo con otra falla no suma),
  `modo` por ítem en el informe público, etiquetas QR elegibles por equipo y tamaño.
  **Maestro ampliado (Inv. 20):** `equipos` suma `sitio`, `codigo_externo`, `sistema_externo`, `tipo_objeto` (equipo o
  ubicación técnica), `padre` y `clase_iso14224` (opcional), todas admiten NULL (ADR 0010, solo agrega); importación por CSV con
  una plantilla cuyas columnas se llaman como en SAP y Maximo, con vista previa y sin borrar lo que no viene en el archivo. El
  QR sigue llevando `/e/{codigo}` con el TAG de la chapa.
- **Importación y planchas (Ola 1, Propuesta):** [ADR 0027](../../decisiones/0027-integraciones-y-avisos.md), sección 7:
  vista previa, un código de otro sitio es un conflicto, nunca se da de baja lo que no viene; CSV primero y XLSX después
  (`zipfile`, `xml.etree`); plancha de QR en HTML imprimible con aviso fuerte si la dirección es `localhost`, `http` o un
  túnel efímero.
- **Dueño:** backend-ia; frontend-campo. **Tamaño:** M–L. **Depende de:** H7; H11 para vencidas. **Migraciones:** 0012
  (`activos_y_recurrencia`, ADR 0013) y 0026 (`importacion_equipos`, ADR 0027).
- **Hecho cuando:** con N condiciones aprobadas de la misma clave en 30 días la recurrencia dice N y la ventana (el borde de
  30 días entra y 30 días y un minuto no, como PAT-06 y PAT-07 del conjunto de calidad; mismo equipo con otra falla, como PAR-07 a
  PAR-09, no suma); un ítem simulado sale rotulado en el
  informe del QR; cambiar la ubicación deja el valor anterior en la auditoría; un QR de un equipo dado de baja sigue permitiendo
  registrar (regla 4). Importar un CSV de ejemplo (ficticio, regla 7) con 3 equipos nuevos y 1 existente crea 3, actualiza 1 y no
  borra los demás; una fila con código inválido se informa con su número de línea y no entra; `/e/P-101` sigue abriendo igual.

### H15. Captura de campo: peligro sin señal, aclaraciones, menos de 20 s
- **Diseño (Ola 1, Propuesta):** aclaraciones de un toque (0 a 2) y peligro inmediato en [ADR 0014](../../decisiones/0014-contrato-del-pipeline-de-ia.md); `chips` y `hora_declarada` en la migración `sincronizacion` del [ADR 0013](../../decisiones/0013-modelo-de-datos-extendido.md).
- **Entregables:** `static/peligro.js` (palabras y chips de un toque que solo suman "Avisá ya por radio o teléfono"); hasta 3
  chips de aclaración opcionales y audio de 5 s; onda con `AnalyserNode` y aviso a los 75 s; confirmación persistente
  "Guardado en el teléfono"; campo `chips` en el alta.
  **Modo campo (Inv. 6):** botón único grande, medidor de nivel mientras graba (la misma onda), confirmación visual y por
  vibración (`navigator.vibrate` si existe; si no, solo visual), aviso "Hay mucho ruido: alejate o escribilo" cuando el nivel
  medio pasa un umbral, y el texto como camino de primera clase (mismo tamaño y lugar que grabar, no un enlace secundario).
  **Hora de la observación (Inv. 1):** pregunta opcional de un toque "¿Cuándo lo viste?" (`Ahora`, `Hace un rato`, elegir hora);
  sin respuesta, el registro se envía igual y la hora queda para el relato o como faltante (H10).
- **Dueño:** frontend-campo y diseno-ux; backend-ia para `chips` y la hora declarada. **Tamaño:** M–L. **Depende de:** H8b,
  H9 (lista de señales compartida). **Migraciones:** columnas `registros.chips` y `registros.hora_declarada`.
- **Hecho cuando** con la red cortada en Playwright: tipear "olor a gas" o tocar el chip muestra el aviso; nunca aparece un
  texto de "sin peligro"; el cartel fijo sigue; un registro sin chips se envía igual; los chips llegan como `origen="chip"`;
  por voz con transcripción emulada, 3 toques o menos sin desplazar; el canvas de onda cambia con el micrófono falso. Con un
  micrófono falso de nivel alto aparece el aviso de ruido; con `navigator.vibrate` reemplazado por un espía, guardar lo llama
  una vez y sin él no hay error; el botón de escribir mide lo mismo que el de grabar; sin conexión, "Hace un rato" llega al
  servidor como `hora_declarada` y un registro sin elegir nada se envía igual. La prueba con guantes y frío es manual (tarea T11).

### H16a. Panel de indicadores del piloto (Inv. 15; se adelanta de H16)
- **Entregables:** `GET /api/indicadores/piloto` y una pantalla en la aplicación de PC, solo con lo que la base ya sabe:
  demora mediana y P90 entre la captura en el celular y la recepción (`creado_cliente` → `recibido`, rotulada "según la hora del
  celular, que puede estar mal"); porcentaje de relatos por texto frente a voz; registros que tardaron **más de 24 h en llegar**;
  fichas con audio corregidas por el revisor (aproximación a "audios con ruido que obligaron a corregir"); costo por registro
  si se cargó el precio por minuto y por pedido. Todo con `{valor, n, excluidos_simulados}`: lo simulado se excluye y se cuenta
  (regla 1). Lo que sigue en el celular sin enviar **no lo puede saber el servidor**: se ve en el aviso "N relatos sin enviar"
  de H5 y se anota a mano en el piloto.
- **Dueño:** backend-ia; pantalla frontend-campo; define producto-docs. **Tamaño:** S–M. **Depende de:** H4. **Migraciones:** ninguna.
- **Hecho cuando** `prueba_api.py` con una base sembrada (fichas reales y simuladas con horas fijas): cada valor coincide con el
  calculado a mano en la prueba; los simulados quedan fuera y contados; un registro con `creado_cliente` vacío o posterior a
  `recibido` no entra en la demora y se cuenta aparte; ningún indicador por persona.

### H16. Indicadores y exportes de auditoría (1.4, 2.4 adelantado)
- **Entregables:** `GET /api/indicadores` con `{valor, n, excluidos_simulados}` (cierre a tiempo, mediana y P90 de MTTR,
  recibido→revisado, indicadores del piloto, mapa equipo × tipo, semanas ISO), gráficos SVG propios; exportes CSV, HTML
  imprimible y XLSX con `zipfile` por rango de fechas, con rótulo SIMULADO por fila y hash de la última auditoría.
- **Dueño:** backend-ia y frontend-campo; define producto-docs. **Tamaño:** M–L. **Depende de:** H7, H11.
- **Hecho cuando:** con una base sembrada (reales y simulados) los valores coinciden con los calculados a mano; los simulados
  quedan excluidos y contados; ningún eje por persona; el XLSX reabierto con `zipfile` + `xml.etree` tiene las mismas filas que
  el CSV; cada exporte queda en la auditoría. **CSV por HTTPS con clave (Inv. 21):** el mismo exporte se puede bajar con una clave
  de integración de H21 con alcance `leer`; sin clave da 401.

### H17. Bandeja de triaje
- **Entregables:** detalle partido (ficha y evidencia), foto ampliable en `<dialog>`, historial del equipo (endpoint con
  sesión si la decisión 9 deja el informe público solo con conteos), atajos (`J`, `K`, `A`, `C`, `D`, `/`) sin acciones en lote, filtros
  combinables en la URL y en `GET /api/bandeja` paginado en SQL con parámetros, "pedir aclaración" humana (tabla
  `aclaraciones`), vistas Kanban (arrastrar nunca cambia el estado) y Analítica (usa H16).
- **Dueño:** frontend-campo y diseno-ux; backend-ia para bandeja y aclaraciones. **Tamaño:** L. **Depende de:** H8b, H3 (S5),
  H16 para Analítica.
- **Hecho cuando:** `tests/prueba_revisor_teclado.py` (1366x900) cubre atajos, foco en `input` y `Esc`; no existe control de
  aprobación en lote; soltar en "Aprobada" no cambia el estado en la API hasta tocar el botón; con 5.000 observaciones la
  bandeja queda bajo el umbral que fije el equipo (hoy 199 ms y 2,5 MiB); "aclarar" deja la ficha pendiente y el celular muestra
  "Pregunta del revisor".

### H18. Foto: análisis, placa, marcas y privacidad
- **Entregables:** `hallazgos_foto`, `texto_placa`, `foto_analizada` (sí, no, descartada); marcas vectoriales sobre la foto
  (`registros.foto_marcas`, la foto no se modifica); "Tapar" a mano y foto sin EXIF; QR dentro de la app con `BarcodeDetector`
  y camino de "Escribí el código".
- **Dueño:** backend-ia; frontend-campo. **Tamaño:** L. **Depende de:** H10; **decisión 9** (datos fuera del país); opción de
  OCR y de QR.
- **Hecho cuando:** una foto de 5 MB deja `foto_analizada="no"` visible al revisor; un `texto_placa` que coincide con un
  equipo llega como "deducido (foto)" y uno que no coincide no completa `lugar`; el JPEG guardado es idéntico byte a byte al
  enviado aunque tenga marcas; no aparece `Exif` en los bytes; con `BarcodeDetector` falso queda elegido el equipo y sin él se
  elige escribiendo, sin conexión.

### H21. Integración saliente: contrato v1, webhooks firmados, API de lectura y Teams (Inv. 11 a 14 y 21)
- **Diseño (Ola 1, Propuesta):** [ADR 0015](../../decisiones/0015-api-versionada.md) (`/api/v1` y convivencia con las rutas de hoy) y contrato [obsex.observacion.v1](../../contratos/observacion_v1.schema.json).
- **Eventos, despachador y destinos (Ola 1, Propuesta):** [ADR 0027](../../decisiones/0027-integraciones-y-avisos.md),
  secciones 4 a 6: `eventos` (el outbox) y `entregas` reemplazan a `envios`; contratos
  [webhook_evento](../../contratos/webhook_evento.schema.json), [destino](../../contratos/destino.schema.json) y
  [entrega](../../contratos/entrega.schema.json). Firma, SSRF y secretos: ADR 0028 (seguridad-datos).
Principio de la investigación: ObseX emite eventos y expone datos; el sistema del cliente crea el aviso o el incidente. Todo con
la biblioteca estándar (`urllib`, `hmac`, `hashlib`, `base64`, `secrets`).
- **Entregables:**
  - **Contrato `obsex.observacion.v1`:** `prompts/contrato_observacion_v1.json` (JSON Schema, validado con `app/validar.py`),
    derivado del esquema de la ficha de H10: `id` = `"{registro_id}:{idx}"`, `version_contrato`, `estado`, `modo`, las tres horas
    (`hora_observacion` con su origen, `capturado_en`, `recibido_en`), `revisado_en`, `resuelta_en`, revisor, reportante, equipo
    con código externo (H14 si existe), `ficha` (`datos_final`), `propuesta_ia` (`datos_ia`), `inferido`, `faltantes`, `enlace`.
    Un solo contrato para API, webhooks y CSV. Columna `observaciones.modificado_en`, que se actualiza en cada cambio.
  - **Outbox y correspondencias:** tablas `eventos` y `entregas` (antes `envios`) y `vinculos_externos`; el evento se escribe en la **misma transacción** que la
    aprobación, corrección, descarte o resolución (en `app/servicios/revision.py`); un hilo reintenta con el calendario de Standard
    Webhooks que cita la investigación (inmediato, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 14 h, 20 h, 24 h).
  - **Webhooks firmados** con el formato Standard Webhooks: `webhook-id` estable entre reintentos, `webhook-timestamp`,
    `webhook-signature: v1,<base64 HMAC-SHA256>`, varias firmas para rotar el secreto. Eventos: `observacion.aprobada`,
    `corregida`, `descartada`, `resuelta`. Solo sale lo revisado por una persona (regla 2).
  - **Bloqueo de lo simulado:** cada destino tiene `acepta_simulado` (falso por defecto); un evento con `modo = simulado` hacia un
    destino que no lo acepta queda `bloqueado_simulado` y no se envía (regla 1).
  - **API de lectura `/api/v1/`:** `GET /api/v1/observaciones?modificado_desde=&estado=&cursor=` y `GET /api/v1/observaciones/{id}`,
    paginada (sirve para Power BI, que se documenta; OData no); **claves por integración** guardadas como hash, con alcance
    (`leer`, `equipos:escribir`), revocables y con último uso. `/docs` y `/openapi.json` cerrados salvo desde la propia
    computadora (el OpenAPI se entrega como archivo en el paquete para el integrador, H23).
  - **Teams por Workflows:** tarjeta adaptativa a la URL del flujo que arma el cliente, con el límite de 28 KB; alternativa por
    correo con `smtplib` (comparte configuración con H12). El aviso de urgencia **antes** de la revisión
    (`registro.urgencia_propuesta`, rotulado "propuesta del modelo, sin revisar" y "no reemplaza la radio") queda **apagado** hasta
    que el dueño lo decida (pregunta 3 de la investigación; afecta la regla 5).
- **Dueño:** backend-ia; seguridad-datos para claves, firmas y `/docs`. **Tamaño:** L. **Depende de:** H4, H7 (transiciones en
  `servicios/revision.py`), H10 (campos del contrato), H6 (quién creó cada clave). **Migraciones:** 0013 (`integracion_salida`,
  SQL en el ADR 0027) y 0014 (`claves_integracion`, seguridad-datos).
- **Hecho cuando** `tests/prueba_integracion.py` contra un receptor falso en Python: aprobar una ficha produce exactamente un
  pedido con firma válida, verificada en la prueba con el secreto; con el receptor devolviendo 500 el segundo intento lleva el
  mismo `webhook-id` y después de recuperarse no hay duplicados; cortar la instancia entre la aprobación y el envío y volver a
  arrancar envía el evento igual (estaba en `eventos`); una ficha simulada hacia un destino de producción queda
  `bloqueada_simulado` y el receptor no recibe nada; una ficha pendiente no genera evento; `GET /api/v1/observaciones` sin clave
  da 401, con una clave revocada 401, con `modificado_desde` devuelve solo lo cambiado después y cada ítem valida contra
  `contrato_observacion_v1.json`; `/docs` desde afuera da 404; el falso de Teams recibe una tarjeta de menos de 28 KB sin el
  audio ni la foto.

### H22. Instalador, arranque como servicio y firma (Inv. 16, 17 y 19; modalidad A instalada)
- **Entregables:** según lo que se acepte del [ADR 0011](../../decisiones/0011-herramientas-de-entrega-y-de-integracion.md):
  instalador que copia `runtime/` y la aplicación a Program Files, crea `%ProgramData%\ObseX` (H20a), registra el arranque (tarea
  programada de H8 o WinSW), crea el acceso directo y al desinstalar **conserva los datos** salvo pedido explícito; instalación
  silenciosa para TI; firma del instalador y de `ObseX.exe` con el certificado OV que compre una persona (tarea T8). Lo arma la
  CI en `windows-latest`.
- **Dueño:** plataforma-entrega; seguridad-datos para la cuenta de servicio. **Tamaño:** M. **Depende de:** H20a, H8, ADR 0011
  aceptado (al menos el instalador), certificado comprado. **Migraciones:** ninguna.
- **Hecho cuando** en la fila `windows-latest` de la CI: instalar en silencio en una carpeta temporal, el servidor responde
  `/api/salud`, desinstalar y la carpeta de datos con un registro de prueba sigue ahí; reinstalar y el registro aparece; la firma
  se verifica con `signtool verify` (o se informa "sin firmar" en claro si el certificado todavía no está). La instalación en una
  PC con Windows real y sin Python queda en la prueba manual (tarea T11).

### H23. Paquete para TI y material de venta (Inv. 23 y 24)
- **Entregables:** CAIQ respondido; diagrama de flujos de datos (qué sale a ElevenLabs, Anthropic y Cloudflare); matriz de
  puertos; procedimiento de actualización y vuelta atrás (usa ADR 0010); declaración de que ObseX no se conecta a SCADA ni a
  sistemas de control; SBOM CycloneDX por versión generado en la CI (según ADR 0011) y análisis de vulnerabilidades de las
  dependencias; paquete para el integrador (OpenAPI de H21, ejemplos de webhooks, tabla de mapeo con la **hora de la observación**
  como hora de inicio, no la de captura); kit de desafío en modo de prueba con su rótulo (regla 1); matriz de cumplimiento de una
  página (numeración de cláusulas a confirmar contra las normas, tarea T12).
- **Dueño:** producto-docs; seguridad-datos (CAIQ, declaración), calidad-pruebas (SBOM y análisis en la CI). **Tamaño:** M.
- **Depende de:** H21 para el paquete del integrador; ADR 0011 para el SBOM. **Migraciones:** ninguna.
- **Hecho cuando:** la CI genera `sbom.cdx.json` en cada versión y una prueba verifica que nombra exactamente los paquetes
  instalados en el entorno de la versión (las tres de `requirements.txt` **y las que ellas traen**), con su versión; el análisis de vulnerabilidades corre en la CI y falla con una vulnerabilidad conocida
  sin excepción anotada; los ejemplos de webhooks del paquete se verifican con la misma función de firma que la prueba de H21; las
  capturas del kit de desafío muestran el rótulo "simulado".

### Calidad transversal (calidad-pruebas, todo el bloque C)
Crece con cada hito: falso de IA con escenarios (`LENTO`, `NO_JSON`, `429`, `STT_VACIO`) y contratos en `tests/contratos/`;
evaluación determinista con 30 a 50 relatos ficticios (`tests/casos_ia/`); unitarias con `unittest` (`--nivel unidad`); proxy
inestable propio para caos; presupuestos de peso por pantalla; auditor de accesibilidad propio; E2E completo (QR sin señal →
ficha → aclaración → revisión → acción → cierre con evidencia → verificación → historial) cuando existan H11 y H14. Hecho
cuando: `python -m tests` corre todo sin red; "no hay olor a gas" y "fuga de gas y gente trabajando" tienen su resultado
escrito; ningún cambio de estado del E2E pasa sin una acción humana con sesión.

---

## Bloque C2: IA proactiva (después de sus dependencias; Ola 1 de diseño el 10/12/2026)

Capa preventiva que pidió el dueño: agrupar reportes de la misma condición, sugerir CAPA con casos previos, detectar patrones de
riesgo emergente y responder preguntas en lenguaje natural. Diseño (Propuesta): [ADR 0020](../../decisiones/0020-agrupacion-de-reportes.md),
[ADR 0021](../../decisiones/0021-copiloto-preguntale-a-obsex.md) y [ADR 0022](../../decisiones/0022-patrones-y-sugerencia-de-capa.md);
contratos `grupo`, `copiloto_pregunta`, `copiloto_respuesta`, `alerta_patron` y `sugerencia_capa` en `docs/contratos/`. Reglas
comunes: sin embeddings (candidatos por reglas y FTS5 de SQLite), ningún SQL escrito por el modelo, cifras y citas que salen del
servidor y se verifican, el camino sin `tool_choice` forzado (regla 9), nada se crea ni se vincula sin una persona (regla 2), y
cada función con su interruptor (`IA_AGRUPAR`, `IA_SUGERENCIA_CAPA`, `IA_RESUMEN`, `IA_COPILOTO`) y apagada en modo "sin IA
externa". Los eventos y permisos nuevos los fija seguridad-datos en el ADR 0023. Van en este orden:

### H28. Agrupación de reportes de la misma condición
- **Diseño:** [ADR 0020](../../decisiones/0020-agrupacion-de-reportes.md) y [grupo](../../contratos/grupo.schema.json).
- **Entregables:** `fichas_texto` (FTS5) mantenida por `servicios/ficha.py`; trabajo `agrupar` en `trabajos_ia` (candidatos por
  sitio, ventana de 12 h de ejemplo, QR, equipo, lugar y FTS5; `ia.comparar_fichas()` solo con los candidatos); tablas `grupos` y
  `grupo_miembros`; `acciones.grupo_id`; rutas de grupos; en la bandeja, "Posible misma condición" con **Vincular**, **No es lo
  mismo** y **Desvincular**; urgencia del grupo = máxima de sus miembros; indicadores de H16 y H16a con `unidad`
  (`reportes` o `condiciones`); el mismo comparador arma las series de la recurrencia de H14 (ventana de 30 días); en cada
  sugerencia, las razones por separado (mismo QR, horas de diferencia, lugar, palabras en común) y la ficha corta.
- **Dueño:** backend-ia; pantalla frontend-campo; textos producto-docs; eventos y permisos seguridad-datos (ADR 0023).
  **Tamaño:** M–L. **Depende de:** H9 (`trabajos_ia`), H10 (ficha v2), H11 (acciones) y el ADR 0023. **Migraciones:** 0020
  `busqueda_texto` y 0021 `grupos`.
- **Hecho cuando** `tests/prueba_agrupar.py` (sin red, con el falso de IA en Python): tres registros sembrados con el mismo QR en
  2 h dan un grupo `propuesto` con dos sugerencias y **ningún** miembro `vinculado` hasta un `POST` con sesión; un registro de otro
  sitio o de hace 13 h no es candidato; el falso devolviendo un id que no se envió no crea sugerencia; el falso que rechaza
  `tool_choice` recibe el segundo pedido sin forzar y la sugerencia sale igual; con un miembro con `peligro_inmediato` el grupo
  lo muestra y la bandeja no baja a ningún reporte; desvincular sin motivo da 422; vincular el mismo reporte a dos grupos da 409;
  una acción creada sobre un reporte vinculado queda con su `grupo_id`; `GET /api/indicadores` con la base sembrada da
  `reportes = 3` y `condiciones = 1`; en modo simulado la sugerencia lleva el rótulo; cada paso queda en la auditoría.
  `prueba_navegador.py`: la bandeja muestra "Posible misma condición" y el rótulo del modo.

### H29. Sugerencia de CAPA basada en casos previos
- **Diseño:** [ADR 0022](../../decisiones/0022-patrones-y-sugerencia-de-capa.md), sección 3, y
  [sugerencia_capa](../../contratos/sugerencia_capa.schema.json).
- **Entregables:** `POST /api/acciones/sugerencia`; casos verificados del mismo sitio en 24 meses (ejemplo) por tipo y equipo, clase
  o FTS5; `ia.sugerir_capa()` con contención y causa raíz separadas, cada ítem con su cita; botón **Usar** que copia al
  formulario; `acciones.tipo_accion`, `causa_raiz` y `sugerencia_id`; cada caso con su ficha corta. Sin IA externa o con
  `IA_SUGERENCIA_CAPA=no`, la misma lista de casos por reglas, sin redacción y rotulada "Casos parecidos por reglas, sin IA.".
- **Dueño:** backend-ia; pantalla frontend-campo. **Tamaño:** M. **Depende de:** H28, H11 y H14 (clase de equipo, opcional).
  **Migraciones:** 0022 `sugerencias_capa`.
- **Hecho cuando** `tests/prueba_sugerencia_capa.py`: sin acciones verificadas parecidas, la respuesta es la fija "sin
  antecedentes" y el falso de IA **no recibe ningún pedido**; en modo sin IA externa, con casos sembrados, la respuesta trae
  los casos, `modo = "sin_ia"`, contención y causa raíz vacías y el falso tampoco recibe nada; con dos casos sembrados, un ítem del falso que cita `k4` (inexistente)
  se quita y `items_quitados = 1` con aviso; una acción `anulada` nunca aparece como caso; después de pedir la sugerencia no hay
  ninguna acción nueva hasta el `POST` de la persona, y esa acción guarda `sugerencia_id`; el nivel y el plazo de la acción son
  los que eligió la persona (plazos de `plazos_riesgo`), aunque el falso devuelva un plazo; nada de lo enviado al falso contiene
  correos ni ids de usuario.

### H30. Patrones de riesgo emergente y resumen semanal
- **Diseño:** [ADR 0022](../../decisiones/0022-patrones-y-sugerencia-de-capa.md), secciones 1 y 2, y
  [alerta_patron](../../contratos/alerta_patron.schema.json).
- **Entregables:** trabajo diario `patrones` con los tres tipos (equipo × tipo × turno, leves en aumento, vencidas por sector) y
  umbrales en `parametros` rotulados "ejemplo"; panel "Patrones observados" en la PC y en la bandeja; cada alerta con sus
  condiciones en ficha corta, y la persona la marca útil, no útil o descartada (HU-111);
  resumen semanal con `ia.resumir()` y citas y cifras verificadas, o solo la tabla sin IA.
- **Dueño:** backend-ia; panel frontend-campo; umbrales y textos producto-docs. **Tamaño:** M. **Depende de:** H28 (condiciones),
  H14 (sector y `parametros`), H11 (vencidas) y H16 (cálculos de indicadores). **Migraciones:** 0023 `patrones`.
- **Hecho cuando** `tests/prueba_patrones.py` con el reloj y la base sembrados: 3 condiciones eléctricas en P-101 en el turno
  22-06 en 14 días dan una alerta con `n = 3`, sus miembros y el umbral "ejemplo"; con 2 no hay alerta; correr el trabajo dos
  veces deja una sola; tres reportes agrupados cuentan como una condición; fichas pendientes y simuladas no cuentan (las
  simuladas se informan en `excluidos_simulados`); la respuesta no tiene ningún campo por persona; el resumen del falso con
  una cita fuera de lo enviado pierde esa cita y avisa; una cifra escrita por el falso fuera de las marcas quita la oración; con
  `IA_RESUMEN` apagado el resumen es la tabla, sin pedido al falso; ningún correo sale (SMTP apagado).

### H31. Copiloto "Preguntale a ObseX"
- **Diseño:** [ADR 0021](../../decisiones/0021-copiloto-preguntale-a-obsex.md) y los contratos
  [copiloto_pregunta](../../contratos/copiloto_pregunta.schema.json) y [copiloto_respuesta](../../contratos/copiloto_respuesta.schema.json).
- **Entregables:** `POST /api/copiloto`; `servicios/copiloto.py` con las cuatro herramientas (`contar`, `listar`, `buscar_texto`,
  `detalle`) con SQL fijo sobre una conexión `query_only`; bucle de herramientas en `ia.preguntar()` (hasta 4 vueltas y 8
  llamadas); marcas de cifras y verificación de citas, cada cita con su marca `[n]` en el texto y su ficha corta; respuestas
  fijas (sin datos, peligro, personas, tope, no disponible); interruptor `IA_COPILOTO` (`no` por defecto); tabla
  `consultas_copiloto` con retención; pantalla con el rótulo y las citas como enlaces.
- **Dueño:** backend-ia; pantalla frontend-campo; matriz y retención seguridad-datos (ADR 0023). **Tamaño:** M–L. **Depende de:**
  H28 (unidad `condiciones` y `fichas_texto`), H6 (sitio de la sesión), H10, y la decisión del dueño sobre la transferencia
  internacional. **Migraciones:** 0024 `copiloto`.
- **Hecho cuando** `tests/prueba_copiloto.py` contra el falso de IA: el falso que pide `contar` con un parámetro `sitio` recibe
  un error y nunca ve datos de otro sitio; un usuario del pad 7 que pregunta por el pad 9 recibe "no encontré"; el falso que
  cita una ficha que no devolvió ninguna consulta de esa pregunta termina con la cita quitada, su marca borrada y el aviso;
  cada `[n]` del texto está en la posición que dice su cita; "¿quién reportó más?" recibe la respuesta fija de personas sin
  pedido; una cifra del texto que
  no viene de una marca quita la oración; con cero resultados la respuesta es la fija y **no hay segundo pedido**; "hay una fuga
  de gas ahora" recibe la respuesta de radio o teléfono sin consultas; un intento de `INSERT` desde una herramienta falla por
  `query_only`; nada de lo enviado al falso contiene relato, transcripción, correos ni nombres de usuario; con `IA_COPILOTO`
  apagado o en modo sin IA externa la respuesta es "no disponible" sin pedido; el falso que rechaza `responder` forzado da una
  respuesta por el camino sin forzar o la lista sin redacción; cada pregunta queda en `consultas_copiloto` y en la auditoría
  con el hash de la pregunta. `prueba_navegador.py`: la respuesta se ve con el rótulo y los enlaces a las fichas.

---

## Bloque C3: capacidades de campo (decisiones del dueño del 10/12/2026; Ola 1 de diseño)

Cuatro capacidades que pidió el dueño para el trabajo en campo. Diseño (Propuesta): [ADR 0025](../../decisiones/0025-capacidades-de-campo.md);
contratos `estado_equipo` y `ronda`, y los campos nuevos de `ficha_v2`, `observacion_v1` y `cola`, en `docs/contratos/`. Las
decisiones de producto (orden, quién puede qué, qué se ve en público, qué se cuenta) las aprobó el dueño y están en el ADR 0025,
sección "Decisiones del dueño". Reglas comunes: nada de esto bloquea capturar (regla 4); la IA no pone estados, no marca
positivas y no toca los ítems de ronda sin relato (regla 2); sin paquetes nuevos ni lector de QR propio (regla 8). Las
migraciones 0015 a 0019 van antes que las de la IA proactiva (0020 a 0024) porque no dependen de ellas (ADR 0013, "Orden
único"). Van en este orden (decisión 1):

### H32. Estado crítico de equipo en el QR
- **Diseño:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md), sección 2, y [estado_equipo](../../contratos/estado_equipo.schema.json).
- **Entregables:** tabla `estados_equipo` (historial de solo agregado); rutas para poner y levantar (`supervisor_turno` o
  `analista_hse`, con sesión) y para ver el historial; en `GET /api/equipos`, `copia_en` y `estados_criticos` (vista pública);
  en el informe del QR, los vigentes con tipo, texto y fecha, sin nombre, id ni sitio, y la leyenda fija del ADR 0026 (2.3);
  en el celular, "Estado al {copia_en}" con la lista guardada; permisos y eventos de seguridad-datos.
- **Dueño:** backend-ia (servidor); frontend-campo (QR, lista y pantalla de carga); diseno-ux (leyenda y color, de `:root`);
  seguridad-datos (permisos y eventos). **Tamaño:** S–M. **Depende de:** H4 paso 7 (`rutas/equipos.py`), H6 (sesión con rol)
  y H7 (auditoría). **Migraciones:** 0015 `estado_equipo`.
- **Hecho cuando** `prueba_api.py`: registrar sobre un equipo con etiqueta roja da la misma respuesta que sin ella; poner un
  estado sin sesión da 401, con rol `operario` 403 y con `supervisor_turno` 201; poner el mismo tipo vigente da 409; levantarlo
  deja dos filas en el historial y el QR deja de mostrarlo; `GET /api/equipos` y el informe del QR traen tipo, texto, fecha y
  `copia_en` y ningún nombre, `usuario_id`, id ni sitio; un texto de más de 200 caracteres da 400; cada movimiento queda en
  la auditoría. `prueba_navegador.py`: sin red, el celular
  muestra el aviso guardado con "Estado al …" y la leyenda fija; ninguna pantalla muestra el equipo como liberado
  (la palabra solo aparece en la negación del aviso sin estados del ADR 0026).

### H33. Observaciones positivas
- **Diseño:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md), sección 3; campo `positiva` en
  [ficha v2](../../contratos/ficha_v2.schema.json) y en [observacion_v1](../../contratos/observacion_v1.schema.json).
- **Entregables:** chip "Buena práctica" en el celular (valor `positiva`); `positiva` en `prompts/esquema_respuesta.json` y en
  `prompts/sistema_estructurar.md` (solo si el relato lo dice; nunca deducida); columnas `observaciones.positiva` y
  `positiva_por`; en la revisión, marcarla o desmarcarla, con auditoría; fuera de "abiertas", de los totales del QR, del mapa,
  de CAPA y de la recurrencia; ninguna métrica por persona.
- **Dueño:** backend-ia (prompt y servidor); frontend-campo (chip y bandeja); producto-docs (glosario y `docs/producto/metricas.md`).
  **Tamaño:** S–M. **Depende de:** H10 (ficha v2), H11 (acciones, para el trigger), H14 (series, para el `CHECK`; si H14 se
  atrasa, ver ADR 0025, sección 1) y H4 paso 8. **Migraciones:** 0016 `positiva`.
- **Hecho cuando** `prueba_api.py`: un registro con el chip "Buena práctica" da una ficha con `positiva` declarada y sin prioridad;
  aprobada, no suma a `abiertas` ni a `urgentes_abiertas` del QR; crear una acción de CAPA sobre ella da 409; no entra a ninguna
  serie de recurrencia; una ficha vieja sin el campo se lee como condición; una propuesta del falso de IA con `positiva`
  deducida no llega como positiva a la bandeja (la frena la coherencia de ADR 0014). `prueba_modelo_sin_forzar.py` sigue en
  verde. Una prueba de código verifica que ninguna consulta cuente positivas por persona.

### H34. Ronda de inspección sin señal, con parte consolidado
- **Diseño:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md), secciones 4 y 5; [ronda](../../contratos/ronda.schema.json)
  y [cola](../../contratos/cola.schema.json).
- **Entregables:** IndexedDB v2 con el almacén `rondas` y el índice `por_ronda` (en la misma subida de versión que H5: si H5 sale
  antes, ya los trae); pantalla de ronda (empezar, ítem por QR con la cámara del teléfono o por el selector, "Sin novedad", "No
  accesible" con motivo, "Contar una novedad", cerrar); envío en lote con resultado por ítem; rutas de lote y de cierre sin
  sesión, con firma `declarado`; `PUT /api/v1/registros/{id}` acepta `ronda`; parte consolidado con `faltan`; "visto" de a uno.
- **Dueño:** frontend-campo (celular y cola); backend-ia (rutas y servicio); diseno-ux (pantalla de ronda para usar con guantes);
  producto-docs (textos del parte); seguridad-datos (permisos y eventos). **Tamaño:** M–L. **Depende de:** H5 (cola v2), H4
  pasos 7 y 8, H6 (firma y roles) y H7 (auditoría del visto). **Migraciones:** 0017 `rondas`; IndexedDB v1→v2 (la misma de H5).
- **Hecho cuando** `prueba_navegador.py`: una ronda de 5 ítems sin red numera de 1 a 5 aunque el reloj del celular retroceda
  entre ítems; al volver la red, con el servidor rechazando el ítem 3, llegan 1, 2, 4 y 5 y el 3 queda en "Requiere atención",
  sin borrarse; `/e/P-101` sin red abre la pantalla del equipo con la ronda en curso; una base v1 abre como v2 sin perder nada;
  con el servidor contestando 405 a `/api/v1/**`, los registros salen por la ruta vieja y los ítems de ronda quedan en el
  celular; un 200 con HTML (portal de Wi-Fi) no marca nada como entregado.
  `prueba_api.py`: un `sin_novedad` sin texto se acepta; un lote con un ítem inválido guarda los demás; reenviar el mismo lote
  da 200 por ítem sin duplicar; el parte de una ronda con un hueco lo muestra en `faltan`; marcar visto sin sesión da 401, un
  `con_novedad` da 409 y el mismo ítem dos veces da 409; no hay ruta para marcar varios.

### H35. Reporte confidencial por sitio
- **Diseño:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md), sección 6 (lo que tiene que cumplir), y
  [ADR 0026](../../decisiones/0026-identidad-confidencial-y-estado-critico.md), de seguridad-datos, que escribe también la
  migración.
- **Entregables:** política por sitio, apagada de entrada; custodia de la identidad; revelación por dos `analista_hse` distintos del
  sitio (nunca el Administrador), con auditoría; audio fuera de la bandeja; la ronda no puede ser confidencial.
- **Dueño:** seguridad-datos; backend-ia y frontend-campo para las pantallas; el dictamen del abogado es una tarea del equipo
  humano. **Tamaño:** M. **Depende de:** H6, H7, H34 (`registros.ronda_id`) y el dictamen del abogado. **Migraciones:** 0018
  `identidad_por_sitio` (seguridad-datos).
- **Hecho cuando** (lo completa seguridad-datos en su ADR): un registro confidencial no muestra quién lo hizo en la bandeja, el
  CSV, la API ni el informe del QR; su audio da 404 a todos; revelar pide dos `analista_hse` distintos del sitio, y un
  `supervisor_turno` o el Administrador reciben 403; cada paso queda en la auditoría; una ronda marcada como confidencial se
  acepta y la marca se ignora.

### H36. Plano de planta y mapa de calor (después del piloto)
- **Diseño:** [ADR 0025](../../decisiones/0025-capacidades-de-campo.md), sección 7.
- **Entregables:** planos por sitio o por sector; pines de equipos y ubicaciones técnicas; ubicación de la observación desde el
  QR y, en la PC, tocando el plano; mapa de calor de condiciones aprobadas y no resueltas, con crítico, capa de pendientes,
  simuladas excluidas y contadas, y lista aparte de las sin ubicar.
- **Dueño:** backend-ia (servidor); frontend-campo (pantalla de la PC); diseno-ux (colores del mapa); arquitectura (migración
  0019). **Tamaño:** M–L. **Depende de:** el piloto, H14 (ubicaciones técnicas con padre) y H4 paso 9; si se acepta, H28 (un
  grupo cuenta una vez). **Migraciones:** 0019 `planos`.
- **Hecho cuando** `prueba_api.py`, con una base sembrada ficticia: el mapa cuenta 3 donde hay 3 condiciones aprobadas sin
  resolver y no cuenta una resuelta, una positiva ni una pendiente (que sale en su capa); una simulada no se dibuja y suma a "N
  del modo de prueba no se muestran"; una observación de un equipo sin pin va a la lista aparte; crítico cuenta `urgente_ahora`
  y prioridad alta. `prueba_navegador.py`: tocar el plano en la PC ubica una observación sin QR y queda `ubicada_por = persona`.

---

## Bloque D: a pedido de un cliente (después del piloto)

No se empiezan sin un cliente que lo pida y, cuando corresponde, sin que el dueño acepte la herramienta en el ADR 0011. Ninguno
cambia `requirements.txt` (decisión confirmada 8).

### H24. Modalidad B: servidor en la planta y redes cerradas (Inv. 25 y 26)
- **Entregables:** paquete para Linux con unidad de systemd, entorno de Python y las tres dependencias, variables de proxy y
  guía de TLS (CA interna o DNS-01); imagen de contenedor **solo si el ADR 0011 la acepta** y un cliente la pide. Modo "sin IA
  externa": no se llama a ElevenLabs ni a Anthropic, el relato llega escrito y la ficha se completa a mano, rotulada "sin IA"
  en pantalla, CSV y contrato (regla 1). Es distinto del modo "solo texto" de la decisión 9, que sí manda el texto al modelo.
- **Dueño:** plataforma-entrega; backend-ia para el modo sin IA. **Tamaño:** M–L. **Depende de:** H20, H8. **Migraciones:** ninguna.
- **Hecho cuando:** con `MODO=sin_ia_externa` y los falsos de ElevenLabs y Claude encendidos, `prueba_api.py` registra y revisa
  fichas y los falsos no reciben **ningún** pedido; la ficha y el CSV dicen "sin IA"; `/api/salud` informa el modo. La unidad de
  systemd se prueba en la CI de Ubuntu: arranca, responde `/api/salud` y se reinicia sola tras matar el proceso.

### H25. Conectores y exportes a pedido (Inv. 28, 29 y 31)
- **Entregables:** primero el paquete para el integrador (H23). Después, con un ambiente de prueba del cliente: conector SAP PM
  (`API_MAINTNOTIFICATION`), apagado por defecto, con `vinculos_externos` para no duplicar y la **hora de la observación** como
  inicio de la falla; SCIM mínimo; Maximo, Intelex o SAP EHS según el cliente; SFTP según el ADR 0011 (primero FTPS con
  `ftplib` o una carpeta de red).
- **Dueño:** backend-ia; seguridad-datos para SCIM. **Tamaño:** L cada conector. **Depende de:** H21, H14 (código externo).
- **Hecho cuando** cada conector tiene su servidor simulado en `tests/` como el de `prueba_llamadas_externas.py`: un aviso por
  ficha aprobada, ninguno por simulada ni por pendiente, ninguno repetido tras un corte; el tipo de aviso lo fija una persona.

### H26. IA local (Inv. 30)
- **Entregables:** solo si un cliente lo paga, como **proceso aparte** al que `app/ia.py` llama por HTTP con `urllib`, con su
  ADR y midiendo la calidad con relatos reales del cliente contra la ficha con Claude.
- **Dueño:** backend-ia y arquitectura. **Tamaño:** L. **Depende de:** H24, ADR 0011.
- **Hecho cuando:** `prueba_llamadas_externas.py` con un falso que imita el servidor local pasa los mismos chequeos que contra el
  falso de Claude, incluido el camino sin herramienta obligatoria (regla 9); la ficha dice qué modelo la hizo.

### H27. Envoltorio TWA para Android (Inv. 32)
- **Entregables:** solo si las pruebas de campo muestran que la página instalable no alcanza (micrófono, cola, MDM).
- **Dueño:** frontend-campo y plataforma-entrega. **Tamaño:** L. **Depende de:** dominio fijo (H8), ADR 0011, cuenta de
  desarrollador (persona).
- **Hecho cuando:** la misma `prueba_navegador.py` pasa contra la página que carga el envoltorio y la verificación de Digital Asset
  Links del dominio da bien; la prueba en un Android real queda en la prueba manual.

---

## Tareas del equipo humano (no las hace ningún agente)

Fechas relativas al **inicio del piloto (P)**; "P−6" = seis semanas antes. Las fuentes están en la investigación; lo que allá
figura sin confirmar sigue sin confirmar. Ninguna de estas tareas tiene prueba automática: se dan por hechas cuando el documento
existe y una persona lo anota en `docs/ESTADO.md`.

| # | Tarea | Quién (propuesta) | Fecha objetivo | Bloquea |
|---|---|---|---|---|
| T1 | Decidir la sociedad: SAS con domicilio y tributación en Neuquén (permite Compre Neuquino) o en la IGJ (más rápida) [comercial, Rec. 1] | las tres personas, con contador | P−10 | T2, T6 |
| T2 | Constituir la sociedad y pedir la certificación Empresa Neuquina (si se eligió Neuquén) | Lautaro | P−6 (el trámite puede seguir durante el piloto) | facturar el piloto |
| T3 | Pedir por escrito a ElevenLabs: región de procesamiento, alcance de las excepciones de su DPA, retención en voz a texto [normativa, Rec. 1] | Juani | P−8 | T4 |
| T4 | Cláusulas modelo de la AAIP (Res. 198/2023) con Anthropic y ElevenLabs, o justificación escrita de por qué no hacen falta | Juani, con abogado | P−2, antes de cargar el primer dato real | el piloto |
| T5 | Evaluación de impacto según la guía de IA responsable de la AAIP; texto de información al trabajador (LCT, art. 71); texto de "qué se envía a quién" para H19; revisión de la lista de canales oficiales de H10 | Juani, con abogado | P−4 | H19 (texto), el piloto |
| T6 | Contrato propio (licencia, tratamiento de datos con subencargados nombrados, propiedad intelectual, SLA, tope de responsabilidad, "no reemplaza la radio", "la IA propone, decide una persona") y plazo de conservación | Lautaro, con abogado | P−4 | firmar el piloto |
| T7 | Cotizar seguros de errores y omisiones y de ciberriesgo, y caución | Lautaro | P−4 | — |
| T8 | Cotizar y comprar el certificado de firma OV con token o HSM en la nube; decidir quién custodia la clave | Lautaro | P−6 si el piloto usa la PC instalada (H22) | H22 |
| T9 | Cuenta, dominio y túnel con nombre; confirmar con TI del cliente la salida al puerto 7844 | Lautaro | P−4 | H8 |
| T10 | Preguntas al cliente antes de firmar: celular en áreas clasificadas y dónde van los QR, personal o corporativo, MDM y navegador, Wi-Fi en la base, proxy, salida a los proveedores de IA, dónde terminan hoy las observaciones [investigación §7] | Lautaro y Santiago | P−6 | ubicación de QR, H8, H22 |
| T11 | Pruebas manuales que no automatiza la CI: Background Sync en un Android real, modo campo con guantes y a −5 °C, instalador en una PC con Windows sin Python, grabación en un celular de gama baja; si el cliente exige captura en Zona 1, la página en su equipo certificado | calidad-pruebas lo planifica, una persona lo corre | P−2 | el piloto |
| T12 | Matriz de cumplimiento: confirmar la numeración de ISO 45001 e ISO 14001:2026 contra el texto de las normas | Juani | P−2 | H23 |
| T13 | Presentar el piloto junto con el cliente ante la Comisión Mixta o su subcomisión técnica, con los compromisos escritos (audio solo al apretar, borrado a los N días, no represalia, el trabajador ve lo suyo) | las tres personas, con el cliente | P−1 | el piloto |
| T14 | Política de áreas clasificadas del cliente por escrito y ubicación de los QR por su especialista | el cliente; lo pide Lautaro | P−2 | imprimir QR |
| T15 | Confirmar la ficha con claves reales (0.3, ya en el plan) | una persona | antes de H9 | H9, el piloto |

---

## Calendario sugerido [O]

Actualizado con la investigación. Lo nuevo va en **negrita**. Las tareas del equipo humano (T1 a T15) corren en paralelo,
con sus fechas relativas al piloto.

| Sprint | Servidor (Juani) | Interfaz (Santiago) | Calidad y entrega (Lautaro) |
|---|---|---|---|
| 1 | H0 | H1 (fusionado) | H2 |
| 2 | H3, después **H20a** (antes de H4) | H3 (pantalla), H8b fase 1, **H19** | H2 (CI), 0.3 con claves, 2.4.2 |
| 3-4 | H4 | H5 (**con Background Sync**) | H8 (túnel, copias, **tarea programada**) |
| 5 | H6 | H8b fase 2 | H8 (HTTP), **H20b** (`/api/salud`), matriz de permisos |
| 6 | H7 | H6 (pantallas) | unitarias, contratos de IA, **H23** (SBOM y análisis en la CI) |
| 7 | H9 (**con keyterms**), después **H16a** | H15 (parte celular, **modo campo**) | evaluación de IA |
| 8-9 | H10 (**hora de la observación, posible incidente, catálogo**), H11 | H15 (**hora declarada**), pantallas de H10 y H11 | caos, presupuestos, **H22** (si el piloto usa la PC instalada) |
| 10 | **H21** (webhooks, API v1, Teams), H13 (lista) | H17 (detalle, atajos), pantalla de **H16a** | **H23** (paquete para TI e integrador), prueba manual previa (T11) |
| 11-14 | **piloto (1.8, 1.10), 8 semanas** · H12, H13 (borrador), H14 (**maestro ampliado**), H16 | H17 (filtros, Kanban, Analítica) | seguimiento del piloto, E2E completo, accesibilidad |
| 15-18 | **H28** (agrupación), **H29** (sugerencia de CAPA) | pantallas de H28 y H29, panel de **H30** | **H30** (patrones), **H31** (copiloto, si el dueño acepta la transferencia) |
| luego | H18 (según decisión 9), **Bloque D (H24 a H27) a pedido**, Etapa 2 (2.1, 2.2 multi-sitio, 2.3, 2.6, 2.7) y Etapa 3 sin cambios | | |

Cambios respecto del calendario anterior: el piloto pasa del sprint 10 al 11, porque los P0 de la investigación (H16a, H19,
H20, H21 y lo que suman H5, H9, H10 y H15) van antes; H12, el borrador de H13 y H14 se hacen durante el piloto. H20a y H16a
son chicos y entran en sprints que ya tenían trabajo, uno detrás del otro dentro del mismo carril: si no alcanzan, se corre la
fecha del piloto; no se saca ningún P0.

**Bloque C3 (H32 a H36):** todavía sin sprint; lo decide el dueño (punto 11 de "Qué necesito que confirme el dueño").
Propuesta [O]: H32 y H33 apenas estén H6, H7, H10 y H11 (sprint 10 en adelante, en el carril de servidor y de interfaz); H34
con H5 si se adelanta la subida de IndexedDB, y si no, después; H35 después del dictamen del abogado; H36 después del piloto.

---

## Decisiones técnicas concretas

"Excepción" = requiere excepción escrita a la regla 8 (ADR que modifique la 0001).

1. **Migraciones:** propias con `user_version`, tabla `migraciones`, copia previa y transacción explícita. Alternativa: Alembic
   + SQLAlchemy (**excepción**). Recomendación: propias.
2. **Estructura del servidor:** `app/rutas/`, `app/servicios/`, `app/bd/` (ADR 0008, decisión 12). Alternativa: hacer funciones
   en `app/main.py` y moverlas después (decisión 16).
3. **Historia de la ficha:** una sola tabla `versiones_ficha` (las áreas propusieron `propuestas_ia` y `versiones_ficha`: quedan
   unificadas). Alternativa: columna JSON con historial (más simple, peor para auditar).
4. **Auditoría:** tabla de solo agregado, triggers y cadena de hash, prometida como detección. Alternativa: archivo de registro
   firmado fuera de la base. Sin dependencias.
5. **Cola de IA:** tabla `trabajos_ia` + hilo. Alternativa: Celery o RQ con Redis (**excepción**, servicio nuevo).
6. **Validación:** extender `app/validar.py`. Alternativa: `jsonschema` (**excepción**; arrastra varias dependencias, alguna
   binaria [O]). Zod no aplica.
7. **Matriz de riesgo:** `prompts/matriz_riesgo.json` + cálculo en código, P y S admiten null. Alternativa: que el modelo dé el
   nivel (choca con regla 3).
8. **Exportes:** CSV + HTML imprimible + XLSX con `zipfile`. Alternativa: `openpyxl`, `reportlab` o `weasyprint` (**excepción**;
   `weasyprint` suma bibliotecas nativas en Windows).
9. **Alertas:** contador en la app + `smtplib` opcional. Alternativa: Web Push con VAPID (**excepción**, `cryptography`).
10. **Gráficos:** SVG generado en JS con colores de `:root`. Alternativa: biblioteca de gráficos (**excepción** de interfaz).
11. **QR en la app:** `BarcodeDetector` con camino de escribir el código. Alternativa: jsQR en `static/vendor/`
    (**excepción** a ADR 0001, segunda biblioteca de interfaz; licencia y tamaño sin verificar).
12. **OCR y análisis de foto:** dentro del mismo pedido a Claude. Alternativa: Tesseract u OpenCV (**excepción**, binarios pesados).
13. **Rostros:** "Tapar" a mano. Alternativas: MediaPipe WASM o OpenCV (**excepción**; falsos negativos).
14. **Cifrado en reposo:** BitLocker como requisito del despliegue A. Alternativa: SQLCipher o `cryptography` (**excepción**).
15. **Base:** SQLite en modo WAL hasta varios sitios; PostgreSQL se evalúa en 3.2 (**excepción**, `psycopg`).
16. **Credencial de dispositivo:** token `secrets` guardado como SHA-256, cuarentena 202 sin IA. Alternativa: exigir sesión
    (choca con regla 4).
17. **Compresión de estáticos:** `GZipMiddleware` (viene con Starlette, sin excepción). Alternativa: seguir sin comprimir.
18. **Pruebas:** `unittest` para unitarias y auditor de accesibilidad propio. Alternativas: `pytest` y `axe-core` **solo de
    desarrollo** (no rompen la regla 8, que habla de ejecución; ADR 0007 ya prevé pytest).
19. **Ingreso corporativo (2.1):** ya planteado en la decisión 8 y ADR 0006 (Propuesta); este plan no lo cambia. La
    investigación ([integracion.md](../../investigacion/integracion.md), recomendación 10) dice haber verificado la opción b'
    contra la especificación; conviene sumarlo al ADR 0006 cuando se discuta.
20. **Vaciar la cola con la página cerrada:** Background Sync del navegador, con respaldo al comportamiento de hoy. Alternativa:
    Periodic Background Sync o notificaciones push (piden permisos y servidor de push). Sin dependencias.
21. **Vocabulario de planta:** `keyterms` de ElevenLabs con camino de respaldo. Alternativa: corregir después con el modelo (más
    tokens y riesgo de "corregir" de más, regla 3).
22. **Arranque sin sesión en la PC del piloto:** Programador de tareas de Windows. Alternativa: WinSW (ADR 0011).
23. **Instalador, SBOM, contenedor, SFTP, IA local y TWA:** [ADR 0011](../../decisiones/0011-herramientas-de-entrega-y-de-integracion.md)
    (Propuesta), con su alternativa sin herramienta nueva para cada una.
24. **Integración saliente:** contrato propio `obsex.observacion.v1`, outbox en SQLite y Standard Webhooks con `hmac`. Alternativa:
    cola externa o un iPaaS (**excepción**, servicio nuevo).

Ninguno de estos hitos necesita una excepción a la regla 8 si se toman las recomendaciones.

---

## Decisiones confirmadas por el dueño (10/12/2026)

1. **CAPA acotado:** solo acciones que nacen de una observación; no se construye una suite EHS completa.
2. **Orden:** el Bloque A (H0-H3) va antes que cualquier función nueva.
3. **ADR 0004, 0005, 0007 y 0008 aceptadas** (organigrama, dónde corre, cómo se prueba, congelar funciones grandes en `app/main.py`).
4. **Decisión 9:** modo "solo texto" (sin enviar audio ni foto a proveedores externos) como opción. **Decisión 15:** para el
   piloto, la matriz de riesgo se carga a mano y queda rotulada "ejemplo" hasta tener la de la operadora.
5. **Roles:** el Administrador no aprueba fichas (separación de funciones).
6. **Credencial de dispositivo:** `opcional` por defecto; ningún envío se rechaza por la credencial (cuarentena con 202).
7. **Plazos de CAPA y escalamiento:** valores de ejemplo, rotulados como ejemplo y no como norma.
8. **Regla 8:** ninguna excepción en este plan. Validador propio, XLSX con `zipfile`, gráficos SVG propios, cifrado del disco
   con BitLocker y "Tapar" rostros a mano en el celular.
9. **Investigación de Vaca Muerta:** sumar al plan los cambios de la sección 6 de `docs/investigacion/README.md` (ubicados en la
   tabla "Cambios de la investigación de Vaca Muerta"). Las herramientas que la investigación marca como excepción quedan en el
   ADR 0011, sin aceptar.

10. **ADR 0009, 0010, 0012, 0013, 0014, 0015, 0016, 0017, 0018 y 0019 aceptadas** (confirmado el 10/12/2026 con "Sí, apruebo
    todo"). 0006 y 0011 siguen en Propuesta.
11. **Tema y marca (decisiones 5 y 6 del plan):** tema A, sol por defecto en el celular y noche a elección, guardada en el
    teléfono; la PC abre en sol con noche opcional. Marca petróleo: `#0e5c68`, en noche `#63b9c6`.
12. **Roles:** el Supervisor de turno no aprueba fichas en el piloto (variante A del ADR 0016; la B queda lista por
    configuración, `SUPERVISOR_APRUEBA`). El Administrador no ve la evidencia (opción a).
13. **Captura:** los nombres de la cola son los de la opción principal de `docs/producto/estados-de-la-cola.md` ("Guardado en el
    celular", "Llegó", "Requiere atención", "Falta un dato", "Revisado por HSE"), a validar con operarios en la prueba de campo.
    **Decisión 7:** se puede registrar sin entrar.
14. **Avisos:** el correo SMTP queda apagado en el piloto, y no hay ningún aviso antes de la revisión (pregunta 9: no; la regla 5
    queda como está).
15. **Valores de ejemplo, rotulados como ejemplo:** plazos de CAPA de 24 h, 72 h, 336 h y 720 h; recurrencia con 3 casos en 30
    días; 24 h de espera por los adjuntos; lo que sale de la foto cuenta como "deducido".
16. **Auditoría:** retención de 5 años o más, a confirmar con un abogado; sello HMAC opcional (`AUDITORIA_CLAVE`); al tapar una
    foto ya recibida se borra la original.
17. **Capacidades de campo** (pedido "Ola 1 · Expansión de campo"): las decisiones 1 a 7 (orden, estado crítico, positivas,
    ronda, confidencial, plano y mapa de calor) quedan registradas en el [ADR 0025](../../decisiones/0025-capacidades-de-campo.md);
    la 8 (recurrencia por condición: sitio, objeto y falla en 30 días) en el ADR 0013, que la anota como aprobada.
18. **Integraciones y avisos** (pedido "Ola 1 · Integraciones y avisos"): las decisiones 1 a 11 (no se reabre la 14; crítico
    = `urgente_ahora` en `datos_final` o CAPA crítica; eventos en español sin evento de urgencia; regla 8 sin excepción; lo
    mínimo en el cuerpo; escalones analista, supervisora y jefe de sitio; permisos; red privada bloqueada; correo y Teams
    apagados; importación sin bajas; valores de ejemplo) quedan registradas en el
    [ADR 0027](../../decisiones/0027-integraciones-y-avisos.md).

Siguen abiertas: 13 (fichas "a mano"), 16 (demostración con fecha), los límites diarios de la credencial de dispositivo, y la
persona para 0.3 con la cuenta y el dominio del túnel con nombre.

## Qué necesito que confirme el dueño

Lo que ya confirmó está en la sección anterior y no se repite. Falta:

**De antes**
1. **Decisiones abiertas del plan:** 13 (fichas "a mano") y 16 (si hay una demostración con fecha).
2. **Límites diarios** de la credencial de dispositivo (el valor por defecto ya está: `opcional`).
3. **Persona para 0.3** (T15) y **cuenta y dominio** para el túnel con nombre (T9).

**Nuevas, por la investigación**
4. **El piloto pasa del sprint 10 al 11** para que entren los P0, y H12, el borrador de H13 y H14 se hacen durante el piloto.
5. **ADR 0011, herramienta por herramienta:** instalador, SBOM en la CI, WinSW, contenedor, SFTP, IA local y TWA. La recomendación
   es aceptar ahora Inno Setup para el instalador, hacer el SBOM con un script propio y dejar las de ejecución para cuando un
   cliente las pida, cada una con su alternativa ya planificada.
6. **Hora de la observación:** que la pueda declarar el operador al capturar (H15) además de salir del relato (H10), y que nunca se
    complete con la hora de captura.
7. **"Posible incidente reportable":** que el modelo lo proponga y una persona lo confirme, sin que ObseX notifique nada, y quién
    revisa la lista de canales oficiales (T5).
8. **Background Sync solo donde el navegador lo tenga** (Chrome y Edge, por lo que se sabe); en iPhone queda el comportamiento de
    hoy y el aviso "N relatos sin enviar".
9. **Tareas del equipo humano T1 a T15:** quién toma cada una (la columna "Quién" es una propuesta) y la fecha real de inicio
    del piloto, para convertir las fechas relativas.
10. **Sociedad:** Neuquén (Compre Neuquino) o IGJ (T1), y si se ofrece IA local o solo el modo "sin IA externa" (H24, H26).

**Nuevas, por las capacidades de campo**
11. **Dónde entra el Bloque C3** (H32 a H36) en el calendario: antes del piloto (lo corre) o durante el piloto. La propuesta
    está en "Calendario sugerido".

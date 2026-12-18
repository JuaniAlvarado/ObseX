# Trazabilidad: historia → hito → contrato o ADR → prueba

Fecha: 10/12/2026. Base: rama `equipo-y-propuestas`, commit `18147db`. Dueño: producto-docs. **Propuesta sin aprobar.**
La sección de IA proactiva (HU-90 a HU-123) se sumó el 10/12/2026 sobre el commit `e7a59c0`, también sin aprobar.

Cada historia de [historias.md](historias.md) con el hito del [roadmap](../propuestas/enterprise/roadmap.md) que la entrega, el
contrato o la decisión que la sostiene y la prueba que la verifica.

- **Contrato o ADR:** los ADR están en `docs/decisiones/`; los contratos (JSON Schema con ejemplos) en
  [`docs/contratos/`](../contratos/README.md), y los de seguridad en [`docs/contratos/seguridad/`](../contratos/seguridad/README.md). Los ADR
  0012 a 0019 los aceptó el dueño el 10/12/2026 (decisión confirmada 10), pero **nada de eso está implementado** todavía.
  Donde dice "**sin contrato**" se nombra lo que el roadmap define y ningún ADR ni contrato fija todavía (al 10/12/2026).
- **Prueba:** `existe` = un chequeo de hoy lo comprueba (se cita); `prevista` = el roadmap la pide en el "Hecho cuando" del hito,
  pero **no existe todavía**; `manual` = caso de `docs/PRUEBA_MANUAL.md` o tarea T11. Una historia con alguna prueba `prevista`
  **no está verificada**.

## 1. Historia → hito → contrato → prueba

| Historia | Persona | Hito | Contrato o ADR | Prueba | Estado de la prueba |
|---|---|---|---|---|---|
| HU-01 Lo que registro sin señal llega solo | Operario | H5 | ADR 0003 (sin señal primero); [ADR 0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md); [cola.schema.json](../contratos/cola.schema.json) (ítem de la cola v2) y [cola_transiciones.json](../contratos/cola_transiciones.json) (estados, con el evento `sync`) | `prueba_navegador.py`: "la cola sobrevive a la recarga", "no se duplican con los reintentos", "el contador dice '2 sin enviar'"; Background Sync y aviso al abrir; Android real | existe (3) · **prevista** (3) · manual T11 |
| HU-02 Un envío que falla no traba a los demás | Operario | H5 | ADR 0003; [ADR 0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) y [cola.schema.json](../contratos/cola.schema.json) (espera por ítem) | `prueba_navegador.py`: "un registro rechazado se ve como 'Requiere atención'"; espera y no bloqueo | existe (1) · **prevista** (2) |
| HU-03 Con señal débil el relato igual sube | Operario | H5 | ADR 0003; [ADR 0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) (adjuntos aparte, en trozos) | `prueba_navegador.py` (2 KB/s, 60 KB, 4 s); SEN-2, RUI-1 a RUI-4 | **prevista** (3) · manual |
| HU-04 Una actualización no borra lo pendiente | Operario | H5 | ADR 0003; [cola.schema.json](../contratos/cola.schema.json) (forma del ítem v2); **sin contrato:** la migración IndexedDB v1→v2 | `prueba_navegador.py` (base v1 como v2, aviso de versión) | **prevista** (2) |
| HU-05 Guantes, ruido y protección auditiva | Operario | H15 | ADR 0003; investigación, campo §4–5 | `prueba_navegador.py` (escribir del mismo tamaño, aviso de ruido, vibración, nivel); GUA-1 a GUA-4, T11 | **prevista** (4) · manual |
| HU-06 Leer y tocar con sol y guantes | Operario | H8b | decisiones 5 y 6 del plan (abiertas) | prueba de interfaz de 56 px y contraste; caso manual de sol (por sumar) | **prevista** (2) · manual (por escribir) |
| HU-07 Registrar sin entrar | Operario | H8b | ADR 0003; decisión 7 del plan (confirmada: decisión 13) | `prueba_acceso.py`: "si no puede consultar al servidor, no bloquea la captura"; registro sin sesión con ingreso activado | existe (1) · **prevista** (1) |
| HU-08 Decir cuándo lo vi | Operario | H15, H10 | [ficha_v2.schema.json](../contratos/ficha_v2.schema.json) (`hora_observacion` con su `fuente`, [ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md); H10 lo copia a `prompts/`); `hora_declarada` en [cola.schema.json](../contratos/cola.schema.json) y en la migración 0003 `sincronizacion` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) | `prueba_navegador.py` (hora declarada sin conexión, envío sin hora); prueba del esquema v2 | **prevista** (3) |
| HU-10 Aviso de radio sin señal | Operario | H15 | ADR 0002; regla 5 | `prueba_navegador.py`: "la barra de peligro inmediato está", "la aplicación abre sin conexión (service worker)"; palabras y chips sin conexión; AND-8, IOS-7 | existe (1) · **prevista** (2) · manual |
| HU-11 Avisos de campo a la vista | Operario | H19 | regla 5; investigación, normativa (texto de T5) | `prueba_api.py`: "el informe no expone nombres de personas"; avisos sin sesión ni conexión, 390x844 | existe (1) · **prevista** (3) |
| HU-12 Confirmar urgencia si el modelo la baja | Analista HSE | H9 | ADR 0002; [ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md) (`confirmar_urgencia` lo pone el servidor con el piso de urgencia de `app/peligro.py`, H9) | `prueba_navegador.py`: "lo urgente aparece primero"; `prueba_inyeccion.py` (confirmar urgencia) | existe (1) · **prevista** (1) |
| HU-13 Nada sale solo antes de la revisión | Supervisor de turno | H21 | ADR 0002; [ADR 0015](../decisiones/0015-api-versionada.md) y [observacion_v1.schema.json](../contratos/observacion_v1.schema.json) (lo pendiente no genera webhooks); pregunta 9 del dueño (confirmada: ningún aviso antes de la revisión, decisión 14) | `prueba_integracion.py` (urgente sin revisar no sale; pendiente sin evento) | **prevista** (2) |
| HU-20 Contesto la repregunta sin señal | Operario | H5 | ADR 0003; [ADR 0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md) (aclaraciones idempotentes) | `prueba_navegador.py`: "con un 409 a la respuesta, el registro dice 'Requiere atención'"; `prueba_api.py`: "dos respuestas simultáneas…"; respuesta sin conexión; AND-7 | existe (2) · **prevista** (1) · manual |
| HU-21 Aclaro de un toque al capturar | Operario | H15 | [ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md) (aclaraciones de un toque); `chips` en [cola.schema.json](../contratos/cola.schema.json) y en la migración 0003 `sincronizacion` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md); en [ficha_v2.schema.json](../contratos/ficha_v2.schema.json) lo elegido con un chip queda con `fuente` `declarado` (no hay un origen `chip` aparte) | `prueba_navegador.py` y `prueba_api.py` (chips, sin chips, 3 toques) | **prevista** (3) |
| HU-22 Pido un dato a quien registró | Analista HSE | H17 | ADR 0002; tabla `aclaraciones` (migración 0003 `sincronizacion` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md)) y `PUT /api/v1/aclaraciones/{id}` para la respuesta ([ADR 0012](../decisiones/0012-sincronizacion-sin-senal-e-idempotencia.md)); **sin contrato:** la ruta con que el revisor hace la pregunta | `prueba_api.py` (sigue pendiente); `prueba_navegador.py` (pregunta del revisor sin señal) | **prevista** (2) |
| HU-23 Veo qué cambió con cada respuesta | Analista HSE | H7 | ADR 0002; ADR 0010; tabla `versiones_ficha` (migración 0006 del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md)) | `prueba_api.py` (v1 y v2, reproceso agrega versión) | **prevista** (2) |
| HU-30 Reviso rápido, una por una | Analista HSE | H17 | ADR 0002 | `prueba_revisor_teclado.py` (atajos, sin aprobación en lote, Kanban no cambia estado); umbral con 5.000 | **prevista** (4) |
| HU-31 Origen de cada dato y matriz de ejemplo | Analista HSE | H10 | [ficha_v2.schema.json](../contratos/ficha_v2.schema.json) (`fuente` y `estado` por campo, [ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md)); decisión confirmada 4 (matriz de ejemplo); **sin contrato:** `prompts/matriz_riesgo.json` | `prueba_navegador.py` (origen, "matriz de ejemplo del equipo"); validador; fichas viejas | **prevista** (4) |
| HU-32 Posible incidente reportable, decido yo | Analista HSE | H10 (texto en H19) | ADR 0002; `posible_incidente` en [ficha_v2.schema.json](../contratos/ficha_v2.schema.json) y en [observacion_v1.schema.json](../contratos/observacion_v1.schema.json) ([ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md), [ADR 0015](../decisiones/0015-api-versionada.md)) | `prueba_navegador.py` (aviso y canales); `prueba_api.py` (descartar no cambia `datos_ia`); `prueba_integracion.py` (sin evento); T5 | **prevista** (3) · manual T5 |
| HU-33 La ficha sale aunque falle el modelo | Analista HSE | H9 | ADR 0001 (biblioteca estándar); regla 9; [ADR 0014](../decisiones/0014-contrato-del-pipeline-de-ia.md) (respaldo y resultado `ia` o `a_mano`); **sin contrato:** la tabla `trabajos_ia` (la cola de trabajos de H9; el ADR 0013 le reserva la migración 0008, que escribe backend-ia) | `prueba_llamadas_externas.py`: pase a "a mano" (hito H0); 429 con espera, respaldo, 401 sin reintento; `prueba_inyeccion.py` | existe (1) · **prevista** (4) |
| HU-34 La jerga de planta se entiende | Operario | H9 | regla 9; **sin contrato:** `prompts/diccionario_planta.json` | `prueba_llamadas_externas.py` (keyterms y camino sin ellos); RUI-4 | **prevista** (2) · manual |
| HU-35 La foto ayuda sin exponer a nadie | Analista HSE | H18 | [ADR 0018](../decisiones/0018-evidencias-y-entradas.md) (privacidad de la foto); decisión 9 del plan (datos fuera del país); decisión confirmada 4 (modo solo texto) | pruebas de H18 (sin analizar, placa, marcas, sin EXIF) | **prevista** (3) |
| HU-36 Toda decisión queda registrada | Analista HSE | H7 | ADR 0002; ADR 0010; [ADR 0017](../decisiones/0017-auditoria-de-solo-agregado.md) y [evento_auditoria.schema.json](../contratos/seguridad/evento_auditoria.schema.json) (auditoría y transiciones) | `prueba_api.py`: aprobar en "procesando" da 409 (hito H0); transiciones y verificación de la auditoría | existe (1) · **prevista** (2) |
| HU-40 Abro una acción desde una observación aprobada | Analista HSE | H11 | decisiones confirmadas 1 y 7; [capa.schema.json](../contratos/capa.schema.json) y migración 0009 `capa` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) (`acciones`, `plazos_riesgo`) | `prueba_api.py` (409 en pendiente, vencimiento, rótulo de ejemplo, sin alta suelta) | **prevista** (4) |
| HU-41 Propongo el cierre con evidencia | Supervisor de turno | H11 | [capa.schema.json](../contratos/capa.schema.json) (evidencia "después"), migración 0009 `capa` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) (`evidencias`) y [ADR 0018](../decisiones/0018-evidencias-y-entradas.md) | `prueba_api.py` (422 sin foto, tipo por bytes) | **prevista** (2) |
| HU-42 Verifica otra persona, nunca el reloj | Analista HSE | H11 | ADR 0002; [capa.schema.json](../contratos/capa.schema.json) y trigger de la migración 0009 `capa` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) | `prueba_api.py` (quien cerró no verifica, reloj adelantado, informe y CSV) | **prevista** (3) |
| HU-43 Me entero de lo que vence | Supervisor de turno | H12 | decisiones confirmadas 7 y 14 (correo apagado en el piloto) | prueba de H12 con correo falso (idempotente, sin relato, estado igual) | **prevista** (3) |
| HU-50 Recibo lo que sigue abierto | Supervisor de turno | H13 | [traspaso.schema.json](../contratos/traspaso.schema.json) y migración 0011 `traspasos` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) (`traspasos`) | `prueba_api.py` (sin resueltas, agrupado, determinístico) | **prevista** (2) |
| HU-51 El borrador con IA lo confirmo yo | Supervisor de turno | H13 | ADR 0002; regla 9 | prueba de H13 (simulado, id inventado, borrador, sin `tool_choice`) | **prevista** (4) |
| HU-60 Veo si una falla se repite | Analista HSE | H14 | migración 0012 `activos_y_recurrencia` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) (recurrencia, calculada al leer; definición por sitio, objeto y falla, aprobada el 10/12/2026); ADR 0010 | `prueba_api.py` (N y ventana, auditoría de ubicación) | **prevista** (2) |
| HU-61 Escaneo el QR y sé qué pasó | Operario | H14 | ADR 0003 | `prueba_api.py`: "el informe del equipo la muestra 'en revisión'", "marcada resuelta…"; `prueba_navegador.py`: "sin conexión, otro QR igual abre y conoce el equipo"; simulado en el informe, equipo de baja; QR-3 | existe (3) · **prevista** (2) · manual |
| HU-62 Cargo los equipos desde su planilla | Administrador | H14 | ADR 0010; columnas del maestro en la migración 0012 `activos_y_recurrencia` del [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md); **sin contrato:** la plantilla CSV del maestro | prueba de importación (3 nuevos, 1 existente, línea inválida, QR viejo) | **prevista** (3) |
| HU-63 Elijo el equipo sin salir de la aplicación | Operario | H18 | decisión técnica 11 del roadmap (`BarcodeDetector`) | prueba de H18 con lector simulado y sin él | **prevista** (2) |
| HU-70 Mido el piloto con lo que la base sabe | Analista HSE | H16a | regla 1; **sin contrato:** `GET /api/indicadores/piloto` con `{valor, n, excluidos_simulados}` | `prueba_api.py` con base sembrada | **prevista** (4) · manual (pendientes en celulares) |
| HU-71 Exporto algo que puedo firmar | Analista HSE | H16 | ADR 0001 (XLSX con `zipfile`); regla 1 | prueba de H16 (CSV = XLSX, rótulo SIMULADO, auditoría, indicadores) | **prevista** (4) |
| HU-72 Bajo los datos con mi clave | Integrador de TI | H16, H21 | [ADR 0015](../decisiones/0015-api-versionada.md) y [observacion_v1.schema.json](../contratos/observacion_v1.schema.json) (API de lectura con clave de integración y `modificado_desde`); **sin contrato:** cómo se crean y revocan las claves de integración (el ADR 0013 reserva la migración 0014 a seguridad-datos) | prueba de H16 (CSV con clave); `prueba_integracion.py` (revocada, `modificado_desde`, contrato) | **prevista** (3) |
| HU-73 Eventos firmados, solo de lo revisado | Integrador de TI | H21 | ADR 0002; [ADR 0015](../decisiones/0015-api-versionada.md) y [observacion_v1.schema.json](../contratos/observacion_v1.schema.json) (cuerpo de los webhooks; `modo` y `acepta_simulado`); **sin contrato:** la firma de los eventos | `prueba_integracion.py` (una entrega, mismo id, corte, simulado bloqueado, pendiente sin evento) | **prevista** (4) |
| HU-74 Entrego a TI lo que pide | Integrador de TI | H23 | ADR 0011 (SBOM, propuesta) | prueba de H23 (firma de ejemplos, SBOM, rótulo del kit) | **prevista** (3) |
| HU-80 Cada persona entra con lo suyo | Administrador | H6 | decisión confirmada 5; [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md) y [matriz_permisos.json](../contratos/seguridad/matriz_permisos.json); ADR 0006 (propuesta, no se implementa acá); pregunta 2 del dueño (abierta) | `prueba_rbac.py` (matriz completa, administrador no aprueba, captura sin sesión, sesión tras reinicio) | **prevista** (4) |
| HU-81 Los celulares de la cuadrilla, sin trabar a nadie | Administrador | H6 | decisión confirmada 6; ADR 0003; [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md) (`dispositivos.gestionar`) | prueba de H6 (opcional entra, cuarentena 202 sin IA, revocado en "Requiere atención") | **prevista** (3) |
| HU-82 La dirección no cambia y los datos se recuperan | Administrador | H8 | ADR 0005 | `prueba_escritorio.py` (túnel simulado), fila Windows de la CI, CSP y CORS; restauración anotada; QR-5 | **prevista** (3) · manual |
| HU-83 Instalo y sé si está sano | Administrador | H20 | ADR 0005; **sin contrato:** la respuesta de `GET /api/salud` (el [ADR 0015](../decisiones/0015-api-versionada.md) solo la nombra, H20b) | prueba de `config` sin servidor; `prueba_api.py` (`/api/salud` sin claves ni relatos) | **prevista** (3) |
| HU-90 Veo una condición una sola vez | Analista HSE | H28 | ADR 0002; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); datos A1 y A2 de [metricas.md](metricas.md) | prueba de H28 (sugerir sin unir, aceptar, rechazar sin repetir, no se acepta sola, auditoría, sin aprobación en lote) | **prevista** (6) |
| HU-91 Separo lo que se agrupó mal | Analista HSE | H28 | [ADR 0017](../decisiones/0017-auditoria-de-solo-agregado.md); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); dato A1 | prueba de H28 (sacar sin borrar, la acción no se hereda, agrupada a mano) | **prevista** (3) |
| HU-92 Lo simulado no se mezcla con lo real | Analista HSE | H28 | regla 1; [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md) (sitio); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H28 (simulado y real, rótulo, dos sitios) | **prevista** (3) |
| HU-93 Mi reporte cuenta aunque otro haya contado lo mismo | Operario | H28 | ADR 0003 (regla 4); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | `prueba_navegador.py` (sin aviso de "ya reportado"); estados de la cola; `prueba_api.py` (informe del QR con "3 reportes", sin nombres) | **prevista** (3) |
| HU-94 El traspaso no repite la misma condición | Supervisor de turno | H28 (sobre H13) | [traspaso.schema.json](../contratos/traspaso.schema.json); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H28 sobre la de H13 (una vez, sin contestar por separado, determinístico) | **prevista** (3) |
| HU-100 La IA me propone una acción; la creo yo | Analista HSE | H29 (sobre H11) | ADR 0002; decisiones confirmadas 1, 7 y 15; [capa.schema.json](../contratos/capa.schema.json); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); datos A2 y A3 | prueba de H29 (rotulada, no crea, nivel y plazo de la persona, texto sugerido y final, 409 en pendiente, no vincula sola, simulado) | **prevista** (7) |
| HU-101 La sugerencia no culpa a nadie | Analista HSE | H29 | normativa, "Qué implica", punto 6; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H29 con relatos ficticios; servidor falso que guarda el pedido (sin nombre); revisión de una muestra en el piloto | **prevista** (2) · manual |
| HU-102 Sé que la acción la decidió una persona | Supervisor de turno | H29 | ADR 0002; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H29 (quién la creó, la IA no es responsable; alta a mano con el modelo caído) | **prevista** (2) |
| HU-110 Veo lo que se está repitiendo, con números | Analista HSE | H30 (sobre H14 y H16) | decisiones confirmadas 14 y 15; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); dato A4 | prueba de H30 con base sembrada (N y ventana, condiciones y no reportes, solo revisado, valores de ejemplo, sin datos suficientes, sin causas) | **prevista** (6) |
| HU-111 Un patrón no se convierte en nada solo | Analista HSE | H30 | decisiones confirmadas 1 y 14; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); dato A4 | prueba de H30 (no crea acción, marca útil o no útil, correo falso sin nada) | **prevista** (3) |
| HU-112 Al entrar al turno veo lo que se repite en mi sitio | Supervisor de turno | H30 | [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md); regla 5; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H30 (dos sitios; aviso de radio en pantalla) | **prevista** (2) |
| HU-113 Ningún patrón me señala | Operario | H30 | normativa, punto 6; regla 1; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); [metricas.md](metricas.md), sección 2 | prueba de H30 (eje por persona da 400, sin nombres, simulados excluidos y contados) | **prevista** (3) |
| HU-120 Pregunto con mis palabras y la respuesta dice de dónde sale | Analista HSE | H31 | regla 3; regla 9; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); dato A5 | prueba de H31 con servidor falso (citas que abren, id inventado quitado, modo y modelo, solo lectura, tiempo y consumo guardados) | **prevista** (5) |
| HU-121 Si no hay datos, me lo dice | Analista HSE | H31 | reglas 1 y 3; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H31 (equipo sin datos, fuera de lo registrado, simulados, pendientes rotulados) | **prevista** (4) |
| HU-122 Pregunto qué tengo que mirar en mi turno | Supervisor de turno | H31 | regla 5; [ADR 0016](../decisiones/0016-roles-permisos-y-aislamiento-por-sitio.md); **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo) | prueba de H31 (citas dentro del traspaso del sitio; peligro en curso remite a la radio y no registra) | **prevista** (2) |
| HU-123 Nadie puede preguntarle a ObseX por mí | Operario | H31 | normativa, punto 6; **sin contrato:** ADR de arquitectura (0020 a 0022, en paralelo); **sin contrato:** quién ve las preguntas y cuánto se guardan (ADR 0023, seguridad-datos, en paralelo) | prueba de H31 (pregunta sobre personas rechazada; pedido sin nombres); la tercera depende del ADR 0023 | **prevista** (3) |
| HU-130 Pongo y levanto la etiqueta roja | Supervisor de turno | H32 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §2 y [ADR 0026](../decisiones/0026-identidad-confidencial-y-estado-critico.md); [estado_equipo](../contratos/estado_equipo.schema.json), [matriz de permisos](../contratos/seguridad/matriz_permisos.json) | prueba de H32 (estado por rol, IA sin efecto, historia, leyenda) | **prevista** (5) |
| HU-131 Veo en el QR que el equipo está restringido | Operario | H32 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §2; [estado_equipo](../contratos/estado_equipo.schema.json), [qr_estado_equipo](../contratos/seguridad/qr_estado_equipo.schema.json) | prueba de H32 (QR con y sin estado, "Estado al", sin copia, sin nombres) | **prevista** (5) |
| HU-140 Reporto una buena práctica | Operario | H33 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §3; [ficha_v2](../contratos/ficha_v2.schema.json), [cola](../contratos/cola.schema.json) | prueba de H33 (chip sin conexión, propuesta de la IA, sin prioridad, aviso de radio) | **prevista** (4) |
| HU-141 Las positivas no se mezclan con el riesgo | Analista HSE | H33 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §3; [observacion_v1](../contratos/observacion_v1.schema.json); [metricas.md](metricas.md), sección 9 | prueba de H33 (indicadores iguales con y sin positivas, sin CAPA, sin ejes por persona) | **prevista** (4) |
| HU-150 Hago la ronda sin señal | Operario | H34 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §4 y §5; [ronda](../contratos/ronda.schema.json), [cola](../contratos/cola.schema.json) | prueba de H34 (ronda sin conexión, tres resultados, cierre con `items_declarados`, sin pedido a la IA, envío único; cámara real `manual`) | **prevista** (7) |
| HU-151 Reviso un parte | Analista HSE | H34 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §4; [ronda](../contratos/ronda.schema.json), [matriz de permisos](../contratos/seguridad/matriz_permisos.json) | prueba de H34 (visto de a un ítem, sin lote, faltantes, simulado) | **prevista** (5) |
| HU-160 Reporto en forma confidencial | Operario | H35 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §6 y [ADR 0026](../decisiones/0026-identidad-confidencial-y-estado-critico.md); texto legal `manual` (abogado) | prueba de H35 (identidad ausente en toda salida, por planta, aviso, sin conexión) | **prevista** (4) |
| HU-161 La identidad se revela solo entre dos personas | Analista HSE | H35 | [ADR 0026](../decisiones/0026-identidad-confidencial-y-estado-critico.md); [evento de auditoría](../contratos/seguridad/evento_auditoria.schema.json), [casos negativos](../contratos/seguridad/casos-negativos.md) | prueba de H35 (una sola no alcanza, segunda distinta, auditoría, rechazos) | **prevista** (4) |
| HU-170 Veo el mapa de calor en la PC | Analista HSE | H36 | [ADR 0025](../decisiones/0025-capacidades-de-campo.md) §7; **sin contrato** de la API del mapa | prueba de H36 (conteos, exclusiones, sin ubicar, sin personas) | **prevista** (5) |
| HU-180 Configuro las reglas de aviso | Analista HSE | H12 | decisiones del dueño del 10/12/2026; **sin contrato:** diseño de integraciones (arquitectura, en paralelo) | prueba de H12 (valores rotulados, nada antes de revisar, silencio, tope) | **prevista** (6) |
| HU-181 Recibo un escalamiento y sé qué es | Supervisor de turno | H12 | decisión 14; regla 5; **sin contrato:** diseño de integraciones (arquitectura, en paralelo) | prueba de H12 (un escalamiento por nivel, no cambia estados, resumen de turno) | **prevista** (6) |
| HU-182 Importo 300 equipos e imprimo planchas | Analista HSE | H14 | [ADR 0013](../decisiones/0013-modelo-de-datos-extendido.md) (maestro); **sin contrato:** CSV y plancha | prueba de H14 (vista previa, errores por línea, sin duplicar); etiqueta impresa `manual` | **prevista** (5) |
| HU-183 Conecto un CMMS | Integrador de TI | H21, H23 | [ADR 0015](../decisiones/0015-api-versionada.md); [integracion.md](integracion.md); **sin contrato:** el cuerpo del evento según las decisiones del 10/12 | `prueba_integracion.py` (tres eventos, sin relato ni nombres, firma, fallidas) | **prevista** (6) |
| HU-184 Roto el secreto de un destino | Administrador | H21 | [integracion.md](integracion.md); **sin contrato:** guarda y rotación del secreto (seguridad-datos) | `prueba_integracion.py` (dos firmas, retiro, auditoría sin secreto) | **prevista** (4) |

## 2. Cobertura por hito

Cada hito de H5 a H19 tiene al menos una historia. Se suman H20, H21 y H23 porque traen historias del Administrador y del
integrador de TI. H28 a H31 son los hitos de la IA proactiva; los números los crea arquitectura en el roadmap, en
paralelo con estas historias.

| Hito | Historias |
|---|---|
| H5 Cola v2 del celular | HU-01, HU-02, HU-03, HU-04, HU-20 |
| H6 Usuarios, roles y credencial de dispositivo | HU-80, HU-81 |
| H7 Versiones de ficha y auditoría | HU-23, HU-36 |
| H8 Despliegue A y endurecimiento HTTP | HU-82 |
| H8b Diseño, temas y 56 px | HU-06, HU-07 |
| H9 IA robusta | HU-12, HU-33, HU-34 |
| H10 Esquema v2, origen, clasificación y matriz | HU-08, HU-31, HU-32 |
| H11 CAPA | HU-40, HU-41, HU-42 |
| H12 Alertas y escalamiento | HU-43, HU-180, HU-181 |
| H13 Traspaso de turno | HU-50, HU-51 |
| H14 Activos y recurrencia | HU-60, HU-61, HU-62, HU-182 |
| H15 Captura de campo | HU-05, HU-08, HU-10, HU-21 |
| H16a Indicadores del piloto | HU-70 |
| H16 Indicadores y exportes | HU-71, HU-72 |
| H17 Bandeja de triaje | HU-22, HU-30 |
| H18 Foto | HU-35, HU-63 |
| H19 Avisos de campo y límites legales | HU-11 (y el texto fijo de HU-32) |
| H20 Instalable y observable | HU-83 |
| H21 Integración saliente | HU-13, HU-72, HU-73, HU-183, HU-184 |
| H23 Paquete para TI | HU-74, HU-183 |
| H28 Agrupación de reportes | HU-90, HU-91, HU-92, HU-93, HU-94 |
| H29 Sugerencia de CAPA | HU-100, HU-101, HU-102 |
| H30 Patrones de riesgo emergente | HU-110, HU-111, HU-112, HU-113 |
| H31 "Preguntale a ObseX" | HU-120, HU-121, HU-122, HU-123 |
| H32 Estado crítico de equipo | HU-130, HU-131 |
| H33 Observaciones positivas | HU-140, HU-141 |
| H34 Ronda sin señal | HU-150, HU-151 |
| H35 Reporte confidencial | HU-160, HU-161 |
| H36 Plano y mapa de calor (después del piloto) | HU-170 |

Sin historia todavía: H22 (instalador y firma) y H24 a H27 (Bloque D, a pedido de un cliente). Ninguna historia queda sin hito.

## 3. Resumen

- 72 historias: 42 de antes, 16 de la IA proactiva (HU-90 a HU-123), 9 de la expansión de campo (HU-130 a HU-170) y 5 de
  integraciones y avisos (HU-180 a HU-184); estas 30 sin nada en el código. Con al menos un chequeo que existe
  hoy: 10 (HU-01, 02, 07, 10, 11, 12, 20, 33, 36 y 61). **Ninguna está
  verificada completa**: todas tienen algún criterio con prueba `prevista` o `manual`.
- Pruebas nuevas que piden los hitos y todavía no existen: `tests/prueba_rbac.py` (H6), `tests/prueba_inyeccion.py` (H9),
  `tests/prueba_revisor_teclado.py` (H17), `tests/prueba_integracion.py` (H21), y las de H10, H11, H12, H13, H14, H16, H16a,
  H18, H20, H23 y H28 a H31 dentro de los archivos existentes o en otros nuevos que decida calidad-pruebas.
- Casos manuales por escribir en `docs/PRUEBA_MANUAL.md`: estado de la cola con sol y guantes (HU-06 y
  [estados-de-la-cola.md](estados-de-la-cola.md)), restauración de una copia (HU-82).

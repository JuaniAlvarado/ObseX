# ObseX hacia una plataforma industrial: plan por hitos

Fecha: 10/12/2026. Base: commit `ffe9a2e`. **Propuesta sin aprobar.** El diagnóstico que la justifica está en
[diagnostico.md](diagnostico.md). Los tamaños y sprints son estimaciones sin medir [O]: **S** = días, **M** = 1 a 3 semanas,
**L** = más de un mes, para el equipo actual.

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

Organigrama propuesto (ADR 0004, Propuesta): **Juani** supervisa arquitectura, backend-ia y seguridad-datos; **Santiago**,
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
- **En paralelo:** H5, H7 y H8 (otros carriles).

### H5. Cola v2 del celular (F3.1, F3.3)
- **Entregables:** IndexedDB v2 con `proximo_intento`, `ultimo_status`, `bytes`, `version_app`, `onblocked` y
  `onversionchange`; espera por ítem `min(300 s, 5 s·2^intentos)` con variación al azar y sin bloqueo de cabeza (un 5xx espera
  ese ítem y sigue con el siguiente); tiempo límite `20 s + bytes / 2 KB/s` (tope 10 min) con progreso; audio a 32 kbps;
  respaldo de achicado con `<img>` y canvas; estados "Guardado en el teléfono / Subiendo / Sincronizado / Requiere atención"
  (nombres a cerrar con diseno-ux; nunca en rojo, regla 11); service worker con tope de 3 s para navegar y aviso de versión
  nueva sin `skipWaiting` automático.
- **Dueño:** frontend-campo; diseno-ux para los estados. **Tamaño:** M. **Depende de:** H1. **Migraciones:** IndexedDB v1→v2.
- **Hecho cuando** `prueba_navegador.py`: con el primero respondiendo 500 el segundo llega en menos de 15 s; con la variación
  apagada por parámetro cada espera es al menos 1,5 veces la anterior; 200 KB a 2 KB/s llegan sin abortar; una base v1 con
  `pendiente`, `enviando` y `error` abre como v2 sin perder nada; 10 s de grabación pesan menos de 60 KB; con 10 s de latencia
  la captura se ve en menos de 4 s; la recarga sin conexión sigue en verde.
- **Riesgos:** calidad de transcripción a 32 kbps sin medir con ElevenLabs real (lo confirma una persona).

### H6. Usuarios, cuatro roles y credencial de dispositivo (1.5, parte de 2.2, F3.5)
- **Entregables:** migración `usuarios` (rol `operario | supervisor_turno | analista_hse | administrador`, contraseña propia),
  `sesiones` en base, `intentos_fallidos`; `operador→operario`, `revisor→analista_hse`; `app/permisos.py` con matriz
  declarativa; `dispositivos`, `codigos_alta`, `uso_diario`, `registros.cuarentena`; cabecera `X-Obsex-Dispositivo`; modo
  `CREDENCIAL_DISPOSITIVO=no|opcional|obligatoria`; S8 (confiar en `cf-connecting-ip` solo desde `127.0.0.1`).
- **Dueño:** seguridad-datos; frontend-campo para pantallas. **Tamaño:** M–L. **Depende de:** H4. **Migraciones:** 0002, 0003.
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
  `usuario_id` nulo). **Migraciones:** 0004, 0005 (con carga inicial desde `datos_ia`/`datos_final`; lo ya perdido no se recupera).
- **Hecho cuando** `prueba_api.py`: tras responder la repregunta existen v1 (con `faltantes=["lugar"]` y la pregunta) y v2;
  reabrir conserva la fecha anterior en la auditoría; `UPDATE auditoria` da error; alterar una fila hace que `verificar`
  informe la primera rota; descartar una resuelta y re-aprobar una descartada sin motivo dan 409.
- **Riesgos:** los triggers no protegen contra quien tiene el archivo: se promete **detección**, no inmutabilidad.

### H8. Despliegue A y endurecimiento HTTP (1.6, F3.6, F3.9, F3.10)
- **Entregables:** túnel con nombre y dominio propio (requisito para campo por A10), servicio de Windows, copias diarias con
  prueba de restauración, aviso si BitLocker no se puede confirmar; CSP con `frame-ancestors 'self'`, `nosniff` global,
  `Referrer-Policy`, `Permissions-Policy`, CORS cerrado con `ORIGENES_PERMITIDOS` (sumado a `prueba_cliente_v0.py` y a la CI).
- **Dueño:** plataforma-entrega; seguridad-datos para cabeceras. **Tamaño:** S–M. **Depende de:** ADR 0005; cuenta y dominio
  que decidan personas; la parte HTTP, de H4 (middleware en la estructura nueva).
- **Hecho cuando:** `prueba_escritorio.py` con `cloudflared` simulado mantiene la dirección entre reinicios y la bandeja sigue
  dentro del `<iframe>`; ningún HTML sin CSP; 0 violaciones de CSP en la consola en `prueba_navegador.py`; un `Origin` ajeno no
  recibe `Access-Control-Allow-Origin`; una restauración probada queda anotada en `docs/ESTADO.md`.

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
- **Dueño:** backend-ia. **Tamaño:** M. **Depende de:** H4. **Migraciones:** 0006.
- **Hecho cuando** `prueba_llamadas_externas.py` y `prueba_modelo_sin_forzar.py`: con 429 y `Retry-After: 1` la espera se
  respeta; un 401 no se reintenta; principal en 500 y respaldo bien → ficha con `modelo` registrado; `tests/prueba_inyeccion.py`:
  un "[Equipo identificado por QR…" escrito en el relato llega neutralizado dentro de `<relato>`; si el falso devuelve
  `urgente_ahora=false` para "olor a gas y gente trabajando" la ficha lleva "confirmar urgencia" con el valor sin cambiar.

### H10. Esquema v2, origen por campo, clasificación y matriz (2.5 adelantado, decisión 15)
- **Entregables:** `prompts/esquema_respuesta.json` v2 con `categoria_peligro`, `acto_o_condicion`, `riesgo_sugerido`
  (`probabilidad`, `severidad` 1-5 o null, `justificacion`), `origen_campos` (`dicho | deducido | foto | qr | chip`), `faltantes`
  solo con nombres de campo; lectura compatible de fichas viejas **sin reescribir `datos_ia`**; `app/validar.py` con minimum,
  maximum, pattern, minItems y const; chequeo de coherencia (todo obligatorio en null figura en faltantes);
  `prompts/matriz_riesgo.json` rotulada "ejemplo del equipo"; `app/servicios/riesgo.py` calcula el nivel.
- **Dueño:** backend-ia; pantalla frontend-campo. **Tamaño:** M–L. **Depende de:** H9, H7; decisión 15.
- **Hecho cuando:** casos de validador para cada palabra nueva; una salida con un campo null fuera de faltantes dispara el
  reintento; los registros viejos se leen igual y su `datos_ia` no cambia; P o S en null dan nivel null y figuran en faltantes;
  la prueba recorre toda la tabla de la matriz; reemplazar el JSON cambia el resultado sin tocar código; `prueba_navegador.py`
  ve "matriz de ejemplo del equipo" y el origen del campo.

### H11. CAPA: acciones, evidencia y verificación (reemplaza y amplía 1.3, "Asignar seguimiento")
- **Entregables:** `plazos_riesgo` (valores de ejemplo editables), `acciones` (estados `abierta | en_curso | cierre_propuesto |
  verificada | rechazada | anulada`, `CHECK verificado_por <> cerrado_por`), `evidencias` (antes/después, tipo por bytes,
  sha256), rutas `POST /api/observaciones/{rid}/{idx}/acciones`, `GET /api/acciones`, `PUT /api/acciones/{id}`,
  `POST /api/acciones/{id}/evidencias`; pantalla de acciones (sumar a `sw.js`).
- **Dueño:** backend-ia; frontend-campo. **Tamaño:** M–L. **Depende de:** H6, H7. **Migraciones:** 0007.
- **Hecho cuando:** crear una acción sobre una ficha pendiente da 409; `vence_en` = creación + horas del nivel **elegido por la
  persona**; proponer cierre sin foto "después" da 422; un HTML renombrado a `.jpg` se rechaza; quien cerró no puede verificar
  (409 y `CHECK`); con el reloj simulado adelantado nada pasa a `verificada` sin un `PUT` de una persona; todo queda en la
  auditoría; el informe del equipo y el CSV muestran responsable y estado.

### H12. Alertas y escalamiento (incluye 1.12 "aviso al supervisor")
- **Entregables:** `revisar_vencimientos()` al arrancar, cada 5 min y en cada bandeja, idempotente; contador en la aplicación;
  correo opcional con `smtplib` sin el relato; la pantalla sigue diciendo que no reemplaza la radio.
- **Dueño:** backend-ia. **Tamaño:** M. **Depende de:** H11. **Migraciones:** 0008 (`escalamientos`).
- **Hecho cuando:** con el reloj adelantado se crea exactamente un escalamiento por nivel aunque se corra dos veces; sin SMTP
  no falla; contra un SMTP falso en Python llega un correo sin relato; el estado de la acción no cambia.

### H13. Traspaso de turno (1.3, segunda mitad)
- **Entregables:** lista determinística imprimible (HTML) de lo aprobado sin resolver por lugar o equipo; borrador opcional
  con IA rotulado con modo y modelo, que cita ids, y se confirma.
- **Dueño:** backend-ia y frontend-campo. **Tamaño:** S (lista) + M (borrador). **Depende de:** lista: H4; borrador: H7, H9.
  **Migraciones:** 0009 (`traspasos`).
- **Hecho cuando:** lo resuelto no aparece; en simulado el borrador dice "simulado"; contra el falso que rechaza `tool_choice`
  sale el borrador; un id inventado en el borrador se descarta; sin confirmar queda `borrador`.

### H14. Activos y recurrencia (1.11)
- **Entregables:** estado del equipo (`activo | fuera_servicio | baja`), historial por la auditoría, riesgo calculado,
  recurrencia en 30 días con N y ventana, `modo` por ítem en el informe público, etiquetas QR elegibles por equipo y tamaño.
- **Dueño:** backend-ia; frontend-campo. **Tamaño:** M. **Depende de:** H7; H11 para vencidas. **Migraciones:** 0010.
- **Hecho cuando:** con N fichas aprobadas en 30 días la recurrencia dice N y la ventana; un ítem simulado sale rotulado en el
  informe del QR; cambiar la ubicación deja el valor anterior en la auditoría; un QR de un equipo dado de baja sigue permitiendo
  registrar (regla 4).

### H15. Captura de campo: peligro sin señal, aclaraciones, menos de 20 s
- **Entregables:** `static/peligro.js` (palabras y chips de un toque que solo suman "Avisá ya por radio o teléfono"); hasta 3
  chips de aclaración opcionales y audio de 5 s; onda con `AnalyserNode` y aviso a los 75 s; confirmación persistente
  "Guardado en el teléfono"; campo `chips` en el alta.
- **Dueño:** frontend-campo y diseno-ux; backend-ia para `chips`. **Tamaño:** M. **Depende de:** H8b, H9 (lista de señales
  compartida). **Migraciones:** columna `registros.chips`.
- **Hecho cuando** con la red cortada en Playwright: tipear "olor a gas" o tocar el chip muestra el aviso; nunca aparece un
  texto de "sin peligro"; el cartel fijo sigue; un registro sin chips se envía igual; los chips llegan como `origen="chip"`;
  por voz con transcripción emulada, 3 toques o menos sin desplazar; el canvas de onda cambia con el micrófono falso.

### H16. Indicadores y exportes de auditoría (1.4, 2.4 adelantado)
- **Entregables:** `GET /api/indicadores` con `{valor, n, excluidos_simulados}` (cierre a tiempo, mediana y P90 de MTTR,
  recibido→revisado, indicadores del piloto, mapa equipo × tipo, semanas ISO), gráficos SVG propios; exportes CSV, HTML
  imprimible y XLSX con `zipfile` por rango de fechas, con rótulo SIMULADO por fila y hash de la última auditoría.
- **Dueño:** backend-ia y frontend-campo; define producto-docs. **Tamaño:** M–L. **Depende de:** H7, H11.
- **Hecho cuando:** con una base sembrada (reales y simulados) los valores coinciden con los calculados a mano; los simulados
  quedan excluidos y contados; ningún eje por persona; el XLSX reabierto con `zipfile` + `xml.etree` tiene las mismas filas que
  el CSV; cada exporte queda en la auditoría.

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

### Calidad transversal (calidad-pruebas, todo el bloque C)
Crece con cada hito: falso de IA con escenarios (`LENTO`, `NO_JSON`, `429`, `STT_VACIO`) y contratos en `tests/contratos/`;
evaluación determinista con 30 a 50 relatos ficticios (`tests/casos_ia/`); unitarias con `unittest` (`--nivel unidad`); proxy
inestable propio para caos; presupuestos de peso por pantalla; auditor de accesibilidad propio; E2E completo (QR sin señal →
ficha → aclaración → revisión → acción → cierre con evidencia → verificación → historial) cuando existan H11 y H14. Hecho
cuando: `python -m tests` corre todo sin red; "no hay olor a gas" y "fuga de gas y gente trabajando" tienen su resultado
escrito; ningún cambio de estado del E2E pasa sin una acción humana con sesión.

---

## Calendario sugerido [O]

| Sprint | Servidor (Juani) | Interfaz (Santiago) | Calidad y entrega (Lautaro) |
|---|---|---|---|
| 1 | H0 | H1 | H2 |
| 2 | H3 | H3 (pantalla), H8b fase 1 | H2 (CI), 0.3 con claves, 2.4.2 |
| 3-4 | H4 | H5 | H8 (túnel, copias) |
| 5 | H6 | H8b fase 2 | H8 (HTTP), matriz de permisos |
| 6 | H7 | H6 (pantallas) | unitarias, contratos de IA |
| 7 | H9 | H15 (parte celular) | evaluación de IA |
| 8-9 | H10, H11 | H15, pantallas de H11 | caos, presupuestos |
| 10 | H12, H13 | H17 (detalle, atajos) | piloto (1.8, 1.10) |
| 11-12 | H14, H16 | H17 (filtros, Kanban, Analítica) | E2E completo, accesibilidad |
| luego | H18 (según decisión 9), Etapa 2 (2.1, 2.2 multi-sitio, 2.3, 2.6, 2.7) y Etapa 3 sin cambios | | |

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
19. **Ingreso corporativo (2.1):** ya planteado en la decisión 8 y ADR 0006 (Propuesta); este plan no lo cambia.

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

Siguen abiertas: 5 y 6 del plan (tema y marca), 7 (registrar sin entrar), 13 (fichas "a mano"), 16 (demostración con fecha),
si el Supervisor de turno puede aprobar, los nombres de los estados de la cola, el correo SMTP como canal de aviso, y la persona
para 0.3 con la cuenta y el dominio del túnel con nombre.

## Qué necesito que confirme el dueño antes de empezar

1. **Alcance:** CAPA solo para acciones que nacen de una observación, sin suite EHS completa ("no hacer" 8 de `producto.md`).
2. **Orden:** Bloque A (H0-H3) antes que cualquier función nueva, aunque demore lo visible unas 4 semanas [O].
3. **Aprobar o rechazar ADR 0004, 0005, 0007 y 0008** (organigrama, dónde corre, pruebas y congelamiento de `app/main.py`).
4. **Decisiones abiertas del plan:** 5 y 6 (tema y marca), 7 (registrar sin entrar), 9 (datos fuera del país: frena H18),
   13 (fichas "a mano"), 15 (matriz cargada a mano para el piloto) y 16 (si hay una demostración con fecha).
5. **Roles:** si el Supervisor de turno puede aprobar fichas y si el Administrador no aprueba (separación de funciones).
6. **Plazos de ejemplo por nivel** para CAPA y escalamiento, rotulados como ejemplo y no como norma.
7. **Credencial de dispositivo:** valor por defecto (`no`, `opcional` u `obligatoria`) y límites diarios.
8. **Nombres de los estados** de la cola en el celular.
9. **Correo SMTP** como canal de aviso, y qué servidor.
10. **Que ninguna excepción a la regla 8 entra** en este plan salvo decisión explícita, una por una.
11. **Persona para 0.3** (confirmar la ficha con claves reales) y **cuenta y dominio** para el túnel con nombre.

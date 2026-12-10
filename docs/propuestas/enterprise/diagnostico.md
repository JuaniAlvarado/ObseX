# ObseX hacia una plataforma industrial: diagnóstico (Fase 1)

Fecha: 10/12/2026. Rama `equipo-y-propuestas`, commit `ffe9a2e`, ObseX 2.4.1 (`app/main.py:27`).
**Es una propuesta, no está aprobada.** Hasta que una persona la acepte mandan `CLAUDE.md`, `docs/ESTADO.md`,
`docs/HOJA_DE_RUTA.md` y el plan de `docs/propuestas/README.md`. El plan por hitos está en [roadmap.md](roadmap.md).

Este documento **no repite** el trabajo previo (`arquitectura.md`, `plataforma-y-seguridad.md`, `diseno.md`, `producto.md`,
ADR 0001 a 0008): lo usa, lo pone al día y suma lo que encontraron cinco auditorías de esta fase (IA, gestión HSE, sin señal y
seguridad, diseño, pruebas). Rótulos: **[V]** verificado hoy en el código (archivo:línea) o con una corrida en modo de prueba;
**[D]** deducido del código sin ejecutarlo; **[O]** opinión o estimación sin medir. Nadie llamó a ElevenLabs ni a Claude,
nadie leyó `.env` ni corrió `tests/prueba_claves.py`.

---

## 1. Arquitectura y stack actual

| Capa | Qué hay hoy | Dónde |
|---|---|---|
| Servidor | FastAPI + uvicorn, un solo archivo de 891 líneas con API, sesión, rutas de PC y estáticos | `app/main.py` [V] |
| IA | Voz a texto (ElevenLabs, `scribe_v3` con respaldo `scribe_v2`) y ficha con Claude por `urllib`; herramienta forzada y, si el modelo la rechaza, pedido sin forzar; 2 intentos; si falla, ficha "a mano" | `app/ia.py:69-79`, `:146-158`, `:312-327`, `:329-349` [V] |
| Validación | Validador propio de un subconjunto de JSON Schema contra `prompts/esquema_respuesta.json` | `app/validar.py:1-53` [V] |
| Base | SQLite con tres tablas (`registros`, `observaciones`, `equipos`); migraciones "si falta la columna, agregarla"; `PRAGMA user_version = 0` | `app/db.py:9-51`, `:83-93` [V] |
| Archivos | Audio y foto en `datos/audios` y `datos/fotos`, sin cifrar, escritos antes del INSERT | `app/main.py:345-365` [V] |
| Acceso | Correos de `.env` con dos roles (`operador`, `revisor`), **una contraseña para todos** (PBKDF2), sesiones en memoria por 12 h; PIN de 6 dígitos si no hay ingreso | `app/acceso.py:31-44`, `:55-70`, `:27`; `obsex_pc.py:177-179` [V] |
| Celular | HTML + JS sin compilar; IndexedDB `obsex` v1 con la cola; service worker `obsex-v4` red primero | `static/app.js:40-62`, `static/sw.js:4-29` [V] |
| Bandeja | `revisor.*`, dos columnas, consulta cada 4 s; filtra en Python | `static/revisor.js:333`; `app/main.py:589-602` [V] |
| PC | `obsex_pc.py`: servidor + túnel rápido `cloudflared` (dirección nueva en cada arranque) + ventana | `obsex_pc.py:47,115,184` [V] |
| Pruebas | `python -m tests`: 286 chequeos en 8 pruebas, todo en verde en Windows 11 (corrida del área de pruebas); la CI de GitHub corre otra cosa (bash, sin `prueba_ia_simulada`) | `tests/__main__.py`; `.github/workflows/pruebas.yml:34-85` [V] |

Dependencias en ejecución: solo `fastapi`, `uvicorn`, `python-multipart` (regla 8, ADR 0001). En la interfaz, una sola
biblioteca de terceros: `static/vendor/qrcode.js`.

### Flujo de datos, de la captura a la aprobación

```mermaid
flowchart TD
  A[Operador: voz, texto, foto, equipo por QR] -->|"guardar primero (app.js:244-250)"| B[(IndexedDB cola: pendiente)]
  B -->|"latido 3 s, mínimo 8 s entre intentos (app.js:12-13,558-561)"| C{¿Responde el servidor?}
  C -->|"sin red, 5xx, 408, 429, corte 60 s: break (app.js:309-312)"| B
  C -->|"4xx: error permanente (app.js:280)"| X[Tarjeta en error: Quitar borra sin confirmar]
  C -->|"201 o 200 duplicado (main.py:342-344)"| D[(registros: recibido) + archivos en datos/]
  D -->|"BackgroundTask procesar sin try (main.py:368)"| E[procesando]
  E -->|transcribir| F[ElevenLabs]
  E -->|"estructurar (ia.py:312-327)"| G[Claude]
  G -->|válida contra esquema| H[(observaciones: datos_ia = datos_final, pendiente)]
  G -->|"ErrorIA x2"| M[a_mano con relleno]
  G -.->|"timeout, 200 no JSON, lista: excepción sin capturar"| Z[queda en procesando para siempre]
  H -->|repregunta| R[Respuesta del operador]
  R -->|"DELETE + INSERT (main.py:292-294)"| H
  H --> I[Bandeja del revisor]
  M --> I
  I -->|"aprobar, corregir, descartar (main.py:632-663); revisor del cuerpo (:662)"| J[aprobada o corregida]
  J -->|"resolver / reabrir (main.py:645-650)"| K[resuelta_en]
```

### Lo que está sólido [V]

- **Captura sin señal:** guardar primero, id del celular con `crypto.randomUUID` (`static/app.js:16`), alta idempotente
  (`app/main.py:342-344`, `:366-367`); la cola sobrevive a la recarga y llega una sola vez (`tests/prueba_navegador.py:136-152`).
- **La IA propone, decide una persona:** `datos_ia` y `datos_final` separados; nada se aprueba solo; regla de "Avisar ya"
  forzada en código (`app/ia.py:289-290`); cartel fijo de que la app no avisa sola (`static/index.html:14`).
- **Respaldo ante el modelo que rechaza `tool_choice`** con su prueba (`tests/prueba_modelo_sin_forzar.py`).
- **S1 y S2 cerrados** (tipo de foto por bytes, nombre propio, `nosniff`: `app/main.py:110-130`, `:351-358`, `:700-722`).
- **Fase 0 de diseño** fusionada (`static/estilos.css:584-606`), botón Reintentar con guarda contra pisar una revisión
  (`app/main.py:666-690`), orquestador de pruebas sin dependencias.

---

## 2. Puntos críticos y deuda, por severidad

Severidad: **Alta** = pérdida o corrupción de datos, falla de seguridad explotable o choque con una regla del proyecto;
**Media** = degrada operación o auditoría; **Baja** = deuda sin impacto inmediato.

### Alta

| # | Qué | Cómo falla | Evidencia |
|---|---|---|---|
| A1 | **Registro colgado en "procesando" para siempre** | `_pedir_claude` y `_stt_una_vez` solo capturan `HTTPError`/`URLError`; un timeout de lectura, un 200 con HTML (proxy) o un JSON que es lista escapan. `procesar` y `reprocesar_con_respuesta` corren sin `try`; Reintentar solo acepta `a_mano`; no hay recuperación al arrancar (S10, ítem 0.5). La bandeja hace JOIN desde `observaciones`, así que el registro **no aparece**: un "olor a gas" puede quedar invisible. | `app/ia.py:60-66`, `:98-104`, `:315`; `app/main.py:368`, `:436-438`, `:678-679`, `:589-592`; reproducido con un falso por dos áreas [V]; sin `startup`/`lifespan` en `app/` [V, grep] |
| A2 | **Un registro trabado traba toda la cola del celular** | Ante 5xx, 408, 429 o el corte de 60 s se hace `break`: los registros sanos de atrás no salen. Con un registro de ~1,6 MB y señal mala (menos de ~27 KB/s) nunca termina de subir. | `static/app.js:271-272`, `:309-312`; igual en `integraciones/v0/obsex-cliente.js:157` [V]; 6 intentos en 45 s y 0 envíos del sano [V, corrida] |
| A3 | **Se borra un registro no enviado con un toque** | "Quitar de la lista" aparece también en `error`, sin confirmación. | `static/app.js:414` [V] |
| A4 | **Foto cruda de más de 8 MB rechaza el registro entero** | Si falla el achicado se manda el original; el servidor da 413 y el celular lo marca permanente. Contradice el propio criterio del servidor para fotos inválidas. | `static/app.js:154`, `:280`; `app/main.py:33`, `:339-340`, `:352-353` [V] |
| A5 | **Un reproceso puede borrar una revisión humana y la primera propuesta de la IA** | `procesar`, `_dejar_a_mano` y `reprocesar_con_respuesta` hacen DELETE sin condición; `revisar` no mira si el registro está en `procesando`. Se pierde `datos_ia` original (regla 2) y la pregunta hecha. | `app/main.py:220`, `:231`, `:292-294`, `:632-663` [V]; carrera [D] |
| A6 | **La firma del revisor la manda el cliente (S5)** | Cualquiera con acceso a la bandeja aprueba "como" otra persona. | `app/main.py:662`; `static/revisor.js:310`, `:324-325` [V] |
| A7 | **Una contraseña para todos y panel abierto sin PIN** | Un operador que conoce el correo de un revisor entra como revisor (S4). Con `iniciar.py` sin ingreso ni PIN la bandeja responde 200 desde la red. PIN por `?pin=` sin límite (S3). | `app/acceso.py:55-70`, `:87-94`; `app/main.py:96-101`; `iniciar.py:45,48` [V] |
| A8 | **Transiciones de estado sin control y sin historia** | Se descarta una ficha resuelta, se re-aprueba una descartada, cada paso pisa revisor y fecha; "reabrir" borra la fecha anterior. No hay trazabilidad para ISO 45001. | `app/main.py:636-663`, `:645-650` [V, reproducido] |
| A9 | **Marcadores de confianza falsificables desde el relato** | El prompt manda creer un bloque "[Equipo identificado por QR: …]" al principio del mensaje; sin QR el relato va primero y sin delimitar, así que un relato puede fabricarlo. Lo mismo con "[Aviso del sistema]" y "Respuesta de la persona". | `prompts/sistema_estructurar.md:15`; `app/ia.py:309`, `:324`; `app/main.py:284-285` [D] |
| A10 | **El túnel rápido cambia de origen y deja huérfana la cola** | IndexedDB y el service worker son por origen; lo pendiente queda bajo la dirección vieja. | `obsex_pc.py:47,115`; `docs/ESTADO.md:73` [V]; pérdida [D] |
| A11 | **El micrófono sigue grabando oculto** al tocar "Prefiero escribir" durante una grabación; el audio se envía a ElevenLabs. | `static/app.js:570`; `static/index.html:47` [V, código; medido por el área de diseño] |
| A12 | **No hay aviso de peligro sin señal** | "Avisar ya" depende de la ficha del servidor. Riesgo de leer "no salió Avisar ya" como "no es urgente". | `static/app.js:381-389` [V] |
| A13 | **Con ingreso configurado no se puede registrar sin entrar** (regla 4) | Ya planificado en 1.7; el servidor no exige sesión, el bloqueo es de la interfaz. | `static/acceso.js:103-112`, `:147-148`; `static/app.js:584` [V] |

### Media

| # | Qué | Evidencia |
|---|---|---|
| M1 | Inyección de fórmulas en el CSV (S11) | `app/main.py:746-753` [V] |
| M2 | Errores transitorios invisibles: con 500 la tarjeta dice "Guardado" y el chip "Conectado"; respuesta a la repregunta en error mostrada como pendiente | `static/app.js:274`, `:366`, `:370` [V] |
| M3 | Respuesta a la repregunta no idempotente bajo carrera (`resp_id` sin uso; control y UPDATE separados); mismo id con otro contenido se trata como duplicado sin aviso | `app/main.py:411`, `:421-437` [V] |
| M4 | Reintentos de IA sin distinguir error (401 igual que 429), sin `Retry-After`, sin modelo alternativo (1.1) | `app/ia.py:315-319` [V] |
| M5 | La bandeja lee toda la base cada 4 s: 5.000 observaciones ≈ 199 ms y 2,5 MiB por pedido | `app/main.py:589-602`; `static/revisor.js:333` [V código; medición del área de pruebas] |
| M6 | Informe público del QR sin `modo` por ítem: fichas simuladas viejas se verían reales (regla 1) | `app/main.py:559-560`; `static/app.js:523-527` [D] |
| M7 | Confianza por campo binaria; `faltantes` mezcla nombres de campo y datos libres | `prompts/esquema_respuesta.json:70-79`; `app/ia.py:346` [V] |
| M8 | Reglas simuladas con falsos negativos ("fuga de gas y gente trabajando" no da urgente; "no hay olor a gas" sí) | `app/ia.py:173-185`, `:242` [V, corrido] |
| M9 | Migraciones sin versión ni copia previa: no hay camino seguro a tablas nuevas | `app/db.py:83-93` [V] |
| M10 | Sesiones y bloqueos en memoria; `cf-connecting-ip` confiado sin condición (S8); CORS `*` | `app/acceso.py:27-28`; `app/main.py:44-45`, `:444-445` [V] |
| M11 | Cuota y desalojo del celular: `persist()` ignorado, sin `estimate()`, blobs enviados quedan para siempre | `static/app.js:596`, `:414` [V] |
| M12 | Service worker red primero sin tiempo límite; IndexedDB sin `onblocked`/`onversionchange` | `static/sw.js:22-29`; `static/app.js:40-48` [V] |
| M13 | Objetivos de toque bajo 56 px (casi todos); contraste dependiente de la foto de fondo; sin tema claro | `static/estilos.css:104-106`, `:427-430` [V, medido] |
| M14 | Orquestador de pruebas puede tomar por propio un servidor ajeno en el mismo puerto; puertos fijos 8111/8112/8961 | `tests/__main__.py:127-139`, `:207-221`; `tests/prueba_modelo_sin_forzar.py:15` [V; carrera D] |
| M15 | La CI no es la suite: no corre `prueba_ia_simulada`, no usa el orquestador ni Windows | `.github/workflows/pruebas.yml:12`, `:34-85` [V] |
| M16 | Acoplamiento: un archivo de 891 líneas mezcla API, proceso de IA, sesión, PC y estáticos; ADR 0008 (Propuesta) congela funciones grandes ahí | `app/main.py` [V] |

### Baja

`prefers-reduced-motion` no detiene el latido (`static/estilos.css:96` vs `:397`); "Peligro inmediato." del revisor a 3,59:1
con estilo en línea (`static/revisor.js:242`, paso 7 de diseño sin hacer); `#red` sin `aria-live` (`static/index.html:17`);
196 colores literales y cuatro `:root` en `static/estilos.css` (regla 11); `validar.py` acepta tipos desconocidos
(`app/validar.py:20`); `a_mano` sin texto queda con `modo='simulado'` en modo real (`app/main.py:212-214`); ficha pública por id
(`app/main.py:399-407`); `creado_cliente` sin validar (`:364`); esperas fijas en pruebas (`tests/prueba_llamadas_externas.py:103`).

### Riesgo de pérdida de datos sin señal, resumido

Pierde o esconde un registro: A1 (invisible en la bandeja), A2 (no sale), A3 (borrado), A4 (rechazado), A10 (huérfano),
M11 (desalojo en iOS [D]). Pierde historia: A5, A8. **Ninguno pierde el crudo ya guardado en el servidor** (audio, foto y
texto se escriben antes de procesar, `app/main.py:345-365`).

### Correcciones al trabajo previo [V]

- Las citas de `app/main.py` en `plataforma-y-seguridad.md`, `arquitectura.md`, ADR 0002 y 0003 y el plan se corrieron 40 a 60
  líneas (S5 está en `:662`, no `:605`; el borrado de la repregunta en `:292`, no `:251`; S11 en `:725-756`).
  `static/revisor.js:251` y `:264-265` son hoy `:310` y `:324-325`. ADR 0003 cita `static/app.js:215-231` (hoy `:234-251`).
- ADR 0008 y el punto 0.9 dicen 795 líneas y 186 chequeos: hoy son **891** y **286**. ADR 0007 menciona `--todas`, que no existe.
- La decisión 13 cita `app/ia.py:303-323`: hoy `observacion_manual` está en `:329-349`.
- `plataforma-y-seguridad.md:152` (S13) propone `frame-ancestors 'none'`: rompería la aplicación de PC, que muestra la bandeja
  en un `<iframe>` del mismo origen (`static/pc.html:29`). Tiene que ser `'self'`.
- ADR 0003 afirma que "la persona ve el estado de cada envío" (`:25`): parcial, ver M2.
- Estado de la Etapa 0 hoy: hechos 0.1, 0.3b, 0.8 (menos el paso 7) y la mitad de 0.9 (orquestador y falsos en Python; falta la
  CI). Abiertos: 0.2 (no hay `VERSION`), 0.3 (con claves reales, `docs/ESTADO.md:58`), 0.4, 0.5, 0.6, 0.7, 0.10 y 0.11.

---

## 3. Brechas contra el pedido enterprise

### 2.1 Pipeline de IA multimodal y asistencia

| Punto | Estado | Nota |
|---|---|---|
| Foto cruzada con el relato | Parcial | Viaja a Claude (`app/ia.py:124-126`, `:305-308`) sin consigna por familia ni campo propio; no queda si el modelo la vio |
| EPP, derrames, fugas, obstrucciones, señalización, altura, corrosión | No existe | Solo la regla genérica 6 del prompt |
| OCR de placas | No existe | |
| Clasificación por tipo de peligro | Parcial | Enum de 11 valores (`esquema_respuesta.json:43-57`); faltan ergonómico y ambiental |
| Acto vs condición | No existe | |
| Matriz P×S con justificación editable | No existe | Prioridad de 3 niveles con criterios de ejemplo (`sistema_estructurar.md:17-23`) |
| Peligro inminente en servidor / sin señal | Existe / No existe | |
| Aclaraciones con chips o audio corto | Parcial | Repregunta del modelo por texto o audio, solo con red |
| Validación de esquema | Existe (subconjunto) | Sin minimum, maximum, pattern, minItems, const |
| Ruido industrial | No existe | Planificado como 1.10 |
| Confianza por campo | Parcial | Dicho vs deducido, binario |
| Respaldo de voz y modelo sin perder el crudo | Parcial | Crudo a salvo; registro puede colgarse (A1); sin modelo alternativo |
| Protección contra inyección | Parcial | Solo el prompt (A9) |
| Evaluación de regresión con falsos | Parcial | ~84 chequeos de forma, sin casos de comportamiento |

### 2.2 Gestión HSE, CAPA, turno, activos, analítica, auditoría y roles

| Punto | Estado | Nota |
|---|---|---|
| CAPA (responsable, vencimiento, escalamiento, evidencia, verificación) | No existe | Solo "resolver/reabrir" sin autor (`app/main.py:645-650`); 1.3 define un mínimo |
| Nada se cierra solo | Existe | Pero sin prueba de quién cerró |
| Traspaso de turno | No existe | Especificado en `HOJA_DE_RUTA.md` §1 |
| Activos: historial, estado, recurrencia 30 días | Parcial | Informe del QR (`app/main.py:537-562`); recurrencia es 1.11 |
| Etiquetas QR imprimibles | Existe, básico | `static/equipos.js:20-58` |
| Analítica (cierre a tiempo, MTTR, mapa de calor, tendencias, con N y sin simulados) | No existe | Solo conteos en `/api/estado` |
| Audit trail inmutable | No existe | Solo `datos_ia`/`datos_final`, con pérdidas (A5, A8) |
| Exportes CSV / HTML-PDF / XLSX / por fechas | Existe / Parcial / No / No | CSV con S11 abierta |
| RBAC de cuatro roles | No existe | Dos roles y una contraseña |
| Migraciones numeradas y reversibles | No existe | Numeradas planificadas en 0.10 |

### 3 Sin señal primero, sincronización y seguridad

| Punto | Estado | Nota |
|---|---|---|
| Persistencia local de audio y foto | Existe | Audio ~122 kbps sin control |
| Foto comprimida | Parcial | 1280 px JPEG 0,8; si falla va cruda (A4) |
| Metadatos (versión, dispositivo, hash, tamaño, ubicación) | Parcial | Ubicación sin decisión escrita |
| Reintentos exponenciales por ítem | No existe | Fijo ~9 s y bloqueo de cabeza (A2) |
| Idempotencia ante respuesta perdida / corte de subida | Existe / Deducido | Sin hash |
| Conflictos | No existe | A5, M3 |
| Estados Guardado / Subiendo / Sincronizado / Requiere atención | Parcial | Falta "requiere atención" (M2) |
| Cuota y desalojo (iOS) | No existe | M11 |
| Service worker y actualización | Parcial | M12 |
| Credencial de dispositivo y límites | No existe | S7, plan 1.5 |
| Cifrado en reposo | No existe | BitLocker propuesto en 1.6 |
| Difuminado de rostros | No existe | |
| Cabeceras (CSP), CORS cerrado | No existe | Solo `nosniff` en audio y foto |

### 4 Diseño UI/UX de campo y escritorio

| Punto | Estado | Nota |
|---|---|---|
| Una mano, guantes (56 px) | Parcial | Solo Grabar y un botón superan 56 px |
| Menos de 20 s | Parcial | Por voz sí (3 toques + relato); por texto no |
| Alto contraste al sol / oscuro nocturno | No existe / Parcial | Decisión 5 sin tomar |
| Grabar con onda y temporizador | Parcial | Temporizador sí; sin onda ni aviso del límite de 90 s |
| Marcar sobre la foto | No existe | |
| QR dentro de la app | No existe | Se usa la cámara del sistema |
| Microinteracciones y confirmación persistente | Parcial | Aviso de 3,2 s |
| Triaje: detalle partido, foto ampliable, historial del equipo, atajos | Parcial / No | Ficha editable existe |
| Pedir aclaración (humana) | No existe | Solo la repregunta de la IA |
| Filtros combinables, Kanban, Analítica | No existe | Tres pestañas excluyentes |

### 5 Testing, calidad, performance y accesibilidad

| Punto | Estado | Nota |
|---|---|---|
| Unitarias sin servidor | Parcial | Solo `prueba_ia_simulada.py` |
| Matriz de permisos | Parcial | 401 en 4 de 10 rutas protegidas |
| Caos: modo avión, recarga, repetidos | Existe | |
| Caos: corte a mitad, intermitencia, 5xx/429, portal cautivo, concurrencia | No existe | |
| IA: timeout, no JSON, 429, STT vacío | No existe | Y fallan (A1) |
| E2E completo con cierre | No existe | Falta la función de cierre |
| Presupuestos de peso y volumen | No existe | Medido a mano hoy |
| Accesibilidad automatizada | No existe | 1 contraste bajo y objetivos chicos medidos |
| CI Linux + Windows con el orquestador | Parcial | ADR 0007 en Propuesta |

---

## 4. Choques con las reglas del proyecto y cómo se resuelven

| Parte del pedido | Regla | Resolución propuesta |
|---|---|---|
| Matriz de riesgo "de la operadora" | 3 (no inventar) | `prompts/matriz_riesgo.json` rotulada "ejemplo del equipo" en pantalla hasta tener la del cliente (decisión 15). P y S admiten null y van a faltantes; el nivel lo calcula el código, no el modelo. |
| Análisis de foto y OCR | 3 | Lista aparte `hallazgos_foto` con origen "foto" y claridad; la foto no completa lugar ni equipo salvo coincidencia exacta con `equipos`, y aun así como "deducido". La foto puede proponer subir la prioridad, nunca bajarla. |
| Detección de peligro inminente | 5 y 2 | Reglas locales que solo **suman** "Avisá por radio ya"; nunca muestran "sin peligro"; el cartel fijo se queda. En el servidor, "piso de urgencia" que avisa al revisor sin cambiar el valor del modelo. |
| Escalamiento automático, aprobación final, vencimientos | 2 | El escalamiento solo avisa; nunca reasigna, cierra ni aprueba. Quien cierra no verifica. El nivel que fija el plazo lo elige una persona al crear la acción (las fichas "a mano" traen "media" puesta por código, `app/ia.py:344`). |
| Resumen de turno con IA | 1, 2, 3, 9 | Base determinística desde la base; el texto de IA es borrador opcional, rotulado con modo y modelo, que cita ids y confirma una persona; usa el camino con respaldo de `tool_choice`. |
| Analítica | 1 y "no hacer" 9 de `producto.md` | Por defecto solo `modo='real'`, cada número con su N; ningún eje por persona. |
| "Plataforma industrial" | "No hacer" 8 de `producto.md` (no suite EHS) | CAPA solo para acciones que nacen de una observación de ObseX; sin módulos de incidentes, capacitación ni ambiente. Decide el dueño. |
| RBAC, credencial de dispositivo, límites | 4 | Capturar y enviar siguen sin sesión. Sin credencial: 202 en cuarentena (sin IA, decide una persona), nunca rechazo. El celular nunca borra lo que el servidor no confirmó. |
| Aclaraciones y chips | 4 | Siempre opcionales; no frenan el envío. |
| Clasificar "acto" | `producto.md:283` (no apuntar al trabajador) | `acto_o_condicion` sin nombres ni rankings por persona. |
| Zod, jsonschema, OpenCV, Tesseract, MediaPipe, PDF/Excel, Web Push, colas, PostgreSQL, SQLCipher, bibliotecas de gráficos o de QR, axe-core, pytest | 8 | Cada una tiene opción sin dependencias en `roadmap.md`, sección "Decisiones técnicas concretas". Zod no aplica (es JavaScript con compilación). pytest y axe-core serían solo de desarrollo. |
| Tablas y columnas nuevas | ADR 0008 (Propuesta) | Nacen en `app/bd/`, `app/servicios/`, `app/rutas/` después de 0.10; los arreglos de falla pueden ir antes en `app/main.py`. Excepción solo por decisión 16 (demostración con fecha). |
| `frame-ancestors 'none'` | Funcionamiento de la PC | `'self'`. |
| Mocks del LLM | 1 | Con un falso y clave falsa la app se declara "real": nada de esas corridas se muestra fuera de las pruebas. |
| Datos de prueba | 7 | Equipos `P-1xx`, relatos y correos `@obsex.demo` inventados. |

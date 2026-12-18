# Propuestas: índice y plan unificado

Fecha: 10/12/2026. Rama: `equipo-y-propuestas`. Base: ObseX 2.4.1 (commit `b06a3ed`).

**Nada de esta carpeta está aprobado.** Son propuestas de los agentes del equipo para que las tres personas decidan. Lo que
se acepte se registra en `docs/decisiones/`; hasta entonces mandan `CLAUDE.md`, `docs/ESTADO.md` y `docs/HOJA_DE_RUTA.md`.

En todos los documentos se separa lo **verificado** (archivo y línea, captura o prueba local en modo de prueba) de la
**investigación** (fuente con URL) y de la **opinión**. Nadie llamó a ElevenLabs ni a la API de Claude, nadie leyó `.env` y
nadie corrió `tests/prueba_claves.py`.

---

## 1. Índice

| Documento | Área | Qué tiene |
|---|---|---|
| [plataforma-y-seguridad.md](plataforma-y-seguridad.md) | seguridad-datos y plataforma-entrega | **Una falla crítica reproducida** (sección 0), 17 hallazgos de seguridad, qué falta para vender, cumplimiento (Ley 25.326, ISO 45001 y 27001), cuatro opciones de despliegue, operación y plan en etapas. |
| [arquitectura.md](arquitectura.md) | arquitectura | Diagnóstico del código, estructura objetivo de `app/` y `static/`, pruebas con un solo punto de entrada, plan de 15 pull requests. |
| [../decisiones/](../decisiones/README.md) | arquitectura | Formato de registro de decisiones y ADR 0001 a 0003 (reglas vigentes de `CLAUDE.md`). |
| [producto.md](producto.md) | producto-docs | Propuesta de valor, quién usa, paga y decide; competencia con fuentes; unidad de cobro; piloto de 8 semanas con métricas; funcionalidades Ahora, Próximo y Después. |
| [diseno.md](diseno.md) | diseno-ux | Seis errores visibles con su causa, sistema de diseño en dos capas con contrastes calculados, tema claro para campo, marca, componentes y plan en 23 pasos. |
| [diseno/guia-visual.html](diseno/guia-visual.html) | diseno-ux | Guía visual navegable sin internet; capturas en `diseno/guia-*.png` y evidencia de hoy en `diseno/actual/`. |
| [equipo-y-proceso.md](equipo-y-proceso.md) | proceso (arquitectura) | Organigrama de 3 personas y 8 agentes, dueño de cada archivo, worktrees, flujo de pull request, versionado y ritual semanal. |
| [../CONTRIBUIR.md](../CONTRIBUIR.md) y [plantilla de PR](../../.github/pull_request_template.md) | proceso | Cómo preparar el entorno y correr las pruebas en Linux y Windows, ramas, commits y pull requests. |
| [enterprise/diagnostico.md](enterprise/diagnostico.md) y [enterprise/roadmap.md](enterprise/roadmap.md) | arquitectura (con las cinco áreas) | Fase 1 del salto a plataforma industrial: diagnóstico verificado al commit `ffe9a2e` (riesgos de pérdida de datos, seguridad, brechas por fase, choques con las reglas) y plan por hitos en sprints de 2 semanas, integrado con las Etapas 0 a 3. |
| [../investigacion/](../investigacion/README.md) | investigación (aprobada por el dueño el 10/12/2026) | Cómo llevar el producto a operadoras, plantas y yacimientos de Vaca Muerta: campo, instalación, integración, comercial, legal y seguridad, con 32 cambios priorizados. Dónde quedó cada cambio: tabla de [enterprise/roadmap.md](enterprise/roadmap.md); herramientas nuevas: [ADR 0011](../decisiones/0011-herramientas-de-entrega-y-de-integracion.md). |
| [../producto/](../producto/historias.md) | producto-docs | Especificación de qué tiene que lograr cada persona: 42 historias con criterios Dado/Cuando/Entonces, trazabilidad historia → hito → contrato o ADR → prueba, propuesta de nombres de los estados de la cola (decisión 4 del dueño) y glosario. Sin aprobar. |
| [`.claude/agents/`](../../.claude/agents/) | proceso | Un archivo por agente: misión, archivos propios, reglas, pruebas y entregables. Se abren con `claude --agent <rol>`. |

### Contradicciones entre documentos que se resolvieron en esta revisión

- **Orden.** Arquitectura dejaba los cambios de comportamiento (revisor desde la sesión, retomar pendientes, PIN fuera de la
  URL) para después de reorganizar el código; seguridad los ponía como urgentes. Quedan en la Etapa 0, sobre el `app/main.py`
  actual, después de la falla crítica y antes de partir el archivo (`arquitectura.md`, sección 4, con el ajuste anotado).
- **Fuente de la versión.** Arquitectura proponía `app/version.py`; proceso y seguridad, un archivo `VERSION`. Queda el archivo
  `VERSION` en la raíz, porque también lo tiene que leer `fuentes_lanzador/construir.sh`. Lo hace plataforma-entrega.
- **Número del service worker.** Seguridad proponía derivarlo de la versión; proceso y la regla 12 lo dejan independiente. Queda
  independiente; derivarlo es una opción para más adelante.
- **CSS.** Arquitectura proponía una carpeta `static/css/`; diseño rehace `static/estilos.css` en el lugar. Queda en el lugar.
- **Interfaz en módulos y diseño.** El paso 12 de arquitectura (módulos del navegador) va después de la fase 0 de diseño y antes
  de su fase 4, para no mover dos veces los mismos archivos.
- **Revisor desde la sesión.** Aparecía en arquitectura (paso 9), seguridad (S5), producto y diseño (paso 22). Es un solo
  trabajo: el servidor lo hace seguridad-datos en la Etapa 0; diseño solo saca el campo libre de la pantalla.
- **Versiones de la ficha (producto) y auditoría (seguridad).** Se diseñan juntas y necesitan migraciones numeradas.
- **Primeros pasos de los agentes.** `.claude/agents/arquitectura.md` empezaba por partir `app/main.py` y
  `plataforma-entrega.md` por la versión; los dos tocaban `app/main.py` al mismo tiempo que la corrección crítica. Se cambiaron
  (sección 4 de este documento).
- **Dueño de `docs/propuestas/diseno/`.** No figuraba en la tabla de dueños: queda con diseno-ux mientras sea propuesta.
- **Prioridad de `docs/HOJA_DE_RUTA.md`.** Dice que antes de cualquier mejora se cierre el Pendiente 1 de `docs/ESTADO.md`
  (confirmar la ficha con claves reales). Se mantiene, pero la corrección de seguridad no espera: el Pendiente 1 lo hace una
  persona con claves y corre en paralelo.
- **`AGENTS.md`.** Un agente lo había creado como copia de `CLAUDE.md`; se borró para no mantener dos copias: la fuente única es `CLAUDE.md`.

---

## 2. Plan unificado en etapas

Esfuerzo como en `producto.md`: **S** (días), **M** (1 a 3 semanas), **L** (más de un mes) para el equipo actual. Son
estimaciones, no compromisos. "Área" es el agente dueño según `equipo-y-proceso.md`, sección 3; aprueba siempre una persona.

### Etapa 0: orden y base (2 a 3 semanas)

| # | Qué | Área | Esf. | Hecho cuando |
|---|---|---|---|---|
| 0.1 | **Falla crítica S1 y S2:** nombre y tipo de la foto con datos del cliente (`app/main.py:310-312`); en Windows se escribe fuera de `datos/`. Tipo por los primeros bytes, lista fija, `nosniff`. | seguridad-datos (revisa backend-ia) | S | Un envío con `Content-Type` `image/..\..\x` responde y guarda `{id}.jpg`, `.png` o `.webp` según los bytes; la prueba de API verifica el nombre guardado en la base. |
| 0.2 | Archivo `VERSION`, `CHANGELOG.md` y **publicar 2.4.2** con aviso a quien tenga 2.4.x con el túnel abierto. | plataforma-entrega y producto-docs | S | `VERSION`, `/api/estado` y `lanzador.rc` dicen lo mismo; CHANGELOG con la entrada de Seguridad; paquete probado a mano en Windows. La publicación la ordena una persona. |
| 0.3 | Confirmar la ficha de Claude con claves reales (Pendiente 1 de `docs/ESTADO.md`). | una persona del equipo (no un agente) | S | Resultado y tiempo anotados en `docs/ESTADO.md`. |
| 0.3b | **Reintentar** los registros que quedaron "a mano" por una falla del servicio (adelantado desde la Etapa 1 por pedido del equipo: va junto con 0.3). Toca `app/main.py`: empieza cuando se fusione 0.1. | backend-ia y frontend-campo | S | Botón en la bandeja; prueba contra el servidor simulado para la falla y la recuperación. |
| 0.4 | S5: el revisor sale de la sesión (`app/main.py:605`). | seguridad-datos; pantalla frontend-campo | S | Con sesión se guarda el correo de la sesión aunque el cuerpo diga otra cosa; prueba en `prueba_acceso.py`. |
| 0.5 | S10: retomar al arrancar lo que quedó en `recibido` o `procesando`. | backend-ia | S | Prueba que corta la instancia a mitad del procesamiento y al volver la ficha sale o pasa a "a mano" con motivo. |
| 0.6 | S3: límite de intentos al PIN y PIN fuera de la URL (audio, foto y CSV, `static/revisor.js:56,77,92,213,266`). | seguridad-datos y frontend-campo | S–M | `?pin=` rechazado; audio, foto y CSV siguen andando en la prueba de interfaz. |
| 0.7 | S6 (`iniciar.py` en `127.0.0.1` por defecto), S9 (`TrustedHostMiddleware`, que admita el túnel), S11 (fórmulas en el CSV). | plataforma-entrega, seguridad-datos, backend-ia | S | Un chequeo por cada uno. |
| 0.8 | Fase 0 de diseño: paso activo ilegible, barra de acciones transparente, detalle que no sigue al filtro, resumen cortado, peligro tapado por el ingreso, modo de prueba que ofrece voz, foco visible. | diseno-ux, frontend-campo, backend-ia | S | Capturas antes y después en modo de prueba con el rótulo visible; `prueba_navegador.py` verde. |
| 0.9 | Pruebas con un solo punto de entrada (`python -m tests`), falsos en Python, CI también en Windows si se decide. | calidad-pruebas y plataforma-entrega | M | Los 186 chequeos pasan igual en Linux y en una PC con Windows. |
| 0.10 | Partir `app/main.py` y `app/ia.py` (pasos 5 a 8 de arquitectura), con migraciones numeradas. | arquitectura y backend-ia | M | `main.py` de menos de 80 líneas, mismas rutas y mismos chequeos; una base 2.4.1 abre sin cambios. |
| 0.11 | Proceso: remoto, `CODEOWNERS`, `main` protegida, copia de referencia. Fase 1 de diseño (variables sin cambio visual). | personas; diseno-ux | S | Ningún cambio entra a `main` sin pull request, CI verde y aprobación de otra persona. |

### Etapa 1: lo que pide H02 y el piloto (4 a 8 semanas)

| # | Qué | Área | Esf. | Hecho cuando |
|---|---|---|---|---|
| 1.1 | Modelo alternativo automático si el principal falla (la otra mitad de "Reintentar" en `docs/HOJA_DE_RUTA.md`; el botón pasó a 0.3b). | backend-ia | S | Prueba contra el servidor simulado: el principal falla y el alternativo ordena la ficha, rotulada con el modelo que la hizo. |
| 1.2 | Versiones de la ficha (no perder la primera propuesta al responder la repregunta, `app/main.py:251`) y registro de auditoría de solo agregado. | backend-ia y seguridad-datos | M | Cada propuesta y cada cambio quedan con quién, cuándo, antes y después; migración sin romper datos. |
| 1.3 | Asignar el seguimiento y resumen de cambio de turno. | backend-ia y frontend-campo | M | Criterios de `docs/HOJA_DE_RUTA.md`, sección 1. |
| 1.4 | Indicadores del piloto, solo sobre `modo = 'real'` y con el N. | backend-ia, frontend-campo; define producto-docs | M | Las métricas de `producto.md`, sección 4, salen de la base sin estimar. |
| 1.5 | Usuarios con contraseña propia, sesiones en base, bloqueo persistente; credencial de dispositivo y límite de envíos sin exigir sesión viva. | seguridad-datos y frontend-campo | M | Pruebas de acceso actualizadas; la cola sin señal sigue andando sin sesión (regla 4). |
| 1.6 | Despliegue A: servicio de Windows, túnel con nombre y dominio propio, copias diarias con prueba de restauración. | plataforma-entrega | S–M | Un QR impreso sigue funcionando después de reiniciar; una restauración probada y anotada. |
| 1.7 | Fases 2 y 3 de diseño (semántica de color, tema campo, tamaños para guantes, marca) y "Registrar sin entrar". | diseno-ux y frontend-campo | M | Contrastes de `diseno.md` 3.2 medidos en la aplicación; probado al sol en un teléfono de gama baja. |
| 1.8 | Plan de prueba manual y prueba en campo (ruido, guantes, señal real, QR impreso). | calidad-pruebas | M | Resultado fechado en `docs/ESTADO.md`. |
| 1.9 | Acuerdo de datos tipo, texto para el trabajador, pedido de retención cero a los proveedores, consulta legal. | personas, con apoyo de seguridad-datos | — | Firmado antes de cargar datos reales de un cliente. |
| 1.11 | **Condiciones repetidas:** avisar en la bandeja y en el informe del equipo cuando el mismo equipo o lugar acumula observaciones abiertas. | backend-ia y frontend-campo | S–M | Umbral configurable; el aviso dice cuántas y desde cuándo; prueba de API. |
| 1.12 | **Aviso al supervisor** por prioridad alta (sin reemplazar la radio, regla 5) y **manos libres** (lee la pregunta que falta y acepta la respuesta hablada). Adelantado desde la Etapa 2 (antes 2.8) por pedido del equipo. | backend-ia y frontend-campo | M | La pantalla sigue diciendo que no reemplaza la radio; manos libres probado con guantes en la prueba de campo (1.8). |
| 1.10 | Diccionario de la planta y piloto de 8 semanas con línea de base. | backend-ia; producto-docs | M | Criterios de éxito firmados con el cliente antes de empezar. |

### Etapa 2: venta a la primera operadora (2 a 4 meses)

Si la decisión 3 elige empezar por un contratista, esta etapa se hace igual pero en otro orden: primero 2.3 y 2.4.

| # | Qué | Área | Esf. | Hecho cuando |
|---|---|---|---|---|
| 2.1 | Ingreso con la cuenta corporativa (OIDC: Entra ID, después Google). | seguridad-datos | M–L | Depende de la decisión 8; pruebas contra un proveedor simulado. |
| 2.2 | Roles ampliados, permisos por sitio, multi-sitio con una base por cliente. | backend-ia y seguridad-datos | L | Prueba que recorre la matriz rol por ruta; un revisor de un sitio no ve otro. |
| 2.3 | Despliegue en nube administrada (C) con `/api/salud`, registros rotados y monitoreo. | plataforma-entrega | M–L | Depende de la decisión 4. |
| 2.4 | Exporte para auditoría (PDF y CSV, con rótulo de simulado cuando corresponde). | backend-ia y frontend-campo | M | Por rango y sitio, con relato, propuesta, cambios, quién y cuándo. |
| 2.5 | Plantilla de la operadora y su matriz de riesgo. El equipo la quiere para el piloto: ver decisión 15. | backend-ia | L | Se cambia sin tocar código; todo campo nuevo admite "no dicho" (regla 3). |
| 2.6 | Retención y borrado configurables; paquete de seguridad para compradores (cuestionario tipo 27001, anexo 45001). | seguridad-datos y producto-docs | M | Documentos listos y borrado probado. |
| 2.7 | Releases automáticas, `.exe` firmado. Interfaz en módulos (pasos 12 y 13) y fase 4 de diseño. | plataforma-entrega; frontend-campo y diseno-ux | M | Release armada por el CI; `prueba_navegador.py` con recarga sin conexión verde. |
| 2.8 | (Pasó a 1.12.) | | | |

### Etapa 3: escala (6 meses o más, según clientes)

| # | Qué | Área | Esf. | Hecho cuando |
|---|---|---|---|---|
| 3.1 | Servidor en la planta del cliente (B) empaquetado. | plataforma-entrega | L | Instalación y actualización remota probadas en una red de prueba. |
| 3.2 | Evaluar PostgreSQL (alta disponibilidad) y voz a texto local (sin sacar audio del país). | arquitectura | M cada uno | ADR con costo, dependencias y alternativa. |
| 3.3 | Integración con permisos de trabajo y envío a la suite EHS del cliente. | backend-ia | L | Sin duplicar (mismo identificador); ObseX no abre ni cierra permisos. |
| 3.4 | Variantes de jerga e idioma, tendencias entre sitios, aplicación Android si la página no alcanza. | backend-ia, frontend-campo | M–L | Decididas con datos de campo, siempre con el N. |
| 3.5 | Certificación ISO 27001 si un contrato la exige. | personas y seguridad-datos | L | — |

---

## 3. Decisiones que tiene que tomar el equipo

Recomendación de los agentes y alternativa. Ninguna está tomada.

1. **Falla crítica.** Recomendación: corregirla ya en una 2.4.2 y avisar en forma directa a quien recibió un paquete 2.4.x.
   Alternativa: retirar la Release 2.4.x hasta tener la corrección.
2. **Organigrama y proceso.** Recomendación: aceptar `equipo-y-proceso.md` (Juani: arquitectura, backend-ia y seguridad;
   Santiago: diseño y frontend; Lautaro: producto, calidad y entrega), confirmar usuarios de GitHub, remoto y copia de
   referencia. Alternativa: rotar la supervisión por etapa.
3. **Primer cliente.** Recomendación: contratista mediano (ciclo más corto). Alternativa: operadora, con la Etapa 2 completa antes.
4. **Dónde corre.** Recomendación: A (PC mejorada) para el piloto, C (nube con una base por cliente) como producto, B (planta)
   a pedido. Alternativa: solo B, sin datos fuera del cliente pero con soporte caso por caso.
5. **Tema del celular.** Recomendación: claro de alto contraste con superficies sólidas, oscuro opcional. Alternativa: oscuro
   sólido sin foto ni vidrio.
6. **Marca y color.** Recomendación: petróleo y grafito; rojo solo para riesgo a personas; faltante y sin señal en neutro; sacar
   "Desafío H02" y el ingreso tipo Windows. Alternativa: naranja solo en el logo, nunca en botones ni en la barra de peligro.
7. **Sesión en el celular (regla 4).** Recomendación: "Registrar sin entrar", con el registro sin firma. Alternativa: pedir la
   sesión recién al enviar. Exigir sesión para capturar obligaría a cambiar la regla 4 por escrito.
8. **Excepción a la regla 8 para el ingreso corporativo.** Recomendación de seguridad: `PyJWT[crypto]` o `authlib` (suma
   `cryptography`), con ADR. Alternativa sin dependencias: pedir el perfil a `userinfo` del proveedor.
9. **Datos que salen del país.** Recomendación: pedir retención cero, firmar cláusulas modelo, consulta legal, ofrecer un modo
   "solo texto" y que el informe público del QR muestre solo conteos. Alternativa: consentimiento del trabajador (débil en lo laboral).
10. **Unidad de cobro.** Recomendación: por sitio con observadores ilimitados, después de medir el costo por registro en el
    piloto. Alternativa: por revisor con observadores ilimitados.
11. **Pruebas.** Recomendación: orquestador propio sin dependencias, CI también en `windows-latest` y el enganche de cinco
    líneas en `obsex_pc.py`. Alternativa: pytest como dependencia solo de desarrollo.
12. **Congelar funciones grandes en `app/main.py`** mientras se parte (0.10). Recomendación: sí; "Asignar seguimiento" y
    "Resumen de turno" nacen en la estructura nueva. Alternativa: hacerlas antes y moverlas después.
13. **Fichas "a mano" con relleno.** Hoy traen `urgente_ahora: false` y `prioridad_sugerida: "media"` aunque el relato diga
    otra cosa (`app/ia.py:303-323`, ADR 0002). Recomendación (opinión del director): mostrarlas arriba de la bandeja, rotuladas
    "sin ordenar", hasta que una persona las complete. Alternativa: dejar el orden actual con un aviso.
14. **Imágenes en el repositorio.** `docs/propuestas/diseno/actual/` y las capturas de la guía suman varios MB. Recomendación:
    conservarlas mientras dure la discusión y después moverlas a la Release o borrarlas.
15. **Campos de la operadora en el piloto.** La lista del equipo pone la plantilla configurable y la matriz de riesgo en
    el piloto; el plan la tenía en la Etapa 2 por su esfuerzo (L) y porque necesita la estructura nueva de `app/`.
    Recomendación: para el piloto, cargar a mano la plantilla y la matriz de ese cliente en `prompts/` (sin pantalla para
    editarla) y dejar la versión configurable para la Etapa 2. Alternativa: hacerla completa antes del piloto y correrlo después.
16. **"Se arman en horas" y la decisión 12.** Resumen de turno, asignar seguimiento e indicadores son chicos, pero la decisión
    12 propone que nazcan en la estructura nueva de `app/` y no en `app/main.py`. Recomendación: si hay una demostración o un
    piloto con fecha, hacerlos ya en `app/main.py` y moverlos después; si no, esperar al paso 0.10.

---

## 4. Qué puede arrancar ya cada agente sin pisarse

Cada primer paso es una rama `<rol>/<tema>` en su propio worktree, con su `OBSEX_DATOS` y su puerto. Ningún archivo se repite
entre estos ocho pasos. `CHANGELOG.md` lo crea producto-docs; hasta que se fusione, los demás dejan su entrada en la
descripción del pull request y producto-docs la pasa.

| Agente | Primer paso | Archivos que toca |
|---|---|---|
| seguridad-datos | Corregir S1 y S2 (0.1). Después, en otras ramas, S5 y S3. | `app/main.py` (guardado de archivos, alta del registro, servir audio y foto, middleware de cabeceras), `tests/prueba_api.py` |
| backend-ia | Cortar por palabra el resumen simulado (diseño, paso 4). Después, S10. | `app/ia.py`, `tests/prueba_ia_simulada.py` (nuevo, sin servidor) |
| frontend-campo | Diseño, pasos 3 y 6: vaciar el detalle cuando el filtro queda vacío; en modo de prueba, texto primero y sin "Responder con voz". | `static/revisor.js`, `static/app.js`, `static/index.html`, `tests/prueba_navegador.py` |
| diseno-ux | Diseño, pasos 1, 2, 5 y 8: paso activo, barra de acciones sólida, peligro por encima del ingreso, foco visible; y la clase de texto de riesgo para el paso 7. | `static/estilos.css` |
| calidad-pruebas | Orquestador `python -m tests` que corre los `prueba_*.py` de hoy sin cambiarlos, y plan de prueba manual. | `tests/__main__.py` (nuevo), `docs/PRUEBA_MANUAL.md` (nuevo) |
| plataforma-entrega | Falsos en Python y enganche en `obsex_pc.py` (paso 2). La versión única, después de que se fusione S1. | `tests/falsos/cloudflared.py`, `tests/falsos/navegador.py` (nuevos), `obsex_pc.py` |
| producto-docs | `CHANGELOG.md` con 2.4.1 y "Sin publicar". | `CHANGELOG.md` (nuevo) |
| arquitectura | Registrar como "Propuesta" las decisiones 2, 4, 8, 11 y 12 de la sección 3. | `docs/decisiones/0004-…` en adelante, `docs/decisiones/README.md` |

Lo que espera: todo otro cambio en `app/main.py` (va después de S1, de a uno), el paso 7 de diseño (necesita la clase de
diseno-ux), cambiar `.github/workflows/pruebas.yml` (cuando estén el orquestador y los falsos en Python) y partir `app/main.py`.

---

## 5. Lo que quedó sin verificar

- La explotación de S1 a través del servidor real la reprodujo el área de seguridad en una carpeta temporal; la revisión solo
  comprobó cómo resuelve la ruta Windows. S9 (*DNS rebinding*) no se reprodujo.
- Que `TrustedHostMiddleware` funcione con el túnel rápido: los pedidos pueden llegar con el `Host` de `trycloudflare.com`.
- No se comprobó si en Windows `.js` puede servirse como `text/plain` y romper los módulos del navegador.
- Los 186 chequeos se corrieron el 10/12/2026 en una PC con Windows 11 y Python 3.14, en modo de prueba, y pasaron todos.
  Para `prueba_acceso` y `prueba_escritorio` se usaron versiones `.cmd` del túnel y del navegador falsos, fuera del
  repositorio, porque los de `tests/falsos/` son de bash; eso es lo que resuelve el paso de plataforma-entrega.
- Precios y datos de mercado: de la web solo se abrieron algunas fuentes (Mitti y el anuncio de HSI Donesafe). Lo de retención
  cero de los proveedores, el tope de pedidos del túnel rápido y los costos de despliegue y de firma de código no se verificaron.
- Lectura al sol, guantes, iPhone y Android reales: los contrastes están calculados, no probados en campo. La recomendación de
  56 px para guantes se apoya en guías de práctica, no en una norma.
- Los esfuerzos (S, M, L) y las duraciones de cada etapa son estimaciones de los agentes, sin medir.

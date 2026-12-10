# Registro de decisiones de arquitectura

Acá se anotan las decisiones que dan forma al producto y que alguien, más adelante, va a querer entender o discutir.
El formato adapta el de Michael Nygard (contexto, decisión, consecuencias) y suma dos secciones propias:
**dónde se ve en el código** y **cómo se verifica**. La propuesta completa está en `docs/propuestas/arquitectura.md`, sección 5.

## Reglas

- Un archivo por decisión: `NNNN-titulo-en-minusculas.md`, numerado en orden.
- Estados: `Propuesta`, `Aceptada`, `Reemplazada por NNNN`, `Descartada`.
- Una decisión aceptada no se reescribe: si cambia, se escribe otra que la reemplaza y se marca la vieja.
- Se escribe un ADR cuando el cambio afecta a más de un módulo, suma o saca una dependencia, cambia el formato de los datos
  o una regla de `CLAUDE.md`, o cuando alguien va a preguntar "¿por qué está hecho así?".
- Cada afirmación sobre el código cita archivo y línea. Lo que no está verificado se dice.
- Una decisión en estado `Propuesta` lleva además **Opciones** (con costo, riesgo y dependencias), **Recomendación** en lugar de
  "Decisión" y **Qué la haría cambiar**. Solo una persona del equipo la pasa a `Aceptada` o `Descartada`; un agente nunca.
- La línea **Origen** dice de dónde sale la decisión (una regla de `CLAUDE.md`, una propuesta de `docs/propuestas/`).
- En español rioplatense, como el resto del proyecto.

## Índice

| N.º | Decisión | Estado |
|---|---|---|
| [0001](0001-pocas-dependencias.md) | Pocas dependencias y llamadas externas con la biblioteca estándar | Aceptada |
| [0002](0002-ia-propone-persona-decide.md) | La IA propone, decide una persona | Aceptada |
| [0003](0003-sin-senal-primero.md) | Sin señal primero | Aceptada |
| [0004](0004-organigrama-y-proceso.md) | Organigrama y proceso de trabajo: personas, agentes y dueños de archivos | Aceptada (10/12/2026) |
| [0005](0005-donde-corre-el-sistema.md) | Dónde corre el sistema: PC mejorada para el piloto, nube por cliente como producto | Aceptada (10/12/2026) |
| [0006](0006-excepcion-regla-8-ingreso-corporativo.md) | Ingreso con la cuenta corporativa (OIDC): ¿excepción a la regla 8? | Propuesta |
| [0007](0007-como-se-prueban-las-cosas.md) | Cómo se prueban las cosas: orquestador propio, CI también en Windows y falsos en Python | Aceptada (10/12/2026) |
| [0008](0008-congelar-funciones-grandes-en-main.md) | Congelar las funciones grandes en `app/main.py` mientras se parte | Aceptada (10/12/2026) |
| [0009](0009-estructura-de-app-por-modulos.md) | Estructura de `app/` por módulos: rutas, servicios y datos (con el mapa de `app/main.py` y el plan de H4) | Aceptada (10/12/2026) |
| [0010](0010-migraciones-numeradas-sqlite.md) | Migraciones numeradas en SQLite, con copia previa | Aceptada (10/12/2026) |
| [0011](0011-herramientas-de-entrega-y-de-integracion.md) | Herramientas de entrega y de integración: de construcción (instalador, SBOM) y de ejecución (servicio, contenedor, criptografía, IA local, SFTP, TWA) | Propuesta |
| [0012](0012-sincronizacion-sin-senal-e-idempotencia.md) | Sincronización sin señal e idempotencia: ids del cliente, metadatos y adjuntos separados, máquina de estados de la cola | Aceptada (10/12/2026) |
| [0013](0013-modelo-de-datos-extendido.md) | Modelo de datos extendido: sitio, usuarios, auditoría, sincronización, CAPA, traspaso y recurrencia; orden único de las migraciones de la Ola 2 | Aceptada (10/12/2026); el cambio de recurrencia por condición, aprobado por el dueño (10/12/2026) |
| [0014](0014-contrato-del-pipeline-de-ia.md) | Contrato del pipeline de IA: entrada, ficha v2, peligro inmediato, aclaraciones y respaldo | Aceptada (10/12/2026) |
| [0015](0015-api-versionada.md) | API versionada: `/api/v1`, convivencia con las rutas de hoy y contrato `obsex.observacion.v1` | Aceptada (10/12/2026) |
| [0016](0016-roles-permisos-y-aislamiento-por-sitio.md) | Roles, permisos y aislamiento por sitio (matriz de todas las rutas) | Aceptada (10/12/2026) |
| [0017](0017-auditoria-de-solo-agregado.md) | Auditoría de solo agregado, encadenada por hash, con verificación paso a paso | Aceptada (10/12/2026) |
| [0018](0018-evidencias-y-entradas.md) | Evidencias y entradas: URLs firmadas, límites, inyección y privacidad de la foto | Aceptada (10/12/2026) |
| [0019](0019-analisis-estatico-con-herramienta-externa.md) | Análisis estático de Python con una herramienta externa (ruff) solo en la integración continua | Aceptada (10/12/2026) |
| [0020](0020-agrupacion-de-reportes.md) | Agrupación de reportes de la misma condición: candidatos por reglas y FTS5, el modelo compara, una persona vincula; reportes y condiciones | Propuesta |
| [0021](0021-copiloto-preguntale-a-obsex.md) | Copiloto "Preguntale a ObseX": cuatro herramientas de consulta del servidor, cifras y citas verificadas, solo lectura | Propuesta |
| [0022](0022-patrones-y-sugerencia-de-capa.md) | Patrones de riesgo emergente calculados por el servidor y sugerencia de CAPA con casos previos citados | Propuesta |
| [0023](0023-seguridad-de-la-ia-sobre-el-historial.md) | Seguridad de la IA sobre el historial: sitio y rol de la sesión, inyección directa e indirecta, datos hacia Claude, topes y agrupación | Propuesta |
| [0024](0024-costo-y-latencia-de-la-ia.md) | Costo y latencia de la IA: un registro por pedido, precios configurables y tope diario por sitio | Propuesta |
| [0025](0025-capacidades-de-campo.md) | Capacidades de campo: estado crítico de equipo, observaciones positivas, ronda sin señal, reporte confidencial y plano | Propuesta (las decisiones de producto, aprobadas por el dueño el 10/12/2026) |
| [0026](0026-identidad-confidencial-y-estado-critico.md) | Identidad confidencial custodiada y revelada entre dos, estado crítico de equipo en el QR sin nombres, rondas, positivas y plano: controles de seguridad | Propuesta |
| [0027](0027-integraciones-y-avisos.md) | Integraciones y avisos: reglas de aviso sobre lo revisado, escalamiento que solo avisa, despachador con webhooks firmados e importación de equipos con planchas de QR | Propuesta (las once decisiones de producto, aprobadas por el dueño el 10/12/2026) |
| [0028](0028-seguridad-de-la-salida.md) | Seguridad de la salida: webhooks firmados, claves de integración, cliente contra SSRF, mensaje mínimo, avisos e importación de equipos | Propuesta |

0001 a 0003 registran reglas que ya rigen en `CLAUDE.md`; las redactó un agente y falta que una persona del equipo confirme
el texto (lo dice la línea "Origen" de cada una). 0004 a 0008 son las decisiones 2, 4, 8, 11 y 12 de
`docs/propuestas/README.md`, sección 3: el dueño aceptó 0004, 0005, 0007 y 0008 el 10/12/2026; 0006 sigue en discusión.
0009 y 0010 preparan el hito H4 de `docs/propuestas/enterprise/roadmap.md`.
0011 reúne las herramientas que la investigación de Vaca Muerta (`docs/investigacion/`) marca como excepción o como
herramienta nueva; se decide herramienta por herramienta.
0012 a 0015 son la Ola 1 del plan enterprise: fijan contratos y modelo de datos antes de que la Ola 2 toque código. Sus
JSON Schema y ejemplos están en `docs/contratos/` y se comprueban con `python docs/contratos/comprobar.py`.
0016 a 0018 son el diseño de seguridad de la Ola 1 (H6, H7, H8, H9 y H18); sus contratos y casos negativos están en
`docs/contratos/seguridad/`.
0023 fija los controles de seguridad de la IA proactiva (copiloto, agrupación, patrones y sugerencia de CAPA) sobre 0016 a
0018; el diseño funcional es de 0020 a 0022 (arquitectura).
0025 registra las siete decisiones del dueño sobre las capacidades de campo (estado crítico, positivas, ronda, confidencial y
plano) y propone cómo hacerlas: migraciones 0015 a 0019 en la tabla de 0013 (las de la IA proactiva pasan a 0020-0024), la
cola v2 del celular con la ronda y dónde caen las rutas en la partición de H4.
0026 fija los controles de seguridad y privacidad de la expansión de campo (reporte confidencial, estado crítico
en el QR, ronda, positivas y plano); el modelo de datos y los contratos funcionales son del 0025 (arquitectura).
0027 registra las once decisiones del dueño sobre integraciones y avisos y propone cómo hacerlas: el motor de reglas de
aviso (solo sobre lo revisado), el escalamiento que solo avisa, un despachador para la IA, los webhooks y los avisos, y la
importación de equipos con planchas de QR. Escribe el SQL de la 0010 (`avisos`) y la 0013 (`integracion_salida`), que
estaban reservadas sin SQL, y suma la 0026 (`importacion_equipos`). La firma, la protección contra SSRF, los secretos y la
matriz son del 0028 (seguridad-datos).
0028 fija los controles de seguridad de la salida hacia sistemas del cliente (firma de webhooks, claves de integración,
cliente contra SSRF, límites, qué puede salir, avisos e importación de equipos); el motor y sus contratos son del 0027
(arquitectura).

## Plantilla

```markdown
# NNNN. Título en una línea

- **Estado:** Propuesta | Aceptada | Reemplazada por NNNN | Descartada
- **Fecha:** DD/MM/AAAA
- **Quién decide:** el equipo (o la persona responsable del área)

## Contexto
Qué problema hay, qué restricciones, qué alternativas se consideraron. Hechos, no opiniones.

## Decisión
Qué se decidió, en presente y en voz activa ("Usamos…", "No permitimos…").

## Consecuencias
Qué se gana, qué se pierde, qué queda pendiente. Incluir las negativas.

## Dónde se ve en el código
Archivos y líneas donde la decisión se materializa.

## Cómo se verifica
Qué prueba automática o qué revisión manual muestra que se sigue cumpliendo.
```

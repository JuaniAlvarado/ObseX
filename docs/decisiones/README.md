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
| [0009](0009-estructura-de-app-por-modulos.md) | Estructura de `app/` por módulos: rutas, servicios y datos (con el mapa de `app/main.py` y el plan de H4) | Propuesta |
| [0010](0010-migraciones-numeradas-sqlite.md) | Migraciones numeradas en SQLite, con copia previa | Propuesta |
| [0011](0011-herramientas-de-entrega-y-de-integracion.md) | Herramientas de entrega y de integración: de construcción (instalador, SBOM) y de ejecución (servicio, contenedor, criptografía, IA local, SFTP, TWA) | Propuesta |
| [0012](0012-sincronizacion-sin-senal-e-idempotencia.md) | Sincronización sin señal e idempotencia: ids del cliente, metadatos y adjuntos separados, máquina de estados de la cola | Propuesta |
| [0013](0013-modelo-de-datos-extendido.md) | Modelo de datos extendido: sitio, sincronización, CAPA, traspaso y recurrencia, con sus migraciones | Propuesta |
| [0014](0014-contrato-del-pipeline-de-ia.md) | Contrato del pipeline de IA: entrada, ficha v2, peligro inmediato, aclaraciones y respaldo | Propuesta |
| [0015](0015-api-versionada.md) | API versionada: `/api/v1`, convivencia con las rutas de hoy y contrato `obsex.observacion.v1` | Propuesta |

0001 a 0003 registran reglas que ya rigen en `CLAUDE.md`; las redactó un agente y falta que una persona del equipo confirme
el texto (lo dice la línea "Origen" de cada una). 0004 a 0008 son las decisiones 2, 4, 8, 11 y 12 de
`docs/propuestas/README.md`, sección 3: el dueño aceptó 0004, 0005, 0007 y 0008 el 10/12/2026; 0006 sigue en discusión.
0009 y 0010 preparan el hito H4 de `docs/propuestas/enterprise/roadmap.md`.
0011 reúne las herramientas que la investigación de Vaca Muerta (`docs/investigacion/`) marca como excepción o como
herramienta nueva; se decide herramienta por herramienta.
0012 a 0015 son la Ola 1 del plan enterprise: fijan contratos y modelo de datos antes de que la Ola 2 toque código. Sus
JSON Schema y ejemplos están en `docs/contratos/` y se comprueban con `python docs/contratos/comprobar.py`.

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

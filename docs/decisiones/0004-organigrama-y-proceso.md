# 0004. Organigrama y proceso de trabajo: personas, agentes y dueños de archivos

- **Estado:** Aceptada (confirmada por el dueño del proyecto el 10/12/2026, al aprobar la Fase 1 del roadmap enterprise)
- **Fecha:** 10/12/2026
- **Quién decide:** las tres personas del equipo (Lautaro, Juani y Santiago), de acuerdo las tres, porque les asigna trabajo a cada una
- **Origen:** decisión 2 de `docs/propuestas/README.md`, sección 3; detalle en `docs/propuestas/equipo-y-proceso.md`

## Contexto

- El repositorio tiene tres commits: la importación de 2.4.1 (`b06a3ed`) y dos con las propuestas de los agentes. En `main`
  no hay remoto, ni `CODEOWNERS`, ni rama protegida (`docs/propuestas/equipo-y-proceso.md`, sección 1).
- `docs/ESTADO.md:12-13` deja abierto cuál es la copia de referencia del proyecto.
- Hay ocho agentes definidos en `.claude/agents/`, uno por área, que trabajan en paralelo en worktrees propios. Un agente
  puede pisar el trabajo de otro si dos tocan el mismo archivo; el lugar más probable es `app/main.py` (795 líneas, nueve
  secciones de áreas distintas marcadas con comentarios en las líneas 56, 139, 259, 392, 458, 515, 663, 722 y 782).
- La regla del producto "la IA propone, decide una persona" (ADR 0002) tiene su espejo en el desarrollo: un agente no
  aprueba ni fusiona. Pero alguien tiene que aprobar, y el equipo son tres personas con roles declarados en `README.md:169-173`
  (Backend, Analista de Datos, Diseñador Gráfico).
- **Lo que ya pasa y la propuesta no dice:** hoy una sesión "directora" de Claude Code abre las sesiones de cada agente y les
  pasa el trabajo (así se escribió este ADR). `equipo-y-proceso.md` (sección 5, "Pase de trabajo entre roles") dice que el pase
  entre roles lo hace una persona. Las dos cosas pueden convivir, pero hay que decirlo.

## Opciones

| Opción | Qué es | Costo | Riesgo | Depende de |
|---|---|---|---|---|
| **A. Aceptar `equipo-y-proceso.md` como está** | Juani supervisa arquitectura, backend-ia y seguridad-datos; Santiago, diseno-ux y frontend-campo; Lautaro, producto-docs, calidad-pruebas y plataforma-entrega (sección 2). Un dueño por archivo (sección 3), un worktree por agente (4), pull request con revisión del agente dueño y aprobación de **otra** persona (5), squash, versionado semántico y CHANGELOG (6 y 7), reunión semanal de 30 minutos (9). | Media hora por semana de las tres personas, más revisar pull requests. Configurar el remoto y `CODEOWNERS`: horas. | Cuello de botella: cada pull request espera a una de las otras dos personas. Juani concentra lo más delicado (`app/`, acceso y la estructura). | Usuarios de GitHub reales para `CODEOWNERS` (sección 3.2) y elegir la copia de referencia. |
| **B. Rotar la supervisión por etapa** | Igual que A, pero la asignación de agentes a personas cambia en cada etapa del plan (`docs/propuestas/README.md`, sección 2). | Igual que A, más el traspaso en cada cambio de etapa. | Nadie se vuelve experto en un área; en un equipo de tres, cada traspaso es un tercio del equipo aprendiendo algo nuevo. | Lo mismo que A. |
| **C. Una sola persona supervisa a todos los agentes** | Una persona da el trabajo a los ocho agentes; las otras dos solo aprueban. | Menos coordinación. | Esa persona es el único punto de paso; sin ella se frena todo. Las otras dos aprueban cosas que no siguieron. | Lo mismo que A. |

En las tres opciones vale lo que no se discute: ningún agente fusiona, publica, sube a un remoto, lee `.env` ni llama a los
servicios reales (`equipo-y-proceso.md`, sección 10).

## Recomendación

**A**, con tres agregados:

1. **Pase entre agentes.** Se permite que una sesión directora reparta trabajo a los agentes y reciba sus resúmenes, siempre que
   cada encargo quede escrito (en el pull request o en el issue) y que ninguna sesión apruebe, fusione ni marque "Aceptada" una
   decisión. Así la práctica de hoy queda dentro del proceso en vez de al costado.
2. **Desempate cuando la persona que debe aprobar está ausente** más de tres días: aprueba cualquiera de las otras dos que no
   haya dirigido el cambio. Evita que el pull request se pudra (la sección 9 ya pide revisar o cerrar los de más de tres días).
3. **Copia de referencia:** el primer paso de la Etapa 0.11 es elegirla, crear el remoto privado y proteger `main`. Hasta
   entonces, la copia de referencia es la carpeta donde vive este repositorio con historial y nadie trabaja en otra.

## Consecuencias

- **A favor:** cada archivo tiene un dueño y un revisor; dos agentes no tocan el mismo archivo a la vez sin acuerdo; las
  decisiones quedan escritas en `docs/decisiones/` y no en un chat.
- **En contra:** más pasos para un cambio chico (rama, pull request, dos revisiones). En un equipo de tres, la regla de "aprueba
  otra persona" puede frenar entregas urgentes; el agregado 2 lo alivia, pero no lo elimina.
- **Pendiente:** `CODEOWNERS` (necesita usuarios reales, no se inventan), sumar `.claude/worktrees/` a `.gitignore`
  (seguridad-datos), y el nombre de las ramas: el proceso pide `<rol>/<tema>` y las sesiones de la aplicación de escritorio crean
  `claude/<rol>-<tema>-<sufijo>`; hay que renombrarlas antes del pull request (`equipo-y-proceso.md`, sección 4, punto 2) o
  aceptar el otro formato.

## Qué la haría cambiar

- Que se sume una cuarta persona o que alguien deje el proyecto: la asignación se rehace.
- Que la revisión cruzada frene más de una semana un cambio de seguridad: revisar el agregado 2.
- Que dos agentes se pisen igual a pesar de la tabla de dueños: partir el archivo en disputa (ver ADR 0008) o pasar a trabajo en
  serie en esa área.

## Dónde se ve en el código

- `.claude/agents/*.md`: misión, archivos propios y archivos que no toca cada agente.
- `docs/propuestas/equipo-y-proceso.md`, secciones 2 a 9; `docs/CONTRIBUIR.md`; `.github/pull_request_template.md`.
- `CLAUDE.md`, sección "Equipo de agentes".

## Cómo se verifica

- Ningún commit llega a `main` sin pull request, integración continua verde y aprobación de una persona distinta de la que lo
  dirigió (se verifica con la protección de rama, cuando exista el remoto).
- En la reunión semanal: lista de pull requests abiertos más de tres días (debería estar vacía).

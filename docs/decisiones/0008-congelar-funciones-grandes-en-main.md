# 0008. Congelar las funciones grandes en `app/main.py` mientras se parte

- **Estado:** Aceptada (confirmada por el dueño del proyecto el 10/12/2026, al aprobar la Fase 1 del roadmap enterprise).
  **Cumplida:** el congelamiento se levantó al cerrar H4 (paso 9 del ADR 0009), con `app/main.py` en 75 líneas.
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo. Juani (supervisa arquitectura y backend-ia) y Lautaro (prioriza la hoja de ruta), según la
  propuesta de ADR 0004
- **Origen:** decisión 12 de `docs/propuestas/README.md`, sección 3; detalle en `docs/propuestas/arquitectura.md`, secciones 4 y 6

## Contexto

- `app/main.py` tiene 795 líneas con nueve áreas separadas solo por comentarios (líneas 56, 139, 259, 392, 458, 515, 663, 722 y
  782). El SQL está repartido por las rutas y el mismo `json.loads(...["datos_final"])` se repite en seis lugares
  (`arquitectura.md`, punto 2). Las migraciones son "si falta la columna, agregarla" (`app/db.py:86-90`), sin número de versión.
- El plan de migración parte el archivo en los pasos 5 a 8 (`arquitectura.md`, sección 4): `app/bd/` con migraciones numeradas,
  `app/ia/`, `app/servicios/` y `app/rutas/` con un `APIRouter` por área (ya incluido en FastAPI, sin dependencias nuevas). Son
  pasos **sin cambio de comportamiento**: mismas rutas, mismas respuestas, mismos 186 chequeos. Estimación de arquitectura, sin
  medir: una semana de una persona, en pull requests de menos de un día.
- Antes de partir van, sobre el archivo tal como está, la corrección crítica S1 y S2 y los cambios de seguridad S5, S10 y S3
  (ajuste del director en `arquitectura.md`, sección 4, y Etapa 0 del plan unificado). Y antes de eso, las pruebas con un solo
  punto de entrada (ADR 0007), que son la red de seguridad del movimiento.
- Las dos funciones siguientes de la hoja de ruta, **"Resumen de cambio de turno"** y **"Asignar el seguimiento"**
  (`docs/HOJA_DE_RUTA.md:8-16`), caen en `app/main.py`. La hoja de ruta las estima en horas cada una. "Asignar el seguimiento"
  además necesita columnas nuevas en la base, o sea otra migración a mano.

## Opciones

| Opción | Qué es | Costo | Riesgo | Depende de |
|---|---|---|---|---|
| **A. Congelar** | Mientras duren los pasos 5 a 8, en `app/main.py` solo entran: las correcciones de la Etapa 0 (0.1, 0.2, 0.4 a 0.7), arreglos de fallas y lo que mueve código del propio plan. Las funciones nuevas grandes nacen ya en `app/servicios/`, `app/bd/` y `app/rutas/`. | Las funciones de H02 esperan lo que tarde el corte (estimado: una semana de una persona, sin medir). | Si el corte se estira, la demora pega en lo que pide H02 y en el piloto. | ADR 0007 (pruebas) y que se cierren las correcciones de la Etapa 0. |
| **B. Hacerlas antes y moverlas después** | Se suman al archivo de hoy y el corte las mueve con el resto. | Horas por función ahora, según la hoja de ruta; más tiempo después, porque se mueve más código y hay una migración a mano más que el paso 5 tiene que reproducir. | Más conflictos entre agentes en `app/main.py`; dos agentes (backend-ia y frontend-campo, más seguridad-datos con la Etapa 0) en el mismo archivo. | Nada. |
| **C. Congelar solo las secciones que se mueven** | Se parte primero la sección del revisor (515-662) y lo nuevo nace ahí; el resto sigue abierto. | Menos espera para las funciones del revisor. | El orden de abajo hacia arriba del plan (datos, IA, servicios, rutas) se rompe: la ruta nueva no tiene `bd/` donde apoyarse y repite el SQL que se quiere sacar. | ADR 0007. |

## Recomendación

**A, con un plazo.** El congelamiento empieza cuando se fusione el orquestador de pruebas (ADR 0007) y termina cuando
`app/main.py` quede en menos de 80 líneas (hecho cuando del punto 0.10 del plan). Si a las **cuatro semanas** de empezar no
terminó, el equipo lo revisa en la reunión semanal y puede levantarlo.

Durante el congelamiento, lo que no toca `app/main.py` sigue: backend-ia y producto-docs pueden dejar escritos el diseño de
"Asignar el seguimiento" (campos, estados, migración numerada) y del "Resumen de turno"; diseno-ux y frontend-campo, las pantallas.
Así, cuando el corte termina, las dos funciones se escriben en días.

Qué cuenta como **función grande**: una ruta nueva, una tabla o columna nueva, o un cambio que toque más de una sección del
archivo. Un arreglo de una falla o un cambio de texto no.

## Consecuencias

- **A favor:** las funciones nuevas nacen con su capa de datos y sus migraciones numeradas; el corte se hace sobre un archivo
  quieto, con un solo dueño por paso; menos conflictos entre agentes.
- **En contra:** "Asignar el seguimiento" y "Resumen de turno", que son lo que pide H02 y lo que se ve en una demostración, se
  demoran. Si la demostración a un cliente se adelanta, esta decisión molesta.
- **Pendiente:** cuando se levante el congelamiento, actualizar la tabla de dueños (`docs/propuestas/equipo-y-proceso.md`,
  sección 3.1): cada módulo nuevo pasa a tener un solo dueño y `app/main.py` deja de ser de todos.

## Qué la haría cambiar

- Una demostración o un piloto con fecha que necesite esas funciones antes de que termine el corte: B solo para esa función, con
  su migración escrita de forma que el paso 5 la pueda reproducir.
- Que las pruebas con un solo punto de entrada (ADR 0007) se demoren: sin esa red, el corte es más riesgoso que sumar funciones.
- Que el equipo decida no partir `app/main.py` (rechazo de la estructura de `arquitectura.md`, sección 2): esta decisión pierde sentido.

## Dónde se ve en el código

- `app/main.py` (795 líneas; secciones en las líneas citadas arriba).
- `app/db.py:86-90`: migraciones a mano, que el paso 5 reemplaza por migraciones numeradas.
- `docs/HOJA_DE_RUTA.md:8-16`: las dos funciones que esperan.

## Cómo se verifica

- Durante el congelamiento, en cada pull request que toque `app/main.py`, la plantilla dice a qué punto de la Etapa 0 o a qué
  paso del plan corresponde; arquitectura lo revisa (es dueño del archivo mientras sea uno solo).
- Al terminar: `app/main.py` de menos de 80 líneas, mismas rutas y los mismos 186 chequeos en verde; una base 2.4.1 abre sin cambios.

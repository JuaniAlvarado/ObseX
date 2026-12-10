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
- En español rioplatense, como el resto del proyecto.

## Índice

| N.º | Decisión | Estado |
|---|---|---|
| [0001](0001-pocas-dependencias.md) | Pocas dependencias y llamadas externas con la biblioteca estándar | Aceptada |
| [0002](0002-ia-propone-persona-decide.md) | La IA propone, decide una persona | Aceptada |
| [0003](0003-sin-senal-primero.md) | Sin señal primero | Aceptada |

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

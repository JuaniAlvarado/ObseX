# Desafío H02 (HSE): registro de condiciones observadas en campo

Resumen de la ficha del desafío en la web de Vaca Muerta Build. No es una copia textual, salvo la pregunta.

- **Pregunta orientativa:** "¿Cómo puede una cuadrilla dejar una observación útil para HSE cuando hay poco tiempo o conectividad?"
- **Por qué importa:** si al registro le faltan la tarea, el lugar o el contexto, el turno siguiente puede no enterarse de una condición que sigue presente. Un reporte utilizable le permite a supervisión asignar el seguimiento.
- **Quién interviene:** la persona que observa la condición y el referente que revisa el reporte.
- **Qué observar en campo:** el referente necesita la tarea, el lugar y la condición para evaluar el seguimiento; un registro incompleto obliga a volver a consultar al turno.
- **Información por verificar:** un ejemplo ficticio de observación, los campos que usa la operación y las condiciones de conectividad.
- **Origen:** VeSHA, punto 7 del mapa de problemas de campo.

## Cómo responde ObseX a cada punto

| Lo que plantea el desafío | Lo que hace ObseX | Dónde está |
|---|---|---|
| Poco tiempo | Se cuenta con la voz, con un botón; foto opcional. | `static/app.js` |
| Poca conectividad | El registro queda en el celular y sale solo cuando vuelve la señal, una sola vez. | `static/app.js`, `static/sw.js` |
| Que no falten tarea, lugar y contexto | La ficha tiene esos campos; lo que no se dijo queda como faltante y el operador recibe una sola pregunta. | `prompts/`, `app/ia.py` |
| El turno siguiente | Lo aprobado y sin resolver queda en la bandeja y en el informe de cada equipo. Falta el resumen de cambio de turno. | `static/revisor.js`, `docs/HOJA_DE_RUTA.md` |
| Asignar el seguimiento | Hoy hay prioridad sugerida y estado "resuelta". Falta responsable y fecha. | `docs/HOJA_DE_RUTA.md` |
| Quien observa y quien revisa | Celular para quien observa, aplicación de PC para el referente, cada uno con su ingreso. | `static/index.html`, `static/pc.html` |
| Campos que usa la operación | Los del esquema son una propuesta del equipo; hay que ajustarlos con la operadora. | `prompts/esquema_respuesta.json` |
| Ejemplo ficticio | El relato de la bomba P-101; todos los datos de ejemplo son inventados y la pantalla lo dice. | `app/db.py` |

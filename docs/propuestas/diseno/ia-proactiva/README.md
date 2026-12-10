# IA proactiva · prototipos (Ola 1)

Fecha: 10/12/2026. Dueño: diseno-ux. **Propuesta sin aprobar.** Ninguna de estas cuatro capacidades existe en el código.

Cinco prototipos HTML estáticos, con datos inventados. Se abren con doble clic, sin red: empezar por [`index.html`](index.html).
`?tema=noche` los muestra en el tema noche. Toman los colores, las medidas y los componentes de `static/estilos.css` (H8b) y solo
suman las clases de [`ia.css`](ia.css); si cambia `estilos.css`, cambian con él.

| Prototipo | Historias | Qué muestra |
|---|---|---|
| [`a-sugerencia-agrupacion.html`](a-sugerencia-agrupacion.html) | HU-90, 91, 92 | La línea en la bandeja, los reportes lado a lado con la razón, Vincular o Descartar sugerencia, y desvincular con motivo |
| [`b-condicion-agrupada.html`](b-condicion-agrupada.html) | HU-90, 93, 94 | Una condición con 3 reportes: urgencia máxima, toda la evidencia, revisión por reporte y una sola lista de acciones |
| [`c-patrones.html`](c-patrones.html) | HU-110 a 113 | Los tres tipos de patrón con n, ventana, umbral "ejemplo" y fichas; descartar con motivo; sin datos suficientes |
| [`d-sugerencia-capa.html`](d-sugerencia-capa.html) | HU-100 a 102 | Contención y causa raíz con su antecedente, formulario sin nada preelegido, "Sin antecedentes en esta planta" y las fallas |
| [`e-preguntale.html`](e-preguntale.html) | HU-120 a 123 | Respuesta con citas y tabla del servidor, cita quitada, sin datos, peligro, personas, tope, apagado y sin IA externa |

## Criterios de diseño

1. **Lo que propone la IA no se ve como un dato:** borde punteado en petróleo, rótulo en palabras y "simulado" cuando corresponde.
2. **Nada se decide solo.** Todo control que vincula, crea o descarta es un botón que aprieta una persona, de a un ítem. No hay
   "vincular todo", "aprobar todo" ni "fusionar".
3. **Vincular y Descartar pesan igual.** Unir mal esconde una condición, así que ninguno va resaltado.
4. **"Descartar sugerencia", no "Descartar":** en la bandeja "Descartar" ya descarta un reporte.
5. **"Usar este texto" solo copia.** La acción se crea al guardar el formulario, con nivel y responsable elegidos a mano.
6. **El rojo, solo para riesgo a personas.** Citas quitadas, fallas, topes y "apagado" son avisos neutros.
7. **Sin personas:** ningún nombre de quien reportó o revisó en la condición, los patrones ni el copiloto.

## Verificación

```bash
python docs/propuestas/diseno/ia-proactiva/contraste.py   # contraste.md: pares en los dos temas y colores sueltos
python docs/propuestas/diseno/ia-proactiva/capturas.py    # capturas/ y capturas/verificacion.md
```

`capturas.py` también falla si aparece un `<form>`, un botón sin `type="button"`, algo preelegido, un botón en lote o un script
que no sea `tema.js`.

## Qué necesita frontend-campo

**Piezas.** diseno-ux pasa las clases de `ia.css` a `static/estilos.css` cuando se apruebe (todo menos el andamio `.cinta`,
`.escena` y `.nota-diseno`). frontend-campo arma el HTML con esas clases: `.propuesta`, `.rotulo-ia`, `.aviso-ia`, `.vacio-ia`,
`.abrir`, `.lado-a-lado`, `.reporte`, `.razones`, `.urgencia`, `.patron`, `.item-capa`, `.dos-col`, `.pregunta-fila`, `.tabla`.

**Comportamiento.**
- Pintar la respuesta del copiloto con `textContent`; los únicos enlaces son los de las citas verificadas (ADR 0023).
- Desvincular y descartar un patrón: botón apagado hasta que haya motivo. Crear acción: apagado hasta nivel y responsable.
- Los avisos de cifra o cita quitada van arriba de la respuesta.
- Después de vincular o descartar, el aviso queda en pantalla (no un toast que se va).

**Datos que los contratos todavía no dan** (pedido a arquitectura; sin esto la pantalla no se puede armar como está dibujada):

| Pantalla | Falta |
|---|---|
| a) razón de la sugerencia | `grupo.v1` trae `puntaje` y `motivo_sugerencia`, no las razones por separado (mismo QR, diferencia de horas, lugar, palabras en común) |
| c) y e) filas de fichas | `alerta_patron.miembros` y `copiloto.citas` traen solo ids: faltan equipo, fecha, resumen, prioridad y si está revisada |
| e) marcas [1] [2] en el texto | La respuesta no dice a qué parte del texto corresponde cada cita. Si no se agrega, quedan solo las filas de abajo |
| c) "Útil" y "No útil" | `alerta_patron.estado` es `nueva`, `vista`, `descartada` o `convertida` |

## Provisorio y contradicciones para resolver

Los ADR 0020 a 0022 no estaban fusionados: me basé en las historias y en `arquitectura/ia-proactiva-ola1` (commit `b4f59cf`).

| Tema | Dice una fuente | Dice otra | Dibujado |
|---|---|---|---|
| Nombre del interruptor del copiloto | `IA_COPILOTO` (ADR 0021) | `COPILOTO` (ADR 0023) | No se muestra el nombre |
| CAPA sin IA externa | Lista de casos (ADR 0022) | No disponible (ADR 0023) | No disponible (0023, fusionado) |
| Marcar un patrón | Útil, no útil, descartado (HU-111) | Vista, descartada, convertida (ADR 0022) | HU-111 |
| Nombre del panel | "Riesgo emergente" (ADR 0022) | "Patrones observados" (glosario) | Glosario |
| Pregunta sobre personas | "no analiza personas" (HU-123) | "no informa quién reporta ni quién revisa" (ADR 0023) | ADR 0023 |
| Rótulo de la respuesta | Texto fijo del contrato | "respuesta generada: verificá en las fichas" (pedido de la tarea) | Contrato, que dice las dos cosas |

## Pendiente

- Probar con una persona que revise: si "lado a lado" alcanza con más de 4 reportes en la misma condición.
- La barra de peligro queda desbalanceada en escritorio con `estilos.css` de hoy; `ia.css` la compensa en 821 px o más.
- Revisión de `.aviso-datos` (T5): usa solo tokens y llega a 56 px, pero `summary { display: flex }` **borra el triángulo**, así
  que parece una caja que no se abre. Arreglo: `display: list-item; line-height: var(--toque); list-style-position: inside` en vez
  de `display: flex; align-items: center`.

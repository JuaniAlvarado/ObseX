# Expansión de campo · prototipos (Ola 1)

Fecha: 10/12/2026. Dueño: diseno-ux. **Propuesta sin aprobar.** Nada de esto existe en el código.

Siete prototipos HTML estáticos con datos inventados. Se abren con doble clic, sin red: empezar por [`index.html`](index.html).
`?tema=noche` los muestra en el tema noche. Usan los tokens de `static/estilos.css`, el andamio de
[`../ia-proactiva/ia.css`](../ia-proactiva/ia.css) y las clases nuevas de [`campo.css`](campo.css).

| Prototipo | Historias | Qué muestra |
|---|---|---|
| [`a-ronda.html`](a-ronda.html) | HU-150 | Ronda libre: empezar, escanear, "Sin novedad" en un toque, novedad por voz, "No accesible", contador, sin señal y cierre |
| [`b-parte-de-ronda.html`](b-parte-de-ronda.html) | HU-151 | Ítems por secuencia, "Visto" de a uno, novedad pendiente y el ítem que todavía no llegó |
| [`c-estado-critico.html`](c-estado-critico.html) | HU-131 | Los tres estados en el QR, "Estado al …", sin estado y sin copia |
| [`d-buena-practica.html`](d-buena-practica.html) | HU-140, 141 | El chip en la captura, la bandeja, pasar a condición, propuesta de la IA y peligro en el relato |
| [`e-confidencial.html`](e-confidencial.html) | HU-160, 161 | La opción y su aviso, pocas personas, anónimo, lo que ve HSE y la revelación entre dos personas |
| [`f-plano.html`](f-plano.html) | HU-170 | Mapa de calor con críticas, capa de pendientes, "sin ubicar", tabla y sin plano |
| [`g-poner-levantar.html`](g-poner-levantar.html) | HU-130 | Poner y levantar un estado (supervisor o analista, con sesión), historial y rechazos |

## Criterios de diseño

1. **Las tres respuestas de un ítem pesan igual.** Resaltar "Sin novedad" invitaría a tocarlo sin mirar.
2. **La ronda es libre.** No hay equipos previstos; un hueco de la secuencia es "todavía no llegó", nunca "sin novedad".
3. **Un estado crítico se reconoce por palabra y forma** (octógono, triángulo, cuadrado), no solo por color. La falta de estado
   nunca se presenta como buena noticia: "No hay estados críticos cargados en ObseX para este equipo. Esto no indica que el equipo esté liberado." y la leyenda del contrato.
4. **Positivas:** estrella y filete verde, sin prioridad ni rojo. Si el relato cuenta un peligro, el aviso gana.
5. **Confidencial:** se elige por registro, nace apagado y se explica antes de grabar. Solo se ofrece si el servidor confirmó
   que la planta lo tiene.
6. **Mapa:** el color es cantidad, no riesgo; las críticas van con número. La tabla es su equivalente accesible.
7. **Nada decide solo:** pedir, aprobar, ubicar o guardar son botones que aprieta una persona, de a uno.

## Verificación

```bash
python docs/propuestas/diseno/campo/contraste.py   # contraste.md: pares en los dos temas y colores sueltos
python docs/propuestas/diseno/campo/capturas.py    # capturas/ y capturas/verificacion.md
```

`capturas.py` mide 56 px en las pantallas de celular en los dos anchos y 48 en las de bandeja a 1366, y falla si hay un
`<form>`, algo preelegido, un botón en lote (incluido "visto" de la ronda), un control de levantar fuera de `g-poner-levantar`, falta la leyenda del
contrato o aparece "liberado" o "habilitado" en las pantallas de ronda y de estado, o un nombre en el QR.

## Qué necesita frontend-campo

**Orden** (el aprobado): estado crítico y positivas; ronda; confidencial después del abogado; plano después del piloto.

**Piezas.** Cuando se apruebe, diseno-ux pasa a `static/estilos.css`: `.estado-eq`, `.estado-cab`, `.estado-leyenda`,
`.dato-de`, `.conmutador`, `.chip.positiva`, `.item.positiva`, `.opciones`, `.contador`, `.tramos`, `.puntos`, `.secuencia`,
`.conf` y las del plano. No van `.pantallas`, `.fono` ni `.vidrio` (andamio).

**Comportamiento** (rutas y campos: ADR 0025, `docs/contratos/estado_equipo.schema.json` y `ronda.schema.json`).
- Estado crítico: debajo del nombre del equipo, visible en las tres pestañas. Viaja en `GET /api/equipos` con `copia_en`; la
  pantalla muestra "Estado al {copia_en}" y "Puesto el {en}". La vista interna del revisor no lleva `copia_en`.
- Poner: `POST /api/equipos/{codigo}/estados`. Levantar: `POST /api/equipos/{codigo}/estados/{tipo}/levantar`. Historial:
  `GET /api/equipos/{codigo}/estados`. Solo con conexión; los controles no aparecen sin `supervisor_turno` o `analista_hse`.
- Ronda: libre, sin nada que descargar; cada ítem se guarda en el celular con su `secuencia`; cerrar no depende de la red.
- Parte: `POST /api/rondas/{ronda_id}/items/{item_id}/visto`, un botón por ítem `sin_novedad` o `no_accesible`.
- Botones apagados hasta que haya dato: guardar "No accesible", guardar la novedad, poner el estado, "Pasar a condición",
  pedir revelación, guardar ubicación.
- Conmutadores con `aria-pressed`, apagados al abrir.

## Contradicciones y provisorio

Alineado con `docs/propuestas/campo/alineacion-ola1.md` (643ac4b). Queda sin unificar:

| Tema | Dice una fuente | Dice otra | Dibujado |
|---|---|---|---|
| Leyenda del estado | Texto largo, fijo (ADR 0025 y 0026, los dos contratos) | | Resuelto en la alineación del 10/12/2026 |
| Sin estado vigente | "No hay estados críticos cargados… no indica que el equipo esté liberado." (ADR 0026, los dos contratos) | | Resuelto en la alineación del 10/12/2026 |
| Largo del texto | 200 (los dos contratos y el CHECK del ADR 0025) | | Resuelto en la alineación del 10/12/2026 |
| Sin señal y sin copia | Sin texto fijado | | "no se sabe si este equipo tiene un estado crítico" |
| Pendientes en el mapa | Capa aparte (decisión del dueño) | Las pendientes no entran (HU-170) | Capa apagada al abrir, que no suma |
| Confidencial | Aviso de la planta (pedido) | Se elige por registro (HU-160) | Aviso y elección por registro |

Propuestas de diseño que nadie decidió: la lista cerrada de motivos de "No accesible", la nota opcional al levantar (se
guarda en `texto` de la fila `levantado`), la vista previa antes de poner un estado y "Aprobar" para una positiva. Los plazos y
cortes (72 horas, 5 personas, tramos del mapa) son de ejemplo.

## No dibujado

- Cargar el plano. La ronda planificada no está: sería una decisión nueva.

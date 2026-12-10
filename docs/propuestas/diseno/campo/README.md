# Expansión de campo · prototipos (Ola 1)

Fecha: 10/12/2026. Dueño: diseno-ux. **Propuesta sin aprobar.** Nada de esto existe en el código.

Seis prototipos HTML estáticos con datos inventados. Se abren con doble clic, sin red: empezar por [`index.html`](index.html).
`?tema=noche` los muestra en el tema noche. Usan los tokens de `static/estilos.css`, el andamio de
[`../ia-proactiva/ia.css`](../ia-proactiva/ia.css) y las clases nuevas de [`campo.css`](campo.css).

| Prototipo | Historias | Qué muestra |
|---|---|---|
| [`a-ronda.html`](a-ronda.html) | HU-150 | Empezar, ir al punto, "Sin novedad" en un toque, hallazgo por voz, "No accesible", contador, sin señal y cierre |
| [`b-parte-de-ronda.html`](b-parte-de-ronda.html) | HU-151 | Puntos en orden, "sin novedad" agrupados, hallazgo abierto, "Visto" y novedades posteriores |
| [`c-estado-critico.html`](c-estado-critico.html) | HU-131 | Etiqueta roja, restricción y verificar bloqueo en el QR, sin señal, sin estado y sin copia |
| [`d-buena-practica.html`](d-buena-practica.html) | HU-140, 141 | El chip en la captura, la bandeja, pasar a condición, propuesta de la IA y peligro en el relato |
| [`e-confidencial.html`](e-confidencial.html) | HU-160, 161 | La opción y su aviso, pocas personas, anónimo, lo que ve HSE y la revelación entre dos personas |
| [`f-plano.html`](f-plano.html) | HU-170 | Mapa de calor con críticas, capa de pendientes, "sin ubicar", tabla y sin plano |

## Criterios de diseño

1. **Las tres respuestas de un punto pesan igual.** Resaltar "Sin novedad" invitaría a tocarlo sin mirar.
2. **Lo que no se visitó es "sin dato"**, nunca "sin novedad".
3. **Un estado crítico se reconoce por palabra y forma** (octógono, triángulo, cuadrado), no solo por color. La falta de estado
   nunca se presenta como buena noticia.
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
`<form>`, algo preelegido, un botón en lote o que levante un estado, o un nombre o "liberado" en el QR.

## Qué necesita frontend-campo

**Orden** (el aprobado): estado crítico y positivas; ronda; confidencial después del abogado; plano después del piloto.

**Piezas.** Cuando se apruebe, diseno-ux pasa a `static/estilos.css`: `.estado-eq`, `.estado-cab`, `.estado-leyenda`,
`.dato-de`, `.conmutador`, `.chip.positiva`, `.item.positiva`, `.opciones`, `.contador`, `.tramos`, `.puntos`, `.secuencia`,
`.conf` y las del plano. No van `.pantallas`, `.fono` ni `.vidrio` (andamio).

**Comportamiento.**
- Estado crítico: debajo del nombre del equipo, visible en las tres pestañas; se guarda con la hora de la consulta.
- Ronda: descargada antes de empezar; cada punto se guarda solo en el celular; cerrar no depende de la red.
- Botones apagados hasta que haya dato: guardar "No accesible", "Pasar a condición", pedir revelación, guardar ubicación.
- Conmutadores con `aria-pressed`, apagados al abrir.

**Datos** (los tiene que fijar el ADR 0025, que al cierre no tenía commits): estado de equipo (tipo, texto, desde,
consultado), ronda y punto (orden, resultado, motivo, firma, escaneado o elegido), parte (visto y novedades), planta con
confidencial y si reportan pocas personas, y conteos por sector con críticas.

## Contradicciones y provisorio

Basado en `producto-docs/campo-ola1` (1c2eccc) y el ADR 0026 de `seguridad-datos/campo-ola1` (50f8c8d), sin fusionar.

| Tema | Dice una fuente | Dice otra | Dibujado |
|---|---|---|---|
| Texto sin estado crítico | "no indica que el equipo esté **liberado**" (ADR 0026) | Nunca dice "liberado" (decisión del dueño) ni habilitado (HU-131) | "no quiere decir que el equipo esté disponible" |
| Pendientes en el mapa | Capa aparte (pedido) | Las pendientes no entran (HU-170) | Capa apagada al abrir, que no suma |
| Condiciones sin revisar en el QR | Solo el número (ADR 0026) | El operario ve "en revisión" (HU-61, existe) | No se dibujó el informe |
| Confidencial | Aviso de la planta (pedido) | Se elige por registro (HU-160) | Aviso y elección por registro |

Propuestas de diseño que nadie decidió: "Corregir" después de "Sin novedad", la lista cerrada de motivos de "No accesible",
marcar si el equipo se eligió de la lista, y "Aprobar" para una positiva. Los plazos y cortes (72 horas, 5 personas, tramos del
mapa) son de ejemplo.

## No dibujado

- Poner y levantar un estado crítico (HU-130): no estaba en el pedido y hace falta antes de construirlo.
- Armar una ronda (qué puntos y en qué orden) y cargar el plano.

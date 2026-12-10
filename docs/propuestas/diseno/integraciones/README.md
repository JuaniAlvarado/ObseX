# Integraciones y avisos · prototipos (Ola 1)

Fecha: 10/12/2026. Dueño: diseno-ux. **Propuesta sin aprobar.** Nada de esto existe en el código.

Prototipos HTML estáticos con datos inventados. Se abren con doble clic, sin red: empezar por [`index.html`](index.html).
`?tema=noche` los muestra en el tema noche. Usan los tokens de `static/estilos.css`, el andamio de
[`../ia-proactiva/ia.css`](../ia-proactiva/ia.css) y las clases nuevas de [`integraciones.css`](integraciones.css).

| Prototipo | Historias | Qué muestra |
|---|---|---|
| [`a-reglas.html`](a-reglas.html) | HU-43 | Pendientes urgentes primero, reglas, silencio, tope, vista previa de la semana pasada, cero y tope alcanzado |
| [`b-escalamiento.html`](b-escalamiento.html) | HU-43 | Analista HSE, supervisor de turno y jefe de sitio; historial de avisos y nivel sin destino |
| [`c-destinos.html`](c-destinos.html) | HU-73 | Solo desde la PC, lista, prueba, rotación del secreto (una sola vez) y qué sale |
| [`d-entregas.html`](d-entregas.html) | HU-73 | Entregado, reintentando, fallado y bloqueado, próximo intento y reintento, solo metadatos |
| [`e-importar.html`](e-importar.html) | HU-62 | Archivo, vista previa con errores por línea y conflictos, confirmación y resultado |
| [`f-plancha-2x4.html`](f-plancha-2x4.html), [`f-plancha-3x8.html`](f-plancha-3x8.html) | HU-62 | Planchas A4 con marcas de corte y aviso de dirección pasajera |

Los QR de las planchas son dibujos que dicen "EJEMPLO": no se leen. La aplicación ya genera QR de verdad en `static/equipos.js`.

## Criterios de diseño

1. **Lo pendiente no avisa.** Solo se ordena primero, con contador (decisión del dueño).
2. **Todo nace quieto:** la regla apagada, el destino en pausa y sin eventos, la importación sin guardar.
3. **Cada envío, cambio o importación es un botón** que dice qué va a hacer ("Confirmar: 3 altas y 2 cambios").
4. **Lo que no pasó se dice:** nivel sin destino, tope alcanzado, simulado bloqueado, líneas que no entran, "0 bajas".
5. **Estados con forma y palabra** (círculo, triángulo, cuadrado, aro, raya), no solo color. Las formas se dibujan con CSS: la
   tipografía embebida no trae esos signos y el navegador salía a buscar otra.
6. **La etiqueta pasajera lo lleva impreso**, para que el aviso sobreviva al PDF.

## Verificación

```bash
python docs/propuestas/diseno/integraciones/contraste.py   # contraste.md: pares en los dos temas y colores sueltos
python docs/propuestas/diseno/integraciones/capturas.py    # capturas/ (con los PDF) y capturas/verificacion.md
```

## Qué necesita frontend-campo

**Piezas.** Al aprobarse, diseno-ux pasa a `static/estilos.css`: `.lista`, `.fila-lista`, `.estado`, `.rejilla`, `.campo-f`
(hoy `estilos.css` no da estilo a los campos de número ni de dirección), `.eventos`, `.cadena`, `.hitos`, `.secreto`,
`.vista-envio`, `.pasos-imp`, `.resumen`, `.aviso-ia.fuerte`, `.pasajera` y las de plancha (`.hoja`, `.grilla`, `.corte`,
`.etq`, con `@page A4`).

**Comportamiento.**
- Botones apagados hasta que haya dato: ver vista previa, guardar regla, guardar destino, revisar archivo, confirmar con 0.
- La vista previa de una regla no envía nada y separa lo callado por silencio de lo recortado por el tope.
- Destinos: fuera de la propia computadora no se muestran direcciones ni secretos. El secreto se muestra una vez.
- Historial: ni relato, ni ficha, ni nombres. Reintentar usa el mismo identificador.
- Importación: la confirmación falla entera si los equipos cambiaron desde la vista previa; nunca da de baja.
- Plancha: la impresión del navegador, sin librerías; en la dirección pasajera, aviso en pantalla y texto en cada etiqueta.

## Pendiente de acordar

| Tema | Situación | Dibujado |
|---|---|---|
| Qué viaja en un webhook | `obsex.observacion.v1` (ADR 0015) lleva la ficha revisada y los nombres de quien reportó y revisó | "Sin relato" quiere decir sin audio, foto ni transcripción; se dice qué sí viaja |
| Avisos de escalamiento hacia afuera | El contrato y la hoja de ruta solo tienen eventos `observacion.*` | Un evento "Avisos de escalamiento" y una tarjeta de Teams con equipo, prioridad, fecha y nivel |
| "Jefe de sitio" | No es un rol de `matriz_permisos.json` | Un destino que carga el administrador |
| Permisos | La matriz no tiene acciones para reglas, cadena, destinos, historial ni importación (solo `equipo.editar`) | Destinos solo el administrador desde la PC (decidido); el resto, sin rol asignado |
| Plazos, silencio y tope | Valores de ejemplo | Rotulados "ejemplo" |

Propuestas de diseño que nadie decidió: la regla nace apagada, el destino nace en pausa, el secreto anterior sigue firmando
24 horas, la prueba sin datos de fichas, las columnas del CSV tal como están en la migración 0012, no nombrar el otro sitio en un
conflicto y los dos tamaños de plancha (99 × 68 y 63 × 34 mm).

# Expansión de campo: planos, precacheo, túnel y costo

**Estado:** propuesta de plataforma-entrega, sin aprobar (10/12/2026). No cambia código.
**Base:** medido sobre `049be3b`; alineado con el ADR 0025, el ADR 0026 y las decisiones del dueño en `643ac4b`
(`docs/propuestas/campo/alineacion-ola1.md`).

## 1. Dónde viven los planos

**Recomendación:** en la carpeta de datos, `OBSEX_DATOS/planos/`. Nunca en `static/` ni en la caché del service worker.

| Tema | Recomendación | Por qué |
|---|---|---|
| Formato | PNG y JPEG. PNG para dibujos de líneas. Sin SVG ni PDF. | Un SVG puede traer código; leer PDF pide una dependencia (regla 8). El plano se exporta a PNG desde el programa de origen. |
| Tope por archivo | 8 MB (el mismo de las fotos, `MAX_FOTO`) y 4096 px de lado mayor. La ventana de la PC achica antes de subir, como `reducirFoto` en el celular. | 4096 × 2896 ocupa unos 47 MB en memoria al dibujarlo: va bien en una PC, mal en un celular. |
| Tope total | 10 planos vigentes por sitio (80 MB en el peor caso). | Mantiene chica la copia de seguridad. Es un número de arranque: se ajusta con el piloto. |
| Validación en el servidor | Firma de los primeros bytes (como `_tipo_foto`) y ancho y alto leídos de la cabecera, con la biblioteca estándar. | No confiar en la extensión ni en lo que diga el navegador. |
| Nombre | Lo genera el servidor (`<id>.png`). El nombre original va solo como texto en la base. | Sin rutas armadas con datos del usuario. |
| Versiones | Un plano nuevo no pisa al anterior: se marca cuál está vigente. | Los puntos ubicados sobre el plano viejo siguen teniendo sentido. |
| Escritura | A un temporal y después renombrar, como la portada. | Un corte de luz no deja un archivo a medias. |

**Quién los ve (ADR 0026).** El acceso es por rol y sitio, no por el PIN: `plano.cargar` es del Analista HSE de su sitio;
`plano.ver`, del Supervisor y del Analista de su sitio. El Administrador, el Operario y quien no tiene sesión no entran.

**Cómo se sirven.** Desde `rutas/planos.py` (ADR 0025), con esos dos permisos y, además, `_solo_local`: el plano va solo en la
PC (decisión del dueño) y no sale por el túnel. Entran con los controles del ADR 0018 (tipo por bytes, tamaño, sin EXIF) y se
devuelven con `X-Content-Type-Options: nosniff`. Al estar bajo `/api/`, el service worker no los guarda. Si más adelante el
mapa se tiene que ver desde otra computadora, es otra decisión, junto con el ADR 0005.

**Copia de seguridad.** Hoy no hay copia programada: solo la que se hace antes de una migración (ADR 0010), y es de la base.
Los planos no se recuperan de la base. La copia tiene que ser **base + `audios/` + `fotos/` + `planos/`** juntas; la base con la
API de copia de SQLite, no copiando el archivo en uso. Los planos no cambian una vez subidos, así que alcanza con copiar los
nuevos. `--limpiar` borra toda la carpeta de datos, planos incluidos: la ayuda del comando lo tiene que decir cuando existan.

## 2. La regla 12 frente a lo que se hace hoy

La regla 12 dice que todo archivo nuevo de `static/` va a la lista de `static/sw.js`. En la práctica `revisor.*`, `equipos.*`,
`pc.*`, `vendor/qrcode.js` e `icon-512.png` no están, y `herramientas/ci/regla_12.py` los tiene como excluidos con motivo.

**Recomendación (la confirma el dueño):** se precachea **lo que tiene que abrir sin señal en el celular**. Lo que se usa en la
PC, con el servidor al lado o con conexión, no. Texto propuesto para la regla 12:

> Todo archivo de `static/` está en la lista de `static/sw.js` o en las exclusiones de `regla_12.py`, con motivo y fecha. Va a
> la lista lo que tiene que abrir sin señal en el celular. Si agregás o renombrás uno de la lista, subí `obsex-vN`.

Con eso: `ronda.js` (y su HTML o CSS, si tiene) **va a la lista**; `mapa.*` **no** (solo PC); las pantallas de PC siguen afuera.

**Medido en `049be3b`** (bytes sin comprimir, finales de línea LF):

| Conjunto | Archivos | Bytes |
|---|---|---|
| Todo `static/` (lo que mide `peso_static`) | 24 | 335.910 |
| Base de `peso_static` / tope (+15 %) | | 324.889 / 373.622 |
| Margen libre | | 37.712 |
| Lista `BASE` actual (lo que baja un celular al instalar) | 13 | 181.438 |
| Si entraran `revisor.*` | 2 | +24.012 |
| `equipos.*` | 2 | +8.859 |
| `pc.*` | 2 | +13.896 |
| `vendor/qrcode.js` + `icons/icon-512.png` | 2 | +77.083 |

- Meter las pantallas de PC en la lista **no cambia `peso_static`** (ya cuenta todo `static/`). Cambia la descarga del celular:
  de 181.438 a 305.288 bytes (+68 %), por pantallas que el operario no usa. Y si una entrada falla, falla toda la
  instalación del service worker.
- `ronda.js` y `mapa.*` **sí suman a `peso_static`** y todavía no existen. Estimación por parecido con `equipos.*` (8.859) y
  `revisor.*` (24.012): `ronda.js` 10.000 a 20.000 bytes; `mapa.html` + `mapa.js` 15.000 a 25.000, más 2.000 a 5.000 de
  estilos. Total **27.000 a 50.000 bytes** contra 37.712 de margen: en la parte alta, el chequeo falla.
- Es esperable que falle: cuando entre cada función, quien la agrega sube `BASE_BYTES` en el mismo cambio, con fecha y motivo.
  No conviene subirlo por adelantado.
- Con `ronda.js` en la lista, la descarga del celular queda en unos 191.000 a 201.000 bytes.

**Un límite que no es de la lista:** la ronda sin señal necesita además la lista de equipos guardada en el celular, como hoy
`obsex.equipos`. La ronda es libre, sin recorrido planificado. Precachear el código no alcanza.

## 3. Qué expone el túnel con el estado crítico

**Lo que pasa hoy.** Con el túnel abierto, cualquiera que tenga la dirección puede, sin sesión ni PIN:

- `GET /api/equipos`: la lista completa (código, nombre, tipo y ubicación).
- `GET /api/equipos/{codigo}/informe`: de cada equipo, resumen, prioridad, urgencia, estado y fecha de sus observaciones no
  descartadas, **incluidas las que todavía no revisó nadie** (propuestas de la IA). Sin nombres, audio ni fotos.
- CORS acepta cualquier origen si no se define `ORIGENES_PERMITIDOS`: cualquier página web puede leer esas rutas desde el
  navegador de un visitante.

La dirección rápida es larga y al azar, pero **no es un secreto**: está impresa en el QR pegado en cada equipo. Con una sola
alcanza para pedir la lista y recorrer todos los informes.

**Qué agrega el estado crítico.** El dueño decidió que sea público (decisión 2, ADR 0025 y 0026): viaja en `GET /api/equipos`,
con `copia_en`, y en el QR, con tipo, texto y fecha. Entonces un tercero con la dirección ve de un solo pedido **qué equipos
de la planta están restringidos o con el bloqueo a verificar, dónde están y qué dice el texto**. Lo que sigue lo da por hecho
y busca limitar el daño.

| Dato | Público (lista y QR, sin sesión) | Con sesión |
|---|---|---|
| Tipo, texto y fecha de puesta de cada estado vigente | Sí | Sí |
| Quién lo puso o lo levantó, y el historial | **No** | Sí, según rol |
| Ids internos y sitio | **No** | |

**Mitigaciones propuestas** (ninguna saca el estado de lo público):

1. **El texto se escribe sabiendo que es público.** Además de "No escribas nombres" (ADR 0026), la pantalla de carga puede
   decir "Lo lee cualquiera que tenga el QR: no detalles la falla ni cómo está el equipo por dentro". Son 200 caracteres.
2. **Cerrar CORS** antes de publicar estados: `ORIGENES_PERMITIDOS` con el dominio real y, si no hay interfaz externa, sin `*`
   por defecto. No frena a quien pide con un programa; sí a otra página web que quiera mostrar los datos.
3. **Límite de pedidos por origen** en las dos rutas públicas (hoy no hay), holgado para una cuadrilla que sale de la misma
   dirección.
4. **Sin túnel rápido para esta función.** La dirección cambia en cada arranque y los QR impresos dejan de abrir
   (`docs/GUIA.md`, sección 4): un equipo restringido quedaría con un QR muerto. Hace falta dirección fija (túnel con nombre o
   servidor, ADR 0005). Con dirección fija, quien haya visto un QR puede consultar cuando quiera: el límite de pedidos y el
   registro de accesos importan más.
5. **La copia, siempre fechada** ("Estado al {copia_en}", ADR 0025): el celular guarda la lista y un estado viejo no se puede
   leer como actual, esté puesto o levantado. Nunca "liberado", "habilitado" ni "seguro", y siempre la leyenda "Solo
   informativo: no reemplaza el bloqueo y etiquetado."

Aparte del estado crítico: el informe público sigue mostrando propuestas de la IA sin revisar. Conviene decidirlo junto con el
punto 3.

## 4. Costo de IA de una ronda

**Cómo se cuenta (ADR 0024).** Cada pedido queda en `pedidos_ia` con sus tokens y segundos de audio, y el costo sale de la
tabla `precios_ia.json`. En la ronda, **"sin novedad" y "no accesible" no llaman a nadie** (HU-150): ni voz a texto ni Claude.
Solo cuesta el ítem con un hallazgo. Conviene una prueba contra el servidor falso que lo fije.

**Precios usados**, consultados el 10/12/2026:

- Claude Sonnet 5.5, el modelo por defecto de la aplicación: USD 2 por millón de tokens de entrada y USD 10 de salida
  ([precios de Anthropic](https://platform.claude.com/docs/en/about-claude/pricing)).
- ElevenLabs Scribe v3, el modelo por defecto: USD 0,20 por hora de audio
  ([precios de ElevenLabs](https://elevenlabs.io/pricing/api)).

Pueden cambiar. No incluyen impuestos ni el plan contratado.

**Tokens: estimados, no medidos.** La aplicación todavía no lee `usage` y no se hizo ningún pedido real. Las instrucciones
(6.078 caracteres) y el esquema (2.749) viajan en cada pedido.

| Por hallazgo | Entrada | Salida | Claude | Voz (20 a 60 s) | Total |
|---|---|---|---|---|---|
| Bajo | 3.000 | 700 | USD 0,013 | 0,001 | **USD 0,014** |
| Central | 3.500 | 1.500 | USD 0,022 | 0,001 | **USD 0,023** |
| Alto (con foto) | 5.500 | 3.000 | USD 0,041 | 0,003 | **USD 0,044** |

La salida es lo más incierto: Sonnet 5.5 rechaza la herramienta obligatoria, la aplicación sigue por el camino sin forzar
(`max_tokens` 8.000) y el modelo razona antes de responder, con el esfuerzo por defecto (alto). Ese razonamiento se cobra como
salida. El primer pedido rechazado (400) no se cobra. Peor caso por hallazgo, con dos intentos que agotan la salida: unos
USD 0,18.

**Una ronda de 30 ítems** (cuántos tienen hallazgo es un supuesto):

| Ítems con hallazgo | Costo central |
|---|---|
| 0 | USD 0 |
| 1,5 (5 %) | USD 0,03 |
| 3 (10 %) | USD 0,07 |
| 6 (20 %) | USD 0,14 |
| 30 (techo) | USD 0,69 |

**Un sitio por mes (30 días), con 3 rondas por turno.** El pedido no dice cuántos turnos hay: van los dos casos.

| Hallazgos por ronda | 2 turnos de 12 h (180 rondas) | 3 turnos de 8 h (270 rondas) |
|---|---|---|
| 5 % | USD 6 | USD 9 |
| 10 % | USD 12 | USD 19 |
| 20 % | USD 25 | USD 37 |
| 100 % (techo) | USD 124 | USD 186 |

Con el caso alto (con foto) y 10 % en 3 turnos: unos USD 36. No entran las repreguntas (cada una agrega otro pedido de
ordenado: si una de cada tres fichas la tiene, sumar un 30 %), los registros fuera de la ronda, la agrupación, las sugerencias
ni el copiloto.

**Recomendación:**

1. Presupuestar **USD 20 por mes y por sitio** para las rondas (central, 10 %, 3 turnos) y revisar a las dos semanas del piloto
   con los `usage` reales.
2. El gasto de las rondas es obligatorio (no se corta), pero **suma al gasto del día**: `IA_TOPE_DIARIO` tiene que quedar por
   encima, o se apagan el copiloto y el resumen por hacer rondas. Como punto de partida, USD 3 por día (unas cinco veces el
   gasto central de las rondas).
3. **Medir antes de optimizar.** La primera palanca es fijar un esfuerzo bajo para `estructurar` (con su camino de respaldo,
   regla 9) y comparar con el conjunto de evaluación. Cambiar de modelo es otra decisión.

## Qué necesita de otros

- **Dueño:** confirmar la política de la regla 12 y cuántos turnos tiene el sitio piloto.
- **backend-ia:** rutas y migración de planos (ADR 0025); registrar `usage` y segundos de audio (ADR 0024).
- **seguridad-datos:** CORS por defecto y límite de pedidos en las rutas públicas.
- **frontend-campo:** `ronda.js` en la lista `BASE`; datos de la ronda guardados en el celular.

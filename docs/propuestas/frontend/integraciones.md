# Integraciones y avisos: diseño técnico de las pantallas (Ola 1)

- **Estado:** propuesta de frontend-campo, sin aprobar y sin código.
- **Fecha:** 10/12/2026. **Base:** `ff45fb9`.
- **Alcance:** plancha de QR, asistente de importación CSV, pantallas de reglas de aviso, destinos e historial, regla 12 y aviso T5.
- **Depende de:** ADR 0027 (arquitectura) y ADR 0028 (seguridad), que se escriben en paralelo. Lo que depende de ellos está
  marcado **[0027]** o **[0028]** y es provisorio: nombres de rutas, campos, estados, permisos y textos.

Decisiones del dueño que se toman como dadas (10/12/2026): regla 8 sin excepción (HTML con `@page` y `static/vendor/qrcode.js`,
impreso con "Guardar como PDF"); primero CSV y después XLSX leído en el servidor; un código de otro sitio es un conflicto;
nunca se da de baja lo que no viene; aviso fuerte antes de imprimir con una dirección `localhost`, `http` o de `trycloudflare`;
las reglas las configura `analista_hse`, los destinos solo el administrador desde la PC, y el historial muestra solo metadatos.

## 0. Resumen

| Tema | Propuesta |
|---|---|
| Plancha | A4 vertical, tres tamaños (6, 12 y 24 por hoja; por defecto 12), líneas de corte compartidas, código y nombre |
| Importación | El servidor lee el CSV; vista previa que no guarda nada y después confirmación |
| Reglas e historial | Página propia `avisos.html`, enlazada desde la bandeja y la PC |
| Destinos | Página `destinos.html`, solo desde la PC (rutas `/api/pc/…`) |
| Regla 12 | Ninguna pantalla nueva va a la lista del service worker; se anotan como excluidas |
| T5 | Cambia también la frase del nombre: el contrato saliente lleva `reportante` |

## 1. Plancha de QR

Se queda en `equipos.html`, que ya genera e imprime los QR (`equipos.js:20-34` y `:69`). Suma un selector de tamaño, un filtro de
qué equipos imprimir (todos, los de la última importación, por tipo, o marcados a mano) y un botón **Preparar plancha**.

### 1.1 Tamaños sobre A4

Hoja de 210 × 297 mm con 10 mm de margen interior: quedan 190 × 277 mm útiles.

| Tamaño | Por hoja | Etiqueta (aprox.) | QR con zona blanca | Módulo (versión 4 a 6) | Código / nombre | Para qué |
|---|---|---|---|---|---|---|
| Grande | 2 × 3 = 6 | 95 × 92 mm | 55 mm | 1,1 a 1,3 mm | 17 / 10 pt | tanques y equipos que se leen de lejos |
| **Mediano** (por defecto) | 3 × 4 = 12 | 63 × 69 mm | 40 mm | 0,8 a 1,0 mm | 13 / 8,5 pt | bombas, compresores, tableros |
| Chico | 4 × 6 = 24 | 47 × 46 mm | 29 mm | 0,6 a 0,7 mm | 10 / 6,5 pt | instrumentos y válvulas |

La versión del QR sale del largo de la dirección. Medido con corrección **M** y un código del largo máximo (24): versión 5 con una
dirección completa de 63 caracteres (dominio propio) y versión 6 con una de 87 (túnel). Se mantiene M: con **Q** (aguanta más suciedad) las
mismas direcciones pasan a versión 6 y 8, o sea módulos más chicos. La distancia a la que lee cada tamaño **no está probada**:
hace falta imprimir y escanear (punto 8).

### 1.2 Cortes y márgenes

- `@page { size: A4; margin: 0 }` y los 10 mm los pone la hoja (`padding`). Con margen de página 0, Chrome y Edge no tienen
  dónde dibujar su encabezado y pie (fecha, dirección), y 10 mm queda dentro de lo que imprime una impresora común.
- Las etiquetas se tocan: la línea punteada de 0,2 mm es compartida y un solo corte separa dos. Adentro quedan al menos 1,5 mm
  de aire, así un corte corrido 1 mm no come texto ni QR.
- La zona blanca del QR pasa de 3 a **4 módulos**, que es lo que pide la norma del QR (ISO/IEC 18004).
- Cada hoja lleva al pie, dentro del margen, la dirección usada y la fecha: `Dirección: https://… · 10/12/2026`. Sirve para saber
  después a dónde apuntan las etiquetas pegadas.
- El `@page` va **dentro de `equipos.html`**, no en `estilos.css`: esa hoja la comparte la bandeja, que también imprime el
  detalle (`estilos.css:408`), y un margen 0 global se lo cambiaría. Las clases de la plancha sí van en `estilos.css` con las
  variables `--qr-*` (regla 11; las revisa diseno-ux).

### 1.3 Qué texto va bajo cada QR

1. **Código**, grande y en monoespaciada, con guion que no corta el renglón (como hoy).
2. **Nombre**, hasta 2 líneas; si no entra, se corta con puntos suspensivos.
3. En grande y mediano, una línea fija: "ObseX · escaneá para registrar".

No va nada más: ni personas, ni condiciones, ni estado crítico (ADR 0026), ni sitio, ni **ubicación**, que hoy sí se imprime
(`equipos.js:54`) y se saca. El nombre es texto libre de quien cargó el equipo: la plancha en pantalla es la revisión antes
de imprimir.

### 1.4 La dirección que llevan los QR

Hoy hay un renglón de aviso para `localhost` y `http`, ninguno para `trycloudflare`, y en la PC la dirección del túnel se
elige sola (`equipos.js:101`): lo más fácil hoy es imprimir etiquetas que dejan de andar al reiniciar. Cambio:

| Dirección | Qué pasa |
|---|---|
| Incompleta o inválida | No hay QR ni plancha (como hoy) |
| `localhost`, `127.*`, `[::1]` | Aviso fuerte: "Un celular no puede abrir esta dirección." |
| `http://` | Aviso fuerte: "Con http no se puede grabar ni usar sin señal." |
| `*.trycloudflare.com` | Aviso fuerte: "Es una dirección temporal: cambia cada vez que se cierra ObseX. Las etiquetas pegadas dejan de andar." |
| Cualquier otra `https` | Imprime directo |

El aviso fuerte es un bloque sobre la plancha, con una casilla "Imprimir igual, sé que estas etiquetas pueden no funcionar".
Sin marcarla, el botón queda deshabilitado **y** la hoja impresa muestra solo ese aviso en lugar de las etiquetas, para que
Ctrl+P no lo saltee. La casilla no se recuerda: se vuelve a marcar si cambia la dirección o se recarga. Si se imprime igual, el
pie de cada hoja suma "· dirección temporal" (o "· solo esta computadora", "· sin https").

### 1.5 Cuánto pesa con 300 equipos

Medido en esta PC con un prototipo fuera del repositorio (sin la línea fija ni el pie), Chromium sin ventana, 300 equipos
ficticios, `page.pdf()` y los trazos unidos que se explican abajo:

| Tamaño | Hojas | PDF (dominio / túnel) | HTML generado | Armar y acomodar |
|---|---|---|---|---|
| Grande | 50 | 1,8 / 2,4 MB | 1,2 a 1,5 MB | 1,5 a 2,3 s |
| Mediano | 25 | 1,4 / 1,4 MB | 1,2 a 1,5 MB | 1,5 a 2,2 s |
| Chico | 13 | 1,1 / 1,2 MB | 1,2 a 1,5 MB | 1,5 a 2,4 s |

Como referencia, la hoja de hoy con los mismos 300 equipos da 50 hojas y 1,2 MB. No viaja nada por la red al imprimir: el
servidor manda la lista (decenas de KB) y la librería (59 KB, que ya está).

Dos cambios de código que salen de la medición:

- **Unir los módulos contiguos de cada fila** en un solo trazo. Hoy se dibuja un cuadrado por módulo (`equipos.js:25`); unidos,
  el PDF y el HTML pesan cerca de la mitad (por ejemplo, 2,7 a 1,4 MB en mediano).
- **No redibujar todo en cada tecla.** Hoy `pintar()` corre en cada letra del campo de dirección (`equipos.js:68`): con 300
  equipos tarda de 1,5 a 1,7 s **por tecla** (medido sobre la página actual). Se dibuja al tocar **Preparar plancha**; mientras
  tanto la lista se ve sin QR, y si cambia la dirección, el tamaño o la selección la plancha queda "desactualizada" y no imprime.

Tope propuesto: **600 etiquetas por impresión**; si hay más, se filtra e imprime por tandas. Por estimación lineal (no medida),
600 tardan 3 a 5 s en armarse.

### 1.6 Chrome y Edge al "Guardar como PDF"

Chromium 153, Chrome 158 y Edge 158 sin ventana dieron las mismas hojas y casi el mismo peso, sin etiquetas que desborden. Eso
prueba el armado de página, **no el cuadro de diálogo**, que no se probó a mano en ninguno de los dos.

Instrucciones que la pantalla muestra junto al botón: Destino **Guardar como PDF**; Márgenes **Predeterminados**; Escala
**100**. Con "Ninguno" no debería cambiar; con "Personalizados" o con "Ajustar" se achican las etiquetas. "Gráficos de fondo" no
hace falta: el QR es SVG y las líneas son bordes. Para pegar en planta conviene imprimir el PDF al 100 % en papel autoadhesivo A4.
No se usa un formato de plancha troquelada comercial: cada una tiene sus medidas y se pediría aparte.

## 2. Asistente de importación

Va en `equipos.html` como sección **Importar desde CSV**, con su lógica en `static/importar.js`. La ve quien puede
`equipo.editar`: `analista_hse` en su sitio y el administrador en todos (matriz de ADR 0016) **[0028]**.

### 2.1 Dónde se lee el CSV: en el servidor

La vista previa manda el archivo y **no guarda nada**. Motivos:

- Saber si una fila es nueva, actualiza o choca con otro sitio necesita los datos del servidor, y `GET /api/equipos` (público)
  no devuelve el sitio ni debe hacerlo.
- El XLSX se va a leer en el servidor: los dos formatos entran por el mismo camino.
- Un solo juego de reglas, probado en Python con `csv`, sin repetirlo en JavaScript.

Se descarta leerlo en el navegador: el archivo no sale de la computadora hasta confirmar, pero las reglas quedan duplicadas y
los conflictos igual exigen ir al servidor. El destino es el servidor de la empresa, no un tercero.

Rutas que haría falta **[0027]**: `POST /api/v1/equipos/importar/vista-previa` y `POST /api/v1/equipos/importar`, las dos con el
archivo como cuerpo del pedido (como la foto de fondo, sin multipart) y el sitio elegido. La vista previa devuelve una `huella`
del archivo y del estado de los equipos afectados; confirmar la manda y, si algo cambió en el medio, responde 409 y se muestra
una vista previa nueva. Todo se aplica en una sola transacción.

### 2.2 Pasos

1. **Archivo.** Botón "Bajar la plantilla" (con BOM y `;`, dos filas ficticias) y selector `.csv`.
2. **Vista previa.** Arriba, los totales: nuevos, se actualizan, sin cambios, **conflictos**, **con error**. Siempre la frase
   "No se da de baja nada: N equipos que no están en el archivo quedan como están". Abajo, la tabla con filtro "solo con
   problemas"; las actualizaciones muestran el valor de antes y el nuevo. También la codificación y el separador detectados.
3. **Confirmar.** Botón con el número: "Importar 42 equipos". Las filas con error o conflicto no entran; las demás sí.
4. **Resultado.** Cuántos entraron y cuáles no, y "Preparar plancha de los importados".

Volver a subir el mismo archivo da todo "sin cambios": reintentar es seguro.

### 2.3 Codificación y separador

Excel en es-AR separa con `;`. Se detecta así, en el servidor:

1. Si empieza con `PK`: "Es un archivo de Excel. Guardalo como CSV" (hasta que entre el XLSX).
2. Marca UTF-16 al principio: UTF-16 ("Texto Unicode").
3. Si no, UTF-8 con o sin BOM; si falla, **Windows-1252** (el "CSV delimitado por comas" de Excel). Si tampoco, se rechaza.
4. Separador: el que más aparece en la línea de encabezados entre `;`, `,` y tabulación. No se usa `csv.Sniffer`: con una sola
   columna devolvió el salto de línea como separador.

Se probó con archivos generados en Python en las tres codificaciones; **no con archivos guardados por Excel**.

### 2.4 Columnas y reglas

Encabezados obligatorios `codigo` y `nombre`; opcionales `tipo` y `ubicacion`, y las del maestro ampliado de H14
(`codigo_externo`, `sistema_externo`, `tipo_objeto`, `padre`, `clase_iso14224`) **[0027: nombres finales]**. Se comparan sin
mayúsculas ni acentos. Una columna desconocida se ignora y se avisa cuál; si falta una obligatoria, se rechaza el archivo entero.

| Caso | Resultado |
|---|---|
| Código que no cumple letras, números, `-` o `_`, hasta 24 | Error en la fila |
| Código repetido dentro del archivo | Error en **todas** sus filas: no se adivina cuál vale |
| Código que existe en otro sitio | Conflicto; no se toca |
| Nuevo sin nombre | Error |
| Celda vacía o columna ausente en un equipo que existe | No se borra el dato **[0027: confirmar]** |
| Tipo desconocido | Nuevo: entra como "otro", con aviso. Existente: queda el tipo que tenía |
| Texto de más de 90 caracteres | Entra recortado, con aviso |

Ojo para backend-ia: `servicios/equipos.guardar` pisa con vacío lo que no viene; la importación tiene que combinar antes de
guardar. Un valor que empieza con `=`, `+`, `-` o `@` se guarda tal cual y toda salida a planilla lo neutraliza, como ya hace
`exportar.celda`. Excel puede convertir un código en fecha (cae por la regla de caracteres) o comerse los ceros de adelante
(no se puede detectar: se ve en la lista de "nuevos").

El mensaje de conflicto dice "El código P-101 ya está usado en otro sitio" **sin decir cuál**, salvo para el administrador
**[0028]**. El conflicto existe porque `equipos.codigo` es clave primaria global (riesgo ya anotado en ADR 0025).

### 2.5 Límites y errores

- **1 MB y 2.000 filas** por archivo (una fila como las de ejemplo ronda los 100 bytes). Se controla en el navegador antes de
  subir y de nuevo en el servidor (413).
- Cada problema se informa con **número de línea del archivo** (la del encabezado es la 1), columna, el valor recortado, qué pasa
  y qué hacer. Ejemplo: `Línea 14 · codigo · "P 103" · tiene un espacio · usá guion: P-103`.
- Se muestran hasta 200 en pantalla, con el total. Se corrige el archivo original y se vuelve a subir. Bajar los errores en CSV
  queda para después.

### 2.6 Sin conexión

La importación **no entra en la cola** del celular: es una tarea de oficina, no una captura (la regla 4 no se toca).

- Sin servidor: "Sin conexión con el servidor. No se importó nada." El archivo queda elegido para reintentar.
- Si se corta al confirmar: la transacción entró entera o no entró. La pantalla dice "No sabemos si se importó: volvé a pedir
  la vista previa" y ahí se ve (si entró, todo sale "sin cambios").
- En la PC sin internet funciona igual, porque el servidor está en la misma computadora; la plancha también.

## 3. Dónde viven las pantallas

| Pantalla | Dónde | Quién | Protección |
|---|---|---|---|
| Reglas de aviso | `avisos.html`, pestaña "Reglas" | `analista_hse` y administrador | sesión y matriz, en `/api/v1` **[0027, 0028]** |
| Historial de entregas | `avisos.html`, pestaña "Historial" | los mismos | igual |
| Destinos | `destinos.html` | administrador, desde la PC | rutas `/api/pc/…` con `_solo_local` |

**Por qué no adentro de la bandeja:** la bandeja es para decidir sobre observaciones; ADR 0016 separa configurar de aprobar, y
`revisor.js` ya es el segundo script propio más grande. `avisos.html` se enlaza desde el encabezado de la bandeja, y la PC la
abre en su marco, igual que Equipos. **Por qué destinos aparte y solo en la PC:** se escriben secretos y direcciones. La página
es un archivo estático y cualquiera puede pedirla; lo que protege son las rutas: `_es_local` descarta la red, el túnel (por sus
cabeceras) y otros sitios. Abierta desde otra computadora muestra "Solo desde la computadora donde corre ObseX". La entrada en
el menú de `pc.html` y `pc.js` es de plataforma-entrega.

Hasta que existan los roles (H6): las reglas piden sesión de revisor y, con PIN solo, se ven pero no se editan, porque el PIN es
compartido y no dice quién cambió qué; destinos alcanza con estar en la PC **[0028]**.

### 3.1 Reglas

Una regla dice: **cuándo** (observación aprobada, corregida, descartada o resuelta), **cuáles** (prioridad, urgente, tipo de
condición, equipo, sitio) y **a qué destino**, con un interruptor. El analista elige entre los destinos existentes y de cada uno
ve solo nombre y tipo, nunca la dirección ni el secreto. La pantalla dice siempre: "Solo sale lo que revisó una persona" (regla
2), "Un aviso no reemplaza la radio ni el teléfono" (regla 5) y, en cada destino que no los acepta, "Los registros simulados no
salen" (regla 1). Los filtros y eventos salen del contrato **[0027]**.

### 3.2 Destinos

Nombre, tipo, dirección `https`, "acepta simulados" (apagado), activo y **Enviar prueba** (un evento rotulado como prueba, con
datos ficticios). El secreto se muestra **una sola vez**, al crearlo o rotarlo, con botón de copiar; después solo "configurado".
La dirección guardada se muestra recortada a protocolo y dominio: las de Teams llevan la firma de acceso en la propia
dirección **[0028]**. Campos con `autocomplete="off"`; nada de esto va a `localStorage`.

### 3.3 Historial: solo metadatos

Fecha y hora, evento, destino (por nombre), estado (pendiente, enviado, reintentando, falló, bloqueado por simulado), intentos,
código HTTP, próximo reintento, `webhook-id` y el id de la observación con enlace a la bandeja. **Nunca** el cuerpo enviado, la
respuesta del destino, la dirección, los encabezados ni el nombre de quien reportó. La respuesta de la API tampoco los trae:
no alcanza con no mostrarlos. Filtros por destino y estado, de a 50, con botón Actualizar. "Reintentar" en un fallido queda
propuesto **[0027, 0028]**.

Sin conexión, las tres pantallas muestran "Sin conexión con el servidor", dejan lo último cargado con su hora y deshabilitan
guardar. No encolan nada ni guardan datos en el teléfono.

## 4. Regla 12

- `avisos.html`, `avisos.js`, `destinos.html`, `destinos.js` e `importar.js` **no van** a `BASE` de `static/sw.js`: solo sirven
  con el servidor a mano, como la bandeja y equipos. Se anotan en `EXCLUIDOS` de `herramientas/ci/regla_12.py` con motivo y
  fecha; si no, el control falla.
- El service worker igual guarda lo que pasa por la red y nunca toca `/api/`: ni destinos ni historial quedan en caché. Sin
  conexión, una página nunca abierta cae en la pantalla de captura, como hoy la bandeja.
- `obsex-vN` **sube** en el cambio que toque `estilos.css` (clases nuevas) y en el del aviso T5 (`index.html` y quizá `app.js`),
  porque están en `BASE`.
- **Peso:** hoy quedan 37,7 KB antes del tope de `peso_static` (+15 %). Estas pantallas se estiman en 20 a 30 KB y las de campo
  en 25 a 34 KB: juntas **no entran**. Habrá que subir `BASE_BYTES` en un cambio aparte y a la vista.

## 5. Aviso T5 al encender un destino

El texto lo propone seguridad-datos **[0028]**; acá va qué tiene que cubrir y cómo se muestra.

**Lo que se rompe hoy:** el aviso dice "Tu nombre, si lo cargás, queda en el servidor y no se manda a esos servicios". El
contrato saliente (`observacion_v1`) lleva `reportante` y `revisor`. Con un destino encendido, la frase sigue hablando de
ElevenLabs y Anthropic, pero quien la lee entiende que su nombre no sale. Hay que decidir si los destinos reciben el nombre
(por destino, apagado por defecto, sería lo prudente) y que el texto lo diga. Además, el ADR 0028 tiene que asegurar que una
identidad confidencial (ADR 0026) no salga.

El texto tiene que decir: que después de la revisión el registro puede mandarse a otros sistemas de la empresa; qué va (ficha,
equipo, ¿nombre?); que no van el audio ni la foto (el contrato no tiene esos campos; lleva un `enlace`) **[0027]**; y que lo que
ya se mandó no se puede traer de vuelta.

**Cómo se muestra:**

- Un renglón más en la lista de `index.html`, entregado en el mismo commit que habilita el envío.
- `/api/estado` suma un dato público y mínimo, `avisos_salientes: true | false`: sin nombres ni direcciones **[0027]**.
- `false`: el renglón se oculta. `true`: se muestra. **Sin dato** (sin señal y sin valor guardado): se muestra en forma
  condicional, "tu empresa puede tenerlo conectado con otros sistemas". Ante la duda se avisa de más.
- El último valor se guarda en el teléfono, porque el service worker no guarda `/api/`. No bloquea nada (regla 4).
- Pregunta para seguridad-datos: un relato que quedó en la cola cuando no había destinos puede salir si se enciende uno antes
  de la revisión. ¿Alcanza con el aviso o el envío tiene que respetar lo que regía al capturar? También si al encender el
  primer destino hace falta mostrarlo desplegado una vez, y no cerrado como hoy.

## 6. Qué hace falta de otros

| De | Qué |
|---|---|
| arquitectura (ADR 0027) | rutas y contratos de importación, reglas, destinos e historial; columnas del CSV; estados de entrega; filtros de las reglas; `avisos_salientes` en `/api/estado` |
| seguridad-datos (ADR 0028) | acciones en la matriz para reglas, destinos, historial y reintento; reglas con PIN; texto T5; si viaja `reportante`; qué se dice de otro sitio en un conflicto |
| backend-ia | importación con vista previa y transacción; sitio en equipos (H14); outbox y entregas (H21) |
| plataforma-entrega | entrada "Avisos" y "Destinos" en la ventana de PC |
| diseno-ux | estilos de la plancha, la tabla de vista previa y el aviso fuerte |
| calidad-pruebas | `EXCLUIDOS` de regla 12 y tope de peso; pruebas de abajo |

**Orden posible:** la plancha (tamaños, aviso de dirección, no redibujar por tecla) no depende de nadie y puede salir primero.
La importación necesita el sitio; las pantallas de avisos necesitan H21 y los dos ADR.

## 7. Cómo se va a comprobar ("hecho cuando")

- Plancha: 300 equipos dan 50, 25 y 13 hojas; cada etiqueta lleva solo código, nombre y la línea fija; con dirección riesgosa
  sin confirmar no se imprime ninguna etiqueta, tampoco con Ctrl+P; ningún pedido sale a otro servidor.
- Importación: 3 nuevos y 1 existente crean 3, actualizan 1 y no borran nada (H14); fila mala informada con su línea; las tres
  codificaciones conservan los acentos; la vista previa no cambia la base; repetir la importación no cambia nada.
- Avisos: desde otra máquina o por el túnel, las rutas de destinos dan 403; ni el secreto ni la dirección completa aparecen en
  ninguna respuesta después de crearlos; el historial no trae el cuerpo.
- T5: los tres estados del renglón, con y sin conexión.

## 8. Verificado y sin verificar

**Verificado** (10/12/2026, modo de prueba, datos temporales): hojas, pesos y tiempos de 1.5 con el prototipo; la hoja actual con
300 equipos y el tiempo por tecla; versiones de QR; detección de codificación y separador con archivos generados.

**Sin verificar:** el diálogo "Guardar como PDF" a mano en Chrome y Edge; impresión en papel y escaneo de los tres tamaños con un
celular; archivos guardados por Excel; tiempos en una PC más lenta; todo lo marcado **[0027]** y **[0028]**.

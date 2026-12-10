# Propuesta de diseño visual y de interacción

Área: diseño. Fecha: 10/12/2026. Estado: **propuesta para discutir en el equipo**, no decisión tomada. No cambia `static/`.

Acompañan a este documento:

- `docs/propuestas/diseno/guia-visual.html`: guía visual navegable (paleta con contrastes calculados en la página, tipografía,
  componentes y maquetas del celular y de la bandeja). Se abre con doble clic; no usa internet.
- `docs/propuestas/diseno/guia-celular.png` (390 px de ancho) y `guia-escritorio.png` (1440 px): capturas de esa guía.
- `docs/propuestas/diseno/actual/`: siete capturas de ObseX 2.4.1 tal como está hoy, tomadas en modo de prueba con datos
  ficticios. Son la evidencia de los problemas graves de la sección 1.
- `docs/propuestas/diseno/ola1/`: Ola 1, con los tokens de los temas sol y noche, ocho prototipos de campo y de la bandeja
  con sus capturas, el contraste calculado y el traspaso a frontend-campo (empezar por su `README.md`).
- `docs/propuestas/diseno/ia-proactiva/`: prototipos de agrupación, patrones, sugerencia de CAPA y "Preguntale a ObseX", en los
  dos temas (empezar por su `README.md`).
- `docs/propuestas/diseno/campo/`: prototipos de la expansión de campo (ronda, parte, estado crítico, buenas prácticas, reporte
  confidencial y mapa de calor), en los dos temas (empezar por su `README.md`).
- `docs/propuestas/diseno/integraciones/`: prototipos de reglas de aviso y escalamiento, destinos y entregas de webhooks,
  importación de equipos por CSV y planchas de QR, en los dos temas (empezar por su `README.md`).

Cómo leer este documento:

- **[V]**: verificado hoy en el código (archivo y línea), en una captura o en una medición.
- **[I]**: sale de una norma, documentación oficial o un estudio; fuente al final.
- **[O]**: opinión o criterio de diseño; hay que validarlo en campo.

Lo que ninguna propuesta de acá puede romper (reglas de `CLAUDE.md`): el rótulo de lo simulado, que una persona decide,
no inventar datos, capturar sin señal ni sesión, el aviso de peligro inmediato en pantalla, pocas dependencias y colores
solo desde `:root` (regla 11).

---

## 1. Diagnóstico de la interfaz actual

La auditoría se hizo con el servidor en `MODO=simulado`, carpeta de datos vacía, celular a 390x844 y escritorio a 1366 y
1920 de ancho. El juego completo de 34 capturas quedó en una carpeta temporal de la sesión de auditoría; las siete que
prueban los problemas graves están copiadas en `docs/propuestas/diseno/actual/`.

### 1.1 Errores que hay que corregir ya (todos [V])

| # | Problema | Causa en el código | Captura |
|---|---|---|---|
| 1 | El paso activo del instructivo no se lee: texto casi negro sobre vidrio oscuro, **1,10:1**. | `body.captura .paso` (`static/estilos.css:454`, especificidad 0,2,1) le gana a `.paso.act` (`static/estilos.css:353`, 0,2,0): el fondo naranja nunca se aplica. | `actual/m09b_equipo_instructivo_paso2.png` |
| 2 | En el celular, la pantalla de ingreso tapa la barra de peligro y el aviso de modo de prueba; con señal y contraseña definida no se puede registrar sin entrar. | `.acc` es `position: fixed; inset: 0; z-index: 100` (`static/estilos.css:492-494`). `static/app.js:563` llama a `ObsexAcceso.exigir({})`; el modo "entrar" no tiene "Ahora no" (solo el modo "definir" lo tiene, `static/acceso.js:104-110`). Sin señal no pasa: `estado()` devuelve `null` y la captura sigue (`static/acceso.js:137`). | `actual/m11_ingreso_celular.png` |
| 3 | En la aplicación de PC la barra Aprobar / Descartar / Imprimir es transparente y el formulario pasa por detrás. | `html.en-app .rev-acciones { background: transparent }` (`static/estilos.css:571`) anula el fondo de `static/estilos.css:179` y `348`. | `actual/d07_pc_detalle_1366.png` |
| 4 | Al filtrar "Aprobadas (0)" la lista dice "Nada para mostrar." pero el detalle sigue mostrando la ficha pendiente con su botón Aprobar. | `static/revisor.js:119` vacía la lista y no el detalle. | `actual/d03_revisor_aprobadas_vacio.png` |
| 5 | El resumen simulado se corta a mitad de palabra ("…trabajando al lad", "…resbaloso e"). | `app/ia.py:235`: `("Revisar: " + …)[:90]`. El esquema también limita a 90 (`prompts/esquema_respuesta.json:40`). | `actual/m06_registro_urgente.png`, `actual/d07_pc_detalle_1366.png` |
| 6 | El modo de prueba se contradice: el aviso dice que no hay transcripción de audio, pero Grabar sigue siendo el protagonista y la tarjeta urgente ofrece "Responder con voz". | Interfaz de `static/index.html` y `static/app.js` igual en ambos modos. | `actual/m01_inicio_vacio.png`, `actual/m06_registro_urgente.png` |

El punto 2 choca con la regla 4 y con lo que dice `docs/ESTADO.md` ("Enviar un registro no exige sesión, a propósito"):
enviar no exige sesión, pero con señal la pantalla de ingreso impide llegar a capturar.

### 1.2 Problemas de sistema

- **Rojo con cuatro significados [V].** El rojo de `--alta` se usa para peligro, para prioridad alta, para dato faltante
  (`static/estilos.css:174-175`, `350`) y para descartar (`static/estilos.css:328`), aunque el comentario de
  `static/estilos.css:13` dice "el rojo es solo para peligro". En una ficha urgente (`actual/d02_revisor_detalle.png`) el
  peligro real compite con seis cajas rojas de faltantes. El estado sin conexión también es rojo (`static/estilos.css:368-369`, `451`).
- **Contraste insuficiente [V]** (calculado con la fórmula de WCAG 2.x):
  - rojo `#d92d20` como texto: 3,98:1 sobre `--papel` y 3,59:1 sobre `--tarjeta` (WCAG 1.4.3 pide 4,5:1). Ocurre en el
    "Peligro inmediato." del detalle, que además va con estilo en línea (`static/revisor.js:223`);
  - borde `--linea` `#2a3644`: 1,56:1 sobre `--papel` y 1,41:1 sobre `--tarjeta` (WCAG 1.4.11 pide 3:1 en bordes de campos);
  - texto sobre vidrio translúcido (`--vidrio`, `static/estilos.css:422-425`): no se puede garantizar, depende de la foto.
- **Marca y seguridad mezcladas [V]+[I].** `--acento: #ff7a1a` es casi el naranja de ADVERTENCIA de ANSI Z535. La base lo
  usa para enmarcar la barra de peligro (`static/estilos.css:49`), aunque hoy esa regla queda pisada por el ámbar de las
  líneas 324 y 439; el naranja sigue en Grabar, en la pestaña activa, en Aprobar y en el logo. Sobre blanco da 2,61:1: no
  sirve como texto en un tema claro.
- **Tamaños de toque [V].** Grabar mide 156x156 (muy bien), pero los enlaces de acción miden 40 px de alto
  (`static/estilos.css:99`: "Prefiero escribir", "Enviar ahora", "Quitar") y "Cerrar sesión" tiene `min-height: 0`
  (`static/estilos.css:463`). Con guantes no alcanza.
- **CSS en capas que se pisan [V].** Tres bloques `:root` (líneas 3, 197 dentro de `@media print`, y 420), una base, un
  "tema atardecer" (desde la línea 322) y un "v2.4 vidrio" (desde la 416); `.peligro` se define en 47, 324 y 438. Hay
  176 apariciones de colores literales fuera del primer `:root` (116 valores distintos) y 29 tamaños de letra fijos distintos,
  entre `.68rem` y `3.1rem`, más un `clamp()` de hasta `4.2rem` en el reloj del ingreso (`static/estilos.css:499`).
  El logo con `#ff7a1a` fijo está repetido en `static/index.html:15`, `:36` y en `static/acceso.js`.
- **Foco [V].** Hay cuatro reglas de foco en todo `static/estilos.css` (líneas 473, 520, 523 y 532), y dos de ellas sacan
  el contorno (`outline: 0`). Los botones de la bandeja no tienen `:focus-visible` propio.
- **Producto de demostración [V].** El pie dice "Desafío H02 · HSE" (`static/index.html:105`) y la vista "Celular" de la
  PC le muestra al revisor `winget install …` y nombres de variables de claves. El ingreso copia la pantalla de bloqueo de
  Windows (`static/acceso.js:2`).

### 1.3 Lo que está bien y se conserva [V]

La barra de peligro en todas las pantallas del celular (10,49:1 con `--peligro-texto` sobre `--peligro-fondo`; en la
pantalla del celular el fondo es translúcido, `static/estilos.css:438-441`); los chips "simulado" punteados y el aviso de modo de
prueba; el botón Grabar grande y único; los textos de "sin conexión" y "en cola"; las etiquetas "falta" e "inferido por la
IA" por campo; las etiquetas QR imprimibles; la tipografía embebida para andar sin señal; `prefers-reduced-motion`
(`static/estilos.css:89` y `548`).

---

## 2. Principios de diseño para ObseX [O]

1. **El aviso de peligro manda.** Es el único elemento de máximo impacto, está en todas las pantallas del celular y nada lo tapa, tampoco el ingreso.
2. **La marca no usa colores de seguridad.** Rojo, naranja, amarillo, verde y azul tienen significado en la cartelería (IRAM 10005, ISO 3864, ANSI Z535) [I].
3. **Rojo solo para riesgo a personas:** prioridad alta y peligro inmediato. Faltante, error de envío y "descartar" no son rojos.
4. **Nunca solo color** (WCAG 1.4.1 [I]): forma, palabra y color. Triángulo "Alta", rombo "Media", círculo "Baja".
5. **Legible al sol:** tema claro de alto contraste por defecto en el celular, superficies sólidas, texto de la ficha a 7:1 o más.
6. **Hecho para guantes:** 56 px todo lo tocable, 64 px la acción principal, 8 px entre objetivos, ninguna acción solo por gesto.
7. **Sin señal es normal:** "guardado en el teléfono" se muestra neutro; cada registro dice en qué paso está.
8. **Se ve qué dijo la persona y qué agregó la máquina:** dicho, deducido y falta con estilos distintos (regla 3 y `prompts/sistema_estructurar.md`).
9. **Lo simulado se ve simulado** en pantalla, impresión y exportación (regla 1), con un rótulo que se distingue también en blanco y negro.
10. **Un solo sistema:** tokens en dos capas, un solo `:root`, cero colores sueltos, cifras tabulares en todo lo numérico.

---

## 3. Sistema de diseño propuesto

Todo se implementa con CSS en `static/estilos.css`, sin frameworks ni paquetes (regla 8). Los valores exactos están en el
`<style>` de `guia-visual.html`, que se puede copiar.

### 3.1 Tokens en dos capas [O]

- **Base:** valores crudos, nombrados por tono (`--gris-900`, `--petroleo-700`, `--rojo-700`…). Los componentes no los usan.
- **Semántica:** el rol (`--fondo`, `--superficie`, `--texto`, `--borde-control`, `--marca`, `--riesgo`…). Es lo único que
  usan los componentes. El tema oscuro y la impresión redefinen solo esta capa.

Es el mismo criterio de roles de Material 3 y de los temas de Siemens iX [I], sin sus bibliotecas.

### 3.2 Color y contraste

Contrastes calculados con la fórmula de luminancia relativa de WCAG 2.x [V]; la guía los recalcula en la página sobre los
valores reales de las variables. AA = 4,5:1 texto normal; AAA = 7:1; bordes y foco = 3:1 (1.4.11).

**Tema campo (claro), por defecto en el celular**

| Token semántico | Valor | Par medido | Contraste | Nivel |
|---|---|---|---|---|
| `--texto` | `#12161b` | sobre `--superficie` `#ffffff` | 18,16 | AAA |
| `--texto` | | sobre `--fondo` `#eef0f2` | 15,90 | AAA |
| `--texto-2` | `#46505b` | sobre `--superficie` / `--fondo` | 8,21 / 7,18 | AAA |
| `--borde-control` | `#6c7682` | sobre `--superficie` / `--fondo` | 4,61 / 4,04 | pasa 3:1 |
| `--borde` (decorativo) | `#d3d8de` | separa tarjetas; no es borde de control | — | — |
| `--marca` | `#0e5c68` | blanco sobre marca | 7,64 | AAA |
| `--marca` | | sobre `--marca-suave` `#e3f0f2` | 6,55 | AA |
| `--marca` (foco) | | sobre `--fondo` | 6,69 | pasa 3:1 |
| `--riesgo-fondo` | `#b42318` | blanco sobre rojo | 6,57 | AA |
| `--riesgo` (texto) | `#b42318` | sobre `--superficie` / `--riesgo-suave` `#fdecea` | 6,57 / 5,75 | AA |
| `--media-fondo` | `#f5a524` | `#1b1200` sobre ámbar | 9,08 | AAA |
| `--media` (texto) | `#8a4b00` | sobre `--superficie` | 6,80 | AA |
| `--baja-fondo` | `#e4e7eb` | `--texto` sobre gris | 14,64 | AAA |
| `--ok` | `#157347` | sobre `--superficie` | 5,87 | AA |
| `--peligro-fondo` | `#ffd23f` | `#141000` sobre amarillo | 13,17 | AAA |

**Tema oscuro: noche, cabina y PC (opcional)**

| Token semántico | Valor | Par medido | Contraste | Nivel |
|---|---|---|---|---|
| `--texto` | `#eef1f4` | sobre `--superficie` `#181d23` / `--fondo` `#0f1317` | 14,95 / 16,45 | AAA |
| `--texto-2` | `#a9b3be` | sobre `--superficie` / `--superficie-2` `#20262d` | 7,97 / 7,18 | AAA |
| `--borde-control` | `#7b8794` | sobre `--superficie` / `--fondo` | 4,63 / 5,09 | pasa 3:1 |
| `--marca` | `#63b9c6` | `#06252a` sobre marca | 7,11 | AAA |
| `--marca` | | sobre `--superficie` | 7,50 | AAA |
| `--marca` | | sobre `--marca-suave` `#13333a` | 5,94 | AA |
| `--riesgo-fondo` | `#c8281c` | blanco sobre rojo | 5,56 | AA |
| `--riesgo` (texto) | `#ff8a80` | sobre `--superficie` | 7,43 | AAA |
| `--media` | `#f5a524` | sobre `--superficie` | 8,31 | AAA |
| `--ok` | `#4fd39a` | sobre `--superficie` | 8,97 | AAA |
| `--peligro-fondo` | `#ffd23f` | igual que en claro | 13,17 | AAA |

Comparación con hoy [V]: el rojo como texto pasa de 3,59–3,98 a 6,57 (claro) y 7,43 (oscuro); el borde de los campos pasa
de 1,41–1,56 a más de 4; el paso activo del instructivo, de 1,10 (medido en la captura) a 7,11 en oscuro y 7,64 en claro.

El amarillo de la barra de peligro sobre blanco da 1,44:1: por eso la barra lleva un filete inferior de 2 px en
`--peligro-texto`, que la separa del contenido.

### 3.3 Tres escalas que no se mezclan [O]

| Escala | De dónde sale | Valores | Tratamiento |
|---|---|---|---|
| Prioridad del hallazgo | `prioridad_sugerida` del esquema | Alta, Media, Baja | Única con color de seguridad: rojo + triángulo, ámbar + rombo, gris + círculo. Siempre con la palabra. |
| Estado del flujo | `observaciones.estado` (`app/db.py:37`) y `resuelta_en` (`app/db.py:41`) | Pendiente, Aprobada, Corregida, Descartada; Resuelta sale de `resuelta_en`, no de `estado` | Neutro con borde e ícono (reloj, tilde, cruz). El tilde va en `--ok`. |
| Estado del sistema | `registros.estado` (`app/db.py:20`) y la cola del celular | En el teléfono, Enviando, Ordenando, Ficha lista, Completar a mano | Neutro o marca, con ícono. **Nunca rojo.** |

Regla de tarjeta: un registro muestra como mucho un rojo. "Alta" con el bloque "Avisá ya" es un solo mensaje.

"Baja" deja de ser azul (`--baja: #4aa3ff` hoy): en IRAM 10005 el azul es obligación [I] y además se confunde con un enlace
(SAP Fiori desaconseja el azul de información para estados [I]).

### 3.4 Marca: rojo o naranja (pendiente de `docs/ESTADO.md`)

`docs/ESTADO.md` anota que la presentación usa rojo y la aplicación naranja. **Recomendación: ninguno de los dos.**

| Opción | A favor | En contra |
|---|---|---|
| Rojo (presentación) | Continuidad con la presentación del hackathon. | Es el color de peligro y prohibición en IRAM 10005 e ISO 3864 [I] y en ObseX es el "Avisá ya". El logo competiría con cada aviso real. |
| Naranja `#ff7a1a` (aplicación) | Es lo que la gente ya vio en la app. | Es ADVERTENCIA en ANSI Z535 [I]; la base lo pone en el borde de la barra de peligro (`static/estilos.css:49`, hoy pisado por ámbar). Sobre blanco da 2,61:1: inutilizable como texto en un tema claro. |
| **Petróleo `#0e5c68` + grafito (recomendada)** | No es color de seguridad. 7,64:1 con blanco. Se lee técnico e industrial, y deja que rojo y amarillo signifiquen algo. | Cambia la identidad del hackathon: hay que rehacer el ícono (`static/icons/`), `theme-color` y el manifiesto. |

Se conserva el símbolo del logo (`static/index.html:15`) y cambia solo su color. En el oscuro, petróleo claro `#63b9c6`.

### 3.5 Tipografía

- [V] Plus Jakarta Sans embebida (`static/estilos.css:26-29`), cuatro pesos (400, 600, 700, 800).
- [O] Mantenerla y bajar a tres pesos (400, 600, 700): un archivo menos en la caché del celular.
- [O] Escala fija de siete pasos: **12, 14, 16, 18, 22, 28, 36 px** (`--tx-xs` a `--tx-3xl`). En el celular el mínimo es 14 y
  el texto de lectura, 16. El 12 queda para rótulos cortos en mayúscula en el escritorio. Reemplaza los 29 tamaños de hoy.
- [O] Monoespaciada del sistema para todo identificador (códigos de equipo, número de registro): separa `l`, `I` y `1`.
- [O] `font-variant-numeric: tabular-nums` en horas, contadores y tablas (hoy solo en `static/estilos.css:390` y `499`).
- [I] Alternativa a evaluar: Atkinson Hyperlegible (Braille Institute, licencia OFL), pensada para distinguir caracteres.
  Es un archivo de fuente, no un paquete. Costo: cambia la identidad y hay que volver a probar anchos.

### 3.6 Espaciado, radios, elevación

- Espaciado base 4: `--e-1` 4, `--e-2` 8, `--e-3` 12, `--e-4` 16, `--e-5` 24, `--e-6` 32, `--e-7` 48.
- Radios: 8 px controles, 12 px tarjetas, píldora para chips. Hoy `--radio: 16px`; menos redondeo se ve más industrial [O].
- Elevación: en claro, borde `--borde` y una sombra mínima; en oscuro, superficies más claras por nivel (criterio de
  Material [I]). **Sin `backdrop-filter`** en pantallas de trabajo: cuesta en gama baja y hace imprevisible el contraste.

### 3.7 Tamaños de toque

- [I] WCAG 2.5.8 (AA) pide 24x24 px como mínimo y 2.5.5 (AAA) 44x44; Material, 48 dp. Guías de obra sugieren 56 con guantes.
- [O] Tokens: `--toque-min: 48px` (solo escritorio), `--toque: 56px` (todo lo tocable en el celular),
  `--toque-principal: 64px`, `--grabar: 168px`. Separación mínima `--e-2` (8 px).
- [O] "Enviar ahora", "Quitar" y "Prefiero escribir" pasan de enlace de 40 px a botón de 56 px.

### 3.8 Estados de interacción

- **Foco:** anillo de 3 px en `--marca`, separado 3 px, con `:focus-visible` en todo lo interactivo. Prohibido `outline: 0`
  sin reemplazo de 3:1.
- **Deshabilitado:** opacidad .55 más cursor; nunca como única señal de un estado de negocio.
- **Grabando:** fondo invertido (`--texto`), doble anillo en marca, cronómetro y la palabra "Grabando". No rojo.
- **Movimiento:** animaciones cortas solo con `transform` u `opacity`; todo lo continuo (latido de Grabar, instructivo 3D)
  se apaga con `prefers-reduced-motion` y el 3D tiene botón Pausar (WCAG 2.2.2 [I]).

### 3.9 Temas: claro para sol, oscuro opcional

- [I] Con luz ambiente fuerte, texto oscuro sobre fondo claro se lee igual o mejor que al revés (Dobres y otros, 2017;
  NN/g matiza que con poca luz el oscuro molesta menos).
- [O] Celular: tema campo (claro) por defecto, oscuro elegible y automático con `prefers-color-scheme: dark` si el equipo lo
  decide. PC: claro por defecto, oscuro opcional. Impresión: siempre claro, forzando la capa semántica (reemplaza el
  `:root` de `static/estilos.css:197`).
- [O] La foto de atardecer sale de las pantallas de trabajo; puede quedar en la portada o en la pantalla de la PC.

---

## 4. Componentes clave

Todos están dibujados en `guia-visual.html` (secciones 5 a 7).

- **Barra de peligro inmediato.** Negro sobre amarillo de seguridad, ícono de teléfono, filete negro inferior, 48 px de alto
  mínimo, mismo texto que hoy (`static/index.html:14`). Va por encima de todo: la pantalla de ingreso empieza debajo de ella
  (corrige el error 2). Sin el color de la marca.
- **Botón Grabar.** Círculo de 168 px en `--marca`, ícono de micrófono y la palabra. Tres estados: reposo, grabando y
  "sin voz" (modo de prueba, deshabilitado y con explicación). En modo de prueba la vista principal es el campo de texto
  (corrige el error 6).
- **Tarjeta de registro.** Filete izquierdo de 6 px por prioridad, chip de prioridad con forma, chip de estado del sistema,
  rótulo "Simulado" si corresponde, resumen de hasta dos líneas cortado por palabra (corrige el error 5), metadatos con
  cifras tabulares y código en monoespaciada. La urgente agrega el bloque "Avisá ya por radio o teléfono" en
  `--riesgo-fondo` y no ofrece "Quitar de la lista". La repregunta va en un bloque neutro punteado; "Responder con voz" solo
  cuando la transcripción es real.
- **Cola sin enviar.** Bloque neutro con borde fuerte, ícono "sin señal", "N registros en el teléfono · se envían solos
  cuando vuelva la señal" y botón "Enviar ahora" de 56 px. Nunca rojo.
- **Rótulo simulado.** Borde punteado de 2 px y trama diagonal, en mayúsculas cortas. Se distingue en blanco y negro, en
  foto y en impresión. Variante de bloque para el aviso de modo de prueba.
- **Origen del dato.** Campo dicho: borde sólido y "Dicho" con tilde. Deducido: borde punteado en marca, fondo
  `--marca-suave`, "Deducido por la IA". Falta: borde rayado neutro, "No se dijo" en cursiva e ícono de pregunta. Ninguno es rojo.
- **Bandeja del revisor (PC).** Tres columnas: navegación lateral (Bandeja, Equipos y QR; "Administración" aparte con
  "Conectar celulares" y "Configuración"; "Cerrar sesión" y "Apagar ObseX…" al pie, separados), lista ordenada por prioridad
  y antigüedad con filtros como píldoras, detalle con la ficha a la izquierda y el relato original y el historial a la derecha.
  Barra de acciones **sólida** (corrige el error 3): Aprobar (principal), Descartar… (secundario, pide motivo, no rojo),
  Imprimir. El nombre del revisor sale de la sesión. Si el filtro queda vacío, el detalle se vacía (corrige el error 4).
  Atajos de teclado como propuesta (J/K, A). **Sin aprobación en lote** (regla 2). Por debajo de 1100 px pasa a lista →
  detalle a pantalla completa.
- **Ficha de equipo.** Código en monoespaciada que no se parte, nombre y ubicación debajo a todo el ancho, pestañas de 56 px
  con ícono y palabra, subrayado en marca para la activa. Instructivo con pasos en lista vertical de 56 px en lugar de carrusel
  horizontal; paso activo en marca sólida (7,11:1 en oscuro, 7,64:1 en claro).
- **Navegación del celular** [O]: barra inferior con Registrar, Mis registros (con cantidad) y Equipo, para que la
  confirmación de envío esté a un toque y no debajo del pliegue.
- **Ingreso** [O]: sobrio, con marca, nombre de la organización cliente, correo, contraseña y botón "Entrar" con palabra
  (no "→"), con contorno de foco visible y pegado de contraseña permitido (WCAG 3.3.8 [I]). La opción "Registrar sin entrar"
  depende de la decisión 2.

En las maquetas todo lo que representa una salida del modo de prueba lleva "Simulado", y lo que no existe hoy en la 2.4.1
lleva "Propuesta" o "Nuevo" (cambio de turno, indicadores, historial, barra inferior, atajos).

---

## 5. Plan de implementación en pasos chicos

Cada paso es una rama y un pull request a `main`, con `python tests/prueba_navegador.py` y `tests/prueba_api.py` en verde
y captura antes/después. Si un paso agrega o renombra archivos de `static/`, se suman a `static/sw.js` y se sube
`obsex-v4` (`static/sw.js:4`). Si cambia el comportamiento, se actualizan `docs/GUIA.md` y `docs/ESTADO.md` en el mismo cambio.

**Fase 0: correcciones sin decisión (una a dos jornadas).** No cambian la identidad. Quién hace cada paso según la tabla de
dueños (`docs/propuestas/equipo-y-proceso.md`, sección 3): 1, 2, 5 y 8 diseno-ux (solo `static/estilos.css`); 3, 6 y 7
frontend-campo (`static/revisor.js`, `static/app.js`, `static/index.html`), con la clase de texto rojo que define diseno-ux;
4 backend-ia (`app/ia.py`).

1. `.paso.act` gana la cascada: `body.captura .paso.act { … }` junto a `static/estilos.css:454`.
2. Fondo sólido de `.rev-acciones` en la aplicación de PC: sacar `.rev-acciones` de `static/estilos.css:571`.
3. Vaciar el detalle cuando la lista filtrada queda vacía (`static/revisor.js:119`); prueba de navegador.
4. Cortar el resumen simulado por palabra en `app/ia.py:235` (sin pasar de 90); prueba en `tests/prueba_api.py`.
5. Barra de peligro por encima del ingreso: `.acc` empieza debajo de `.peligro` o la barra sube de `z-index`. Probar en 390x844.
6. En modo de prueba: texto primero, Grabar deshabilitado con explicación, sin "Responder con voz".
7. Rojo como texto: pasar "Peligro inmediato." de `static/revisor.js:223` a una clase y usar un rojo de texto ≥ 4,5:1.
8. `:focus-visible` con anillo de 3 px en botones, pestañas y enlaces; quitar `outline: 0` de `static/estilos.css:523` y `532`.

**Fase 1: tokens sin cambio visual (una jornada).**

9. Un solo `:root` con la capa base y la semántica, mapeando los valores de hoy (`--superficie: var(--tarjeta)`, etc.). La
   pantalla no cambia; se verifica con capturas comparadas.
10. Reemplazar colores literales de componentes por tokens, por bloques (cabecera, tarjetas, bandeja, equipos, ingreso).
    Quitar estilos en línea de `static/revisor.html`, `static/equipos.html` y `static/revisor.js`.
11. Escala tipográfica y de espacios como variables; reemplazar los 29 tamaños por los 7 de la escala.

**Fase 2: semántica de color (requiere decisión 3).**

12. Faltante y descartar dejan el rojo (`static/estilos.css:174-175`, `328`, `350`); sin señal deja el rojo (`368-369`, `451`).
13. Chips de prioridad con forma (triángulo, rombo, círculo) y "Baja" en neutro.
14. `--borde-control` a ≥ 3:1 en todos los campos.

**Fase 3: tema campo y toque (requiere decisiones 1 y 3).**

15. Capa semántica clara y oscura; `color-scheme` y `theme-color` por tema; impresión fuerza el claro.
16. Sacar `backdrop-filter` y la foto de las pantallas de trabajo (`static/estilos.css` desde la 416).
17. Tokens de toque: todo lo tocable del celular a 56 px; enlaces de acción a botones.
18. Marca petróleo: logo en un solo lugar (símbolo SVG reutilizable), íconos de `static/icons/` y `static/manifest.webmanifest`.

**Fase 4: componentes nuevos (cada uno con su prueba).**

19. Juego de íconos propio en `static/iconos.svg` (sumar a `static/sw.js`).
20. Navegación inferior del celular y "Mis registros" como pestaña.
21. Pasos del instructivo en lista vertical y botón Pausar del 3D.
22. Bandeja: navegación lateral con "Administración", atajos de teclado, y sacar el campo libre "Tu nombre" cuando hay sesión.
    Que el servidor tome el revisor de la sesión es la corrección S5 de `docs/propuestas/plataforma-y-seguridad.md`
    (Etapa 0, seguridad-datos); este paso solo acompaña la pantalla.
23. Ingreso propio (deja de imitar Windows) y quitar "Desafío H02" del pie y de la PC; el rótulo de datos ficticios queda
    solo en modo de prueba.

Lo que exige trabajo de servidor y no es solo diseño (historial visible por registro, motivo al descartar, cambio de turno)
queda para las propuestas de producto y arquitectura.

---

## 6. Decisiones para el equipo

1. **Tema por defecto del celular.** Recomendación: tema campo claro con superficies sólidas, oscuro como opción.
   Costo: rehacer la capa "v2.4 vidrio" (unas 150 líneas de `static/estilos.css`) y perder la estética del hackathon en las
   pantallas de trabajo. Alternativa intermedia: oscuro sólido de alto contraste (sin foto ni vidrio), que corrige el
   contraste pero no la lectura a pleno sol. En los dos casos, probar con teléfonos de gama baja al sol antes de cerrar.
2. **Sesión en el celular y regla 4.** Hoy, con señal y contraseña definida, no se puede registrar sin entrar. Opciones:
   (a) "Registrar sin entrar" en la pantalla de ingreso, con el registro sin firma (recomendada: respeta la regla 4 y lo que
   dice `docs/ESTADO.md`); (b) pedir la sesión recién al enviar; (c) aceptar que capturar con señal exige sesión, lo que
   contradice la regla 4 y obliga a cambiarla por escrito.
3. **Marca y semántica de color.** Recomendación: marca petróleo y grafito, rojo solo para riesgo a personas, faltante y
   sin señal en neutro. Cierra el pendiente rojo contra naranja de `docs/ESTADO.md`. Costo: nuevo ícono, manifiesto y
   material comercial; cambia lo que el jurado y los primeros contactos vieron. Alternativa: conservar el naranja solo en el
   logo, nunca en botones ni en la barra de peligro, aceptando que en tema claro no sirve como texto.

Decisiones menores que pueden ir después: Plus Jakarta Sans o Atkinson Hyperlegible; navegación inferior en el celular;
si el tema oscuro sigue automáticamente al sistema.

---

## Fuentes

Normas de color y señalización

- Guía de señalización (argentina.gob.ar): https://argentina.gob.ar/sites/default/files/05_guia_senalizacion_ok.pdf
- Color en higiene y seguridad (UNICEN): https://www.fio.unicen.edu.ar/usuario/segumar/Laura/material/Color_higiene.pdf
- La señalización en seguridad (Red Proteger): https://www.redproteger.com.ar/wp-content/uploads/2024/09/72_La_Senalizacion_en_Seguridad_1a_edicion_Octubre2021.pdf
- ANSI Z535.1-2022 (blog ANSI): https://blog.ansi.org/ansi-z535-1-2022-safety-colors-standard/
- Norma ANSI Z535 (Brady): https://www.bradyid.com/resources/ansi-z535-safety-signs-standard
- ANSI armoniza con ISO (Graphic Products): https://www.graphicproducts.com/blog/ansi-harmonizes-safety-colors-with-iso/

Accesibilidad

- W3C, Understanding SC 2.5.8 Target Size (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum
- W3C, What's New in WCAG 2.2: https://w3.org/WAI/standards-guidelines/wcag/new-in-22/
- W3C, Understanding SC 1.4.11 Non-text Contrast: https://w3.org/WAI/WCAG22/Understanding/non-text-contrast
- W3C, Animation from Interactions: https://w3.org/WAI/WCAG21/Understanding/animation-from-interactions
- W3C Mobile A11y TF, Touch/Pointer Target Size: https://www.w3.org/WAI/GL/mobile-a11y-tf/wiki/Summary_of_Research_on_Touch/Pointer_Target_Size
- Nielsen Norman Group, Touch Target Size: https://www.nngroup.com/articles/touch-target-size/
- web.dev, Accessible tap targets: https://web.dev/articles/accessible-tap-targets
- web.dev, Motion: https://web.dev/learn/accessibility/motion?hl=en

Legibilidad y campo

- Iluminación, polaridad y legibilidad (PubMed): https://pubmed.ncbi.nlm.nih.gov/28166901/
- Polaridad del contraste (Universidad de Düsseldorf): https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-31413
- NN/g, Dark mode: https://www.nngroup.com/articles/dark-mode/
- Microsoft, Light-aware user interfaces: https://learn.microsoft.com/en-us/windows/win32/sensorsapi/examples-of-light-aware-user-interfaces
- Microsoft, Guidelines for touch targets: https://learn.microsoft.com/en-us/windows/uwp/design/input/guidelines-for-targeting
- Apps para obreros de la construcción (Glance): https://thisisglance.com/learning-centre/how-should-i-design-apps-for-construction-workers
- SafetyCulture, uso sin conexión: https://help.safetyculture.com/en-US/002907
- DNV, software de auditoría EHS: https://www.dnv.com/article/ehs-audit-management-software-a-complete-guide-to-audit-workflows-tracking-and-reporting/

Sistemas de diseño

- Siemens iX, colores: https://ix.siemens.io/docs/styles/colors
- Siemens iX, temas: https://ix.siemens.io/docs/styles/theming/usage-developers
- Carbon, tabla de datos: https://carbondesignsystem.com/components/data-table/usage/
- SAP Fiori, colores semánticos: https://www.sap.com/design-system/fiori-design-web/v1-136/foundations/best-practices/ui-elements/how-to-use-semantic-colors
- Material, tema oscuro: https://m2.material.io/design/color/dark-theme
- Material 3, superficies por tono: https://material.io/blog/tone-based-surface-color-m3

Tipografía

- Atkinson Hyperlegible (Google Fonts): https://fonts.google.com/specimen/Atkinson%2BHyperlegible/about

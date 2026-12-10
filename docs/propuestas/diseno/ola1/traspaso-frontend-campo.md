# Traspaso a frontend-campo: componentes de la Ola 1

Estado: **propuesta**. Las pantallas de `docs/propuestas/diseno/ola1/*.html` son maquetas estáticas: no tienen la lógica de la
aplicación. Este documento dice qué hay que construir en la Ola 2, con qué tokens, en qué estados y cómo se maneja con teclado.

Reglas para todo lo que sigue:

- Los colores salen solo de la **capa semántica** de `proto.css` (`tokens.md`). Cuando H8b pase los temas a
  `static/estilos.css`, los nombres van a ser los mismos. Ningún color suelto (regla 11).
- **Celular:** todo lo tocable mide 56 px o más de alto y de ancho (`--toque`), y los botones principales, 64 px
  (`--toque-principal`). Entre objetivos hay 8 px (`--e-2`) como mínimo. La única excepción son los enlaces dentro de un texto.
- **Escritorio:** 48 px de mínimo (`--toque-min`), porque se usa con mouse y teclado.
- **Foco:** `:focus-visible` con un anillo de 3 px en `--foco`, separado del control por un filo de 2 px en `--foco-halo`. Dentro
  de un contenedor con `overflow: hidden`, el anillo va hacia adentro (`outline-offset: -3px` y `box-shadow: inset 0 0 0 5px
  var(--foco-halo)`). Nunca `outline: 0` sin un reemplazo.
- **Cifras:** `font-variant-numeric: tabular-nums` en el `body`. Los códigos de equipo van en `--mono`.
- **Prioridad:** siempre forma, palabra y color. Una tarjeta muestra como mucho **un** rojo.
- **El rojo es solo para riesgo a personas:** prioridad Alta, "Avisá ya", "Peligro inmediato" y chips de peligro. Lo que falta,
  los errores de envío, "descartar" y "sin señal" van en neutro.

## Componentes

| Componente | Prototipo | Tamaño | Tokens | Estados | Teclado y lector de pantalla |
|---|---|---|---|---|---|
| Barra de peligro inmediato (`.peligro`) | todos los del celular | alto mínimo `--toque`; ícono de 24 px | `--peligro-fondo`, `--peligro-texto` (también el filete de 2 px) | uno solo: no se cierra ni se esconde | `role="note"`; va antes del contenido. Queda `sticky` arriba y por encima de la pantalla de ingreso (`z-index` mayor que el diálogo) |
| Botones Grabar y Escribir (`.grande`) | `a-captura` 1 y 4 | `--grabar` (160) de alto, dos columnas iguales | Grabar: `--marca` y `--marca-sobre`; Escribir: `--superficie`, `--borde-control` | reposo; en modo de prueba se invierten (Escribir lleno, Grabar con "Sin transcripción") | `<button>` con texto visible; Enter o Espacio. Escribir mide lo mismo que Grabar (H15) |
| Pantalla Grabando (`.grabando`) | `a-captura` 2 | Terminar de `--grabar` de alto; Cancelar y Pasar a escribir de `--toque` | `--invertido`, `--invertido-texto`, `--invertido-texto-2`; onda y punto en `--onda` | grabando; con ruido (`.aviso-ruido`, `role="status"`); a los 75 s, aviso; a los 90 s corta y guarda | el foco va a Terminar al empezar; Esc = Cancelar con confirmación. El cronómetro con `aria-live="off"`, y se anuncia solo al terminar. No usa rojo |
| Confirmación (`.confirmacion`) | `a-captura` 3, `d-chips` | ancho completo | borde y tilde en `--ok`; texto en `--texto`, `--texto-2` | persistente hasta el siguiente registro | `role="status"`; vibra una vez con `navigator.vibrate` si existe |
| Equipo leído del QR (`.campo-equipo`) | `a-captura` 1 | alto `--toque`; "Cambiar" de `--toque` | `--borde-control`, código con `--mono` | leído del QR, elegido, sin equipo | el botón Cambiar abre la lista; el código se lee como texto |
| Chips de aclaración (`.chip`) | `a-captura` 1, `d-chips` | `--toque` × `--toque` como mínimo; píldora | sin elegir: `--superficie`, `--borde-control`; elegido: `--marca`, `--marca-sobre` y tilde | sin elegir, elegido (`aria-pressed="true"` y tilde visible) | `<button aria-pressed>`; por pregunta, un grupo con `role="group"` y `aria-labelledby`. Hasta 3 aclaraciones. Llegan con `origen="chip"` |
| Chip de peligro (`.chip.peligroso`) | `d-chips` | igual que el chip | sin elegir: borde `--riesgo`, ícono de alerta; elegido: `--riesgo-fondo`, `--riesgo-sobre` | al elegirlo aparece "Avisá ya". Nunca hay un "sin peligro" | igual que el chip; el aviso que aparece lleva `role="alert"` |
| Avisá ya (`.avisa-ya`) | `b-peligro`, `d-chips`, `e-cola` | ancho completo; ícono de 28 px | `--riesgo-fondo`, `--riesgo-sobre` | aparece por una palabra o un chip, o porque la ficha es urgente; no se cierra | `role="alert"` la primera vez. El botón "Llamar a la sala de control" (`tel:`) aparece solo si la planta cargó el número |
| Rótulo simulado (`.simulado`, `.aviso-simulado`) | todos | `--tx-xs` en mayúsculas; borde punteado de 2 px y trama | `--texto`, `--trama`, `--superficie` | uno solo | texto real ("Simulado"), no un ícono. Se ve en blanco y negro y en la impresión (regla 1) |
| Herramientas de foto (`.herramienta`) | `c-foto` | 4 columnas de 64 px de alto | sin elegir: `--superficie`; elegida: `--marca` | Círculo, Flecha, Tapar y Deshacer; una elegida a la vez | `role="toolbar"`; con flechas se pasa de una a otra; Ctrl+Z = Deshacer |
| Marcas sobre la foto (`.marca-circulo`, `.marca-flecha`, `.tapa`) | `c-foto`, `f-bandeja` | trazo de 7 px con un borde de 11 px | `--anotacion` sobre `--anotacion-borde` (13,17:1): se ve sobre cualquier foto | dibujada, elegida (para mover o borrar) | las marcas son vectores aparte (`registros.foto_marcas`, H18) y el JPEG no se toca. Hay que poder borrar cada marca sin arrastrar |
| Comparador (`.comparador`) | `h-comparador` | manija de `--toque` | divisor y manija en `--invertido`, `--invertido-texto`; rótulos en `--invertido` | 0 a 100 %; vista "Lado a lado" | manija con `role="slider"`, `aria-valuenow`; flechas de 10 en 10, Inicio y Fin. Necesita JS: `clip-path` según el valor |
| Estado de la cola (`.estado`) | `e-cola` | píldora de `--tx-s` | neutro (`--borde-control`); "Revisada" con borde `--ok`; "Requiere atención" con borde de 2 px en `--texto` | Guardado en el teléfono · Enviando… · Recibido · ordenando · Ficha lista · Requiere atención · Pregunta del revisor · Revisada (**nombres provisorios**: los define producto-docs) | ícono más palabra. Un cambio de estado se anuncia con una región `aria-live="polite"` en la lista |
| Resumen de la cola (`.resumen-cola`) | `e-cola` | ancho completo; "Enviar ahora" de `--toque` | borde de 2 px en `--texto` | con pendientes; vacío (no se muestra) | el contador es texto ("3 relatos sin enviar") |
| Insignia de severidad (`.sev`) | `e-cola`, `f`, `g` | `--tx-s` | Alta: `--riesgo-fondo` y triángulo; Media: `--media-fondo` y rombo; Baja: `--baja-fondo` y círculo | — | la forma es `aria-hidden`; la palabra se lee |
| Origen del campo (`.origen`) | `f-bandeja` | `--tx-xs` | Dicho: borde sólido `--texto` y tilde; Deducido por la IA: borde punteado `--marca` y fondo `--marca-suave`; No se dijo: borde punteado `--borde-control`, cursiva, ícono de pregunta y trama en el campo; Chip, QR y Declarada: neutros | — | el origen va dentro del `<label>` del campo, así el lector lo dice junto con el nombre. No completa nada solo (regla 3) |
| Lista de la bandeja (`.item`) | `f-bandeja` | 48 px como mínimo | filete por prioridad; el actual lleva borde y sombra interior en `--marca` | normal, actual (`aria-current="true"`) | `J` y `K` mueven la actual; Enter abre; el foco no se pierde al refrescar |
| Barra de acciones (`.acciones`) | `f-bandeja` | 48 px | sólida (`--fondo`), `sticky` abajo | Aprobar, o "Corregir y aprobar" si algo cambió; Pedir aclaración; Descartar | `A`, `C`, `D` (Descartar pide confirmar). **No hay acción en lote** |
| Filtros (`.filtro`) | `f`, `g` | 48 px | activo: borde de 2 px `--marca`, `--marca-suave` y tilde | activo, inactivo | `<button aria-pressed>`; el estado queda en la URL |
| Pestañas de vista (`.pestanas`) | `f`, `g` | 48 px | elegida: `--marca` | Lista, Kanban, Analítica | `role="tablist"`, con flechas izquierda y derecha; foco hacia adentro |
| Kanban (`.kanban`, `.kcard`) | `g-vistas` | columnas iguales | columna de destino: borde punteado `--marca`; tarjeta arrastrada: borde punteado y sombra `--velo` | arrastrando; soltada (`.aviso-soltar`) | **soltar no cambia el estado**: abre la ficha con el botón Aprobar. Con teclado, sin arrastrar: Enter abre la ficha |
| Gráficos (`.grafico`) | `g-vistas` | SVG sin bibliotecas | una sola serie en `--marca`; ejes `--borde-control`; grilla `--borde`; texto `--texto-2` y `--texto` | hover en cada barra o punto (`<title>`) | cada gráfico tiene "Ver como tabla"; siempre `n` y "se excluyen N simuladas"; ningún eje por persona |

## Atajos de la bandeja (H17)

| Tecla | Acción | Detalle |
|---|---|---|
| `J` / `K` | siguiente y anterior | mueve `aria-current` y el foco de la lista |
| `A` | Aprobar | si hubo cambios, pasa a "Corregir y aprobar" (`C`) |
| `C` | Corregir y aprobar | solo con cambios |
| `D` | Descartar | pide confirmación |
| `/` | buscar | lleva el foco a la búsqueda |
| `Esc` | salir | cierra el diálogo o la foto ampliada, o sale del campo |
| `?` | mostrar atajos | diálogo con esta tabla |

Las letras no actúan si el foco está en un `input`, un `textarea` o un `select`. No hay atajo ni control para aprobar en lote.

## Orden de tabulación

- **Celular:** barra de peligro (no tiene foco: es una nota) → Grabar → Escribir → Equipo → chips → enlaces de la lista.
- **Grabando:** Terminar → Cancelar → Pasar a escribir.
- **Bandeja:** búsqueda → pestañas → filtros → lista → detalle (audio, campos de la ficha) → barra de acciones.

## Lo que no se puede verificar con estas maquetas

- Que se pueda usar con guantes de trabajo a -5 °C, que se lea al sol y el tiempo real de captura: queda para la prueba manual
  T11, con teléfonos reales.
- El comportamiento del deslizador, del arrastre y de las marcas: la maqueta no tiene JS.

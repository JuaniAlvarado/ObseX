# Ola 1 de diseño: tokens y prototipos de campo y de la bandeja HSE

Estado: **propuesta para que el dueño decida tema y marca** (decisiones 5 y 6). No cambia `static/`. En la Ola 2, diseno-ux pasa
los temas a `static/estilos.css` (H8b) y frontend-campo construye las pantallas (H15, H17, H18).

Para verlos, abrí `index.html` con doble clic: no necesita internet ni servidor. Cada prototipo tiene arriba una cinta gris con
"Ver en tema noche" o "Ver en tema sol" (`?tema=noche`).

## Qué hay

| Archivo | Qué muestra |
|---|---|
| `proto.css` | Tokens (capa base y capa semántica de los temas sol y noche) y los componentes. Es el único archivo con colores |
| `tokens.md` | Lista de variables con su valor en cada tema y cómo se llaman hoy (generada) |
| `contraste.md` | Contraste WCAG calculado de cada par de texto y fondo, y de bordes y foco, en los dos temas (generada) |
| `a-captura.html` | Captura en el celular: reposo (Grabar y Escribir del mismo tamaño), Grabando (cronómetro, onda, aviso de ruido), Guardado en el teléfono y modo de prueba |
| `b-peligro.html` | Barra fija de peligro inmediato (regla 5), aviso "Avisá ya" por palabra o chip, la barra encima del ingreso con "Registrar sin entrar", tarjeta urgente |
| `c-foto.html` | Anotación sobre la foto: círculo, flecha, tapar rostro y deshacer, y la foto adjunta |
| `d-chips.html` | Aclaraciones de un toque: gente cerca, si sigue pasando, cuándo lo viste y chips de peligro |
| `e-cola.html` | Estados de la cola con nombres provisorios, "N relatos sin enviar" y Enviar ahora |
| `f-bandeja.html` | Bandeja dividida: lista filtrable; audio, transcripción, foto, ficha con el origen de cada campo, historial del equipo y atajos |
| `g-vistas.html` | Vistas Lista, Kanban (soltar no aprueba) y Analítica (con "se excluyen N simuladas" y la tabla de datos) |
| `h-comparador.html` | Comparador de fotos antes y después: deslizador y lado a lado |
| `capturas/*.png` | Captura de página entera de cada prototipo en sol y noche (celular 390x844 a 2x, escritorio 1366x768) |
| `capturas/verificacion.md` | Cada prototipo abierto sin red, en los dos temas: tipografía, objetivos táctiles y errores de consola (generada) |
| `traspaso-frontend-campo.md` | Componentes, estados, tamaños, tokens y teclado para la Ola 2 |
| `contraste.py`, `capturas.py`, `tema.js` | Herramientas: calcular el contraste y buscar colores sueltos; sacar las capturas; elegir el tema en el prototipo |

Para regenerar todo:

```bash
python docs/propuestas/diseno/ola1/contraste.py --verificar   # contraste.md, tokens.md; falla si hay un color fuera de los tokens
python docs/propuestas/diseno/ola1/capturas.py                # capturas/ y verificacion.md (Playwright, sin red)
```

## Criterios de "hecho"

| Criterio | Resultado | Dónde se ve |
|---|---|---|
| Texto de cuerpo del tema sol a 7:1 o más | Cumple: el mínimo es 8,13 (texto secundario sobre el fondo); el texto principal da 15,64 o más. En noche, el mínimo es 8,02 | `contraste.md` |
| Los demás textos a 4,5:1 o más, en los dos temas | Cumple: el mínimo es 5,75 en sol (rojo como texto sobre el fondo) y 5,56 en noche (blanco sobre el rojo de riesgo) | `contraste.md` |
| Bordes de controles, íconos y foco a 3:1 | Cumple: el mínimo es 4,88 en sol y 3,05 en noche (el bloque "Avisá ya" contra la tarjeta; lleva texto blanco a 5,56) | `contraste.md` (72 de 72 pares) |
| Ningún objetivo táctil de campo por debajo de 56 px | Cumple en los 6 prototipos del celular, en los dos temas (medido en Chromium) | `capturas/verificacion.md` |
| Cada prototipo abre sin red en Chrome, en los dos temas, con su captura | Cumple: 16 de 16 aperturas sin pedidos externos ni errores | `capturas/verificacion.md`, `capturas/` |
| Regla 5 y rótulo simulado donde corresponde | Cumple: la barra está en todas las pantallas del celular; "Simulado" va en las fichas y las listas que vienen de la IA simulada, en el modo de prueba y en la bandeja | capturas |
| Ningún color fuera de la lista de tokens | Cumple: `contraste.py --verificar` no encuentra ningún color fuera del bloque TOKENS ni en los HTML | salida del script |

## Decisión 5: tema

| Opción | Qué es | A favor | En contra |
|---|---|---|---|
| **A. Sol por defecto en el celular y noche a elección (recomendada)** | El celular abre en sol; un control en la cabecera pasa a noche y queda guardado en el teléfono. La PC abre en sol, con noche opcional | Texto de cuerpo AAA con sol directo. Noche para el turno nocturno y la cabina, sin depender del teléfono | Es un control más en la cabecera |
| B. Según el teléfono (`prefers-color-scheme`) | Sigue el modo oscuro del sistema | Cero configuración | Muchos teléfonos están en oscuro todo el día, y al sol se lee peor. Lo decide algo que el operador no ve |
| C. Solo sol | Un tema | Menos para mantener y probar | De noche encandila y gasta más batería en pantallas OLED |

Los dos temas son sólidos: no tienen foto de fondo ni vidrio desenfocado, que hoy hacen imprevisible el contraste y pesan en los
teléfonos de gama baja. La foto queda, como mucho, para la portada.

## Decisión 6: marca

| Opción | Contraste | A favor | En contra |
|---|---|---|---|
| **Petróleo `#0e5c68` (noche `#63b9c6`), recomendada** | blanco sobre petróleo 7,64; texto oscuro sobre petróleo claro 7,11 | No es un color de seguridad (IRAM 10005, ISO 3864, ANSI Z535). Se lee técnico e industrial y deja que rojo y amarillo signifiquen algo | Cambia lo que se vio en el hackathon: hay que rehacer el ícono, `theme-color` y el manifiesto |
| Grafito `#10141a` (la marca es el texto) | blanco sobre grafito 18,47 | Lo más sobrio; cero choque con la seguridad | Sin color propio: botones y estados activos se distinguen menos de los neutros |
| Naranja de hoy `#ff7a1a` | como texto sobre blanco, 2,61 (no sirve); texto oscuro sobre naranja, 7,29; contra el amarillo de seguridad, 1,81 | Continuidad con la aplicación del hackathon | Es ADVERTENCIA en ANSI Z535 y compite con la barra de peligro. No se puede usar como texto en el tema sol |

El rojo de la presentación (blanco sobre `#d92d20`, 4,83) queda descartado como marca: es el color de "Avisá ya". Para probar
otra marca en los prototipos alcanza con cambiar `--marca`, `--marca-sobre`, `--marca-suave` y `--marca-texto` en `proto.css`;
`contraste.py` recalcula la tabla.

## Lo que queda sin verificar

- La lectura al sol y el uso con guantes de trabajo a -5 °C: va a la prueba manual T11, con teléfonos reales.
- Los tiempos reales de captura: la maqueta solo muestra que alcanzan 3 toques.
- Los nombres de los estados de la cola son provisorios hasta que producto-docs los fije.

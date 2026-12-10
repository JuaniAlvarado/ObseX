# Contraste calculado (Ola 1)

Generado por `contraste.py` a partir del bloque TOKENS de `proto.css` (fórmula de luminancia relativa de WCAG 2.x).
Mínimos: **cuerpo** 7:1 en el tema sol y 4,5:1 en noche; **texto** 4,5:1; **no-texto** (bordes de controles, íconos,
foco) 3:1 (WCAG 1.4.11). Un fondo `a+b` es el color `a` con transparencia sobre `b`. ✗ marca un par que no llega.

| Par | Tokens | Tipo | Sol: colores | Sol | Nivel | Noche: colores | Noche | Nivel |
|---|---|---|---|---|---|---|---|---|
| Texto de cuerpo sobre la superficie (tarjetas, ficha) | `--texto` / `--superficie` | cuerpo | #10141a / #ffffff | **18.47** | AAA | #eef1f4 / #181d23 | **14.95** | AAA |
| Texto de cuerpo sobre el fondo de pantalla | `--texto` / `--fondo` | cuerpo | #10141a / #eef0f2 | **16.17** | AAA | #eef1f4 / #0f1317 | **16.45** | AAA |
| Texto de cuerpo sobre superficie 2 (cintas, encabezados de tabla) | `--texto` / `--superficie-2` | cuerpo | #10141a / #f6f7f8 | **17.22** | AAA | #eef1f4 / #20262d | **13.46** | AAA |
| Texto secundario (metadatos, ayudas) sobre la superficie | `--texto-2` / `--superficie` | cuerpo | #3f4852 / #ffffff | **9.29** | AAA | #b4bdc7 / #181d23 | **8.92** | AAA |
| Texto secundario sobre el fondo | `--texto-2` / `--fondo` | cuerpo | #3f4852 / #eef0f2 | **8.13** | AAA | #b4bdc7 / #0f1317 | **9.81** | AAA |
| Texto secundario sobre superficie 2 | `--texto-2` / `--superficie-2` | cuerpo | #3f4852 / #f6f7f8 | **8.66** | AAA | #b4bdc7 / #20262d | **8.02** | AAA |
| Texto de un campo deducido (fondo marca suave) | `--texto` / `--marca-suave` | cuerpo | #10141a / #e3f0f2 | **15.84** | AAA | #eef1f4 / #13333a | **11.86** | AAA |
| Texto de la barra de peligro inmediato | `--peligro-texto` / `--peligro-fondo` | cuerpo | #141000 / #ffd23f | **13.17** | AAA | #141000 / #ffd23f | **13.17** | AAA |
| Texto del rótulo simulado sobre la trama | `--texto` / `--trama+superficie` | cuerpo | #10141a / #ececed | **15.64** | AAA | #eef1f4 / #292e34 | **12.07** | AAA |
| Pantalla Grabando: texto sobre superficie invertida | `--invertido-texto` / `--invertido` | cuerpo | #ffffff / #10141a | **18.47** | AAA | #0f1317 / #eef1f4 | **16.45** | AAA |
| Pantalla Grabando: texto secundario | `--invertido-texto-2` / `--invertido` | texto | #b4bdc7 / #10141a | **9.71** | AAA | #3f4852 / #eef1f4 | **8.20** | AAA |
| Botón Terminar: texto sobre su fondo | `--invertido` / `--invertido-texto` | texto | #10141a / #ffffff | **18.47** | AAA | #eef1f4 / #0f1317 | **16.45** | AAA |
| Botón principal y chip elegido: texto sobre la marca | `--marca-sobre` / `--marca` | texto | #ffffff / #0e5c68 | **7.64** | AAA | #06252a / #63b9c6 | **7.11** | AAA |
| Enlaces y filtros activos (marca como texto) sobre la superficie | `--marca-texto` / `--superficie` | texto | #0e5c68 / #ffffff | **7.64** | AAA | #63b9c6 / #181d23 | **7.50** | AAA |
| Marca como texto sobre marca suave (filtro activo, deducido) | `--marca-texto` / `--marca-suave` | texto | #0e5c68 / #e3f0f2 | **6.55** | AA | #63b9c6 / #13333a | **5.94** | AA |
| Avisá ya, insignia Alta y chip de peligro elegido | `--riesgo-sobre` / `--riesgo-fondo` | texto | #ffffff / #b42318 | **6.57** | AA | #ffffff / #c8281c | **5.56** | AA |
| Rojo como texto (Peligro inmediato en la ficha) sobre la superficie | `--riesgo` / `--superficie` | texto | #b42318 / #ffffff | **6.57** | AA | #ff8a80 / #181d23 | **7.43** | AAA |
| Rojo como texto sobre el fondo | `--riesgo` / `--fondo` | texto | #b42318 / #eef0f2 | **5.75** | AA | #ff8a80 / #0f1317 | **8.17** | AAA |
| Insignia Media | `--media-sobre` / `--media-fondo` | texto | #1b1200 / #f5a524 | **9.08** | AAA | #1b1200 / #f5a524 | **9.08** | AAA |
| Insignia Baja | `--baja-sobre` / `--baja-fondo` | texto | #10141a / #e4e7eb | **14.89** | AAA | #eef1f4 / #2f3740 | **10.64** | AAA |
| Texto de cuerpo sobre la insignia Baja | `--texto` / `--baja-fondo` | texto | #10141a / #e4e7eb | **14.89** | AAA | #eef1f4 / #2f3740 | **10.64** | AAA |
| Tapar rostro: texto sobre la tapa | `--anotacion` / `--anotacion-borde` | texto | #ffd23f / #141000 | **13.17** | AAA | #ffd23f / #141000 | **13.17** | AAA |
| Borde de campos y botones sobre la superficie | `--borde-control` / `--superficie` | no-texto | #5f6975 / #ffffff | **5.58** | pasa 3:1 | #7b8794 / #181d23 | **4.63** | pasa 3:1 |
| Borde de campos y botones sobre el fondo | `--borde-control` / `--fondo` | no-texto | #5f6975 / #eef0f2 | **4.88** | pasa 3:1 | #7b8794 / #0f1317 | **5.09** | pasa 3:1 |
| Botón principal (marca) contra la superficie | `--marca` / `--superficie` | no-texto | #0e5c68 / #ffffff | **7.64** | pasa 3:1 | #63b9c6 / #181d23 | **7.50** | pasa 3:1 |
| Botón principal (marca) contra el fondo | `--marca` / `--fondo` | no-texto | #0e5c68 / #eef0f2 | **6.69** | pasa 3:1 | #63b9c6 / #0f1317 | **8.25** | pasa 3:1 |
| Onda y punto de Grabando sobre la superficie invertida | `--onda` / `--invertido` | no-texto | #63b9c6 / #10141a | **8.17** | pasa 3:1 | #0e5c68 / #eef1f4 | **6.74** | pasa 3:1 |
| Bloque Avisá ya contra la superficie | `--riesgo-fondo` / `--superficie` | no-texto | #b42318 / #ffffff | **6.57** | pasa 3:1 | #c8281c / #181d23 | **3.05** | pasa 3:1 |
| Tilde de Guardado y borde de Hecho (ok) | `--ok` / `--superficie` | no-texto | #157347 / #ffffff | **5.87** | pasa 3:1 | #4fd39a / #181d23 | **8.97** | pasa 3:1 |
| Chip de peligro sin elegir: borde rojo | `--riesgo` / `--superficie` | no-texto | #b42318 / #ffffff | **6.57** | pasa 3:1 | #ff8a80 / #181d23 | **7.43** | pasa 3:1 |
| Anillo de foco sobre la superficie | `--foco` / `--superficie` | no-texto | #10141a / #ffffff | **18.47** | pasa 3:1 | #eef1f4 / #181d23 | **14.95** | pasa 3:1 |
| Anillo de foco sobre el fondo | `--foco` / `--fondo` | no-texto | #10141a / #eef0f2 | **16.17** | pasa 3:1 | #eef1f4 / #0f1317 | **16.45** | pasa 3:1 |
| Anillo de foco contra su filo | `--foco` / `--foco-halo` | no-texto | #10141a / #ffffff | **18.47** | pasa 3:1 | #eef1f4 / #0f1317 | **16.45** | pasa 3:1 |
| Filo del foco contra la marca (botón principal enfocado) | `--foco-halo` / `--marca` | no-texto | #ffffff / #0e5c68 | **7.64** | pasa 3:1 | #0f1317 / #63b9c6 | **8.25** | pasa 3:1 |
| Marca de anotación (amarillo) contra su borde oscuro | `--anotacion` / `--anotacion-borde` | no-texto | #ffd23f / #141000 | **13.17** | pasa 3:1 | #ffd23f / #141000 | **13.17** | pasa 3:1 |
| Barra de peligro: filete inferior contra el fondo (sol) | `--peligro-texto` / `--fondo` | no-texto | #141000 / #eef0f2 | **16.65** | pasa 3:1 | — | — | no aplica |
| Barra de peligro: amarillo contra el fondo (noche) | `--peligro-fondo` / `--fondo` | no-texto | — | — | no aplica | #ffd23f / #0f1317 | **12.92** | pasa 3:1 |

Resultado: **72 de 72 pares llegan a su mínimo**.

Pares que no se miden a propósito: el filete de prioridad de 6 px y el ámbar o gris de las insignias contra la tarjeta son
decorativos (la prioridad siempre va con forma y palabra, WCAG 1.4.1); las ilustraciones de las fotos de ejemplo no son texto.

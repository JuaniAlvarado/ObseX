# Tokens propuestos (Ola 1)

Generado por `contraste.py` desde `proto.css`. Los componentes solo usan la **capa semántica**; la **capa base** son los
valores crudos y no se usa directo. El tema sol es el claro de alto contraste (celular, por defecto); noche es el oscuro sólido.

## Capa semántica (cambia con el tema)

| Token | Sol | Noche | Hoy en `static/estilos.css` |
|---|---|---|---|
| `--anotacion` | `var(--amarillo-seg)` → #ffd23f | `var(--amarillo-seg)` → #ffd23f | nuevo |
| `--anotacion-borde` | `var(--amarillo-seg-sobre)` → #141000 | `var(--amarillo-seg-sobre)` → #141000 | nuevo |
| `--baja` | `var(--gris-600)` → #3f4852 | `var(--noche-5)` → #b4bdc7 | nuevo |
| `--baja-fondo` | `var(--gris-200)` → #e4e7eb | `var(--noche-3)` → #2f3740 | `--baja` (azul, sale) |
| `--baja-sobre` | `var(--gris-900)` → #10141a | `var(--noche-6)` → #eef1f4 | nuevo |
| `--borde` | `var(--gris-300)` → #c9cfd6 | `var(--noche-3)` → #2f3740 | `--linea` |
| `--borde-control` | `var(--gris-500)` → #5f6975 | `var(--noche-4)` → #7b8794 | `--linea` (no llega a 3:1) |
| `--foco` | `var(--gris-900)` → #10141a | `var(--noche-6)` → #eef1f4 | `--foco` |
| `--foco-halo` | `var(--gris-0)` → #ffffff | `var(--noche-0)` → #0f1317 | `--foco-halo` |
| `--fondo` | `var(--gris-100)` → #eef0f2 | `var(--noche-0)` → #0f1317 | `--papel` |
| `--invertido` | `var(--gris-900)` → #10141a | `var(--noche-6)` → #eef1f4 | nuevo |
| `--invertido-texto` | `var(--gris-0)` → #ffffff | `var(--noche-0)` → #0f1317 | nuevo |
| `--invertido-texto-2` | `var(--noche-5)` → #b4bdc7 | `var(--gris-600)` → #3f4852 | nuevo |
| `--marca` | `var(--petroleo-700)` → #0e5c68 | `var(--petroleo-300)` → #63b9c6 | `--acento` |
| `--marca-sobre` | `var(--gris-0)` → #ffffff | `var(--petroleo-900)` → #06252a | `--acento-sobre` |
| `--marca-suave` | `var(--petroleo-100)` → #e3f0f2 | `var(--petroleo-800)` → #13333a | nuevo |
| `--marca-texto` | `var(--petroleo-700)` → #0e5c68 | `var(--petroleo-300)` → #63b9c6 | nuevo |
| `--media` | `var(--ambar-800)` → #8a4b00 | `var(--ambar-400)` → #f5a524 | nuevo |
| `--media-fondo` | `var(--ambar-400)` → #f5a524 | `var(--ambar-400)` → #f5a524 | `--media` |
| `--media-sobre` | `var(--ambar-950)` → #1b1200 | `var(--ambar-950)` → #1b1200 | nuevo |
| `--media-suave` | `var(--ambar-50)` → #fff4e0 | `var(--ambar-900)` → #33260a | nuevo |
| `--ok` | `var(--verde-700)` → #157347 | `var(--verde-300)` → #4fd39a | `--ok` |
| `--ok-suave` | `var(--verde-50)` → #e6f4ec | `var(--verde-950)` → #12301f | nuevo |
| `--onda` | `var(--petroleo-300)` → #63b9c6 | `var(--petroleo-700)` → #0e5c68 | nuevo |
| `--peligro-fondo` | `var(--amarillo-seg)` → #ffd23f | `var(--amarillo-seg)` → #ffd23f | `--peligro-fondo` |
| `--peligro-texto` | `var(--amarillo-seg-sobre)` → #141000 | `var(--amarillo-seg-sobre)` → #141000 | `--peligro-texto` |
| `--riesgo` | `var(--rojo-700)` → #b42318 | `var(--rojo-300)` → #ff8a80 | `--riesgo-texto` |
| `--riesgo-fondo` | `var(--rojo-700)` → #b42318 | `var(--rojo-600)` → #c8281c | `--alta` |
| `--riesgo-sobre` | `var(--gris-0)` → #ffffff | `var(--gris-0)` → #ffffff | nuevo |
| `--riesgo-suave` | `var(--rojo-50)` → #fdecea | `var(--rojo-950)` → #3a1714 | nuevo |
| `--sombra` | `0 1px 2px rgba(16, 20, 26, .12)` → 0 1px 2px rgba(16, 20, 26, .12) | `none` → none | nuevo |
| `--superficie` | `var(--gris-0)` → #ffffff | `var(--noche-1)` → #181d23 | `--tarjeta` |
| `--superficie-2` | `var(--gris-50)` → #f6f7f8 | `var(--noche-2)` → #20262d | `--tarjeta-2` |
| `--texto` | `var(--gris-900)` → #10141a | `var(--noche-6)` → #eef1f4 | `--tinta` |
| `--texto-2` | `var(--gris-600)` → #3f4852 | `var(--noche-5)` → #b4bdc7 | `--suave` |
| `--trama` | `rgba(16, 20, 26, .08)` → rgba(16, 20, 26, .08) | `rgba(238, 241, 244, .08)` → rgba(238, 241, 244, .08) | nuevo |
| `--velo` | `rgba(16, 20, 26, .55)` → rgba(16, 20, 26, .55) | `rgba(0, 0, 0, .6)` → rgba(0, 0, 0, .6) | nuevo |

## Capa base y medidas (iguales en los dos temas)

| Token | Valor |
|---|---|
| `--gris-0` | `#ffffff` |
| `--gris-50` | `#f6f7f8` |
| `--gris-100` | `#eef0f2` |
| `--gris-200` | `#e4e7eb` |
| `--gris-300` | `#c9cfd6` |
| `--gris-500` | `#5f6975` |
| `--gris-600` | `#3f4852` |
| `--gris-900` | `#10141a` |
| `--noche-0` | `#0f1317` |
| `--noche-1` | `#181d23` |
| `--noche-2` | `#20262d` |
| `--noche-3` | `#2f3740` |
| `--noche-4` | `#7b8794` |
| `--noche-5` | `#b4bdc7` |
| `--noche-6` | `#eef1f4` |
| `--petroleo-700` | `#0e5c68` |
| `--petroleo-100` | `#e3f0f2` |
| `--petroleo-300` | `#63b9c6` |
| `--petroleo-800` | `#13333a` |
| `--petroleo-900` | `#06252a` |
| `--rojo-700` | `#b42318` |
| `--rojo-600` | `#c8281c` |
| `--rojo-50` | `#fdecea` |
| `--rojo-300` | `#ff8a80` |
| `--rojo-950` | `#3a1714` |
| `--ambar-800` | `#8a4b00` |
| `--ambar-400` | `#f5a524` |
| `--ambar-50` | `#fff4e0` |
| `--ambar-950` | `#1b1200` |
| `--ambar-900` | `#33260a` |
| `--verde-700` | `#157347` |
| `--verde-50` | `#e6f4ec` |
| `--verde-300` | `#4fd39a` |
| `--verde-950` | `#12301f` |
| `--amarillo-seg` | `#ffd23f` |
| `--amarillo-seg-sobre` | `#141000` |
| `--ilus-cielo` | `#9fb3c4` |
| `--ilus-suelo` | `#6b6558` |
| `--ilus-metal` | `#8d99a6` |
| `--ilus-metal-osc` | `#4b5560` |
| `--ilus-aceite` | `#2a2116` |
| `--ilus-piel` | `#c99a78` |
| `--ilus-ropa` | `#e2732a` |
| `--ilus-casco` | `#f2f2ee` |
| `--ilus-limpio` | `#a59e8f` |
| `--fuente` | `"Plus Jakarta Sans", system-ui, "Segoe UI", Roboto, Arial, sans-serif` |
| `--mono` | `ui-monospace, "Cascadia Mono", Consolas, "SF Mono", Menlo, monospace` |
| `--tx-xs` | `12px` |
| `--tx-s` | `14px` |
| `--tx-m` | `16px` |
| `--tx-l` | `18px` |
| `--tx-xl` | `22px` |
| `--tx-2xl` | `28px` |
| `--tx-3xl` | `36px` |
| `--e-1` | `4px` |
| `--e-2` | `8px` |
| `--e-3` | `12px` |
| `--e-4` | `16px` |
| `--e-5` | `24px` |
| `--e-6` | `32px` |
| `--e-7` | `48px` |
| `--r-control` | `8px` |
| `--r-tarjeta` | `12px` |
| `--r-chip` | `999px` |
| `--toque-min` | `48px` |
| `--toque` | `56px` |
| `--toque-principal` | `64px` |
| `--grabar` | `160px` |
| `--borde-ancho` | `1px` |
| `--borde-control-ancho` | `2px` |
| `--foco-ancho` | `3px` |
| `--filete-prioridad` | `6px` |

Renombres respecto de hoy: `--papel` → `--fondo`, `--tarjeta` → `--superficie`, `--tinta` → `--texto`, `--suave` →
`--texto-2`, `--linea` → `--borde` y `--borde-control`, `--acento` → `--marca`, `--alta` → `--riesgo-fondo`. Salen `--baja`
azul, `--error` (pasa a `--riesgo` solo si es riesgo a personas; un error del sistema es neutro) y las variables de vidrio
(`--vidrio`, `--vidrio-borde`, `--vidrio-brillo`, `--desenfoque`, `--foto`).

# Verificación de los prototipos (Ola 1)

Generado por `capturas.py`: Chromium de Playwright, sin red (`offline` y todo pedido que no sea `file://` bloqueado),
celular a 390x844 y escritorio a 1366x768, captura de la página entera. Mínimo táctil: 56 px en el celular (alto y ancho);
48 px en el escritorio (se usa con mouse y teclado). La cinta gris de arriba es del prototipo, no de la aplicación, y no se mide.

| Prototipo | Tema | Captura | Abre sin red | Tipografía embebida | Objetivos táctiles | Errores de consola |
|---|---|---|---|---|---|---|
| `a-captura.html` | sol | `capturas/a-captura-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `a-captura.html` | noche | `capturas/a-captura-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `b-peligro.html` | sol | `capturas/b-peligro-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `b-peligro.html` | noche | `capturas/b-peligro-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `c-foto.html` | sol | `capturas/c-foto-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `c-foto.html` | noche | `capturas/c-foto-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `d-chips.html` | sol | `capturas/d-chips-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `d-chips.html` | noche | `capturas/d-chips-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `e-cola.html` | sol | `capturas/e-cola-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `e-cola.html` | noche | `capturas/e-cola-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `h-comparador.html` | sol | `capturas/h-comparador-sol.png` | sí | sí | 56 px: todos llegan | ninguno |
| `h-comparador.html` | noche | `capturas/h-comparador-noche.png` | sí | sí | 56 px: todos llegan | ninguno |
| `f-bandeja.html` | sol | `capturas/f-bandeja-sol.png` | sí | sí | 48 px: todos llegan | ninguno |
| `f-bandeja.html` | noche | `capturas/f-bandeja-noche.png` | sí | sí | 48 px: todos llegan | ninguno |
| `g-vistas.html` | sol | `capturas/g-vistas-sol.png` | sí | sí | 48 px: todos llegan | ninguno |
| `g-vistas.html` | noche | `capturas/g-vistas-noche.png` | sí | sí | 48 px: todos llegan | ninguno |

Resultado: 16 de 16 aperturas sin fallas.

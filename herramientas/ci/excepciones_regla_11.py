"""Colores escritos a mano que ya estaban el 10/12/2026 (equipo-y-propuestas, 18147db), para regla_11.py.

No se arreglaron en la Ola 1: los decide el dueño de cada archivo con diseno-ux. Al pasarlos a variables de :root,
borrá la línea; regla_11.py avisa cuando una excepción ya no aparece. Clave: (archivo, color en minúsculas y sin
espacios). Valor: fecha, quién decide y las líneas donde estaba ese día (solo como referencia; cambian con el archivo).
"""

EXCEPCIONES = {
    # static/pc.js: 2 colores; decide plataforma-entrega (QR negro sobre blanco; con diseno-ux)
    ('static/pc.js', '#000'): "10/12/2026 · líneas 39",
    ('static/pc.js', '#fff'): "10/12/2026 · líneas 38",
}

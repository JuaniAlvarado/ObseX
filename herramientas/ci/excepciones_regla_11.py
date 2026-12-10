"""Colores escritos a mano que ya estaban el 10/12/2026 (equipo-y-propuestas, 18147db), para regla_11.py.

No se arreglaron en la Ola 1: los decide el dueño de cada archivo con diseno-ux. Al pasarlos a variables de :root,
borrá la línea; regla_11.py avisa cuando una excepción ya no aparece. Clave: (archivo, color en minúsculas y sin
espacios). Valor: fecha, quién decide y las líneas donde estaba ese día (solo como referencia; cambian con el archivo).
"""

EXCEPCIONES = {
    # static/acceso.js: 2 colores; decide frontend-campo (logo en línea; con diseno-ux)
    ('static/acceso.js', '#0b0f14'): "10/12/2026 · líneas 9",
    ('static/acceso.js', '#ff7a1a'): "10/12/2026 · líneas 9",
    # static/equipos.js: 2 colores; decide frontend-campo (QR negro sobre blanco; con diseno-ux)
    ('static/equipos.js', '#000'): "10/12/2026 · líneas 31",
    ('static/equipos.js', '#fff'): "10/12/2026 · líneas 30",
    # static/holograma.js: 5 colores; decide frontend-campo (dibujo en canvas del instructivo 3D; con diseno-ux)
    ('static/holograma.js', '#020a0f'): "10/12/2026 · líneas 181",
    ('static/holograma.js', '#1a1200'): "10/12/2026 · líneas 279",
    ('static/holograma.js', 'rgba(0,0,0,0)'): "10/12/2026 · líneas 183",
    ('static/holograma.js', 'rgba(2,14,20,0.88)'): "10/12/2026 · líneas 277",
    ('static/holograma.js', 'rgba(30,150,180,0.22)'): "10/12/2026 · líneas 183",
    # static/pc.js: 2 colores; decide plataforma-entrega (QR negro sobre blanco; con diseno-ux)
    ('static/pc.js', '#000'): "10/12/2026 · líneas 39",
    ('static/pc.js', '#fff'): "10/12/2026 · líneas 38",
}

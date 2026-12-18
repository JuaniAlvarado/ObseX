"""Errores de las reglas del producto, sin HTTP (ADR 0009).

Un servicio que rechaza un pedido levanta `Rechazo(codigo, detalle)`. Un solo manejador en app/main.py lo convierte en la
misma respuesta que daba HTTPException: `{"detail": detalle}` con ese código.
"""


class Rechazo(Exception):
    def __init__(self, codigo, detalle):
        super().__init__(detalle)
        self.codigo = codigo
        self.detalle = detalle

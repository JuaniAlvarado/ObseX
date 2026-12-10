"""Estado de la aplicación de PC. Lo escribe obsex_pc.py (que arranca el servidor, el túnel y la ventana)
y lo lee la API para mostrarlo en la pantalla "Celular" de la aplicación."""

ESTADO = {
    "gestionado": False,      # True cuando el servidor lo arrancó obsex_pc.py
    "puerto": None,
    "tunel": {"estado": "no_gestionado", "detalle": ""},   # no_gestionado | no_instalado | iniciando | activo | error
    "pin_generado": False,    # True si el PIN del revisor se generó solo al arrancar
    "apagar": None,           # threading.Event que apaga la aplicación (lo pone obsex_pc.py)
}

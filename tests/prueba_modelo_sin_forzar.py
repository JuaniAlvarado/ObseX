#!/usr/bin/env python3
"""Prueba de la llamada a Claude con un modelo que no acepta que se le obligue a usar la herramienta
(responde HTTP 400 "tool_choice ... not supported for this model"). Usa un servidor falso: no llama a Anthropic.

  python tests/prueba_modelo_sin_forzar.py
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
PUERTO = 8961
pedidos = []
FICHA = {"transcripcion_limpia": "En la bomba P-101 hay una pérdida de aceite debajo del sello.", "observaciones": [{
    "resumen": "Revisar pérdida de aceite en la P-101", "tipo_condicion": "derrame_o_fuga", "lugar": "bomba P-101",
    "tarea_en_curso": None, "descripcion": "Pérdida de aceite debajo del sello.", "potencial_dano": "resbalón",
    "exposicion_personas": "si", "control_afectado": None, "accion_inmediata": None, "casi_accidente_o_evento": False,
    "urgente_ahora": False, "prioridad_sugerida": "media", "motivo_prioridad": "Hay una persona trabajando al lado.",
    "faltantes": [], "repregunta": None, "inferido": []}]}


class Falso(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        j = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)))
        pedidos.append(j)
        modelo, tc = j.get("model"), j.get("tool_choice")
        if modelo != "modelo-clasico" and tc and tc.get("type") in ("tool", "any"):
            codigo, cuerpo = 400, {"type": "error", "error": {"type": "invalid_request_error",
                                   "message": 'tool_choice: type "tool" and "any" are not supported for this model.'}}
        elif modelo == "modelo-que-escribe":
            codigo, cuerpo = 200, {"stop_reason": "end_turn", "content": [
                {"type": "thinking", "thinking": "..."}, {"type": "text", "text": "Acá va:\n```json\n" + json.dumps(FICHA) + "\n```"}]}
        elif modelo == "modelo-cortado":
            codigo, cuerpo = 200, {"stop_reason": "max_tokens", "content": [{"type": "thinking", "thinking": "..."}]}
        else:
            codigo, cuerpo = 200, {"stop_reason": "tool_use", "content": [
                {"type": "thinking", "thinking": "..."}, {"type": "tool_use", "id": "t1", "name": "registrar_observaciones", "input": FICHA}]}
        datos = json.dumps(cuerpo).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


ok = fallos = 0


def chequeo(nombre, cond, detalle=""):
    global ok, fallos
    if cond:
        ok += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


srv = HTTPServer(("127.0.0.1", PUERTO), Falso)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(ANTHROPIC_API_KEY="clave-falsa", ANTHROPIC_URL=f"http://127.0.0.1:{PUERTO}/v1/messages", MODO="")
from app import ia  # noqa: E402

RELATO = "En la bomba P-101 hay una pérdida de aceite debajo del sello y un compañero está limpiando al lado."

os.environ["ANTHROPIC_MODEL"] = "modelo-que-razona"
salida, intentos, error, modo = ia.estructurar(RELATO)
chequeo("con un modelo que no acepta la herramienta obligatoria, igual sale la ficha", bool(salida) and not error and modo == "real", (error, modo))
chequeo("lo resuelve dentro del mismo intento", intentos == 1, intentos)
chequeo("primero prueba obligando y después sin obligar", len(pedidos) == 2 and "tool_choice" in pedidos[0] and "tool_choice" not in pedidos[1], [p.get("tool_choice") for p in pedidos])
chequeo("sin obligar, la instrucción pide usar la herramienta y hay más lugar para razonar",
        "registrar_observaciones" in pedidos[1]["system"][-160:] and pedidos[1]["max_tokens"] >= 8000 and pedidos[1]["tools"][0]["name"] == "registrar_observaciones")
pedidos.clear()
salida, intentos, error, modo = ia.estructurar(RELATO)
chequeo("la segunda vez ya no pierde tiempo probando", len(pedidos) == 1 and "tool_choice" not in pedidos[0] and bool(salida), pedidos[:1] and pedidos[0].get("tool_choice"))

pedidos.clear()
os.environ["ANTHROPIC_MODEL"] = "modelo-que-escribe"
salida, intentos, error, modo = ia.estructurar(RELATO)
chequeo("si el modelo contesta la ficha en texto, también se acepta", bool(salida) and salida["observaciones"][0]["lugar"] == "bomba P-101", error)

pedidos.clear()
os.environ["ANTHROPIC_MODEL"] = "modelo-cortado"
salida, intentos, error, modo = ia.estructurar(RELATO)
chequeo("si la respuesta queda cortada, lo dice y pasa a completar a mano", salida is None and "cortada" in (error or ""), error)

pedidos.clear()
os.environ["ANTHROPIC_MODEL"] = "modelo-clasico"
salida, intentos, error, modo = ia.estructurar(RELATO)
chequeo("un modelo que sí la acepta sigue igual que antes, con un solo pedido", bool(salida) and len(pedidos) == 1 and pedidos[0]["tool_choice"]["type"] == "tool" and pedidos[0]["max_tokens"] == 2500, error)

print(f"\n{ok} chequeos bien, {fallos} con falla")
sys.exit(1 if fallos else 0)

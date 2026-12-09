#!/usr/bin/env python3
"""Prueba el camino "real" de la aplicación (transcripción + modelo) contra un servidor FALSO que imita
la forma de las respuestas de ElevenLabs y de la API de Claude.

QUÉ PRUEBA: que la aplicación arma bien los pedidos HTTP (cabeceras, multipart, herramienta obligatoria,
imagen en base64), lee bien las respuestas, reintenta cuando el modelo devuelve algo inválido o falla,
y deja "a mano" lo que no pudo procesar.
QUÉ NO PRUEBA: los servicios reales. Eso solo se prueba con las claves de verdad (ver docs/GUIA.md).

  python tests/prueba_llamadas_externas.py
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.ia import estructurar_simulado  # noqa: E402
from prueba_api import Cliente, multipart  # noqa: E402

PUERTO_FALSO, PUERTO_APP = 8112, 8111
registro = []  # lo que recibió el servidor falso
ok = fallos = 0


def chequeo(nombre, cond, detalle=""):
    global ok, fallos
    if cond:
        ok += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


class Falso(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _responder(self, codigo, cuerpo):
        datos = json.dumps(cuerpo).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_POST(self):
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = self.rfile.read(largo)
        if self.path == "/v1/speech-to-text":
            modelo = ""
            if b'name="model_id"' in cuerpo:
                modelo = cuerpo.split(b'name="model_id"\r\n\r\n', 1)[1].split(b"\r\n", 1)[0].decode()
            registro.append({"api": "stt", "clave": self.headers.get("xi-api-key"), "modelo": modelo,
                             "tiene_archivo": b'name="file"' in cuerpo, "idioma_spa": b"spa" in cuerpo})
            if modelo == "scribe_v3" and os.environ.get("FALSO_422_V3") == "1":
                return self._responder(422, {"detail": "model_id no soportado"})
            return self._responder(200, {"text": "Hay una pérdida de aceite en la bomba del pad 5 y el operador está limpiando al lado.",
                                         "language_code": "spa"})
        if self.path == "/v1/messages":
            j = json.loads(cuerpo)
            texto = [b for b in j["messages"][0]["content"] if b["type"] == "text"][0]["text"]
            tiene_img = any(b["type"] == "image" for b in j["messages"][0]["content"])
            registro.append({"api": "claude", "clave": self.headers.get("x-api-key"), "version": self.headers.get("anthropic-version"),
                             "modelo": j.get("model"), "tool_choice": j.get("tool_choice"), "tiene_imagen": tiene_img,
                             "tools": [t["name"] for t in j.get("tools", [])], "reintento": "[Aviso del sistema]" in texto,
                             "bloque_equipo": texto.startswith("[Equipo identificado por QR: código P-101;")})
            if "FORZAR_500" in texto:
                return self._responder(500, {"error": "boom"})
            relato = texto.split("\n\n[Aviso")[0]
            if relato.startswith("[Equipo identificado por QR"):
                relato = relato.split("]\n\n", 1)[1]
            salida = estructurar_simulado(relato)
            if "FORZAR_ESQUEMA_MALO" in texto and "[Aviso del sistema]" not in texto and salida["observaciones"]:
                salida["observaciones"][0]["prioridad_sugerida"] = "urgentisima"
            return self._responder(200, {"content": [{"type": "text", "text": "ok"},
                                                      {"type": "tool_use", "name": "registrar_observaciones", "input": salida}]})
        self._responder(404, {})


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PUERTO_FALSO), Falso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    datos = tempfile.mkdtemp(prefix="obsex_ext_")
    env = dict(os.environ, OBSEX_DATOS=datos, ANTHROPIC_API_KEY="clave-anthropic-falsa", ELEVENLABS_API_KEY="clave-eleven-falsa",
               ANTHROPIC_URL=f"http://127.0.0.1:{PUERTO_FALSO}/v1/messages",
               ELEVENLABS_STT_URL=f"http://127.0.0.1:{PUERTO_FALSO}/v1/speech-to-text", FALSO_422_V3="1")
    env.pop("MODO", None)
    os.environ["FALSO_422_V3"] = "1"
    app = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PUERTO_APP),
                            "--log-level", "warning"], cwd=str(RAIZ), env=env)
    try:
        time.sleep(2.5)
        c = Cliente(f"http://127.0.0.1:{PUERTO_APP}")
        s, e = c.json("GET", "/api/estado")
        chequeo("con claves arranca en modo real (estructura y voz)", e["modo_estructura"] == "real" and e["modo_transcripcion"] == "real", e)
        chequeo("el modelo por defecto es claude-sonnet-5-5", e["modelo"] == "claude-sonnet-5-5", e)

        print("Audio -> texto -> estructura (con foto)")
        foto = base64.b64decode("/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=")
        rid, s, j = c.alta("", audio=b"\x1aE\xdf\xa3" + b"0" * 4000, foto=foto)
        chequeo("alta con audio y foto", s == 201, (s, j))
        r = c.esperar(rid)
        chequeo("queda 'listo' y en modo real", bool(r) and r["estado"] == "listo" and r["modo"] == "real", r)
        stt = [x for x in registro if x["api"] == "stt"]
        cl = [x for x in registro if x["api"] == "claude"]
        chequeo("la transcripción llevó la clave, el archivo y el idioma", bool(stt) and stt[0]["clave"] == "clave-eleven-falsa" and stt[0]["tiene_archivo"] and stt[0]["idioma_spa"], stt[:1])
        chequeo("con 422 en scribe_v3 reintenta con scribe_v2", [x["modelo"] for x in stt][:2] == ["scribe_v3", "scribe_v2"], [x["modelo"] for x in stt])
        chequeo("Claude recibe clave, versión y herramienta obligatoria",
                bool(cl) and cl[0]["clave"] == "clave-anthropic-falsa" and cl[0]["version"] == "2023-06-01"
                and cl[0]["tool_choice"] == {"type": "tool", "name": "registrar_observaciones"} and cl[0]["tools"] == ["registrar_observaciones"], cl[:1])
        chequeo("la foto viaja a Claude como imagen", bool(cl) and cl[0]["tiene_imagen"] is True, cl[:1])
        chequeo("la transcripción llegó al relato", "pérdida de aceite" in (r["transcripcion"] or "") if r else False, r)
        chequeo("la observación quedó cargada", bool(r) and len(r["observaciones"]) == 1 and r["observaciones"][0]["prioridad"] in ("alta", "media", "baja"), r)

        print("Registro que viene de un QR de equipo")
        antes = len([x for x in registro if x["api"] == "claude"])
        ridq, _, _ = c.alta("Hay una pérdida de aceite debajo del sello.", equipo="P-101")
        rq = c.esperar(ridq)
        nuevos = [x for x in registro if x["api"] == "claude"][antes:]
        chequeo("el modelo recibe el equipo del QR al principio del mensaje", bool(nuevos) and nuevos[0]["bloque_equipo"] is True, nuevos)
        chequeo("si el modelo deja el lugar vacío, se completa con el equipo del QR",
                bool(rq) and rq["observaciones"] and "P-101" in (rq["observaciones"][0]["lugar"] or "") and "lugar" not in rq["observaciones"][0]["faltantes"], rq)

        print("El modelo devuelve algo inválido")
        antes = len([x for x in registro if x["api"] == "claude"])
        rid2, _, _ = c.alta("FORZAR_ESQUEMA_MALO hay una pérdida de aceite en el pad 2")
        r2 = c.esperar(rid2)
        nuevos = [x for x in registro if x["api"] == "claude"][antes:]
        chequeo("reintenta una vez avisando del error de esquema", len(nuevos) == 2 and nuevos[1]["reintento"] is True, nuevos)
        chequeo("y termina bien tras el reintento", bool(r2) and r2["estado"] == "listo" and r2["observaciones"], r2)
        s, det = c.json("GET", f"/api/observaciones/{rid2}/0")
        chequeo("el detalle registra 2 intentos", det.get("intentos_ia") == 2, det.get("intentos_ia"))

        print("El modelo falla siempre")
        rid3, _, _ = c.alta("FORZAR_500 pérdida en la manguera")
        r3 = c.esperar(rid3, seg=60)
        chequeo("pasa a 'a_mano' y explica el error", bool(r3) and r3["estado"] == "a_mano" and "HTTP 500" in (r3["error"] or ""), r3)
        s, b = c.json("GET", "/api/bandeja?filtro=pendientes")
        manual = [i for i in b["items"] if i["registro_id"] == rid3]
        chequeo("queda en la bandeja para completar a mano", len(manual) == 1 and manual[0]["origen"] == "manual", manual)
        chequeo("el relato original se conserva en la observación manual",
                "pérdida en la manguera" in c.json("GET", f"/api/observaciones/{rid3}/0")[1]["datos_final"]["descripcion"])
    finally:
        app.terminate()
        srv.shutdown()
    print(f"\n{ok} chequeos bien, {fallos} con falla")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()

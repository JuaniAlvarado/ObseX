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
servicio = {"caido": True}  # para "FALLA_TEMPORAL": el modelo falla hasta que la prueba lo "levanta"
ESPERA_S = 2      # ANTHROPIC_TIMEOUT_S y ELEVENLABS_TIMEOUT_S de la instancia: el falso tarda más con "FORZAR_DEMORA"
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

    def _crudo(self, codigo, datos, tipo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def _demorar(self):
        time.sleep(ESPERA_S + 2)
        try:
            self._responder(200, {"content": []})
        except OSError:
            pass  # la aplicación ya cortó por tiempo: es lo que se quiere probar

    def do_POST(self):
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = self.rfile.read(largo)
        if self.path == "/v1/speech-to-text":
            modelo = ""
            if b'name="model_id"' in cuerpo:
                modelo = cuerpo.split(b'name="model_id"\r\n\r\n', 1)[1].split(b"\r\n", 1)[0].decode()
            registro.append({"api": "stt", "clave": self.headers.get("xi-api-key"), "modelo": modelo,
                             "tiene_archivo": b'name="file"' in cuerpo, "idioma_spa": b"spa" in cuerpo})
            if b"STT_HTML" in cuerpo:
                return self._crudo(200, b"<html><body>Proxy: acceso bloqueado</body></html>", "text/html")
            if b"STT_DEMORA" in cuerpo:
                return self._demorar()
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
            if "FORZAR_HTML" in texto:
                return self._crudo(200, b"<html><body>502 Bad Gateway</body></html>", "text/html")
            if "FORZAR_LISTA" in texto:
                return self._crudo(200, b'[{"type": "text", "text": "hola"}]', "application/json")
            if "FORZAR_BLOQUES_RAROS" in texto:
                return self._responder(200, {"content": ["texto suelto", None, 3], "stop_reason": "end_turn"})
            if "FORZAR_DEMORA" in texto:
                return self._demorar()
            if "FORZAR_500" in texto or ("FALLA_TEMPORAL" in texto and servicio["caido"]):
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
               ELEVENLABS_STT_URL=f"http://127.0.0.1:{PUERTO_FALSO}/v1/speech-to-text", FALSO_422_V3="1",
               ANTHROPIC_TIMEOUT_S=str(ESPERA_S), ELEVENLABS_TIMEOUT_S=str(ESPERA_S))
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

        print("Reintentar: el servicio falla y después vuelve")
        rid4, _, _ = c.alta("FALLA_TEMPORAL hay una pérdida de aceite en la bomba del pad 4 y el operador está al lado.")
        r4 = c.esperar(rid4, seg=60)
        chequeo("con el servicio caído queda 'a_mano'", bool(r4) and r4["estado"] == "a_mano" and "HTTP 500" in (r4["error"] or ""), r4)
        s, det = c.json("GET", f"/api/observaciones/{rid4}/0")
        chequeo("el detalle ofrece reintentar", det.get("puede_reintentar") is True and det.get("registro_estado") == "a_mano", det.get("puede_reintentar"))
        intentos_antes = det.get("intentos_ia") or 0
        servicio["caido"] = False
        antes = len([x for x in registro if x["api"] == "claude"])
        s1, j1 = c.json("POST", f"/api/registros/{rid4}/reintentar")
        s2, j2 = c.json("POST", f"/api/registros/{rid4}/reintentar")
        chequeo("el reintento se acepta (202)", s1 == 202 and j1.get("duplicado") is False, (s1, j1))
        chequeo("apretar dos veces no lanza otro proceso", s2 == 200 and j2.get("duplicado") is True, (s2, j2))
        r4 = c.esperar(rid4, seg=60)
        nuevos = [x for x in registro if x["api"] == "claude"][antes:]
        chequeo("y se recupera: queda 'listo', en modo real, ordenado por la IA",
                bool(r4) and r4["estado"] == "listo" and r4["modo"] == "real" and r4["observaciones"]
                and r4["observaciones"][0]["origen"] == "ia", r4)
        chequeo("con un solo pedido al modelo", len(nuevos) == 1, len(nuevos))
        s, det = c.json("GET", f"/api/observaciones/{rid4}/0")
        chequeo("conserva lo anterior: suma los intentos y dice por qué había fallado",
                det.get("intentos_ia") == intentos_antes + 1 and "Antes había fallado" in (det.get("error") or "") and "HTTP 500" in (det.get("error") or ""),
                (det.get("intentos_ia"), det.get("error")))
        chequeo("la ficha nueva queda pendiente de revisión y ya no ofrece reintentar",
                det.get("estado") == "pendiente" and det.get("puede_reintentar") is False, (det.get("estado"), det.get("puede_reintentar")))
        s, j = c.json("POST", f"/api/registros/{rid4}/reintentar")
        chequeo("reintentar algo que ya quedó listo no vuelve a procesar", s == 200 and j.get("duplicado") is True and j.get("estado") == "listo", (s, j))
        chequeo("y no hay más pedidos al modelo", len([x for x in registro if x["api"] == "claude"][antes:]) == 1)

        print("Reintentar: no pisa lo que ya revisó una persona")
        servicio["caido"] = True
        rid5, _, _ = c.alta("FALLA_TEMPORAL cable pelado en el tablero del obrador.")
        c.esperar(rid5, seg=60)
        s, det5 = c.json("GET", f"/api/observaciones/{rid5}/0")
        datos = dict(det5["datos_final"], resumen="Revisar cable pelado en el tablero", lugar="Tablero del obrador")
        c.json("PUT", f"/api/observaciones/{rid5}/0", json.dumps({"accion": "aprobar", "datos": datos, "revisor": "Prueba"}).encode(), "application/json")
        servicio["caido"] = False
        antes = len([x for x in registro if x["api"] == "claude"])
        s, j = c.json("POST", f"/api/registros/{rid5}/reintentar")
        chequeo("si una persona ya la completó a mano, responde 409", s == 409, (s, j))
        time.sleep(1.5)
        s, det5b = c.json("GET", f"/api/observaciones/{rid5}/0")
        chequeo("y la ficha revisada queda igual (datos_ia y datos_final)",
                det5b["estado"] == "corregida" and det5b["datos_final"] == datos and det5b["datos_ia"] == det5["datos_ia"]
                and len([x for x in registro if x["api"] == "claude"][antes:]) == 0, det5b.get("estado"))

        print("Respuestas raras del servicio: nada queda colgado en 'procesando'")
        casos = [
            ("FORZAR_HTML", "200 con una página HTML (un proxy)", "no es JSON"),
            ("FORZAR_LISTA", "200 con un JSON que es una lista", "se esperaba un objeto JSON"),
            ("FORZAR_BLOQUES_RAROS", "200 con bloques que no son objetos", "no trae el resultado de la herramienta"),
            ("FORZAR_DEMORA", f"sin respuesta en {ESPERA_S} s (timeout configurable)", f"no respondió en {ESPERA_S} s"),
        ]
        for marca, que, texto_error in casos:
            t0 = time.time()
            ridx, _, _ = c.alta(f"{marca} pérdida de aceite en la bomba del pad 6.")
            rx = c.esperar(ridx, seg=60)
            chequeo(f"{que}: queda 'a_mano' con el motivo", bool(rx) and rx["estado"] == "a_mano" and texto_error in (rx["error"] or ""),
                    rx and (rx["estado"], rx["error"]))
            if marca == "FORZAR_DEMORA":
                chequeo(f"el corte respeta ANTHROPIC_TIMEOUT_S={ESPERA_S} (dos intentos, no los 90 s de siempre)",
                        time.time() - t0 < 4 * ESPERA_S + 8, round(time.time() - t0, 1))
            s, j = c.json("POST", f"/api/registros/{ridx}/reintentar")
            chequeo(f"{que}: Reintentar responde 202", s == 202, (s, j))
            rx = c.esperar(ridx, seg=60)
            chequeo(f"{que}: y el reintento también termina (no queda colgado)", bool(rx) and rx["estado"] == "a_mano", rx and rx["estado"])
        for marca, que, texto_error in (("STT_HTML", "la transcripción devuelve HTML", "Transcripción: la respuesta no es JSON"),
                                        ("STT_DEMORA", "la transcripción no responde", f"Transcripción: no respondió en {ESPERA_S} s")):
            ridx, _, _ = c.alta("", audio=bytes([0x1A, 0x45, 0xDF, 0xA3]) + marca.encode() + b"0" * 2000)
            rx = c.esperar(ridx, seg=60)
            chequeo(f"{que}: queda 'a_mano' con el motivo", bool(rx) and rx["estado"] == "a_mano" and texto_error in (rx["error"] or ""),
                    rx and (rx["estado"], rx["error"]))
            s, j = c.json("POST", f"/api/registros/{ridx}/reintentar")
            chequeo(f"{que}: Reintentar responde 202", s == 202, (s, j))
            c.esperar(ridx, seg=60)

        print("El tiempo de espera se configura (regla 9: el valor de siempre si falta o es inválido)")
        from app import config
        guardado = {k: os.environ.get(k) for k in ("ANTHROPIC_TIMEOUT_S", "ELEVENLABS_TIMEOUT_S")}
        try:
            pruebas = {"": 90, "15": 15, "2.5": 2.5, "abc": 90, "0": 90, "-3": 90, "100000": 90}
            res = {}
            for valor, esperado in pruebas.items():
                os.environ["ANTHROPIC_TIMEOUT_S"] = valor
                res[valor] = config.espera_s("ANTHROPIC_TIMEOUT_S")
            chequeo("ANTHROPIC_TIMEOUT_S: número entre 1 y 600; si no, 90", res == pruebas, res)
            os.environ["ELEVENLABS_TIMEOUT_S"] = "45"
            chequeo("ELEVENLABS_TIMEOUT_S se lee aparte", config.espera_s("ELEVENLABS_TIMEOUT_S") == 45)
        finally:
            for k, v in guardado.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    finally:
        app.terminate()
        srv.shutdown()
    print(f"\n{ok} chequeos bien, {fallos} con falla")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()

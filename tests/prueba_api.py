#!/usr/bin/env python3
"""Prueba de la API contra un servidor ya levantado (solo biblioteca estándar).

  python tests/prueba_api.py http://127.0.0.1:8000            # modo simulado o real: chequeos que valen para ambos
  python tests/prueba_api.py http://127.0.0.1:8000 --pin 1234 # si el servidor tiene PIN_REVISOR

Con un modelo real, los chequeos de contenido (prioridad, lugar) pueden variar: el script solo exige
lo que no depende del modelo (formato, idempotencia, estados, bandeja, revisión, exportación).
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

ok_total = fallos = 0


def chequeo(nombre, cond, detalle=""):
    global ok_total, fallos
    if cond:
        ok_total += 1
        print("  ok   ", nombre)
    else:
        fallos += 1
        print("  FALLA", nombre, detalle)


def multipart(campos, archivos=()):
    borde = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for campo, nombre, datos, tipo in archivos:
        partes.append((f'--{borde}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nombre}"\r\n'
                       f"Content-Type: {tipo}\r\n\r\n").encode() + datos + b"\r\n")
    partes.append(f"--{borde}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={borde}"


class Cliente:
    def __init__(self, base, pin=""):
        self.base, self.pin = base.rstrip("/"), pin

    def pedir(self, metodo, ruta, cuerpo=None, ctype=None):
        h = {"X-Pin": self.pin} if self.pin else {}
        if ctype:
            h["Content-Type"] = ctype
        req = urllib.request.Request(self.base + ruta, data=cuerpo, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                datos = r.read()
                return r.status, datos, r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def json(self, metodo, ruta, cuerpo=None, ctype=None):
        s, d, _ = self.pedir(metodo, ruta, cuerpo, ctype)
        try:
            return s, json.loads(d.decode("utf-8"))
        except ValueError:
            return s, d

    def alta(self, texto="", audio=None, foto=None, rid=None, reportante="Prueba", equipo=""):
        rid = rid or str(uuid.uuid4())
        arch = []
        if audio:
            arch.append(("audio", "audio.webm", audio, "audio/webm"))
        if foto:
            arch.append(("foto", "foto.jpg", foto, "image/jpeg"))
        cuerpo, ct = multipart({"id": rid, "creado": "2026-12-09T12:00:00Z", "reportante": reportante, "texto": texto, "equipo": equipo}, arch)
        s, j = self.json("POST", "/api/registros", cuerpo, ct)
        return rid, s, j

    def esperar(self, rid, estados=("listo", "a_mano"), seg=90):
        t0 = time.time()
        while time.time() - t0 < seg:
            s, j = self.json("GET", "/api/registros/" + rid)
            if s == 200 and j["estado"] in estados:
                return j
            time.sleep(0.7)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--pin", default="")
    a = ap.parse_args()
    c = Cliente(a.base, a.pin)

    print("Estado")
    s, e = c.json("GET", "/api/estado")
    chequeo("responde /api/estado", s == 200 and e.get("ok") is True)
    simulado = e.get("modo_estructura") == "simulado"
    print("   modo estructura:", e.get("modo_estructura"), "| transcripción:", e.get("modo_transcripcion"))

    print("Alta e idempotencia")
    rid, s, j = c.alta("Hay una pérdida de aceite en la bomba de la locación, el operador está al lado.")
    chequeo("alta devuelve 201", s == 201 and j.get("duplicado") is False, (s, j))
    rid_bis, s2, j2 = c.alta("otro texto distinto", rid=rid)
    chequeo("reenviar el mismo id no duplica", s2 == 200 and j2.get("duplicado") is True, (s2, j2))
    _, s3, _ = c.alta("")
    chequeo("sin audio ni texto da 400", s3 == 400, s3)
    s4, _ = c.json("POST", "/api/registros", *multipart({"id": "../../etc/passwd", "texto": "x"}))
    chequeo("id con caracteres raros da 400", s4 == 400, s4)
    r = c.esperar(rid)
    chequeo("el registro llega a 'listo'", bool(r) and r["estado"] == "listo", r)
    if r:
        chequeo("trae al menos una observación con prioridad válida",
                bool(r["observaciones"]) and r["observaciones"][0]["prioridad"] in ("alta", "media", "baja"), r["observaciones"])

    print("Urgencia")
    ridu, _, _ = c.alta("Siento olor a gas fuerte cerca del separador y hay dos personas trabajando al lado.")
    ru = c.esperar(ridu)
    if ru and ru["observaciones"]:
        o = ru["observaciones"][0]
        chequeo("marca urgente_ahora", o["urgente"] is True, o)
        chequeo("el motivo empieza con 'Avisar ya'", o["motivo"].lower().startswith("avisar ya"), o["motivo"])
    else:
        chequeo("el relato de gas devolvió observaciones", False, ru)

    print("Audio sin transcripción disponible")
    rida, _, _ = c.alta("", audio=b"RIFF....audio-falso" * 200)
    ra = c.esperar(rida)
    if e.get("modo_transcripcion") == "simulado":
        chequeo("sin clave de voz queda 'a_mano' y lo dice", bool(ra) and ra["estado"] == "a_mano" and "transcrip" in (ra["error"] or "").lower(), ra)
    else:
        chequeo("con audio inválido no se rompe (listo o a_mano)", bool(ra) and ra["estado"] in ("listo", "a_mano"), ra)

    print("Bandeja")
    s, b = c.json("GET", "/api/bandeja?filtro=pendientes")
    chequeo("lista pendientes", s == 200 and len(b["items"]) >= 3, b if s != 200 else len(b["items"]))
    if s == 200 and b["items"]:
        chequeo("lo urgente va primero", b["items"][0]["urgente"] is True or not any(i["urgente"] for i in b["items"]), b["items"][0])
        orden = {"alta": 0, "media": 1, "baja": 2}
        sin_urg = [i for i in b["items"] if not i["urgente"]]
        chequeo("después, por prioridad", [orden[i["prioridad"]] for i in sin_urg] == sorted(orden[i["prioridad"]] for i in sin_urg))

    print("Revisión")
    _, antes_csv, _ = c.pedir("GET", "/api/export.csv?filtro=aprobadas")
    filas_antes = len([x for x in antes_csv.decode("utf-8-sig").splitlines() if x.strip()])
    s, det = c.json("GET", f"/api/observaciones/{rid}/0")
    chequeo("detalle trae datos_ia y datos_final", s == 200 and "datos_ia" in det and "datos_final" in det, det if s != 200 else "")
    mal = dict(det["datos_final"]); mal["prioridad_sugerida"] = "urgentisima"
    s, j = c.json("PUT", f"/api/observaciones/{rid}/0", json.dumps({"accion": "aprobar", "datos": mal}).encode(), "application/json")
    chequeo("una corrección que rompe el esquema da 422", s == 422, (s, j))
    bien = dict(det["datos_final"]); bien["lugar"] = "Locación de prueba, pad 7"
    s, j = c.json("PUT", f"/api/observaciones/{rid}/0", json.dumps({"accion": "aprobar", "datos": bien, "revisor": "Prueba"}).encode(), "application/json")
    chequeo("corregir y aprobar queda 'corregida'", s == 200 and j.get("estado") == "corregida", (s, j))
    s, j = c.json("PUT", f"/api/observaciones/{ridu}/0", json.dumps({"accion": "aprobar"}).encode(), "application/json")
    chequeo("aprobar sin cambios queda 'aprobada'", s == 200 and j.get("estado") == "aprobada", (s, j))
    s, dt, h = c.pedir("GET", "/api/export.csv?filtro=aprobadas")
    texto = dt.decode("utf-8-sig")
    lineas = [x for x in texto.splitlines() if x.strip()]
    chequeo("el CSV tiene encabezado y suma las 2 aprobadas", s == 200 and len(lineas) == filas_antes + 2 and lineas[0].startswith("registro_id;"), (filas_antes, len(lineas)))
    chequeo("el CSV marca la corregida y respeta el lugar corregido", "Locación de prueba, pad 7" in texto and ";sí;" in texto)

    print("Repregunta y respuesta")
    ridq, _, _ = c.alta("Hay una pérdida en una manguera.")
    rq = c.esperar(ridq)
    if rq and rq["preguntas"]:
        chequeo("la persona puede responder", rq["puede_responder"] is True, rq)
        cuerpo, ct = multipart({"resp_id": str(uuid.uuid4()), "texto": "Es la manguera de hidráulico de la grúa, en el pad 3, pasa aceite a presión y no hay nadie cerca."})
        s, j = c.json("POST", f"/api/registros/{ridq}/respuesta", cuerpo, ct)
        chequeo("la respuesta se acepta (201)", s == 201, (s, j))
        s, j2 = c.json("POST", f"/api/registros/{ridq}/respuesta", cuerpo, ct)
        chequeo("reenviar la respuesta no duplica", s == 200 and j2.get("duplicado") is True, (s, j2))
        rq2 = c.esperar(ridq)
        chequeo("vuelve a 'listo' tras la respuesta", bool(rq2) and rq2["estado"] == "listo" and rq2["respondido"] is True, rq2)
        if rq2 and simulado:
            chequeo("la respuesta quedó registrada para el revisor", "hidráulico" in (c.json("GET", f"/api/observaciones/{ridq}/0")[1].get("respuesta") or ""))
        c.json("PUT", f"/api/observaciones/{ridq}/0", json.dumps({"accion": "aprobar"}).encode(), "application/json")
        ridq2, _, _ = c.alta("Hay una pérdida en una manguera.")
        rq3 = c.esperar(ridq2)
        c.json("PUT", f"/api/observaciones/{ridq2}/0", json.dumps({"accion": "aprobar"}).encode(), "application/json")
        cuerpo2, ct2 = multipart({"resp_id": str(uuid.uuid4()), "texto": "tarde"})
        s, j = c.json("POST", f"/api/registros/{ridq2}/respuesta", cuerpo2, ct2)
        chequeo("no se puede responder un registro ya revisado (409)", s == 409, (s, j))
    else:
        print("   (el modelo no hizo repregunta para ese relato: se omiten estos chequeos)")

    print("Equipos y QR")
    s, le = c.json("GET", "/api/equipos")
    codigos = [x["codigo"] for x in le.get("equipos", [])] if s == 200 else []
    chequeo("hay equipos de demostración (P-101 entre ellos)", "P-101" in codigos, codigos)
    s, pag, _ = c.pedir("GET", "/e/P-101")
    chequeo("la dirección del QR (/e/P-101) abre la aplicación", s == 200 and b"ObseX" in pag, s)
    ride, s, j = c.alta("Hay una pérdida de aceite y el operador está limpiando al lado.", equipo="p-101")
    re_ = c.esperar(ride)
    chequeo("el registro queda ligado al equipo del QR", bool(re_) and re_.get("equipo") == "P-101", re_)
    if re_ and re_["observaciones"]:
        o = re_["observaciones"][0]
        chequeo("el lugar no queda vacío ni como faltante: sale del QR", bool(o["lugar"]) and "lugar" not in o["faltantes"], o)
        if simulado:
            chequeo("el lugar nombra al equipo", "P-101" in o["lugar"], o["lugar"])
            chequeo("no pregunta por el lugar", not re_["preguntas"], re_["preguntas"])
    s, inf = c.json("GET", "/api/equipos/P-101/informe")
    chequeo("el informe del equipo la muestra 'en revisión'", s == 200 and inf["totales"]["en_revision"] >= 1 and inf["items"][0]["estado"] == "en_revision", inf if s != 200 else inf["totales"])
    chequeo("el informe no expone nombres de personas", "reportante" not in json.dumps(inf) and "Prueba" not in json.dumps(inf))
    s, j = c.json("PUT", f"/api/observaciones/{ride}/0", json.dumps({"accion": "resolver"}).encode(), "application/json")
    chequeo("no se puede marcar resuelta sin aprobar antes (409)", s == 409, (s, j))
    c.json("PUT", f"/api/observaciones/{ride}/0", json.dumps({"accion": "aprobar"}).encode(), "application/json")
    s, inf = c.json("GET", "/api/equipos/P-101/informe")
    chequeo("aprobada: pasa a 'revisada' y sigue abierta", inf["items"][0]["estado"] == "revisada" and inf["totales"]["abiertas"] >= 1, inf["items"][0])
    s, j = c.json("PUT", f"/api/observaciones/{ride}/0", json.dumps({"accion": "resolver"}).encode(), "application/json")
    s2, inf = c.json("GET", "/api/equipos/P-101/informe")
    chequeo("marcada resuelta: el informe la muestra resuelta", s == 200 and inf["items"][0]["estado"] == "resuelta" and inf["totales"]["resueltas"] >= 1, inf["items"][0])
    s, j = c.json("POST", "/api/equipos", json.dumps({"codigo": "p-999", "nombre": "Bomba de prueba P-999", "tipo": "bomba_centrifuga", "ubicacion": "Banco de pruebas"}).encode(), "application/json")
    chequeo("se puede agregar un equipo", s == 200 and j.get("codigo") == "P-999", (s, j))
    s, j = c.json("POST", "/api/equipos", json.dumps({"codigo": "con espacios!", "nombre": "x"}).encode(), "application/json")
    chequeo("un código inválido da 400", s == 400, (s, j))
    s, _ = c.json("GET", "/api/equipos/NOEXISTE/informe")
    chequeo("informe de un equipo que no existe da 404", s == 404, s)
    s, dt, _ = c.pedir("GET", "/api/export.csv?filtro=todas")
    chequeo("el CSV trae el código y el nombre del equipo", s == 200 and ";P-101;Bomba centrífuga de transferencia P-101;" in dt.decode("utf-8-sig"))

    print("Sin novedad")
    ridn, _, _ = c.alta("Todo bien, sin novedad.")
    rn = c.esperar(ridn)
    chequeo("un relato sin condiciones no inventa observaciones", bool(rn) and rn["estado"] == "listo" and rn["observaciones"] == [], rn)

    print(f"\n{ok_total} chequeos bien, {fallos} con falla")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()

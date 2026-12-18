#!/usr/bin/env python3
"""Prueba de la API contra un servidor ya levantado (solo biblioteca estándar).

  python tests/prueba_api.py http://127.0.0.1:8000            # modo simulado o real: chequeos que valen para ambos
  python tests/prueba_api.py http://127.0.0.1:8000 --pin 1234 # si el servidor tiene PIN_REVISOR

Si OBSEX_DATOS (o --datos) apunta a la carpeta de datos del servidor, también revisa el disco y la base
(archivos subidos: que nada quede fuera de la carpeta y qué nombre quedó guardado).

Con un modelo real, los chequeos de contenido (prioridad, lugar) pueden variar: el script solo exige
lo que no depende del modelo (formato, idempotencia, estados, bandeja, revisión, exportación).
"""
import argparse
import csv
import http.client
import io
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from comun import Cliente, apagar_app, arrancar_app, chequeo, multipart, terminar  # noqa: E402,F401  (Cliente y multipart: los importa scripts/capturas.py)


PNG_MIN = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
           b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


def _fila_db(datos, rid):
    if not datos:
        return None
    con = sqlite3.connect(str(Path(datos) / "obsex.db"), timeout=15)
    con.row_factory = sqlite3.Row
    try:
        return con.execute("SELECT foto, foto_tipo, audio, audio_tipo FROM registros WHERE id=?", (rid,)).fetchone()
    finally:
        con.close()


def archivos_subidos(c, datos):
    """S1 y S2: el Content-Type del cliente no arma rutas ni se devuelve al servir audio y foto."""
    marca = "poc-" + uuid.uuid4().hex[:12]
    # En Windows la barra invertida separa carpetas: hasta 2.4.1 el nombre quedaba "{id}..\..\..\..\poc-….txt"
    # y el archivo se escribía en la carpeta que contiene a la de datos. En Linux (CI) no escapa, pero el nombre
    # guardado en la base igual delata la falla.
    malicioso = "image/" + "\\".join([".."] * 4) + "\\" + marca + ".txt"
    rid, s, j = c.alta_archivos([("foto", "foto.jpg", PNG_MIN, malicioso)])
    chequeo("foto con Content-Type malicioso: el registro entra (201)", s == 201 and j.get("duplicado") is False, (s, j))
    s, cuerpo, h = c.pedir("GET", f"/api/registros/{rid}/foto")
    chequeo("la foto se sirve como image/png (por sus bytes, no por el cliente)",
            s == 200 and (h.get("Content-Type") or "").startswith("image/png") and cuerpo == PNG_MIN, (s, h.get("Content-Type")))
    chequeo("la foto se sirve con X-Content-Type-Options: nosniff", (h.get("X-Content-Type-Options") or "").lower() == "nosniff", dict(h or {}))

    html = b"<html><script>alert(1)</script></html>"
    rid_h, s, j = c.alta_archivos([("foto", "foto.html", html, "text/html")])
    chequeo("una 'foto' que no es imagen no traba el envío (201) y se descarta", s == 201 and j.get("foto_descartada") is True, (s, j))
    s, _, _ = c.pedir("GET", f"/api/registros/{rid_h}/foto")
    chequeo("la 'foto' descartada no se sirve (404)", s == 404, s)

    rid_a, s, j = c.alta_archivos([("audio", "audio.html", b"RIFF....audio-falso" * 50, "text/html")], texto="")
    chequeo("audio con Content-Type raro: el registro entra (201)", s == 201, (s, j))
    s, _, h = c.pedir("GET", f"/api/registros/{rid_a}/audio")
    chequeo("el audio se sirve con un tipo de la lista fija y nosniff",
            s == 200 and (h.get("Content-Type") or "").startswith("audio/webm")
            and (h.get("X-Content-Type-Options") or "").lower() == "nosniff", (s, h.get("Content-Type")))

    if not datos:
        print("   (sin OBSEX_DATOS ni --datos: se omiten los chequeos del disco y de la base)")
        return
    base = Path(datos)
    fila = _fila_db(datos, rid)
    chequeo("en la base la foto quedó como {id}.png con tipo image/png",
            bool(fila) and fila["foto"] == f"{rid}.png" and fila["foto_tipo"] == "image/png", dict(fila) if fila else None)
    chequeo("el archivo quedó en datos/fotos/{id}.png", (base / "fotos" / f"{rid}.png").read_bytes() == PNG_MIN
            if (base / "fotos" / f"{rid}.png").is_file() else False)
    fuera = list(base.parent.glob(marca + "*")) + list(base.rglob(marca + "*"))
    chequeo("nada se escribió con el nombre del Content-Type (ni fuera ni dentro de la carpeta)", not fuera, fuera)
    for x in fuera:                      # si la falla volviera, no dejar el marcador tirado
        x.unlink(missing_ok=True)
    fila = _fila_db(datos, rid_h)
    chequeo("la 'foto' descartada no quedó en la base", bool(fila) and fila["foto"] is None and fila["foto_tipo"] is None,
            dict(fila) if fila else None)
    fila = _fila_db(datos, rid_a)
    chequeo("en la base el audio quedó como {id}.webm con tipo audio/webm",
            bool(fila) and fila["audio"] == f"{rid_a}.webm" and fila["audio_tipo"] == "audio/webm", dict(fila) if fila else None)


def _db(datos, sql, args=()):
    con = sqlite3.connect(str(Path(datos) / "obsex.db"), timeout=15)
    try:
        con.execute(sql, args)
        con.commit()
    finally:
        con.close()


def _arrancar(datos, puerto=None):
    env = dict(os.environ, MODO="simulado", OBSEX_DATOS=datos, PIN_REVISOR="", USUARIOS="")
    proc, c = arrancar_app(env, datos, puerto)
    return proc, c, int(c.base.rsplit(":", 1)[1])


def retomar_al_reiniciar():
    """H0: con una instancia propia (modo de prueba, carpeta de datos nueva) se simula un corte en pleno proceso."""
    datos = tempfile.mkdtemp(prefix="obsex_retomar_")
    proc, c, puerto = _arrancar(datos)          # puerto que elige el sistema; el reinicio usa el mismo
    try:
        rid_a, _, _ = c.alta("Hay una pérdida de aceite en la bomba del pad 8 y el operador está al lado.")
        rid_b, _, _ = c.alta("Cable pelado en el tablero del obrador, hay gente trabajando cerca.")
        rid_c, _, _ = c.alta("Hay una pérdida en una manguera.")
        rid_d, _, _ = c.alta("Todo bien, sin novedad.")
        listos = [c.esperar(r) for r in (rid_a, rid_b, rid_c, rid_d)]
        chequeo("instancia propia: los registros quedan listos", all(x and x["estado"] == "listo" for x in listos), listos)

        _db(datos, "UPDATE registros SET estado='procesando' WHERE id=?", (rid_a,))
        s, j = c.json("PUT", f"/api/observaciones/{rid_a}/0", json.dumps({"accion": "aprobar"}).encode(), "application/json")
        chequeo("aprobar mientras el registro se procesa da 409", s == 409, (s, j))
        s, det = c.json("GET", f"/api/observaciones/{rid_a}/0")
        chequeo("y la ficha sigue pendiente", det.get("estado") == "pendiente", det.get("estado"))
        s, j = c.json("PUT", f"/api/observaciones/{rid_a}/0", json.dumps({"accion": "descartar"}).encode(), "application/json")
        chequeo("descartar en ese momento también da 409", s == 409, (s, j))

        _db(datos, "DELETE FROM observaciones WHERE registro_id=?", (rid_a,))
        s, b = c.json("GET", "/api/bandeja?filtro=pendientes")
        suelto = [x for x in b.get("sin_ordenar", []) if x["registro_id"] == rid_a]
        chequeo("un registro sin observaciones que no terminó aparece en la bandeja como 'sin ordenar'",
                len(suelto) == 1 and suelto[0]["estado"] == "procesando" and "pad 8" in suelto[0]["relato"], b.get("sin_ordenar"))
        chequeo("un relato sin novedad (listo y sin observaciones) no figura ahí",
                [x["registro_id"] for x in b.get("sin_ordenar", [])] == [rid_a], b.get("sin_ordenar"))
    finally:
        apagar_app(proc)

    # corte: A quedó en 'procesando' sin fichas, B en 'recibido', C con la respuesta a la repregunta a medio incorporar
    _db(datos, "DELETE FROM observaciones WHERE registro_id=?", (rid_b,))
    _db(datos, "UPDATE registros SET estado='recibido', modo=NULL WHERE id=?", (rid_b,))
    _db(datos, "UPDATE registros SET estado='procesando', respondido=1, respuesta_texto=? WHERE id=?",
        ("Es la manguera hidráulica de la grúa, en el pad 3.", rid_c))
    proc, c, _ = _arrancar(datos, puerto)
    try:
        ra, rb, rc = (c.esperar(r, seg=40) for r in (rid_a, rid_b, rid_c))
        chequeo("al reiniciar, el registro que quedó en 'procesando' se vuelve a procesar",
                bool(ra) and ra["estado"] == "listo" and ra["observaciones"], ra)
        chequeo("y el que quedó en 'recibido' también", bool(rb) and rb["estado"] == "listo" and rb["observaciones"], rb)
        s, det = c.json("GET", f"/api/observaciones/{rid_c}/0")
        chequeo("el que tenía la respuesta a la repregunta la incorpora (va al reproceso con la respuesta)",
                bool(rc) and rc["estado"] == "listo" and rc["respondido"] is True and "grúa" in (det.get("respuesta") or ""),
                (rc, det.get("respuesta")))
        s, b = c.json("GET", "/api/bandeja?filtro=pendientes")
        chequeo("después no queda nada 'sin ordenar'", b.get("sin_ordenar") == [] and b.get("procesando") == 0,
                (b.get("sin_ordenar"), b.get("procesando")))
    finally:
        apagar_app(proc)
        shutil.rmtree(datos, ignore_errors=True)


def respuestas_simultaneas(c):
    rid, _, _ = c.alta("Hay una pérdida en una manguera.")
    r = c.esperar(rid)
    if not (r and r["preguntas"]):
        print("   (el modelo no hizo repregunta para ese relato: se omite)")
        return
    resultados = []

    def responder(texto):
        cuerpo, ct = multipart({"resp_id": str(uuid.uuid4()), "texto": texto})
        resultados.append(c.json("POST", f"/api/registros/{rid}/respuesta", cuerpo, ct)[0])
    hilos = [threading.Thread(target=responder, args=(t,)) for t in ("En el pad 3, la grúa.", "En el pad 9, el camión.")]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    chequeo("dos respuestas simultáneas: una se acepta y la otra queda como duplicada", sorted(resultados) == [200, 201], resultados)
    r = c.esperar(rid)
    chequeo("y el registro termina 'listo' con una sola respuesta incorporada", bool(r) and r["estado"] == "listo" and r["respondido"], r)


RAIZ = Path(__file__).resolve().parent.parent


def _con_host(base, host, ruta="/api/estado"):
    """Pedido con una cabecera Host elegida (como llega por el túnel o en un ataque de DNS rebinding)."""
    u = urlsplit(base)
    con = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=20)
    try:
        con.putrequest("GET", ruta, skip_host=True)
        con.putheader("Host", host)
        con.endheaders()
        return con.getresponse().status
    finally:
        con.close()


def seguridad_h3(c, estado_inicial):
    """H3: versión, S9 (Host), S5 (firma del revisor sin sesión) y S11 (fórmulas en el CSV)."""
    archivo = RAIZ / "VERSION"
    if archivo.is_file():
        v = archivo.read_text(encoding="utf-8").strip()
        chequeo("/api/estado devuelve la versión del archivo VERSION", estado_inicial.get("version") == v, (estado_inicial.get("version"), v))
        rc = RAIZ / "fuentes_lanzador" / "lanzador.rc"
        if rc.is_file():
            chequeo("y coincide con la del lanzador (lanzador.rc)", f'"ProductVersion", "{v}"' in rc.read_text(encoding="utf-8", errors="replace"), v)

    puerto = urlsplit(c.base).port or 80
    chequeo("un Host ajeno da 400 (DNS rebinding)", _con_host(c.base, "atacante.example") == 400)
    chequeo("un Host ajeno con puerto también da 400", _con_host(c.base, f"atacante.example:{puerto}", "/api/pc/estado") == 400)
    chequeo("un nombre que solo empieza como el túnel da 400", _con_host(c.base, "x.trycloudflare.com.atacante.example") == 400)
    chequeo("localhost se acepta", _con_host(c.base, f"localhost:{puerto}") == 200)
    chequeo("la IP de la red local se acepta (--red)", _con_host(c.base, f"192.168.0.10:{puerto}") == 200)
    chequeo("el túnel rápido (*.trycloudflare.com) se acepta", _con_host(c.base, "una-prueba-del-tunel.trycloudflare.com") == 200)

    rid, _, _ = c.alta("Hay una pérdida de aceite en la bomba del pad 4 y el operador está al lado.")
    r = c.esperar(rid)
    if not (r and r["observaciones"]):
        chequeo("el registro para S5 y S11 tiene una observación", False, r)
        return
    s, det = c.json("GET", f"/api/observaciones/{rid}/0")
    datos = dict(det["datos_final"])
    datos.update({"resumen": "=1+2", "lugar": "+54 299 4000000", "descripcion": "@SUMA(A1:A9)", "tarea_en_curso": "-2+3",
                  "accion_inmediata": "\tcmd"})
    s, j = c.json("PUT", f"/api/observaciones/{rid}/0",
                  json.dumps({"accion": "aprobar", "datos": datos, "revisor": "Ana Prueba"}).encode(), "application/json")
    chequeo("se aprueba la ficha con textos que parecen fórmulas", s == 200, (s, j))
    s, det = c.json("GET", f"/api/observaciones/{rid}/0")
    if not c.pin:   # sin sesión ni PIN: lo único que hay es el nombre escrito
        chequeo("sin sesión, el revisor queda como 'nombre declarado'", det.get("revisor") == "Ana Prueba (nombre declarado)", det.get("revisor"))
    s, dt, _ = c.pedir("GET", "/api/export.csv?filtro=todas")
    # utf-8-sig acepta el texto con o sin la marca de orden de bytes: este chequeo es el que la exige (sin ella, Excel
    # abre el CSV con los acentos rotos).
    chequeo("el CSV empieza con la marca de orden de bytes (UTF-8 para Excel)", dt.startswith(b"\xef\xbb\xbf"), dt[:8])
    filas = [f for f in csv.reader(io.StringIO(dt.decode("utf-8-sig")), delimiter=";") if f and f[0] == rid]
    fila = filas[0] if filas else []
    chequeo("en el CSV, una celda '=1+2' sale \"'=1+2\"", "'=1+2" in fila and "=1+2" not in fila, fila)
    chequeo("y lo mismo con +, - y @", all(x in fila for x in ("'+54 299 4000000", "'-2+3", "'@SUMA(A1:A9)")), fila)
    chequeo("y con un tabulador al principio", "'\tcmd" in fila, fila)
    chequeo("los números y fechas no cambian", fila[:2] == [rid, "1"] and fila[2][:1].isdigit(), fila[:3])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--pin", default="")
    ap.add_argument("--datos", default=os.environ.get("OBSEX_DATOS", ""),
                    help="carpeta de datos del servidor (por defecto, OBSEX_DATOS)")
    a = ap.parse_args()
    c = Cliente(a.base, a.pin)

    print("Estado")
    s, e = c.json("GET", "/api/estado")
    chequeo("responde /api/estado", s == 200 and e.get("ok") is True)
    simulado = e.get("modo_estructura") == "simulado"
    print("   modo estructura:", e.get("modo_estructura"), "| transcripción:", e.get("modo_transcripcion"))
    estado_inicial = e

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

    print("Reintentar")
    s, j = c.json("POST", "/api/registros/" + "0" * 32 + "/reintentar")
    chequeo("reintentar un registro que no existe da 404", s == 404, (s, j))
    s, j = c.json("POST", "/api/registros/no..valido/reintentar")
    chequeo("con un id inválido da 400", s in (400, 404), (s, j))
    if r:
        s, j = c.json("POST", f"/api/registros/{rid}/reintentar")
        chequeo("un registro que ya quedó listo no se vuelve a procesar", s == 200 and j.get("duplicado") is True and j.get("estado") == "listo", (s, j))
        chequeo("y el detalle no ofrece reintentar", c.json("GET", f"/api/observaciones/{rid}/0")[1].get("puede_reintentar") is False)
    if ra and ra["estado"] == "a_mano":
        s, b = c.json("GET", "/api/bandeja?filtro=pendientes")
        it = [i for i in b.get("items", []) if i["registro_id"] == rida]
        chequeo("la bandeja marca que el registro 'a mano' se puede reintentar", bool(it) and it[0]["puede_reintentar"] is True and it[0]["registro_estado"] == "a_mano", it)
        s, j = c.json("POST", f"/api/registros/{rida}/reintentar")
        chequeo("el reintento se acepta (202)", s == 202 and j.get("duplicado") is False, (s, j))
        ra2 = c.esperar(rida)
        if e.get("modo_transcripcion") == "simulado":
            chequeo("sin clave de voz vuelve a quedar 'a_mano', lo dice y se puede volver a intentar",
                    bool(ra2) and ra2["estado"] == "a_mano" and "transcrip" in (ra2["error"] or "").lower()
                    and c.json("GET", f"/api/observaciones/{rida}/0")[1].get("puede_reintentar") is True, ra2)
        else:
            chequeo("el reintento termina (listo o a_mano)", bool(ra2) and ra2["estado"] in ("listo", "a_mano"), ra2)

    print("Archivos subidos: tipo y nombre no salen del cliente")
    archivos_subidos(c, a.datos)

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

    print("Flota (vehículos por patente)")
    J = lambda d: json.dumps(d).encode()
    s, le = c.json("GET", "/api/equipos?clase=vehiculo")
    vehs = le.get("equipos", []) if s == 200 else []
    chequeo("la lista pública filtra por clase y trae los vehículos de ejemplo", s == 200 and vehs and all(v["clase"] == "vehiculo" for v in vehs), vehs)
    chequeo("la lista pública no muestra responsable, km ni vencimientos",
            not any(k in v for v in vehs for k in ("responsable", "km", "revision_vence", "seguro_vence", "service_vence")), vehs[:1])
    s, j = c.json("POST", "/api/equipos", J({"clase": "vehiculo", "codigo": "zz 950.aa", "tipo": "camioneta", "modelo": "Camioneta de prueba",
                                             "km": "84.200", "responsable": "Responsable ficticio", "seguro_vence": "2030-01-31",
                                             "fuera_servicio": "false", "nuevo": True}), "application/json")
    chequeo("se agrega un vehículo y la patente queda sin espacios ni puntos", s == 200 and j.get("codigo") == "ZZ950AA", (s, j))
    s, act = c.json("GET", "/api/activos?clase=vehiculo")
    v = next((x for x in act.get("activos", []) if x["codigo"] == "ZZ950AA"), None) if s == 200 else None
    chequeo("/api/activos trae los datos internos del vehículo", bool(v) and v["km"] == 84200 and v["responsable"] == "Responsable ficticio", v)
    chequeo("'false' de texto no lo deja fuera de servicio", bool(v) and v["fuera_servicio"] is False, v)
    chequeo("cada activo trae cuántas fichas son simuladas", bool(v) and "simuladas" in v["fichas"], v)
    s, j = c.json("POST", "/api/equipos", J({"clase": "vehiculo", "codigo": "ZZ950AA", "nombre": "Otro", "nuevo": True}), "application/json")
    chequeo("un alta con una patente que ya existe da 409 y no la pisa", s == 409, (s, j))
    s, j = c.json("POST", "/api/equipos", J({"codigo": "ZZ950AA", "nombre": "Ahora soy equipo"}), "application/json")
    chequeo("una corrección no cambia un vehículo en equipo (409)", s == 409, (s, j))
    s, j = c.json("POST", "/api/equipos", J({"clase": "vehiculo", "codigo": "ZZ951AA", "km": "15800.5"}), "application/json")
    chequeo("un kilometraje con decimales da 400 (no se multiplica)", s == 400, (s, j))
    s, j = c.json("POST", "/api/equipos", J({"clase": "vehiculo", "codigo": "ZZ951AA", "seguro_vence": "31/01/2030"}), "application/json")
    chequeo("una fecha que no es AAAA-MM-DD da 400", s == 400, (s, j))
    s, j = c.json("DELETE", "/api/equipos/ZZ950AA")
    chequeo("se da de baja un vehículo", s == 200, (s, j))
    s, j = c.json("DELETE", "/api/equipos/ZZ950AA")
    chequeo("dar de baja uno que no existe da 404", s == 404, (s, j))
    s, dt, _ = c.pedir("GET", "/api/export.csv?filtro=todas")
    chequeo("el CSV trae el código y el nombre del equipo", s == 200 and ";P-101;Bomba centrífuga de transferencia P-101;" in dt.decode("utf-8-sig"))

    print("Foto de más de 8 MB")
    ridf, s, j = c.alta("Hay una pérdida de aceite en la bomba del pad 2.", foto=b"\xff\xd8\xff\xe0" + b"0" * (9 * 1024 * 1024))
    chequeo("una foto de 9 MB no rechaza el registro: entra sin la foto y lo dice", s == 201 and j.get("foto_descartada") is True, (s, j))
    rf = c.esperar(ridf)
    chequeo("y el registro se procesa igual", bool(rf) and rf["estado"] in ("listo", "a_mano"), rf)

    print("Dos respuestas a la repregunta al mismo tiempo")
    respuestas_simultaneas(c)

    print("Retomar al reiniciar y no pisar lo que se procesa (instancia propia)")
    retomar_al_reiniciar()

    print("Seguridad H3: versión, Host, firma del revisor y fórmulas en el CSV")
    seguridad_h3(c, estado_inicial)

    print("Sin novedad")
    ridn, _, _ = c.alta("Todo bien, sin novedad.")
    rn = c.esperar(ridn)
    chequeo("un relato sin condiciones no inventa observaciones", bool(rn) and rn["estado"] == "listo" and rn["observaciones"] == [], rn)

    terminar()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verificador de referencia de la cadena de auditoría (ADR 0017). Solo biblioteca estándar.

    python docs/contratos/seguridad/verificar_auditoria.py auditoria.jsonl
    python docs/contratos/seguridad/verificar_auditoria.py auditoria.jsonl --ancla 5:94e71c...   # cabeza guardada afuera
    python docs/contratos/seguridad/verificar_auditoria.py auditoria.jsonl --clave-env AUDITORIA_CLAVE  # si hay sello HMAC

Entrada: un evento por línea (JSON Lines), en orden de secuencia, como lo exporta GET /api/auditoria (H7).
Salida: un JSON con {"ok": true, "filas", "cabeza"} o {"ok": false, "primera_rota", "motivo"}. Sale con 0 si está bien y 1 si no.
Sirve para que un tercero (el auditor de la operadora) verifique una exportación sin instalar ObseX.
"""
import argparse
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

CERO = "0" * 64
HEX = set("0123456789abcdef")


def forma_canonica(evento):
    """Todos los campos salvo 'hash' y 'sello', con claves ordenadas y sin espacios, en UTF-8."""
    resto = {k: v for k, v in evento.items() if k not in ("hash", "sello")}
    return json.dumps(resto, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _validador():
    """app/validar.py si se corre dentro del repositorio; si no, se saltea el paso 2 (forma)."""
    raiz = Path(__file__).resolve().parents[3]
    esquema = Path(__file__).with_name("evento_auditoria.schema.json")
    if not (raiz / "app" / "validar.py").is_file() or not esquema.is_file():
        return None
    sys.path.insert(0, str(raiz))
    from app.validar import validar   # noqa: E402  (solo biblioteca estándar)
    esq = json.loads(esquema.read_text(encoding="utf-8"))
    return lambda ev: validar(esq, ev)


def verificar(eventos, anclas=(), clave=None, validar=None):
    anterior, esperada = CERO, 1
    por_secuencia = {}
    for ev in eventos:
        s = ev.get("secuencia")
        # 1. secuencia contigua desde 1
        if s != esperada:
            return {"ok": False, "primera_rota": esperada, "motivo": "hueco" if isinstance(s, int) and s > esperada else "orden"}
        # 2. forma del evento
        if validar:
            errs = validar(ev)
            if errs:
                return {"ok": False, "primera_rota": s, "motivo": "forma", "detalle": errs[:3]}
        h = ev.get("hash") or ""
        if len(h) != 64 or not set(h) <= HEX:
            return {"ok": False, "primera_rota": s, "motivo": "forma", "detalle": ["hash no es SHA-256 hexadecimal"]}
        # 3. enlace con el anterior
        if ev.get("hash_anterior") != anterior:
            return {"ok": False, "primera_rota": s, "motivo": "enlace"}
        # 4. contenido
        if hashlib.sha256(forma_canonica(ev)).hexdigest() != h:
            return {"ok": False, "primera_rota": s, "motivo": "contenido"}
        # 5. sello HMAC, si hay clave y el evento lo tiene
        if clave and ev.get("sello"):
            if not hmac.compare_digest(hmac.new(clave, h.encode(), "sha256").hexdigest(), ev["sello"]):
                return {"ok": False, "primera_rota": s, "motivo": "sello"}
        por_secuencia[s] = h
        anterior, esperada = h, esperada + 1
    # 7. anclas guardadas fuera de la base
    for s, h in anclas:
        if por_secuencia.get(s) != h:
            return {"ok": False, "primera_rota": s, "motivo": "ancla"}
    # 6. todo bien
    n = esperada - 1
    return {"ok": True, "filas": n, "cabeza": {"secuencia": n, "hash": anterior if n else None}}


def leer_jsonl(ruta):
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("archivo")
    ap.add_argument("--ancla", action="append", default=[], help="SECUENCIA:HASH guardado fuera de la base (se puede repetir)")
    ap.add_argument("--clave-env", default="", help="nombre de la variable de entorno con la clave del sello (no la clave)")
    a = ap.parse_args()
    anclas = [(int(x.split(":", 1)[0]), x.split(":", 1)[1].strip().lower()) for x in a.ancla]
    clave = os.environ.get(a.clave_env, "").encode() if a.clave_env else None
    r = verificar(leer_jsonl(a.archivo), anclas, clave or None, _validador())
    print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()

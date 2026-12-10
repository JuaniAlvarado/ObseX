#!/usr/bin/env python3
"""Regla 6 de CLAUDE.md: no hay claves en lo versionado, y .env y datos/ no están en git.

Revisa solo los archivos que git tiene registrados (git ls-files): nunca abre .env ni datos/ de la copia local.
Busca:
- claves de Anthropic (sk-ant-...);
- xi-api-key, ANTHROPIC_API_KEY, ELEVENLABS_API_KEY o PIN_REVISOR con un valor escrito (no una variable ni un ejemplo vacío);
- cadenas largas con forma de base64 y mucha entropía (40 caracteres o más), que suelen ser claves o tokens.
Lo que se sabe que no es secreto va en PERMITIDOS, con motivo.
"""
import math
import re
from collections import Counter

from comun import Informe, argumentos, git, leer_texto, versionados

SK_ANT = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}")
ASIGNACION = re.compile(
    r"""(?i)(xi-api-key|anthropic_api_key|elevenlabs_api_key|pin_revisor)["']?\s*[:=]\s*["']?([A-Za-z0-9_\-+/=.]{6,})""")
BASE64 = re.compile(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{40,}={0,2}(?![A-Za-z0-9+/_-])")
# Valores que aparecen al lado de esos nombres y no son claves: lecturas de configuración, variables, ejemplos.
NO_ES_VALOR = re.compile(r"(?i)^(config|os|env|self|clave|valor|none|null|true|false|ejemplo|tu_|xxx|\.\.\.|process|import)"
                         r"|(?-i:^[A-Z][A-Z0-9_]*$)")   # el nombre de otra variable, como en ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY")

# (archivo, fragmento) que se sabe que no son secretos.
PERMITIDOS = {
    # Ejemplo firmado de la guía del integrador: los secretos decodifican a "secreto-ficticio-de-ejemplo-obsex-000N".
    ("docs/producto/integracion.md", "whsec_c2VjcmV0by1maWN0aWNpby1kZS1lamVtcGxv"),
    ("docs/producto/integracion.md", "/RRf5ppqeu+TNAby2V8dAFKeB3V83/hiQ7xkVrCoXuc="),
    ("docs/producto/integracion.md", "GFuUuROY7Bzsa/zx4uoo6ZfsZfPH7+JqNju5DhI4pZM="),
}

# Archivos que no se leen: binarios conocidos y el registro de excepciones de este mismo chequeo.
SALTEAR = re.compile(r"\.(png|jpe?g|ico|woff2?|pdf|zip|exe|mp3|mp4|webm|ogg|wav)$", re.I)


def entropia(s):
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def parece_clave(s):
    s = s.rstrip("=")
    clases = sum(bool(re.search(p, s)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]"))
    return clases == 3 and entropia(s) >= 4.3 and not re.fullmatch(r"[A-Za-z]+(?:[-_][A-Za-z]+)*", s)


def main():
    a = argumentos(__doc__)
    inf = Informe("secretos")
    es_git = git(a.raiz, "rev-parse", "--is-inside-work-tree", ok_si_falla=True) is not None
    archivos = versionados(a.raiz)
    if not es_git:
        inf.aviso("la carpeta no es un repositorio de git: reviso todos los archivos (menos .env y datos/) y no puedo "
                  "saber qué está versionado")

    # 1. .env y datos/ fuera de git
    for f in archivos:
        nombre = f.rsplit("/", 1)[-1]
        if es_git and nombre.startswith(".env") and nombre != ".env.example":
            inf.falla("este archivo de configuración con claves está en git: sacalo con git rm --cached y revisá el historial", f)
        if es_git and (f.startswith("datos/") or "/datos/" in f and not f.startswith(("docs/", "tests/"))):
            inf.falla("datos/ no se versiona (registros, audios, fotos, contraseñas): sacalo con git rm --cached", f)

    # 2. contenido
    revisados = 0
    for f in archivos:
        if SALTEAR.search(f) or f.startswith("herramientas/ci/"):
            continue
        ruta = a.raiz / f
        if not ruta.is_file():
            continue
        texto = leer_texto(ruta)
        if texto is None:
            continue
        revisados += 1
        for n, linea in enumerate(texto.splitlines(), 1):
            hallazgos = [("clave de Anthropic (sk-ant-…)", m.group(0)) for m in SK_ANT.finditer(linea)]
            for m in ASIGNACION.finditer(linea):
                if not NO_ES_VALOR.match(m.group(2)):
                    hallazgos.append((f"{m.group(1)} con un valor escrito", m.group(2)))
            for m in BASE64.finditer(linea):
                palabra = re.search(r"\S*$", linea[:m.start()]).group(0) + m.group(0)
                if "://" in palabra or palabra.startswith("www."):
                    continue            # parte de una dirección web (las de docs/investigacion/ tienen rutas largas)
                if parece_clave(m.group(0)):
                    hallazgos.append(("cadena larga con forma de clave o token", m.group(0)))
            for que, valor in hallazgos:
                if any(f == pf and frag in valor for pf, frag in PERMITIDOS):
                    continue
                visible = valor[:6] + "…" if len(valor) > 6 else valor   # no se repite la clave entera en la salida
                inf.falla(f"{que}: '{visible}' ({len(valor)} caracteres). Si es una clave, revocala y sacala del historial; "
                          "si no lo es, sumala a PERMITIDOS en herramientas/ci/secretos.py con su motivo", f, n)
    inf.terminar(f"{revisados} archivos de texto versionados sin claves; .env y datos/ fuera de git.")


if __name__ == "__main__":
    main()

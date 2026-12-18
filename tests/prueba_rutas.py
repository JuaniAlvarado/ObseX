#!/usr/bin/env python3
"""Rutas de la aplicación: que partir app/main.py (ADR 0009) no cambie ninguna. Sin servidor y sin servicios externos.

  python tests/prueba_rutas.py              # compara app.routes con la lista fija de abajo
  python tests/prueba_rutas.py --generar    # imprime la lista de hoy (para pegarla cuando una ruta cambia a propósito)

Importa `app.main:app` en este mismo proceso (con MODO=simulado y una carpeta de datos temporal propia) y describe cada ruta
con su método, su dirección, el nombre de la función, si es async y sus parámetros (de dónde sale cada uno, su tipo y su valor
por defecto). Compara esa descripción con RUTAS, que es la de app/main.py ANTES de partirlo. También controla los middlewares
y su orden, y que el `mount` de static/ quede último (si queda antes, static/portada.jpg taparía la ruta /portada.jpg).

Si una ruta cambia a propósito (una nueva, un parámetro nuevo), se actualiza RUTAS en el mismo cambio: así queda a la vista
en la revisión. Mover una función de archivo no cambia nada de lo que se compara.
"""
import inspect
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ["MODO"] = "simulado"
os.environ["ORIGENES_PERMITIDOS"] = ""          # CORS con "*", como en el orquestador: que .env no cambie lo que se compara
DATOS = tempfile.mkdtemp(prefix="obsex-rutas-")
os.environ["OBSEX_DATOS"] = DATOS               # importar app.main inicia la base: nunca la de datos/ reales

from comun import chequeo, terminar  # noqa: E402

# Lo que da app/main.py antes de partirlo (rama equipo-y-propuestas, commit 0e1fec8), con `--generar`.
# Formato: MÉTODOS dirección · función · sync|async · parámetros
RUTAS = [
    "DELETE /api/pc/portada · pc_portada_quitar · sync · Request request",
    "GET /api/acceso/estado · acceso_estado · sync · Request request",
    "GET /api/bandeja · bandeja · sync · Request request, query filtro: str = 'pendientes'",
    # flota (18/12/2026): filtro por clase, baja y estado interno de activos
    "GET /api/equipos · listar_equipos · sync · query clase: str = ''",
    "GET /api/activos · estado_activos · sync · Request request, query clase: str = ''",
    "DELETE /api/equipos/{codigo} · borrar_equipo · sync · Request request, path codigo: str",
    "GET /api/equipos/{codigo}/informe · informe_equipo · sync · path codigo: str",
    "GET /api/estado · estado · sync · Request request",
    "GET /api/export.csv · exportar · sync · Request request, query filtro: str = 'aprobadas'",
    "GET /api/observaciones/{rid}/{idx} · detalle · sync · Request request, path rid: str, path idx: int",
    "GET /api/pc/estado · pc_estado · sync · Request request",
    "GET /api/registros/{rid} · ver_registro · sync · path rid: str",
    "GET /api/registros/{rid}/audio · ver_audio · sync · Request request, path rid: str",
    "GET /api/registros/{rid}/foto · ver_foto · sync · Request request, path rid: str",
    "GET /e/{codigo} · pagina_equipo · sync · path codigo: str",
    "GET /portada.jpg · portada · sync · -",
    "GET /revisor · revisor_redir · sync · -",
    "GET,HEAD /docs · swagger_ui_html · async · -",
    "GET,HEAD /docs/oauth2-redirect · swagger_ui_redirect · async · -",
    "GET,HEAD /openapi.json · openapi · async · -",
    "GET,HEAD /redoc · redoc_html · async · -",
    "POST /api/acceso/definir · acceso_definir · async · Request request",
    "POST /api/acceso/entrar · acceso_entrar · async · Request request",
    "POST /api/acceso/pin · acceso_pin · sync · Request request",
    "POST /api/acceso/salir · acceso_salir · sync · Request request",
    "POST /api/equipos · guardar_equipo · async · Request request",
    "POST /api/pc/abrir-claves · pc_abrir_claves · sync · Request request",
    "POST /api/pc/apagar · pc_apagar · sync · Request request",
    "POST /api/pc/portada · pc_portada · async · Request request",
    "POST /api/pc/recargar-claves · pc_recargar_claves · sync · Request request",
    "POST /api/registros · crear_registro · async · Request request, BackgroundTasks bg, form id: str, "
    "form creado: str = '', form reportante: str = '', form texto: str = '', form equipo: str = '', "
    "file audio: UploadFile | None = None, file foto: UploadFile | None = None",
    "POST /api/registros/{rid}/reintentar · reintentar · sync · Request request, BackgroundTasks bg, path rid: str",
    "POST /api/registros/{rid}/respuesta · responder · async · BackgroundTasks bg, path rid: str, form resp_id: str = '', "
    "form texto: str = '', file audio: UploadFile | None = None",
    "PUT /api/observaciones/{rid}/{idx} · revisar · async · Request request, path rid: str, path idx: int",
]

# app.user_middleware, del de más afuera al de más adentro: cada add_middleware se pone adelante, así que el orden es el
# inverso al del código. sin_cache envuelve a validar_host (también le pone no-cache a su 400) y CORS queda adentro de los dos.
MIDDLEWARES = [
    "BaseHTTPMiddleware sin_cache",
    "BaseHTTPMiddleware validar_host",
    "CORSMiddleware allow_origins=['*'] allow_methods=['*'] allow_headers=['*']",
]


def _tipo(t):
    """Nombre corto de una anotación: int, str, UploadFile | None (sin el módulo, que depende de la versión)."""
    texto = t.__name__ if isinstance(t, type) else str(t)
    return re.sub(r"\b(?:[A-Za-z_]\w*\.)+([A-Za-z_]\w*)", r"\1", texto)


def _parametros(ruta):
    d = ruta.dependant
    partes = []
    if d.request_param_name:
        partes.append(f"Request {d.request_param_name}")
    if d.background_tasks_param_name:
        partes.append(f"BackgroundTasks {d.background_tasks_param_name}")
    for origen, campos in (("path", d.path_params), ("query", d.query_params), ("header", d.header_params),
                           ("cookie", d.cookie_params), ("body", d.body_params)):
        for f in campos:
            fi = f.field_info
            tipo_campo = type(fi).__name__.lower() if origen == "body" else origen   # form, file o body
            texto = f"{tipo_campo} {f.name}: {_tipo(fi.annotation)}"
            if f.alias != f.name:
                texto += f" (alias {f.alias})"
            if not fi.is_required():
                texto += f" = {fi.default!r}"
            partes.append(texto)
    if d.dependencies:
        partes.append("Depends " + ", ".join(getattr(x.call, "__name__", "?") for x in d.dependencies))
    return ", ".join(partes) or "-"


def efectivas(app):
    """[(dirección, ruta)] en el orden en que se buscan. Desde FastAPI 0.166, app.include_router deja en app.routes un nodo
    por router en vez de copiar sus rutas: fastapi.routing.iter_route_contexts las abre, con la dirección que atienden."""
    try:
        from fastapi.routing import iter_route_contexts
    except ImportError:                     # FastAPI anterior: include_router copiaba las rutas a app.routes
        return [(getattr(r, "path", ""), r) for r in app.routes]
    return [(c.path if c.path is not None else getattr(c.original_route, "path", ""), c.original_route)
            for c in iter_route_contexts(app.routes)]


def describir(app):
    """(rutas, mount): la descripción ordenada de cada ruta y la lista de los `mount`, en el orden en que se buscan."""
    from fastapi.routing import APIRoute
    from starlette.routing import Mount
    rutas, montajes = [], []
    for i, (camino, r) in enumerate(efectivas(app)):
        if isinstance(r, Mount):
            montajes.append((i, r))
            continue
        metodos = ",".join(sorted(r.methods or []))
        modo = "async" if inspect.iscoroutinefunction(r.endpoint) else "sync"
        params = _parametros(r) if isinstance(r, APIRoute) else "-"
        rutas.append(f"{metodos} {camino} · {r.name} · {modo} · {params}")
    return sorted(rutas), montajes


def middlewares(app):
    out = []
    for m in app.user_middleware:
        opciones = getattr(m, "kwargs", None) or getattr(m, "options", None) or {}
        if "dispatch" in opciones:
            out.append(f"{m.cls.__name__} {opciones['dispatch'].__name__}")
        else:
            out.append(m.cls.__name__ + "".join(f" {k}={v!r}" for k, v in opciones.items()))
    return out


def main():
    from app.main import app

    rutas, montajes = describir(app)
    if "--generar" in sys.argv:
        for r in rutas:
            print(f"    {r!r},")
        print()
        for m in middlewares(app):
            print(f"    {m!r},")
        return

    faltan = [r for r in RUTAS if r not in rutas]
    sobran = [r for r in rutas if r not in RUTAS]
    chequeo(f"las {len(RUTAS)} rutas son las mismas (método, dirección, función, async y parámetros)",
            not faltan and not sobran,
            "".join(f"\n        falta: {r}" for r in faltan) + "".join(f"\n        sobra: {r}" for r in sobran))
    pares = [r.split(" · ")[0] for r in rutas]
    repetidos = sorted({p for p in pares if pares.count(p) > 1})
    chequeo("ningún método y dirección aparece dos veces (el orden de los routers no cambia qué función atiende)",
            not repetidos, repetidos)

    chequeo("hay un solo mount", len(montajes) == 1, [m.path for _, m in montajes])
    if montajes:
        i, m = montajes[-1]
        total = len(efectivas(app))
        chequeo("el mount de static/ es la última ruta (no tapa /portada.jpg ni /revisor)",
                i == total - 1 and app.routes[-1] is m, f"está en la posición {i} de {total}")
        sf = m.app
        chequeo("el mount sirve static/ en la raíz, con html=True y nombre 'static'",
                type(sf).__name__ == "StaticFiles" and m.path == "" and m.name == "static" and sf.html is True
                and Path(sf.directory).resolve() == (RAIZ / "static").resolve(),
                f"{type(sf).__name__} {m.path!r} {m.name!r} {getattr(sf, 'html', None)} {getattr(sf, 'directory', None)}")

    hoy = middlewares(app)
    chequeo("los middlewares son los mismos y en el mismo orden", hoy == MIDDLEWARES, hoy)

    from app.servicios.errores import Rechazo
    chequeo("los Rechazo de los servicios tienen su manejador (sin él darían 500)", Rechazo in app.exception_handlers)

    # Capas del ADR 0009: main.py → rutas/ → servicios/ → bd/. Lo que ya quedó partido no vuelve atrás.
    def texto(*partes):
        return "\n".join(p.read_text(encoding="utf-8") for parte in partes for p in sorted((RAIZ / "app").glob(parte)))
    capas = texto("servicios/*.py", "bd/*.py", "bd/migraciones/*.py")
    chequeo("app/servicios y app/bd no importan fastapi ni starlette (no saben de HTTP)",
            not re.search(r"^\s*(from|import)\s+(fastapi|starlette)\b", capas, re.M))
    principal = texto("main.py")
    chequeo("app/main.py no tiene SQL (c.execute) ni importa sqlite3: las consultas están en app/bd",
            "c.execute" not in principal and not re.search(r"^\s*import sqlite3\b", principal, re.M))
    # Desde el paso 6 las rutas no leen la base: de app/bd solo queda iniciarla (esquema); el resto va por app/servicios.
    de_bd = re.findall(r"^from \.bd(?:\.(\w+))? import (.+)$", principal, re.M)
    chequeo("app/main.py solo usa app/bd para iniciar la base: las rutas leen y escriben por app/servicios",
            de_bd == [("", "esquema as bd_esquema")], de_bd)
    lineas = len(principal.splitlines())
    chequeo("app/main.py tiene menos de 80 líneas y no declara rutas: todas están en app/rutas (ADR 0009)",
            lineas < 80 and not re.search(r"^@app\.(get|post|put|delete|patch|api_route)\(", principal, re.M), lineas)
    rutas = texto("rutas/*.py")
    chequeo("app/rutas no importa app/bd: lee y escribe por app/servicios",
            not re.search(r"^\s*from \.\.bd\b|^\s*from app\.bd\b|^\s*import app\.bd\b", rutas, re.M))

    version = (RAIZ / "VERSION").read_text(encoding="utf-8").strip() or "desconocida"
    chequeo("título y versión de la aplicación", app.title == "ObseX" and app.version == version, (app.title, app.version))


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(DATOS, ignore_errors=True)
    if "--generar" not in sys.argv:
        terminar()

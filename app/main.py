"""ObseX: registro de condiciones observadas en campo (HSE).

Una sola aplicación: sirve la página del celular, la del revisor, la de equipos y la API, con SQLite.
Acá solo se arma (ADR 0009): base, arranque, middlewares, routers de app/rutas y estáticos, en ese orden.
Arranque:  python iniciar.py      (o: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000)
"""
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .bd import esquema as bd_esquema
from .rutas import acceso as rutas_acceso, celular as rutas_celular, equipos as rutas_equipos
from .rutas import paginas as rutas_paginas, pc as rutas_pc, revision as rutas_revision
from .rutas.dependencias import host_permitido
from .servicios import procesamiento
from .servicios.errores import Rechazo

bd_esquema.iniciar()


@asynccontextmanager
async def _ciclo(_app):
    """Al arrancar retoma lo que quedó a medio procesar (corte de luz, cierre de la ventana)."""
    pendientes = procesamiento.pendientes_al_arrancar()
    if pendientes:
        threading.Thread(target=procesamiento.retomar, args=(pendientes,), name="obsex-retomar", daemon=True).start()
    yield


app = FastAPI(title="ObseX", version=config.VERSION, lifespan=_ciclo)

# Permite que una interfaz servida desde otra dirección (por ejemplo, la hecha en v0 y publicada en Vercel)
# llame a esta API. Para la demostración se acepta cualquier origen; para un piloto, poner la lista en
# ORIGENES_PERMITIDOS (separados por coma).
_origenes = [o.strip() for o in config.clave("ORIGENES_PERMITIDOS").split(",") if o.strip()] or ["*"]
app.add_middleware(CORSMiddleware, allow_origins=_origenes, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def validar_host(request: Request, call_next):
    if not host_permitido(request.headers.get("host", "")):
        return JSONResponse({"detail": "Host no permitido"}, status_code=400)
    return await call_next(request)


@app.middleware("http")
async def sin_cache(request: Request, call_next):
    resp = await call_next(request)
    if not request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.exception_handler(Rechazo)
async def rechazo(_request: Request, e: Rechazo):
    """Un servicio rechazó el pedido: la misma respuesta que daba HTTPException."""
    return JSONResponse({"detail": e.detalle}, status_code=e.codigo)


# ------------------------------------------------------------------ rutas (app/rutas) y estáticos
# Las rutas se buscan en este orden; el mount de static/ va último porque coincide con cualquier dirección.

app.include_router(rutas_celular.router)
app.include_router(rutas_acceso.router)
app.include_router(rutas_equipos.router)
app.include_router(rutas_revision.router)
app.include_router(rutas_pc.router)
app.include_router(rutas_paginas.router)

app.mount("/", StaticFiles(directory=str(config.ESTATICOS), html=True), name="static")

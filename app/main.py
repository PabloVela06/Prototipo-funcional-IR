"""Punto de entrada de la aplicación web (capa de presentación)."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app import clock, config
from app.db import models  # noqa: F401  (registra las tablas en Base.metadata)
from app.db.base import Base, crear_engine, crear_sesiones
from app.web.plantillas import crear_plantillas, plantillas_de
from app.web.routers import (
    caducidades,
    catalogo,
    entradas,
    grupos,
    inventario,
    marcadores,
    perfil,
    productos,
    proveedores,
)

RAIZ = Path(__file__).resolve().parent.parent


def crear_app(cfg: config.Config | None = None, reloj: clock.Reloj | None = None) -> FastAPI:
    cfg = cfg or config.cargar()
    app = FastAPI(title="Clínica Velázquez · Control de caducidades")
    engine = crear_engine(cfg.database_url)
    Base.metadata.create_all(engine)
    app.state.config = cfg
    app.state.reloj = reloj or clock.desde_config(cfg.fecha_fija)
    app.state.sesiones = crear_sesiones(engine)

    app.mount("/static", StaticFiles(directory=RAIZ / "static"), name="static")
    app.state.plantillas = crear_plantillas(RAIZ)
    app.include_router(caducidades.router)
    app.include_router(catalogo.router)
    app.include_router(entradas.router)
    app.include_router(grupos.router)
    app.include_router(inventario.router)
    app.include_router(perfil.router)
    app.include_router(productos.router)
    app.include_router(proveedores.router)
    app.include_router(marcadores.router)

    @app.get("/salud")
    def salud() -> dict[str, str]:
        return {"estado": "ok", "hoy": app.state.reloj.hoy().isoformat()}

    @app.get("/", response_class=HTMLResponse)
    def inicio(request: Request) -> HTMLResponse:
        return plantillas_de(request).TemplateResponse(
            request, "inicio.html", {"activa": "inicio", "hoy": app.state.reloj.hoy()}
        )

    return app

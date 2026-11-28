"""Punto de entrada de la aplicación web (capa de presentación)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import clock, config
from app.db import models  # noqa: F401  (registra las tablas en Base.metadata)
from app.db.base import Base, crear_engine, crear_sesiones
from app.db.seed import reiniciar
from app.integrations.catalogo import CatalogoPrueba
from app.jobs.planificador import crear_planificador
from app.web.plantillas import crear_plantillas
from app.web.routers import (
    caducidades,
    catalogo,
    compra,
    entradas,
    grupos,
    inicio,
    inventario,
    marcadores,
    pedidos,
    perfil,
    productos,
    proveedores,
)

RAIZ = Path(__file__).resolve().parent.parent


def crear_app(cfg: config.Config | None = None, reloj: clock.Reloj | None = None) -> FastAPI:
    cfg = cfg or config.cargar()
    reloj = reloj or clock.desde_config(cfg.fecha_fija)
    plan = crear_planificador(cfg, reloj) if cfg.planificador else None

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        if plan is not None:  # actor Tiempo: revisión diaria automática (RQNF-004)
            plan.start()
        yield
        if plan is not None:
            plan.shutdown(wait=False)

    app = FastAPI(title="Clínica Velázquez · Control de caducidades", lifespan=ciclo_de_vida)
    app.state.planificador = plan
    engine = crear_engine(cfg.database_url)
    if cfg.datos_demo:  # demo: cada arranque parte de los datos de demostración (sobrescribe la BD)
        reiniciar(engine, reloj)
    else:
        Base.metadata.create_all(engine)
    app.state.config = cfg
    app.state.reloj = reloj
    app.state.sesiones = crear_sesiones(engine)
    app.state.catalogo = CatalogoPrueba()  # ADR-006: datos de prueba en el MVP

    app.mount("/static", StaticFiles(directory=RAIZ / "static"), name="static")
    app.state.plantillas = crear_plantillas(RAIZ)
    app.include_router(caducidades.router)
    app.include_router(catalogo.router)
    app.include_router(compra.router)
    app.include_router(entradas.router)
    app.include_router(grupos.router)
    app.include_router(inicio.router)
    app.include_router(inventario.router)
    app.include_router(pedidos.router)
    app.include_router(perfil.router)
    app.include_router(productos.router)
    app.include_router(proveedores.router)
    app.include_router(marcadores.router)

    @app.get("/salud")
    def salud() -> dict[str, str]:
        return {"estado": "ok", "hoy": app.state.reloj.hoy().isoformat()}

    return app

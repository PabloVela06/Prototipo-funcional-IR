"""Jinja2 compartido: filtros de formato y datos comunes del menú lateral."""

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app import config
from app.web import formatos
from app.web.navegacion import MENU


def plantillas_de(request: Request) -> Jinja2Templates:
    """Las plantillas de la app en marcha (app.state.plantillas), con tipo."""
    plantillas: Jinja2Templates = request.app.state.plantillas
    return plantillas


def crear_plantillas(raiz: Path) -> Jinja2Templates:
    plantillas = Jinja2Templates(directory=raiz / "templates")
    plantillas.env.filters["euros"] = formatos.euros
    plantillas.env.filters["euros_centimos"] = formatos.euros_centimos
    plantillas.env.filters["existencias_compacto"] = formatos.existencias_compacto
    plantillas.env.filters["existencias_texto"] = formatos.existencias_texto
    plantillas.env.filters["fecha"] = formatos.fecha
    plantillas.env.filters["url_corta"] = formatos.url_corta
    plantillas.env.globals["menu"] = MENU
    plantillas.env.globals["clinica"] = config.CLINICA
    plantillas.env.globals["usuario"] = config.USUARIO
    return plantillas

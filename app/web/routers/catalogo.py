"""Pantalla 09 · Catálogo (cat-01: grupos funcionales, CU-015)."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import grupos as repo
from app.domain.grupos import NombreDuplicado, NombreVacio, estado_grupo, validar_nuevo
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()


@dataclass(frozen=True)
class FilaGrupo:
    nombre: str
    productos: int
    existencias: int
    stock_minimo: int | None
    preferido: str | None
    estado: str


def _pagina(
    request: Request,
    *,
    status: int = 200,
    creado: str | None = None,
    nombre: str = "",
    error: str | None = None,
) -> Response:
    with sesiones_de(request)() as sesion:
        # Aún no existen los productos (cat-02): todo grupo tiene 0 productos y 0 unidades.
        filas = [
            FilaGrupo(g.nombre, 0, 0, g.stock_minimo, None, estado_grupo(0, g.stock_minimo).value)
            for g in repo.listar(sesion)
        ]
    return plantillas_de(request).TemplateResponse(
        request,
        "catalogo.html",
        {"activa": "catalogo", "filas": filas, "creado": creado, "nombre": nombre, "error": error},
        status_code=status,
    )


@router.get("/catalogo", response_class=HTMLResponse)
def catalogo(request: Request, creado: int | None = None) -> Response:
    aviso = None
    if creado is not None:
        with sesiones_de(request)() as sesion:
            grupo = repo.obtener(sesion, creado)
            aviso = grupo.nombre if grupo else None
    return _pagina(request, creado=aviso)


@router.post("/catalogo/grupos")
def crear_grupo(request: Request, nombre: Annotated[str, Form()] = "") -> Response:
    with sesiones_de(request)() as sesion:
        try:
            limpio = validar_nuevo(nombre, [g.nombre for g in repo.listar(sesion)])
        except NombreVacio:
            return _pagina(request, status=422, nombre=nombre, error="Indica el nombre del grupo")
        except NombreDuplicado:
            return _pagina(
                request,
                status=422,
                nombre=nombre,
                error="Ya existe un grupo funcional con ese nombre",
            )
        grupo = repo.crear(sesion, limpio)
        return RedirectResponse(f"/catalogo?creado={grupo.id}", status_code=303)

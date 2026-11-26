"""Pantalla 11 · Grupo funcional: stock mínimo (CU-011), existencias y productos del grupo."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import grupos as repo_grupos
from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.domain.grupos import (
    StockMinimoNoValido,
    estado_grupo,
    progreso,
    stock_bajo,
    validar_stock_minimo,
)
from app.domain.stock import estado_producto, existencias, existencias_de_grupo
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de
from app.web.routers.catalogo import pagina_catalogo
from app.web.textos import ERROR_CANTIDAD, aviso_stock_guardado

router = APIRouter()


@dataclass(frozen=True)
class FilaProductoGrupo:
    nombre: str
    marca: str
    unidades: int
    existencias: int
    envases: int
    estado: str


def _pagina(
    request: Request,
    grupo_id: int,
    *,
    status: int = 200,
    guardado: bool = False,
    escrito: str | None = None,
    error: str | None = None,
) -> Response:
    """Pinta la pantalla del grupo. Con `escrito`, el campo del mínimo lleva lo que se intentó
    guardar (si no, el valor guardado)."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        en_stock = repo_stock.envases_en_stock_por_producto(sesion)
        filas = []
        for p in repo_productos.listar_productos(sesion):
            if p.grupo_id != grupo.id:
                continue
            envases = en_stock.get(p.id, 0)
            unidades = existencias(envases, p.unidades_por_envase)
            filas.append(
                FilaProductoGrupo(
                    p.nombre,
                    p.marca.nombre,
                    p.unidades_por_envase,
                    unidades,
                    envases,
                    estado_producto(unidades).value,
                )
            )
        total = existencias_de_grupo(f.existencias for f in filas)
        minimo = grupo.stock_minimo
        fraccion = progreso(total, minimo)
        contexto = {
            "activa": "catalogo",
            "grupo": grupo,
            "total": total,
            "estado": estado_grupo(total, minimo).value,
            "porcentaje": None if fraccion is None else round(fraccion * 100),
            "color": "ambar" if stock_bajo(total, minimo) else "verde",
            "filas": filas,
            "valor": escrito if escrito is not None else ("" if minimo is None else str(minimo)),
            "error": error,
            "aviso": (
                aviso_stock_guardado(minimo, total) if guardado and minimo is not None else None
            ),
        }
    return plantillas_de(request).TemplateResponse(
        request, "grupo.html", contexto, status_code=status
    )


@router.get("/grupos/{grupo_id}", response_class=HTMLResponse)
def grupo(request: Request, grupo_id: int, guardado: int | None = None) -> Response:
    return _pagina(request, grupo_id, guardado=guardado is not None)


@router.post("/grupos/{grupo_id}/stock-minimo")
def fijar_stock_minimo(
    request: Request,
    grupo_id: int,
    stock_minimo: Annotated[str, Form()] = "",
    origen: Annotated[str, Form()] = "grupo",
) -> Response:
    """CU-011: guarda el mínimo desde la pantalla del grupo o desde la fila del Catálogo."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        try:
            valor = validar_stock_minimo(stock_minimo)
        except StockMinimoNoValido:
            valido = False
        else:
            repo_grupos.fijar_stock_minimo(sesion, grupo, valor)
            valido = True
    if valido:
        destino = (
            f"/catalogo?stock_guardado={grupo_id}"
            if origen == "catalogo"
            else f"/grupos/{grupo_id}?guardado=1"
        )
        return RedirectResponse(destino, status_code=303)
    if origen == "catalogo":
        return pagina_catalogo(
            request, status=422, aviso_error=ERROR_CANTIDAD, error_stock=(grupo_id, stock_minimo)
        )
    return _pagina(request, grupo_id, status=422, escrito=stock_minimo, error=ERROR_CANTIDAD)

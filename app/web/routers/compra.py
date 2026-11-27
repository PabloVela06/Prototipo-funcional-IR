"""Pantalla 06 · Compra sugerida (CU-009): qué reponer, cuánto y a quién (REGN-008)."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.db import compra as repo_compra
from app.domain.compra import con_reparto, precio_minimo, sugerir
from app.domain.valores import entero
from app.integrations.catalogo import CatalogoProveedores
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()


@router.get("/compra-sugerida", response_class=HTMLResponse)
def compra_sugerida(request: Request, grupo: str = "", producto: str = "") -> HTMLResponse:
    """Genera la sugerencia en cada visita; no escribe nada. `?grupo=` / `?producto=`: la
    sugerencia se inició desde una alerta de stock bajo / de caducidad."""
    catalogo: CatalogoProveedores = request.app.state.catalogo
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        proveedores, caidos = repo_compra.consultar_proveedores(sesion, catalogo)
        sugerencia = sugerir(
            repo_compra.grupos_para_compra(sesion, precio_minimo(proveedores)),
            repo_compra.productos_proximos(sesion, hoy),
            solo_grupo=entero(grupo),
            solo_producto=entero(producto),
        )
        sugerencia = con_reparto(sugerencia, proveedores, caidos)
    contexto = {
        "activa": "compra",
        "sugerencia": sugerencia,
        "desde_alerta": bool(grupo or producto),
    }
    return plantillas_de(request).TemplateResponse(request, "compra.html", contexto)

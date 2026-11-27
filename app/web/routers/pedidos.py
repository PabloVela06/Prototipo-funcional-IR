"""Pantalla 07 · Pedidos: historial agrupado por compra (CU-013, REGN-015, REGN-017).

Solo lectura: desde aquí no se modifica ni se borra ningún pedido (precio congelado, REGN-015)."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.db import pedidos as repo
from app.domain.pedidos import EstadoPedido, agrupar_compras, filtrar
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

ESTADOS = [
    (EstadoPedido.PENDIENTE.value, "Pendiente de recibir"),
    (EstadoPedido.PARCIAL.value, "Recibido parcialmente"),
    (EstadoPedido.ENTREGADO.value, "Entregado"),
    (EstadoPedido.CERRADO.value, "Cerrado incompleto"),
]


def _estado(valor: str) -> EstadoPedido | None:
    return next((e for e in EstadoPedido if e.value == valor), None)


@router.get("/pedidos", response_class=HTMLResponse)
def pedidos(request: Request, q: str = "", estado: str = "") -> HTMLResponse:
    with sesiones_de(request)() as sesion:
        todos = repo.historial(sesion)
    compras = agrupar_compras(filtrar(todos, q, _estado(estado)))
    contexto = {
        "activa": "pedidos",
        "total": len(todos),
        "compras": compras,
        "q": q,
        "estados": ESTADOS,
        "estado_actual": estado,
    }
    return plantillas_de(request).TemplateResponse(request, "pedidos.html", contexto)

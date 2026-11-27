"""Acceso a datos de los pedidos registrados (CU-013, pantalla 01 y ficha de proveedor)."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Pedido
from app.domain.inicio import PedidoPendiente
from app.domain.pedidos import LineaHistorial, PedidoHistorial


def _historial(p: Pedido) -> PedidoHistorial:
    return PedidoHistorial(
        id=p.id,
        proveedor_id=p.proveedor_id,
        proveedor=p.proveedor.nombre,
        fecha_realizacion=p.fecha_realizacion,
        fecha_entrega=p.fecha_entrega,
        gastos_centimos=p.gastos_centimos,
        lineas=[
            LineaHistorial(
                x.producto_id,
                x.producto.nombre,
                x.envases,
                x.precio_centimos,
                x.envases_recibidos,
            )
            for x in p.lineas
        ],
    )


def historial(sesion: Session, proveedor_id: int | None = None) -> list[PedidoHistorial]:
    """Todos los pedidos (o los de un proveedor), sin orden concreto."""
    consulta = select(Pedido)
    if proveedor_id is not None:
        consulta = consulta.where(Pedido.proveedor_id == proveedor_id)
    return [_historial(p) for p in sesion.scalars(consulta)]


def pendientes_de_recibir(sesion: Session) -> list[PedidoPendiente]:
    """Pedidos sin fecha de entrega (REGN-015), del más antiguo al más reciente."""
    return [
        PedidoPendiente(
            p.id,
            p.codigo,
            p.proveedor,
            p.fecha_realizacion,
            len(p.lineas),
            Decimal(p.importe_centimos) / 100,
        )
        for p in sorted(
            (h for h in historial(sesion) if h.fecha_entrega is None),
            key=lambda h: (h.fecha_realizacion, h.id),
        )
    ]

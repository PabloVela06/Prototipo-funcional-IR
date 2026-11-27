"""Acceso a datos de los pedidos registrados (CU-013, pantalla 01 y ficha de proveedor)."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Envase, LineaPedido, Lote, Pedido
from app.domain.inicio import PedidoPendiente
from app.domain.pedidos import LineaHistorial, PedidoHistorial
from app.domain.recepcion import Recepcion
from app.domain.stock import EstadoEnvase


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


def obtener_pendiente(sesion: Session, pedido_id: int) -> Pedido | None:
    """El pedido si existe y sigue pendiente de recibir (sin fecha de entrega, REGN-015)."""
    p = sesion.get(Pedido, pedido_id)
    return p if p is not None and p.fecha_entrega is None else None


def registrar_recepcion(
    sesion: Session, pedido: Pedido, recepcion: Recepcion, *, cerrar: bool = False
) -> Pedido:
    """CU-001 pasos 7-8: crea cada lote con sus envases «en stock», su fecha de recepción y la línea
    por la que llegó (REGN-016), suma lo recibido a la línea y, si el pedido queda completo o se
    cierra como incompleto, rellena su fecha de entrega (REGN-015). Una sola transacción."""
    lineas = {x.id: x for x in pedido.lineas}
    for lote in recepcion.lotes:
        linea = lineas[lote.linea_id]
        sesion.add(
            Lote(
                numero=lote.numero,
                caducidad=lote.caducidad,
                fecha_recepcion=recepcion.fecha,
                producto_id=linea.producto_id,
                proveedor_id=pedido.proveedor_id,
                linea_id=linea.id,
                envases=[Envase(estado=EstadoEnvase.EN_STOCK) for _ in range(lote.envases)],
            )
        )
        linea.envases_recibidos += lote.envases
    if cerrar or all(x.envases_recibidos >= x.envases for x in pedido.lineas):
        pedido.fecha_entrega = recepcion.fecha
    sesion.commit()
    return pedido


def pedidos_de_producto(
    sesion: Session, producto_id: int
) -> list[tuple[PedidoHistorial, LineaHistorial]]:
    """Pedidos con una línea del producto y esa línea, del más reciente al más antiguo (ficha)."""
    ids = sesion.scalars(
        select(LineaPedido.pedido_id).where(LineaPedido.producto_id == producto_id)
    )
    pedidos = [_historial(p) for p in sesion.scalars(select(Pedido).where(Pedido.id.in_(set(ids))))]
    pedidos.sort(key=lambda p: (p.fecha_realizacion, p.id), reverse=True)
    return [(p, x) for p in pedidos for x in p.lineas if x.producto_id == producto_id]

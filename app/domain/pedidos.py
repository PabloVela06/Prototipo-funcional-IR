"""Pedidos (SUBS pedidos): estado, importes, agrupación por compra y filtros (CU-013).

REGN-015: un pedido sin fecha de entrega está pendiente de recibir; con ella está entregado o, si
se cerró sin recibirlo todo, cerrado incompleto. REGN-017: los pedidos con la misma fecha de
realización forman una compra. Funciones puras: reciben los datos ya leídos. Importes en céntimos.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum


class EstadoPedido(Enum):
    PENDIENTE = "pendiente"
    PARCIAL = "parcial"
    ENTREGADO = "entregado"
    CERRADO = "cerrado"


@dataclass(frozen=True)
class LineaHistorial:
    producto_id: int
    producto: str
    envases: int
    precio_centimos: int
    recibidos: int  # envases recibidos hasta ahora

    @property
    def subtotal_centimos(self) -> int:
        return self.envases * self.precio_centimos


@dataclass(frozen=True)
class PedidoHistorial:
    id: int
    proveedor_id: int
    proveedor: str
    fecha_realizacion: date
    fecha_entrega: date | None
    gastos_centimos: int
    lineas: Sequence[LineaHistorial]

    @property
    def codigo(self) -> str:
        return codigo_pedido(self.id)

    @property
    def importe_centimos(self) -> int:
        return sum(x.subtotal_centimos for x in self.lineas)

    @property
    def total_centimos(self) -> int:
        return self.importe_centimos + self.gastos_centimos

    @property
    def estado(self) -> EstadoPedido:
        return estado_pedido(
            self.fecha_entrega,
            sum(x.recibidos for x in self.lineas),
            sum(x.envases for x in self.lineas),
        )


def codigo_pedido(pedido_id: int) -> str:
    """42 → «P-0042»."""
    return f"P-{pedido_id:04d}"


def estado_pedido(fecha_entrega: date | None, recibidos: int, pedidos: int) -> EstadoPedido:
    """Sin fecha de entrega: pendiente (o parcial si ya llegó algo). Con ella: entregado si llegó
    todo; cerrado incompleto si el podólogo lo cerró sin recibirlo todo (REGN-015)."""
    if fecha_entrega is None:
        return EstadoPedido.PARCIAL if recibidos > 0 else EstadoPedido.PENDIENTE
    return EstadoPedido.ENTREGADO if recibidos >= pedidos else EstadoPedido.CERRADO


@dataclass(frozen=True)
class Compra:
    fecha: date
    pedidos: Sequence[PedidoHistorial]


def agrupar_compras(pedidos: Iterable[PedidoHistorial]) -> list[Compra]:
    """REGN-017: una compra por fecha de realización, de la más reciente a la más antigua; dentro,
    los pedidos por número."""
    por_fecha: dict[date, list[PedidoHistorial]] = {}
    for p in pedidos:
        por_fecha.setdefault(p.fecha_realizacion, []).append(p)
    return [
        Compra(f, sorted(por_fecha[f], key=lambda p: p.id)) for f in sorted(por_fecha, reverse=True)
    ]


def filtrar(
    pedidos: Iterable[PedidoHistorial], texto: str = "", estado: EstadoPedido | None = None
) -> list[PedidoHistorial]:
    """Pedidos cuyo número, proveedor o algún producto contiene `texto` (sin distinguir
    mayúsculas) y, si se indica, que están en ese estado."""
    buscado = texto.strip().casefold()

    def coincide(p: PedidoHistorial) -> bool:
        if estado is not None and p.estado is not estado:
            return False
        if not buscado:
            return True
        campos = [p.codigo, p.proveedor, *(x.producto for x in p.lineas)]
        return any(buscado in c.casefold() for c in campos)

    return [p for p in pedidos if coincide(p)]


@dataclass(frozen=True)
class UltimoPrecio:
    producto: str
    precio_centimos: int
    pedido_id: int


def ultimos_precios(pedidos: Iterable[PedidoHistorial]) -> list[UltimoPrecio]:
    """El último precio por envase pagado por cada producto y el pedido en que se pagó (el más
    reciente por fecha de realización y, a igual fecha, por número), ordenado por producto."""
    ultimo: dict[int, tuple[tuple[date, int], UltimoPrecio]] = {}
    for p in pedidos:
        for x in p.lineas:
            clave = (p.fecha_realizacion, p.id)
            if x.producto_id not in ultimo or clave > ultimo[x.producto_id][0]:
                ultimo[x.producto_id] = (clave, UltimoPrecio(x.producto, x.precio_centimos, p.id))
    return sorted((v[1] for v in ultimo.values()), key=lambda u: u.producto.casefold())

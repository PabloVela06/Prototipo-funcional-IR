"""ped-01 (CU-013, REGN-015, REGN-017): reglas puras del historial de pedidos."""

from datetime import date

from app.domain.pedidos import (
    EstadoPedido,
    LineaHistorial,
    PedidoHistorial,
    agrupar_compras,
    codigo_pedido,
    estado_pedido,
    filtrar,
    ultimos_precios,
)


def _pedido(
    id: int,
    proveedor: str = "Fresco Podología",
    realizacion: date = date(2026, 11, 10),
    entrega: date | None = None,
    gastos: int = 0,
    lineas: tuple[LineaHistorial, ...] = (),
) -> PedidoHistorial:
    return PedidoHistorial(id, 1, proveedor, realizacion, entrega, gastos, lineas)


GASA = LineaHistorial(1, "Gasa estéril 10x10", 5, 720, 3)
GUANTE = LineaHistorial(2, "Guante de nitrilo", 3, 950, 0)


def test_ped_01_paso2_pedidos_misma_fecha_forman_una_compra_la_mas_reciente_primero() -> None:
    """REGN-017: se agrupa por fecha de realización, de la más reciente a la más antigua."""
    vieja = _pedido(1, realizacion=date(2026, 3, 3))
    a = _pedido(5, realizacion=date(2026, 11, 10))
    b = _pedido(4, realizacion=date(2026, 11, 10))
    compras = agrupar_compras([vieja, a, b])
    assert [c.fecha for c in compras] == [date(2026, 11, 10), date(2026, 3, 3)]
    assert [p.id for p in compras[0].pedidos] == [4, 5]


def test_ped_01_paso3_importes_y_codigo_del_pedido() -> None:
    p = _pedido(42, gastos=600, lineas=(GASA, GUANTE))
    assert p.codigo == codigo_pedido(42) == "P-0042"
    assert p.importe_centimos == 5 * 720 + 3 * 950
    assert p.total_centimos == p.importe_centimos + 600


def test_ped_01_paso3_estados_segun_fecha_de_entrega_y_envases_recibidos() -> None:
    """REGN-015: sin fecha de entrega, pendiente (o parcial si ya llegó algo)."""
    assert estado_pedido(None, 0, 5) is EstadoPedido.PENDIENTE
    assert estado_pedido(None, 3, 5) is EstadoPedido.PARCIAL
    assert estado_pedido(date(2026, 11, 12), 5, 5) is EstadoPedido.ENTREGADO
    assert estado_pedido(date(2026, 11, 12), 3, 5) is EstadoPedido.CERRADO


def test_ped_01_paso5_filtra_por_pedido_producto_proveedor_o_estado() -> None:
    p1 = _pedido(42, lineas=(GASA,))
    p2 = _pedido(43, proveedor="Farmacia local", lineas=(GUANTE,), entrega=date(2026, 11, 12))
    todos = [p1, p2]
    assert filtrar(todos) == todos
    assert filtrar(todos, "p-0043") == [p2]
    assert filtrar(todos, "FARMACIA") == [p2]
    assert filtrar(todos, "gasa") == [p1]
    assert filtrar(todos, "", EstadoPedido.PARCIAL) == [p1]
    assert filtrar(todos, "gasa", EstadoPedido.CERRADO) == []


def test_ped_01_paso6_ultimo_precio_pagado_por_producto_y_pedido() -> None:
    antiguo = _pedido(
        1, realizacion=date(2026, 3, 3), lineas=(LineaHistorial(1, "Gasa", 1, 600, 0),)
    )
    nuevo = _pedido(
        7, realizacion=date(2026, 11, 10), lineas=(LineaHistorial(1, "Gasa", 1, 720, 0),)
    )
    otro = _pedido(
        3, realizacion=date(2026, 5, 1), lineas=(LineaHistorial(2, "Bisturí", 1, 1790, 0),)
    )
    res = ultimos_precios([nuevo, antiguo, otro])
    assert [(u.producto, u.precio_centimos, u.pedido_id) for u in res] == [
        ("Bisturí", 1790, 3),
        ("Gasa", 720, 7),
    ]

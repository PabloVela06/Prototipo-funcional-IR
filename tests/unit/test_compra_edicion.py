"""compra-03 (CU-014, REGN-008, REST-003): modificar la compra sugerida (dominio). Pasos de la
funcionalidad compra-03 (compra-03 paso 1, 2, 4, 6)."""

from decimal import Decimal as D

from app.domain.compra import (
    CambioLinea,
    CondicionesProveedor,
    LineaSugerida,
    Motivo,
    editar,
)


def _linea(pid: int, envases: int = 3) -> LineaSugerida:
    return LineaSugerida(pid, f"P{pid}", 1, "G", envases, D("0"), (Motivo.STOCK_BAJO,), None)


def _prov(
    i: int, precios: dict[int, str], minimo: str = "0", envio: str = "0"
) -> CondicionesProveedor:
    return CondicionesProveedor(
        i, f"Prov{i}", D(minimo), D(envio), {k: D(v) for k, v in precios.items()}
    )


def _cambio(pid: int, envases: str, prov: int | None) -> CambioLinea:
    """Los valores anteriores son 3 envases y el proveedor 1."""
    return CambioLinea(pid, envases, 3, prov, 1)


def test_compra_03_paso1_cambiar_de_3_a_5_recalcula_subtotal_importe_y_total() -> None:
    """CU-014 paso 3: 5 x 4,00 = 20,00; el mínimo (30) no se alcanza y se suman 5,00 de envío."""
    pedidos, avisos = editar([_linea(1)], [_prov(1, {1: "4.00"}, "30", "5")], [_cambio(1, "5", 1)])
    [p] = pedidos
    assert avisos == []
    assert p.lineas[0].envases == 5 and p.lineas[0].subtotal == D("20.00")
    assert p.importe == D("20.00") and p.gastos == D("5") and p.total == D("25.00")


def test_compra_03_paso2_cantidad_no_valida_se_rechaza_y_se_mantiene_la_anterior() -> None:
    """CU-014 «Cantidad no válida»: 0, negativa, decimal, texto o vacía."""
    for texto in ("0", "-2", "2.5", "2,5", "abc", ""):
        pedidos, avisos = editar([_linea(1)], [_prov(1, {1: "4"})], [_cambio(1, texto, 1)])
        assert pedidos[0].lineas[0].envases == 3, texto
        assert [a.codigo for a in avisos] == ["cantidad"], texto


def test_compra_03_paso4_mover_a_proveedor_con_el_producto_usa_su_precio() -> None:
    """CU-014 paso 2: la línea pasa al bloque del otro proveedor con el precio que publica."""
    pedidos, avisos = editar(
        [_linea(1)], [_prov(1, {1: "4"}), _prov(2, {1: "3"})], [_cambio(1, "3", 2)]
    )
    assert avisos == []
    [p] = pedidos
    assert p.proveedor_id == 2 and p.lineas[0].precio == D("3") and p.total == D("9")


def test_compra_03_paso4_mover_a_proveedor_sin_el_producto_mantiene_el_anterior() -> None:
    """CU-014 «Proveedor sin precio»: aviso y se mantiene el proveedor anterior (REST-003)."""
    pedidos, avisos = editar([_linea(1)], [_prov(1, {1: "4"}), _prov(2, {})], [_cambio(1, "3", 2)])
    assert [a.codigo for a in avisos] == ["proveedor"]
    assert [p.proveedor_id for p in pedidos] == [1] and pedidos[0].lineas[0].precio == D("4")


def test_compra_03_paso6_las_lineas_quitadas_desaparecen_y_sin_lineas_no_hay_pedidos() -> None:
    """Una línea ausente de los cambios se considera quitada; sin líneas no hay pedidos."""
    base = [_linea(1), _linea(2)]
    provs = [_prov(1, {1: "4", 2: "5"})]
    pedidos, _ = editar(base, provs, [_cambio(2, "3", 1)])
    assert [x.producto_id for x in pedidos[0].lineas] == [2]
    assert editar(base, provs, [])[0] == []

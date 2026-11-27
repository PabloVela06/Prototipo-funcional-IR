"""compra-02 (CU-009 pasos 5-6; REGN-007, REGN-008): reparto entre proveedores, pedido mínimo y
gastos de envío (dominio). Pasos de la funcionalidad compra-02 (compra-02 paso 2, 5, 6, 7)."""

from decimal import Decimal as D

from app.domain.compra import (
    CondicionesProveedor,
    LineaSugerida,
    Motivo,
    Sugerencia,
    con_reparto,
    precio_minimo,
    repartir,
)


def _linea(pid: int, envases: int = 1, precio: str = "0") -> LineaSugerida:
    return LineaSugerida(pid, f"P{pid}", 1, "G", envases, D(precio), (Motivo.STOCK_BAJO,), None)


def _prov(
    i: int, precios: dict[int, str], minimo: str = "0", envio: str = "0", nombre: str = ""
) -> CondicionesProveedor:
    return CondicionesProveedor(
        i, nombre or f"Prov{i}", D(minimo), D(envio), {k: D(v) for k, v in precios.items()}
    )


def test_compra_02_paso5_cada_linea_va_al_proveedor_mas_barato() -> None:
    """Sin mínimos ni portes: cada producto al más barato, con el precio de ese proveedor."""
    pedidos = repartir(
        [_linea(1, 2), _linea(2)],
        [_prov(1, {1: "5", 2: "9"}), _prov(2, {1: "4", 2: "10"})],
    )
    por_prov = {p.proveedor: [(x.producto_id, x.precio) for x in p.lineas] for p in pedidos}
    assert por_prov == {"Prov1": [(2, D("9"))], "Prov2": [(1, D("4"))]}


def test_compra_02_paso5_prefiere_menos_proveedores_si_no_sube_el_coste() -> None:
    """Coste 20 con Prov1 solo o con Prov2+Prov3: gana el único proveedor."""
    pedidos = repartir(
        [_linea(1), _linea(2)],
        [_prov(1, {1: "10", 2: "10"}), _prov(2, {1: "10"}), _prov(3, {2: "10"})],
    )
    assert [p.proveedor for p in pedidos] == ["Prov1"]


def test_compra_02_paso5_los_portes_cuentan_en_el_precio_total() -> None:
    """Producto 1: A 10 / B 9; producto 2 solo en A. B (9) añade portes 5 > ahorro 1: todo en A."""
    pedidos = repartir(
        [_linea(1), _linea(2)],
        [_prov(1, {1: "10", 2: "10"}), _prov(2, {1: "9"}, minimo="50", envio="5")],
    )
    assert [p.proveedor for p in pedidos] == ["Prov1"]


def test_compra_02_paso5_consolida_para_alcanzar_el_minimo_y_evitar_portes() -> None:
    """A 100 € sin portes; B 98 € más 7 € de portes (105 €): se compra todo en A."""
    pedidos = repartir(
        [_linea(1, 10)],
        [_prov(1, {1: "10"}), _prov(2, {1: "9.80"}, minimo="200", envio="7")],
    )
    assert [p.proveedor for p in pedidos] == ["Prov1"]
    assert pedidos[0].total == D("100")


def test_compra_02_paso5_el_reparto_es_determinista_en_empate() -> None:
    """Mismo precio en dos proveedores: gana el de menor nombre."""
    pedidos = repartir(
        [_linea(1)],
        [_prov(2, {1: "5"}, nombre="Beta"), _prov(1, {1: "5"}, nombre="Alfa")],
    )
    assert [p.proveedor for p in pedidos] == ["Alfa"]


def test_compra_02_paso2_un_producto_no_se_asigna_a_quien_no_lo_tiene() -> None:
    """El proveedor más barato no tiene el producto 2: ese va al otro."""
    pedidos = repartir(
        [_linea(1), _linea(2)],
        [_prov(1, {1: "1"}), _prov(2, {1: "5", 2: "5"})],
    )
    asignado = {x.producto_id: p.proveedor for p in pedidos for x in p.lineas}
    assert asignado[2] == "Prov2"


def test_compra_02_paso6_importe_gastos_y_total_del_pedido() -> None:
    """2 envases a 4,50 € + 1 a 6,20 € = 15,20 €; mínimo 60 → faltan 44,80 y portes 5,90."""
    [p] = repartir(
        [_linea(1, 2), _linea(2)],
        [_prov(1, {1: "4.50", 2: "6.20"}, minimo="60", envio="5.90")],
    )
    assert [x.subtotal for x in p.lineas] == [D("9.00"), D("6.20")]
    assert p.importe == D("15.20")
    assert p.falta == D("44.80")
    assert p.gastos == D("5.90")
    assert p.total == D("21.10")


def test_compra_02_paso7_por_debajo_del_minimo_ambar_y_suma_portes() -> None:
    """45,00 € con mínimo 60,00 € → faltan 15,00 €, no alcanza, portes sumados (REGN-007)."""
    [p] = repartir([_linea(1, 9)], [_prov(1, {1: "5"}, minimo="60", envio="4")])
    assert p.importe == D("45")
    assert not p.alcanza_minimo
    assert p.falta == D("15")
    assert p.gastos == D("4") and p.total == D("49")
    assert p.progreso == 75


def test_compra_02_paso7_con_minimo_o_mas_verde_y_sin_portes() -> None:
    """60,00 € exactos y 70,00 € → alcanza; portes 0,00 € (REGN-007)."""
    for envases, importe in ((12, D("60")), (14, D("70"))):
        [p] = repartir([_linea(1, envases)], [_prov(1, {1: "5"}, minimo="60", envio="4")])
        assert p.importe == importe
        assert p.alcanza_minimo and p.falta == D("0")
        assert p.gastos == D("0") and p.total == importe
        assert p.progreso == 100


def test_compra_02_paso7_minimo_cero_siempre_alcanzado() -> None:
    [p] = repartir([_linea(1)], [_prov(1, {1: "5"}, minimo="0", envio="9")])
    assert p.alcanza_minimo and p.gastos == D("0") and p.progreso == 100


def test_compra_02_paso6_pie_numero_de_pedidos_y_total() -> None:
    """La sugerencia suma los totales de sus pedidos y cuenta los pedidos."""
    base = Sugerencia([_linea(1), _linea(2)], [], True)
    s = con_reparto(
        base,
        [_prov(1, {1: "10"}, minimo="60", envio="5"), _prov(2, {2: "20"})],
        ["Caido"],
    )
    assert s.num_pedidos == 2
    assert s.total == D("15") + D("20")
    assert s.proveedores_caidos == ["Caido"]
    assert [x.precio for p in s.pedidos for x in p.lineas] == [D("10"), D("20")]


def test_compra_02_paso4_sin_lineas_no_hay_pedidos() -> None:
    s = con_reparto(Sugerencia([], [], True), [_prov(1, {1: "10"})], [])
    assert s.pedidos == [] and s.num_pedidos == 0 and s.total == D("0")


def test_compra_02_paso1_precio_minimo_entre_proveedores() -> None:
    """El precio de comparación de compra-01 es el mínimo entre proveedores."""
    assert precio_minimo([_prov(1, {1: "5", 2: "9"}), _prov(2, {1: "4"})]) == {
        1: D("4"),
        2: D("9"),
    }

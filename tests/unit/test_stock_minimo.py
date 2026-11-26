"""cat-03 (CU-011, REGN-014): reglas del stock mínimo de un grupo y estado de un producto."""

import pytest

from app.domain.grupos import StockMinimoNoValido, progreso, stock_bajo, validar_stock_minimo
from app.domain.stock import EstadoProducto, estado_producto


@pytest.mark.parametrize(
    ("texto", "esperado"), [("500", 500), ("0", 0), (" 120 ", 120), ("007", 7)]
)
def test_el_stock_minimo_es_un_entero_mayor_o_igual_que_cero_cu011(
    texto: str, esperado: int
) -> None:
    """CU-011 paso 5: un entero ≥ 0 es válido (0 incluido: no se avisará de stock bajo)."""
    assert validar_stock_minimo(texto) == esperado


@pytest.mark.parametrize("texto", ["-1", "2,5", "2.5", "abc", "", "  ", "+5", "1e3"])
def test_cantidad_no_valida_cu011(texto: str) -> None:
    """CU-011 «Cantidad no válida»: negativos, decimales (con coma o punto), texto y vacío."""
    with pytest.raises(StockMinimoNoValido):
        validar_stock_minimo(texto)


@pytest.mark.parametrize(
    ("existencias", "minimo", "esperado"),
    [
        (300, 500, True),  # paso 4 de cat-03: por debajo del mínimo
        (0, 500, True),  # sin existencias también es «por debajo»
        (500, 500, False),  # igual al mínimo no baja de él
        (300, 200, False),
        (50, 0, False),  # mínimo 0: nunca hay stock bajo (paso 3)
        (50, None, False),  # sin mínimo no hay stock bajo
    ],
)
def test_stock_bajo_cuando_la_suma_baja_del_minimo_regn014(
    existencias: int, minimo: int | None, esperado: bool
) -> None:
    """REGN-014: stock bajo cuando la suma de las existencias baja del mínimo."""
    assert stock_bajo(existencias, minimo) is esperado


@pytest.mark.parametrize(
    ("existencias", "minimo", "esperado"),
    [(300, 500, 0.6), (50, 100, 0.5), (500, 500, 1.0), (900, 500, 1.0), (0, 500, 0.0)],
)
def test_progreso_es_existencias_entre_minimo_con_tope_del_100_por_cien(
    existencias: int, minimo: int, esperado: float
) -> None:
    """Pantalla 11: la barra se llena con existencias/mínimo y no pasa del 100 %."""
    assert progreso(existencias, minimo) == pytest.approx(esperado)


@pytest.mark.parametrize("minimo", [None, 0])
def test_sin_minimo_o_con_minimo_cero_no_hay_barra(minimo: int | None) -> None:
    """Sin mínimo (o con 0) no hay nada contra lo que medir: sin barra."""
    assert progreso(300, minimo) is None


def test_estado_de_un_producto_en_stock_o_sin_existencias() -> None:
    """Pantalla 11: «En stock» si tiene unidades; «Sin existencias» si no."""
    assert estado_producto(50) is EstadoProducto.EN_STOCK
    assert estado_producto(0) is EstadoProducto.SIN_EXISTENCIAS
    assert {e.value for e in EstadoProducto} == {"En stock", "Sin existencias"}

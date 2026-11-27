"""compra-01 (RINT-004, ADR-006, REGN-018): el catálogo de prueba."""

from decimal import Decimal

import pytest

from app.integrations.catalogo import CatalogoPrueba, PaginaNoDisponible


def test_compra_01_catalogo_prueba_da_precio_minimo_y_envio_sin_pedirlos_a_mano() -> None:
    datos = CatalogoPrueba().consultar("podomed", {"povidona yodada 125 ml", "inexistente"})
    assert datos.precios == {"povidona yodada 125 ml": Decimal("4.10")}
    assert datos.pedido_minimo == Decimal("100.00")
    assert datos.gastos_envio == Decimal("7.50")


@pytest.mark.parametrize("proveedor", ["sanitrade", "desconocido"])
def test_compra_01_catalogo_prueba_proveedor_caido_lanza_pagina_no_disponible(
    proveedor: str,
) -> None:
    with pytest.raises(PaginaNoDisponible):
        CatalogoPrueba().consultar(proveedor, {"x"})

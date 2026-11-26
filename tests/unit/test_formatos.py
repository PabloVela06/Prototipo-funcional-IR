"""base-01 (análisis, "Elementos comunes"): formatos de presentación de importes y fechas."""

from datetime import date
from decimal import Decimal

import pytest
from app.web.formatos import euros, fecha


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("12.5"), "12,50 €"),  # paso 5 de base-01
        (Decimal("0"), "0,00 €"),
        (Decimal("100.3"), "100,30 €"),
        (Decimal("1000"), "1000,00 €"),  # sin punto de millar (decisión del usuario)
        (Decimal("0.005"), "0,01 €"),  # redondeo comercial, no "a par"
    ],
)
def test_base_01_paso5_importe_con_dos_decimales_y_coma(valor: Decimal, esperado: str) -> None:
    """Un importe de 12,5 € se muestra como 12,50 €."""
    assert euros(valor) == esperado


def test_base_01_paso4_fecha_en_formato_dd_mm_aaaa() -> None:
    """Con fecha 25/11/2026 se muestra 25/11/2026; los días y meses de una cifra llevan cero."""
    assert fecha(date(2026, 11, 25)) == "25/11/2026"
    assert fecha(date(2026, 1, 5)) == "05/01/2026"

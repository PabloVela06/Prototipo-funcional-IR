"""base-01 (análisis, "Elementos comunes"): formatos de presentación de importes y fechas."""

from datetime import date
from decimal import Decimal

import pytest

from app.web.formatos import euros, existencias_texto, fecha, url_corta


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


def test_prov_01_url_se_muestra_sin_esquema_ni_barra_final() -> None:
    """prov-01 paso 6 (Figma 4:806): la ficha muestra «frescopodologia.es», no la URL guardada."""
    assert url_corta("https://frescopodologia.es") == "frescopodologia.es"
    assert url_corta("http://fresco.es/tienda/") == "fresco.es/tienda"
    assert url_corta("fresco.es") == "fresco.es"


def test_ent_01_existencias_en_unidades_y_entre_parentesis_en_envases_regn010() -> None:
    """REGN-010 / «Elementos comunes»: «300 u. (3 envases)»; con un solo envase, «(1 envase)»."""
    assert existencias_texto(300, 3) == "300 u. (3 envases)"
    assert existencias_texto(100, 1) == "100 u. (1 envase)"
    assert existencias_texto(0, 0) == "0 u. (0 envases)"

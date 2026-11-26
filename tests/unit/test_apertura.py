"""env-01 (CU-003, REGN-013): validación de la fecha de apertura."""

from datetime import date

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.stock import AperturaFutura, OtroEnvaseAbierto, validar_apertura

HOY = date(2026, 11, 25)


def test_validar_apertura_hoy_es_valida() -> None:
    """env-01-04: hoy es una fecha válida."""
    assert validar_apertura("25/11/2026", HOY, otro_abierto=False, confirmado=False) == HOY


def test_validar_apertura_pasada_es_valida() -> None:
    fecha = validar_apertura("01/11/2026", HOY, otro_abierto=False, confirmado=False)
    assert fecha == date(2026, 11, 1)


def test_validar_apertura_futura_se_rechaza() -> None:
    """env-01-04: posterior a hoy → AperturaFutura."""
    with pytest.raises(AperturaFutura):
        validar_apertura("26/11/2026", HOY, otro_abierto=False, confirmado=False)


@pytest.mark.parametrize("texto", ["", "1/11/2026", "31/02/2026", "hoy"])
def test_validar_apertura_formato_incorrecto(texto: str) -> None:
    with pytest.raises(DatosIncorrectos) as e:
        validar_apertura(texto, HOY, otro_abierto=False, confirmado=False)
    assert e.value.campos == ["apertura"]


def test_validar_apertura_otro_abierto_pide_confirmacion() -> None:
    """env-01-05 (REGN-013): otro abierto sin confirmar → OtroEnvaseAbierto."""
    with pytest.raises(OtroEnvaseAbierto):
        validar_apertura("01/11/2026", HOY, otro_abierto=True, confirmado=False)
    fecha = validar_apertura("01/11/2026", HOY, otro_abierto=True, confirmado=True)
    assert fecha == date(2026, 11, 1)


def test_validar_apertura_futura_antes_que_confirmacion() -> None:
    with pytest.raises(AperturaFutura):
        validar_apertura("30/11/2026", HOY, otro_abierto=True, confirmado=False)

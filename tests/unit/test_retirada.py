"""env-02 (CU-004, REGN-004, REGN-005): validación de la retirada de un envase."""

from datetime import date

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.stock import (
    MotivoNoCaducado,
    MotivoRetirada,
    RetiradaFutura,
    validar_retirada,
)

HOY = date(2026, 11, 25)
VIGENTE = date(2027, 1, 1)
PASADO = date(2026, 11, 14)


def test_motivos_exactos() -> None:
    """env-02-02: exactamente agotado, caducado y deterioro."""
    assert {m.value for m in MotivoRetirada} == {"agotado", "caducado", "deterioro"}


def test_validar_retirada_agotado() -> None:
    d = validar_retirada("agotado", "25/11/2026", HOY, VIGENTE, confirmado=False)
    assert (d.motivo, d.fecha) == (MotivoRetirada.AGOTADO, HOY)


@pytest.mark.parametrize("motivo", ["", "perdido", "AGOTADO"])
def test_validar_retirada_motivo_incorrecto(motivo: str) -> None:
    with pytest.raises(DatosIncorrectos) as e:
        validar_retirada(motivo, "25/11/2026", HOY, VIGENTE, confirmado=False)
    assert e.value.campos == ["motivo"]


@pytest.mark.parametrize("texto", ["", "ayer", "31/02/2026"])
def test_validar_retirada_fecha_incorrecta(texto: str) -> None:
    with pytest.raises(DatosIncorrectos) as e:
        validar_retirada("agotado", texto, HOY, VIGENTE, confirmado=False)
    assert e.value.campos == ["retirada"]


def test_validar_retirada_fecha_futura() -> None:
    with pytest.raises(RetiradaFutura):
        validar_retirada("agotado", "26/11/2026", HOY, VIGENTE, confirmado=False)


def test_validar_retirada_deterioro_con_limite_pasado_propone_caducado() -> None:
    """env-02-03: límite pasado y motivo distinto de caducado → MotivoNoCaducado."""
    for motivo in ("deterioro", "agotado"):
        with pytest.raises(MotivoNoCaducado):
            validar_retirada(motivo, "25/11/2026", HOY, PASADO, confirmado=False)


def test_validar_retirada_confirmada_o_caducado_continua() -> None:
    d = validar_retirada("deterioro", "25/11/2026", HOY, PASADO, confirmado=True)
    assert d.motivo == MotivoRetirada.DETERIORO
    d = validar_retirada("caducado", "25/11/2026", HOY, PASADO, confirmado=False)
    assert d.motivo == MotivoRetirada.CADUCADO


def test_limite_hoy_no_esta_caducado() -> None:
    d = validar_retirada("deterioro", "25/11/2026", HOY, HOY, confirmado=False)
    assert d.motivo == MotivoRetirada.DETERIORO

"""ent-02 (CU-001, REGN-015, REGN-016): validación de un envío de un pedido, sin base de datos."""

from datetime import date

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.recepcion import (
    Diferencia,
    ExcesoDeEnvases,
    LineaPorRecibir,
    LoteEscrito,
    SinLotes,
    texto_recibidos,
    validar_recepcion,
)
from app.domain.stock import LoteCaducado

HOY = date(2026, 11, 25)
GASA = LineaPorRecibir(id=1, producto_id=10, pedidos=5, recibidos=0)
GUANTE = LineaPorRecibir(id=2, producto_id=20, pedidos=3, recibidos=0)


def _lote(numero: str = "L1", caducidad: str = "01/01/2028", envases: str = "5") -> LoteEscrito:
    return LoteEscrito(numero, caducidad, envases)


def test_ent_02_paso1_pendientes_de_una_linea() -> None:
    """ent-02-01: pendientes = pedidos - recibidos, nunca negativos."""
    assert LineaPorRecibir(1, 10, 5, 3).pendientes == 2
    assert LineaPorRecibir(1, 10, 5, 7).pendientes == 0


def test_ent_02_paso1_texto_de_recibidos() -> None:
    """ent-02-01: «3 de 5 envases», «5 de 5 envases», «Sin recibir»."""
    assert texto_recibidos(3, 5) == "3 de 5 envases"
    assert texto_recibidos(5, 5) == "5 de 5 envases"
    assert texto_recibidos(0, 5) == "Sin recibir"


def test_ent_02_paso3_varios_lotes_por_linea_y_filas_vacias_ignoradas() -> None:
    """ent-02-03: dos lotes de una línea, con el producto de la línea (REGN-016); las filas vacías
    no cuentan."""
    r = validar_recepcion(
        [GASA, GUANTE],
        {1: [_lote("A", envases="2"), LoteEscrito(), _lote("B", envases="3")], 2: [LoteEscrito()]},
        "25/11/2026",
        HOY,
    )
    assert [(x.linea_id, x.producto_id, x.numero, x.envases) for x in r.lotes] == [
        (1, 10, "A", 2),
        (1, 10, "B", 3),
    ]
    assert r.fecha == date(2026, 11, 25)
    assert r.envases == 5
    assert r.diferencias == [Diferencia(2, 3)]  # el guante queda sin recibir


def test_ent_02_paso4_envio_incompleto_muestra_la_diferencia() -> None:
    """ent-02-04: 3 envases en una línea de 5 → la línea queda pendiente por 2."""
    r = validar_recepcion([GASA], {1: [_lote(envases="3")]}, "25/11/2026", HOY)
    assert r.diferencias == [Diferencia(1, 2)]
    assert not r.completa


def test_ent_02_paso5_segundo_envio_completa_el_pedido() -> None:
    """ent-02-05: con 3 ya recibidos, 2 más completan la línea (sin diferencias)."""
    linea = LineaPorRecibir(1, 10, 5, 3)
    r = validar_recepcion([linea], {1: [_lote(envases="2")]}, "26/11/2026", HOY)
    assert r.completa


def test_ent_02_paso3_datos_incorrectos_por_fila() -> None:
    """ent-02-03: claves campo:línea:posición, y la fecha de recepción."""
    with pytest.raises(DatosIncorrectos) as e:
        validar_recepcion([GASA], {1: [_lote(), LoteEscrito("", "31/02/2027", "x")]}, "mañana", HOY)
    assert e.value.campos == ["recepcion", "lote:1:1", "caducidad:1:1", "envases:1:1"]


def test_ent_02_paso3_no_se_puede_recibir_mas_de_lo_que_falta() -> None:
    """ent-02-03: el acumulado de la línea no puede pasar de sus pendientes."""
    with pytest.raises(ExcesoDeEnvases) as e:
        validar_recepcion(
            [GASA], {1: [_lote(envases="3"), _lote("B", envases="3")]}, "25/11/2026", HOY
        )
    assert e.value.filas == ["1:1"]


def test_ent_02_paso3_lote_caducado_avisa_y_hoy_es_valido() -> None:
    """ent-02-03 (CU-001 «Lote caducado»): anterior a hoy → error; hoy → válido."""
    with pytest.raises(LoteCaducado):
        validar_recepcion([GASA], {1: [_lote(caducidad="24/11/2026")]}, "25/11/2026", HOY)
    validar_recepcion([GASA], {1: [_lote(caducidad="25/11/2026")]}, "25/11/2026", HOY)


def test_ent_02_paso6_sin_lotes_solo_vale_para_cerrar() -> None:
    """ent-02-06: sin ningún lote falla, salvo al cerrar como incompleto."""
    with pytest.raises(SinLotes):
        validar_recepcion([GASA], {1: [LoteEscrito()]}, "25/11/2026", HOY)
    r = validar_recepcion([GASA], {1: [LoteEscrito()]}, "25/11/2026", HOY, exigir_lotes=False)
    assert r.lotes == [] and r.diferencias == [Diferencia(1, 5)]

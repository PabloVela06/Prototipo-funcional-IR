"""alert-03 (CU-007, RQF-013, REGN-014): reglas puras de los avisos de stock bajo."""

import pytest

from app.domain.alertas import (
    GrupoRevisable,
    grupos_con_stock_bajo_nuevo,
    grupos_repuestos,
    redactar_correo_stock,
)


def _g(
    gid: int, existencias: int, minimo: int | None, nombre: str = "Antiséptico"
) -> GrupoRevisable:
    return GrupoRevisable(gid, nombre, existencias, minimo)


def test_alert_03_s1_grupo_bajo_el_minimo_genera_alerta_con_sus_datos() -> None:
    (a,) = grupos_con_stock_bajo_nuevo([_g(1, 300, 500)], set())
    assert (a.grupo_id, a.grupo, a.existencias, a.stock_minimo) == (1, "Antiséptico", 300, 500)


def test_alert_03_s2_grupo_ya_avisado_no_se_repite() -> None:
    assert grupos_con_stock_bajo_nuevo([_g(1, 300, 500)], {1}) == []


@pytest.mark.parametrize(
    ("existencias", "minimo"), [(0, 0), (5, 0), (0, None), (300, None), (500, 500), (600, 500)]
)
def test_alert_03_s4_sin_stock_bajo_nunca_avisa(existencias: int, minimo: int | None) -> None:
    assert grupos_con_stock_bajo_nuevo([_g(1, existencias, minimo)], set()) == []


def test_alert_03_s3_repuestos_son_los_abiertos_que_ya_no_estan_bajos() -> None:
    grupos = [_g(1, 600, 500), _g(2, 100, 500), _g(3, 0, None)]
    assert grupos_repuestos(grupos, {1, 2, 3}) == {1, 3}


def test_alert_03_s1_correo_con_grupo_existencias_y_minimo() -> None:
    alertas = grupos_con_stock_bajo_nuevo([_g(1, 300, 500), _g(2, 0, 10, "Gasas")], set())
    asunto, cuerpo = redactar_correo_stock(alertas)
    assert "2 alertas" in asunto and "stock" in asunto.lower()
    assert "Antiséptico" in cuerpo and "300" in cuerpo and "500" in cuerpo and "Gasas" in cuerpo

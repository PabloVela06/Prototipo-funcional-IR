"""alert-01 (CU-005, REST-008, RQNF-001) y alert-02 (CU-006, RQF-006, REGN-005): reglas de los
avisos escalonados y del aviso de caducado."""

from datetime import date, timedelta

import pytest

from app.domain.alertas import EnvaseRevisable, alertas_nuevas, redactar_correo, umbral_alcanzado

HOY = date(2026, 11, 25)


def _env(dias: int, envase_id: int = 1) -> EnvaseRevisable:
    return EnvaseRevisable(envase_id, "Gasa", "L1", HOY + timedelta(days=dias), None, None)


@pytest.mark.parametrize(
    ("dias", "esperado"),
    [(31, None), (30, 30), (16, 30), (15, 15), (4, 15), (3, 3), (1, 3), (0, None), (-2, None)],
)
def test_alert_01_umbral_alcanzado_es_el_mas_proximo(dias: int, esperado: int | None) -> None:
    assert umbral_alcanzado(dias) == esperado


def test_alert_01_alerta_con_producto_lote_limite_y_dias() -> None:
    (a,) = alertas_nuevas([_env(30)], HOY, {})
    assert (a.producto, a.lote, a.fecha_limite, a.dias_restantes, a.umbral) == (
        "Gasa",
        "L1",
        date(2026, 12, 25),
        30,
        30,
    )
    assert not a.prioridad_alta


def test_alert_01_umbral_3_tiene_prioridad_alta() -> None:
    (a,) = alertas_nuevas([_env(3)], HOY, {1: 15})
    assert a.umbral == 3 and a.prioridad_alta


def test_alert_01_no_repite_el_umbral_ya_avisado() -> None:
    assert alertas_nuevas([_env(30)], HOY, {1: 30}) == []
    assert alertas_nuevas([_env(29)], HOY, {1: 30}) == []
    assert alertas_nuevas([_env(10)], HOY, {1: 3}) == []  # nunca se retrocede


def test_alert_01_salto_de_umbrales_solo_avisa_el_mas_proximo() -> None:
    (a,) = alertas_nuevas([_env(10)], HOY, {1: 30})
    assert a.umbral == 15


def test_alert_01_tiene_en_cuenta_la_apertura() -> None:
    e = EnvaseRevisable(1, "Gel", "L2", HOY + timedelta(days=400), date(2026, 6, 10), 6)
    (a,) = alertas_nuevas([e], HOY, {})
    assert (a.fecha_limite, a.umbral) == (date(2026, 12, 10), 15)


def test_alert_01_correo_unico_con_todas_las_alertas() -> None:
    alertas = alertas_nuevas([_env(30, 1), _env(2, 2)], HOY, {})
    asunto, cuerpo = redactar_correo(alertas)
    assert "2 alertas" in asunto
    assert cuerpo.count("- ") == 2
    assert cuerpo.index("[PRIORIDAD ALTA]") < cuerpo.index("quedan 30 días")


def test_alert_02_caducado_genera_alerta_de_umbral_0() -> None:
    """CU-006: límite 24/11, hoy 25/11 → alerta de umbral 0 y prioridad alta."""
    (a,) = alertas_nuevas([_env(-1)], HOY, {})
    assert (a.umbral, a.dias_restantes, a.prioridad_alta) == (0, -1, True)


def test_alert_02_el_dia_del_limite_aun_no_es_caducado() -> None:
    assert alertas_nuevas([_env(0)], HOY, {}) == []


def test_alert_02_no_repite_el_aviso_de_caducado() -> None:
    assert alertas_nuevas([_env(-5)], HOY, {1: 0}) == []
    assert len(alertas_nuevas([_env(-5)], HOY, {1: 3})) == 1


def test_alert_02_correo_marca_los_caducados_para_retirar() -> None:
    asunto, cuerpo = redactar_correo(alertas_nuevas([_env(-1, 1), _env(2, 2)], HOY, {}))
    assert "2 alertas" in asunto
    assert "[CADUCADO]" in cuerpo and "retirar" in cuerpo.lower()
    assert cuerpo.index("[CADUCADO]") < cuerpo.index("quedan 2 días")

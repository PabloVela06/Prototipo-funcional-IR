"""inv-01 (CU-002, REGN-010): reglas del inventario: próxima fecha límite, estado y filtros."""

from datetime import date, timedelta

import pytest

from app.domain.inventario import (
    CategoriaCaducidad,
    coincide,
    estado_caducidad,
    fecha_limite_uso,
    proxima_fecha_limite,
    sumar_meses,
)
from app.web.formatos import existencias_compacto

HOY = date(2026, 11, 25)


def test_proxima_fecha_limite_es_la_mas_cercana_cu002() -> None:
    """CU-002 paso 2: de varias caducidades de envases en stock, la más próxima."""
    fechas = [date(2027, 3, 1), date(2026, 12, 8), date(2029, 1, 1)]
    assert proxima_fecha_limite(fechas) == date(2026, 12, 8)


def test_proxima_fecha_limite_sin_envases_es_none_cu002() -> None:
    """Sin envases en stock no hay fecha límite."""
    assert proxima_fecha_limite([]) is None


@pytest.mark.parametrize(
    ("dias", "categoria", "texto"),
    [
        (-1, CategoriaCaducidad.CADUCADO, "Caducado"),  # anterior a hoy
        (0, CategoriaCaducidad.URGENTE, "0 días"),  # hoy todavía es válido
        (3, CategoriaCaducidad.URGENTE, "3 días"),
        (4, CategoriaCaducidad.PROXIMO, "4 días"),
        (30, CategoriaCaducidad.PROXIMO, "30 días"),
        (31, CategoriaCaducidad.CORRECTO, "Correcto"),
        (1000, CategoriaCaducidad.CORRECTO, "Correcto"),
    ],
)
def test_estado_por_umbrales_30_15_3_0_adr005(
    dias: int, categoria: CategoriaCaducidad, texto: str
) -> None:
    """ADR-005: 0-3 días urgente, hasta 30 próximo, más es correcto; pasada, caducado."""
    estado = estado_caducidad(HOY + timedelta(days=dias), HOY)
    assert estado is not None
    assert (estado.categoria, estado.texto) == (categoria, texto)


def test_estado_sin_fecha_es_none() -> None:
    """Sin existencias (sin fecha) no hay estado de caducidad."""
    assert estado_caducidad(None, HOY) is None


def test_un_dia_se_escribe_en_singular() -> None:
    estado = estado_caducidad(HOY + timedelta(days=1), HOY)
    assert estado is not None and estado.texto == "1 día"


def test_coincide_sin_filtros_acepta_todo_cu002() -> None:
    assert coincide("Gasa", 3, CategoriaCaducidad.CORRECTO)


def test_coincide_por_nombre_sin_distinguir_mayusculas_cu002() -> None:
    assert coincide("Gasa estéril", 3, None, buscar="  ESTÉRIL ")
    assert not coincide("Gasa estéril", 3, None, buscar="venda")


def test_coincide_por_marca_cu002() -> None:
    assert coincide("Gasa", 3, None, marca_filtro=3)
    assert not coincide("Gasa", 3, None, marca_filtro=4)


def test_coincide_por_estado_cu002() -> None:
    proximo = CategoriaCaducidad.PROXIMO
    assert coincide("Gasa", 3, proximo, estado=proximo)
    assert not coincide("Gasa", 3, CategoriaCaducidad.CORRECTO, estado=proximo)
    # Sin existencias no hay estado: no cumple ningún filtro de estado.
    assert not coincide("Gasa", 3, None, estado=CategoriaCaducidad.CORRECTO)


def test_coincide_combina_los_filtros_con_y_cu002() -> None:
    assert not coincide("Gasa", 3, CategoriaCaducidad.CORRECTO, buscar="gasa", marca_filtro=9)


def test_existencias_compacto_cu002() -> None:
    """Paso 2 de inv-01: «300 uds (3 env.)»."""
    assert existencias_compacto(300, 3) == "300 uds (3 env.)"
    assert existencias_compacto(0, 0) == "0 uds (0 env.)"


# --- inv-02 (CU-002 paso 4, REGN-001): fecha límite de uso de un envase ---


def test_fecha_limite_sin_apertura_es_la_caducidad_regn001() -> None:
    """Envase sin abrir (o sin validez): la fecha límite es la caducidad del lote."""
    assert fecha_limite_uso(date(2027, 2, 28), None, 6) == date(2027, 2, 28)
    assert fecha_limite_uso(date(2027, 2, 28), date(2026, 5, 14), None) == date(2027, 2, 28)


def test_fecha_limite_apertura_mas_validez_si_es_antes_regn001() -> None:
    """Abierto 14/05/2026 con 6 meses -> 14/11/2026, antes que la caducidad 28/02/2027."""
    assert fecha_limite_uso(date(2027, 2, 28), date(2026, 5, 14), 6) == date(2026, 11, 14)


def test_fecha_limite_caducidad_si_es_antes_regn001() -> None:
    """Abierto 14/05/2026 con 24 meses y caducidad 28/02/2027 -> la caducidad."""
    assert fecha_limite_uso(date(2027, 2, 28), date(2026, 5, 14), 24) == date(2027, 2, 28)


def test_sumar_meses_ajusta_fin_de_mes_y_cruza_de_anio_regn001() -> None:
    """31/08/2026 + 6 meses = 28/02/2027; 15/11/2026 + 3 = 15/02/2027; 31/01/2027 + 1 = 28/02."""
    assert sumar_meses(date(2026, 8, 31), 6) == date(2027, 2, 28)
    assert sumar_meses(date(2026, 11, 15), 3) == date(2027, 2, 15)
    assert sumar_meses(date(2027, 1, 31), 1) == date(2027, 2, 28)

"""cad-01 (REGN-003, RQF-009): vistas de la pantalla de caducidades. Hoy = 25/11/2026."""

from datetime import date

from app.domain.inventario import (
    CategoriaCaducidad,
    VistaCaducidad,
    coincide_envase,
    en_vista,
    estado_caducidad,
)

HOY = date(2026, 11, 25)


def _cat(limite: date) -> CategoriaCaducidad:
    e = estado_caducidad(limite, HOY)
    assert e is not None
    return e.categoria


def test_cad_01_paso2_en_vista_por_categoria() -> None:
    """Caducados y próximos: caducado, urgente y próximo; solo caducados: caducado; todos: todos."""
    for limite, proximos, caducados in [
        (date(2026, 11, 20), True, True),
        (date(2026, 11, 27), True, False),
        (date(2026, 12, 20), True, False),  # 25 días
        (date(2027, 3, 1), False, False),
    ]:
        c = _cat(limite)
        assert en_vista(c, VistaCaducidad.PROXIMOS) is proximos
        assert en_vista(c, VistaCaducidad.CADUCADOS) is caducados
        assert en_vista(c, VistaCaducidad.TODOS) is True


def test_cad_01_paso4_coincide_envase_por_producto_o_lote() -> None:
    assert coincide_envase("Povidona yodada", "L223", "povid")
    assert coincide_envase("Povidona yodada", "L223", " l22 ")
    assert not coincide_envase("Povidona yodada", "L223", "gasa")
    assert coincide_envase("Povidona yodada", "L223", "")

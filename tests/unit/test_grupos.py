"""cat-01 (CU-015, RQF-022): reglas del nombre de un grupo funcional."""

import pytest

from app.domain.grupos import (
    EstadoGrupo,
    NombreDuplicado,
    NombreVacio,
    estado_grupo,
    normalizar_nombre,
    validar_nuevo,
)


@pytest.mark.parametrize(
    ("existencias", "minimo", "esperado"),
    [
        (0, None, EstadoGrupo.SIN_EXISTENCIAS),  # grupo recién creado (cat-01 paso 1)
        (0, 100, EstadoGrupo.SIN_EXISTENCIAS),  # 0 unidades: sin existencias antes que stock bajo
        (50, 100, EstadoGrupo.STOCK_BAJO),  # REGN-014: la suma baja del mínimo
        (100, 100, EstadoGrupo.CORRECTO),  # igual al mínimo no es "bajar de" el mínimo
        (5, None, EstadoGrupo.CORRECTO),  # sin mínimo no hay stock bajo
    ],
)
def test_estado_del_grupo_regn014(
    existencias: int, minimo: int | None, esperado: EstadoGrupo
) -> None:
    """REGN-014 y arquitectura (SinStock | StockBajo | ConStock): estado según existencias y
    stock mínimo."""
    assert estado_grupo(existencias, minimo) == esperado


def test_normalizar_nombre_quita_espacios_sobrantes_cu015() -> None:
    """CU-015: «  Anti   séptico  » se guarda como «Anti séptico» (sin espacios de más)."""
    assert normalizar_nombre("  Anti   séptico  ") == "Anti séptico"


@pytest.mark.parametrize("nombre", ["", "   ", "\t\n"])
def test_nombre_vacio_se_rechaza_cu015(nombre: str) -> None:
    """CU-015 / cat-01 paso 3: un nombre vacío o solo de espacios no es válido."""
    with pytest.raises(NombreVacio):
        validar_nuevo(nombre, existentes=[])


@pytest.mark.parametrize(
    "repetido", ["Antiséptico", "antiséptico", "  ANTISÉPTICO ", "Anti séptico"]
)
def test_duplicado_ignora_mayusculas_y_espacios_cu015(repetido: str) -> None:
    """CU-015 paso 4 / cat-01 paso 2: mismo nombre sin distinguir mayúsculas ni espacios de más"""
    existentes = ["Antiséptico", "Anti séptico"]
    with pytest.raises(NombreDuplicado):
        validar_nuevo(repetido, existentes=existentes)


def test_los_acentos_distinguen_nombres_cu015() -> None:
    """Decisión del usuario: «Antiseptico» (sin tilde) no es el mismo nombre que «Antiséptico»."""
    assert validar_nuevo("Antiseptico", existentes=["Antiséptico"]) == "Antiseptico"


def test_validar_devuelve_el_nombre_normalizado_cu015() -> None:
    """Un nombre nuevo válido se devuelve ya normalizado, listo para registrar (CU-015 paso 5)."""
    assert validar_nuevo("  Gasas  estériles ", existentes=["Antiséptico"]) == "Gasas estériles"

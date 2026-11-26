"""perfil-01 (RQF-012, RINT-001): reglas del perfil del usuario."""

import pytest

from app.domain.perfil import DatosIncorrectos, DatosPerfil, validar_perfil


def _validar(**kw: str) -> DatosPerfil:
    base = {"nombre": "", "correo": "a@b.es", "telefono": "", "codigo_postal": "", "direccion": ""}
    return validar_perfil(**{**base, **kw})


def test_perfil_01_validar_perfil_normaliza_y_vacios_a_none() -> None:
    d = _validar(nombre="  Rafael   Velázquez ", correo=" r@clinica.es ", telefono="  ")
    assert d.nombre == "Rafael Velázquez"
    assert d.correo == "r@clinica.es"
    assert d.telefono is None and d.codigo_postal is None and d.direccion is None


@pytest.mark.parametrize("correo", ["", "  ", "sin-arroba", "a@b", "a b@c.es", "@c.es"])
def test_perfil_01_validar_perfil_rechaza_correo_sin_formato(correo: str) -> None:
    with pytest.raises(DatosIncorrectos) as e:
        _validar(correo=correo)
    assert e.value.campos == ["correo"]

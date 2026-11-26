"""cat-02 (CU-010, CU-019, RQF-021): reglas de marcas y de alta de productos."""

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.grupos import NombreVacio
from app.domain.productos import (
    MarcaDuplicada,
    ProductoDuplicado,
    comprobar_producto_nuevo,
    validar_marca,
    validar_producto,
)

VALIDO = {
    "nombre": "Hoja de bisturí nº 15",
    "marca": "Swann-Morton",
    "grupo": "1",
    "unidades": "100",
    "validez": "",
    "temperatura": "",
}


def _validar(**cambios: str):  # type: ignore[no-untyped-def]
    return validar_producto(**{**VALIDO, **cambios}, grupos_validos={1, 2})


def test_marca_vacia_o_repetida_se_rechaza_cu019() -> None:
    """CU-019 paso 4: nombre vacío → NombreVacio; repetido (sin distinguir mayúsculas ni espacios
    de más) → MarcaDuplicada; uno nuevo se devuelve normalizado."""
    with pytest.raises(NombreVacio):
        validar_marca("  ", existentes=[])
    with pytest.raises(MarcaDuplicada):
        validar_marca(" swann-morton ", existentes=["Swann-Morton"])
    assert validar_marca("  Cristal  mina ", existentes=["Swann-Morton"]) == "Cristal mina"


def test_alta_valida_sin_opcionales_cu010() -> None:
    """CU-010: con nombre, marca, grupo y unidades basta; validez y temperatura quedan vacías."""
    datos = _validar()
    assert (datos.nombre, datos.marca, datos.grupo_id, datos.unidades_por_envase) == (
        "Hoja de bisturí nº 15",
        "Swann-Morton",
        1,
        100,
    )
    assert datos.validez_meses is None
    assert datos.temperatura_max is None


@pytest.mark.parametrize("unidades", ["0", "-5", "2.5", "abc", "", " "])
def test_unidades_por_envase_entero_mayor_que_cero_cu010(unidades: str) -> None:
    """CU-010 «Datos incorrectos»: unidades 0, negativas, no enteras o vacías → campo «unidades»."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(unidades=unidades)
    assert e.value.campos == ["unidades"]


def test_campos_obligatorios_vacios_se_indican_todos_cu010() -> None:
    """CU-010: sin nombre, sin marca, sin grupo y sin unidades → los cuatro campos, en orden."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(nombre=" ", marca="", grupo="", unidades="")
    assert e.value.campos == ["nombre", "marca", "grupo", "unidades"]


def test_grupo_que_no_existe_es_campo_incorrecto_cu010() -> None:
    """CU-010: un grupo que no está entre los existentes no se acepta (no se crea al vuelo)."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(grupo="99")
    assert e.value.campos == ["grupo"]


def test_validez_y_temperatura_opcionales_cu010() -> None:
    """RQF-021: validez 6 meses y temperatura 25 °C se aceptan; la temperatura puede ser negativa;
    validez 0 o temperatura no numérica son campos incorrectos."""
    datos = _validar(validez="6", temperatura="25")
    assert (datos.validez_meses, datos.temperatura_max) == (6, 25)
    assert _validar(temperatura="-18").temperatura_max == -18
    with pytest.raises(DatosIncorrectos) as e:
        _validar(validez="0", temperatura="fría")
    assert e.value.campos == ["validez", "temperatura"]


def test_producto_duplicado_mismo_nombre_y_marca_cu010() -> None:
    """CU-010 «Producto duplicado»: mismo nombre y marca (sin distinguir mayúsculas ni espacios de
    más) → ProductoDuplicado; el mismo nombre con otra marca es un producto distinto."""
    existentes = [("Hoja de bisturí nº 15", "Swann-Morton")]
    with pytest.raises(ProductoDuplicado):
        comprobar_producto_nuevo(
            _validar(nombre=" hoja de  bisturí nº 15", marca="SWANN-MORTON"), existentes
        )
    comprobar_producto_nuevo(_validar(marca="Hartmann"), existentes)

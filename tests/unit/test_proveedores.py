"""prov-01 (CU-012, CU-018, RQF-014, REST-003): reglas de los datos de un proveedor."""

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.proveedores import (
    ProveedorDuplicado,
    comprobar_nombre_libre,
    validar_proveedor,
)

VALIDO = {
    "nombre": "Fresco S.L.",
    "correo": "pedidos@fresco.es",
    "telefono": "956 000 111",
    "url": "https://fresco.es",
}


def _validar(**cambios: str):  # type: ignore[no-untyped-def]
    return validar_proveedor(**{**VALIDO, **cambios})


def test_alta_valida_con_todos_los_datos_cu012() -> None:
    """CU-012: nombre, correo, teléfono y URL válidos se devuelven normalizados."""
    datos = _validar(nombre="  Fresco   S.L. ", telefono=" 956  000 111 ")
    assert (datos.nombre, datos.correo, datos.telefono, datos.url) == (
        "Fresco S.L.",
        "pedidos@fresco.es",
        "956 000 111",
        "https://fresco.es",
    )


def test_correo_telefono_y_url_son_opcionales_cu012() -> None:
    """CU-012 «Datos opcionales sin indicar»: correo, teléfono y URL vacíos quedan en None."""
    datos = _validar(correo="", telefono="  ", url="")
    assert (datos.correo, datos.telefono, datos.url) == (None, None, None)


def test_sin_nombre_es_dato_incorrecto_cu012() -> None:
    """CU-012 «Datos incorrectos»: sin nombre → campo «nombre»."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(nombre="   ")
    assert e.value.campos == ["nombre"]


@pytest.mark.parametrize("correo", ["sin-arroba", "a@b", "a b@c.es", "@c.es", "a@@c.es"])
def test_correo_sin_formato_valido_cu012(correo: str) -> None:
    """CU-012 «Datos incorrectos»: un correo escrito sin forma nombre@dominio.ext es incorrecto."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(correo=correo)
    assert e.value.campos == ["correo"]


@pytest.mark.parametrize(
    "url", ["no es una url", "ftp://x.es", "http://", "localhost", "https://x.es/a b", "x..es"]
)
def test_url_sin_formato_valido_cu012(url: str) -> None:
    """CU-012 «Datos incorrectos»: una URL sin dominio con punto, con otro esquema o con espacios
    es incorrecta."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(url=url)
    assert e.value.campos == ["url"]


@pytest.mark.parametrize(
    ("escrita", "guardada"),
    [
        ("frescopodologia.es", "https://frescopodologia.es"),
        ("  www.fresco.es/tienda ", "https://www.fresco.es/tienda"),
        ("http://fresco.es", "http://fresco.es"),
        ("HTTPS://Fresco.es:8080/a?b=1", "HTTPS://Fresco.es:8080/a?b=1"),
    ],
)
def test_url_se_guarda_con_esquema_cu012(escrita: str, guardada: str) -> None:
    """Decisión del usuario: la URL se acepta con o sin esquema y se guarda con https://."""
    assert _validar(url=escrita).url == guardada


def test_varios_campos_incorrectos_se_indican_en_orden_cu012() -> None:
    """Nombre, correo y URL incorrectos a la vez → los tres campos, en el orden del formulario."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(nombre="", correo="x", url="y")
    assert e.value.campos == ["nombre", "correo", "url"]


def test_el_telefono_es_texto_libre_cu012() -> None:
    """El teléfono no se valida (el paso 4 de prov-01 solo nombra correo y URL)."""
    assert _validar(telefono="+34 956-000-111 ext. 2").telefono == "+34 956-000-111 ext. 2"


def test_nombre_duplicado_ignora_mayusculas_y_espacios_cu012() -> None:
    """CU-012 «Proveedor duplicado»: mismo nombre sin distinguir mayúsculas ni espacios de más;
    los acentos cuentan."""
    with pytest.raises(ProveedorDuplicado):
        comprobar_nombre_libre(" fresco  s.l.", ["Fresco S.L."])
    comprobar_nombre_libre("Fresco S.L. 2", ["Fresco S.L."])
    comprobar_nombre_libre("Podología", ["Podologia"])


def test_la_edicion_excluye_al_propio_proveedor_cu018() -> None:
    """CU-018: al comprobar el nombre en una edición, el llamador pasa los demás proveedores; así
    conservar el nombre o cambiar solo las mayúsculas no es un duplicado."""
    otros = ["Farmacia local"]
    comprobar_nombre_libre("FRESCO S.L.", otros)
    with pytest.raises(ProveedorDuplicado):
        comprobar_nombre_libre("farmacia LOCAL", otros)

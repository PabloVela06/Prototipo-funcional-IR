"""ent-01 (CU-001, REGN-010, REGN-011): reglas de existencias y de la entrada de lotes."""

from datetime import date

import pytest

from app.domain.errores import DatosIncorrectos
from app.domain.stock import (
    EstadoEnvase,
    LoteCaducado,
    existencias,
    existencias_de_grupo,
    parse_fecha,
    validar_entrada,
)

HOY = date(2026, 11, 25)
VALIDO = {
    "producto": "1",
    "proveedor": "",
    "lote": "L123",
    "caducidad": "31/12/2027",
    "envases": "3",
    "recepcion": "25/11/2026",
}


def _validar(**cambios: str):  # type: ignore[no-untyped-def]
    return validar_entrada(
        **{**VALIDO, **cambios},
        productos_validos={1, 2},
        proveedores_validos={7},
        hoy=HOY,
    )


def test_existencias_son_envases_en_stock_por_unidades_regn010() -> None:
    """REGN-010: 3 envases en stock × 100 unidades por envase = 300 unidades."""
    assert existencias(3, 100) == 300
    assert existencias(0, 100) == 0


def test_existencias_nunca_son_negativas_regn010() -> None:
    """REGN-010: las existencias nunca pueden ser negativas."""
    assert existencias(-1, 100) == 0


def test_los_estados_de_un_envase_son_en_stock_y_fuera_de_stock() -> None:
    """Arquitectura (estados): un envase está en stock o fuera de stock."""
    assert {e.value for e in EstadoEnvase} == {"en_stock", "fuera_de_stock"}


@pytest.mark.parametrize(
    ("texto", "esperada"),
    [
        ("25/11/2026", date(2026, 11, 25)),
        (" 31/12/2027 ", date(2027, 12, 31)),
        ("29/02/2028", date(2028, 2, 29)),
    ],
)
def test_parse_fecha_acepta_dd_mm_aaaa(texto: str, esperada: date) -> None:
    """Las fechas se escriben dd/mm/aaaa (análisis, «Elementos comunes»)."""
    assert parse_fecha(texto) == esperada


@pytest.mark.parametrize(
    "texto", ["", "  ", "31/02/2027", "29/02/2027", "2027-12-31", "25/11/27", "1/1/2027", "hoy"]
)
def test_parse_fecha_rechaza_lo_que_no_es_una_fecha_dd_mm_aaaa(texto: str) -> None:
    """Un día que no existe o un formato distinto no es una fecha válida."""
    assert parse_fecha(texto) is None


def test_entrada_valida_cu001() -> None:
    """CU-001 (sin pedido): producto, lote, caducidad, envases y recepción válidos se devuelven
    normalizados; el proveedor es opcional."""
    datos = _validar(lote="  L  123 ")
    assert (datos.producto_id, datos.proveedor_id, datos.lote) == (1, None, "L 123")
    assert (datos.caducidad, datos.envases, datos.recepcion) == (
        date(2027, 12, 31),
        3,
        date(2026, 11, 25),
    )


def test_el_proveedor_es_opcional_pero_debe_existir_cu001() -> None:
    """Decisión del usuario: sin proveedor vale; con uno que existe se guarda; con uno que no
    existe es un campo incorrecto."""
    assert _validar(proveedor="7").proveedor_id == 7
    with pytest.raises(DatosIncorrectos) as e:
        _validar(proveedor="99")
    assert e.value.campos == ["proveedor"]


def test_campos_obligatorios_vacios_se_indican_en_orden_cu001() -> None:
    """CU-001 / paso 4 de ent-01: sin producto, lote, caducidad, envases ni recepción → los cinco
    campos, en el orden del formulario (el proveedor es opcional)."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(producto="", lote=" ", caducidad="", envases="", recepcion="")
    assert e.value.campos == ["producto", "lote", "caducidad", "envases", "recepcion"]


def test_producto_inexistente_es_campo_incorrecto_cu001() -> None:
    """Un producto que no está entre los registrados no se acepta."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(producto="99")
    assert e.value.campos == ["producto"]


@pytest.mark.parametrize("envases", ["0", "-3", "2.5", "abc", "", " "])
def test_envases_entero_mayor_que_cero_cu001(envases: str) -> None:
    """Paso 4 de ent-01: envases 0, negativos, no enteros o vacíos → campo «envases»."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(envases=envases)
    assert e.value.campos == ["envases"]


@pytest.mark.parametrize("caducidad", ["31/02/2027", "2027-12-31", "pronto"])
def test_caducidad_con_formato_invalido_cu001(caducidad: str) -> None:
    """Una caducidad que no es una fecha dd/mm/aaaa es campo incorrecto (no «caducado»)."""
    with pytest.raises(DatosIncorrectos) as e:
        _validar(caducidad=caducidad)
    assert e.value.campos == ["caducidad"]


def test_lote_con_caducidad_anterior_a_hoy_esta_caducado_cu001() -> None:
    """CU-001 «Lote caducado»: caducidad anterior a la fecha actual → LoteCaducado."""
    with pytest.raises(LoteCaducado):
        _validar(caducidad="24/11/2026")


def test_caducar_hoy_no_es_estar_caducado_cu001() -> None:
    """«Anterior a la fecha actual»: un lote que caduca hoy todavía se acepta."""
    assert _validar(caducidad="25/11/2026").caducidad == HOY


def test_los_datos_incorrectos_van_antes_que_el_lote_caducado_cu001() -> None:
    """Una entrada con envases inválidos y caducidad pasada se rechaza por los datos incorrectos,
    no por el lote caducado."""
    with pytest.raises(DatosIncorrectos):
        _validar(envases="0", caducidad="24/11/2026")


def test_la_recepcion_no_tiene_mas_restriccion_que_ser_una_fecha_valida_cu001() -> None:
    """Decisión del plan: la fecha de entrega futura o pasada se acepta si es válida."""
    assert _validar(recepcion="01/01/2030").recepcion == date(2030, 1, 1)
    with pytest.raises(DatosIncorrectos) as e:
        _validar(recepcion="31/02/2026")
    assert e.value.campos == ["recepcion"]


def test_las_existencias_de_un_grupo_son_la_suma_de_las_de_sus_productos_regn014() -> None:
    """REGN-014: un grupo con productos de 300 y 50 unidades tiene 350; sin productos, 0."""
    assert existencias_de_grupo([300, 50]) == 350
    assert existencias_de_grupo([]) == 0

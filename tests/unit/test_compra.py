"""compra-01 (CU-009, REGN-006, REGN-012, REGN-018, ADR-006): qué reponer y cuánto (dominio)."""

from decimal import Decimal as D

import pytest

from app.domain.compra import (
    GrupoParaCompra,
    Motivo,
    ProductoDeGrupo,
    envases_necesarios,
    sugerir,
)


def _p(i: int, nombre: str, precio: str | None, upe: int = 10) -> ProductoDeGrupo:
    return ProductoDeGrupo(i, nombre, upe, D(precio) if precio is not None else None)


def _g(
    gid: int,
    productos: tuple[ProductoDeGrupo, ...],
    existencias: int = 5,
    minimo: int | None = 20,
    preferido: int | None = None,
    nombre: str = "Grupo",
) -> GrupoParaCompra:
    return GrupoParaCompra(gid, f"{nombre} {gid}", existencias, minimo, preferido, productos)


def test_compra_01_paso1_sin_stock_bajo_ni_proximos_no_hay_nada_que_reponer() -> None:
    """compra-01 paso 1 (CU-009): grupo correcto y sin envases próximos → nada que reponer."""
    s = sugerir([_g(1, (_p(1, "A", "5"),), existencias=20)], proximos=set())
    assert s.nada_que_reponer
    assert not s.nada_disponible
    assert s.lineas == [] and s.no_disponibles == []


def test_compra_01_paso1_sin_minimo_o_con_cero_nunca_hay_stock_bajo() -> None:
    """compra-01 paso 1 (REGN-014): minimo vacío o 0 no genera sugerencia."""
    grupos = [_g(1, (_p(1, "A", "5"),), 0, None), _g(2, (_p(2, "B", "5"),), 0, 0)]
    assert sugerir(grupos, set()).nada_que_reponer


def test_compra_01_paso2_el_preferido_gana_aunque_otro_sea_mas_barato() -> None:
    """compra-01 paso 2 (REGN-006)."""
    g = _g(1, (_p(1, "Barato", "2"), _p(2, "Preferido", "9")), preferido=2)
    (linea,) = sugerir([g], set()).lineas
    assert linea.producto == "Preferido"
    assert linea.precio == D("9")
    assert linea.motivos == (Motivo.STOCK_BAJO,)
    assert linea.sustituye_a is None


def test_compra_01_paso3_producto_proximo_entra_aunque_su_grupo_no_este_bajo() -> None:
    """compra-01 paso 3 (REGN-012): una línea de 1 envase con motivo caducidad."""
    g = _g(1, (_p(1, "Crema", "4"),), existencias=100)
    s = sugerir([g], proximos={1})
    assert [(x.producto, x.envases, x.motivos) for x in s.lineas] == [
        ("Crema", 1, (Motivo.CADUCIDAD,))
    ]


def test_compra_01_paso3_producto_proximo_y_grupo_bajo_son_una_linea_con_dos_motivos() -> None:
    """compra-01 paso 3 (REGN-012): coinciden → una línea, cantidad la del grupo."""
    g = _g(1, (_p(1, "Crema", "4"),), existencias=5, minimo=20)
    (linea,) = sugerir([g], proximos={1}).lineas
    assert linea.motivos == (Motivo.STOCK_BAJO, Motivo.CADUCIDAD)
    assert linea.envases == 2  # (20-5)//10 + 1


def test_compra_01_paso3_proximo_distinto_del_elegido_es_otra_linea() -> None:
    """compra-01 paso 3 (REGN-012)."""
    g = _g(1, (_p(1, "Preferido", "9"), _p(2, "Otro", "3")), preferido=1)
    s = sugerir([g], proximos={2})
    assert {x.producto: x.motivos for x in s.lineas} == {
        "Preferido": (Motivo.STOCK_BAJO,),
        "Otro": (Motivo.CADUCIDAD,),
    }


def test_compra_01_paso3_proximo_sin_precio_no_esta_disponible() -> None:
    """compra-01 paso 3 (REGN-018): sin precio → bloque «No disponibles»."""
    g = _g(1, (_p(1, "Sin precio", None),), existencias=100)
    s = sugerir([g], proximos={1})
    assert s.lineas == []
    assert [n.nombre for n in s.no_disponibles] == ["Sin precio"]
    assert s.nada_disponible


def test_compra_01_paso4_preferido_sin_precio_se_sustituye_por_el_mas_barato() -> None:
    """compra-01 paso 4 (REGN-006, REGN-018)."""
    g = _g(
        1,
        (_p(1, "Preferido", None), _p(2, "Caro", "8"), _p(3, "Barato", "3")),
        preferido=1,
    )
    (linea,) = sugerir([g], set()).lineas
    assert linea.producto == "Barato"
    assert linea.sustituye_a == "Preferido"


def test_compra_01_paso4_grupo_sin_ningun_precio_va_a_no_disponibles() -> None:
    """compra-01 paso 4 (REGN-018): no entra en ninguna línea."""
    g = _g(1, (_p(1, "A", None), _p(2, "B", None)), preferido=1)
    s = sugerir([g], set())
    assert s.lineas == []
    assert [n.nombre for n in s.no_disponibles] == ["Grupo 1"]
    assert s.nada_disponible and not s.nada_que_reponer


def test_compra_01_paso4_grupo_sin_productos_no_esta_disponible() -> None:
    """compra-01 paso 4 (REGN-018)."""
    s = sugerir([_g(1, ())], set())
    assert s.no_disponibles[0].motivo == "El grupo no tiene productos"


def test_compra_01_paso5_sin_preferido_se_elige_el_mas_economico() -> None:
    """compra-01 paso 5 (ADR-006); empate → por nombre."""
    g = _g(1, (_p(1, "B", "3"), _p(2, "A", "3"), _p(3, "C", "7")))
    (linea,) = sugerir([g], set()).lineas
    assert linea.producto == "A"


@pytest.mark.parametrize(
    ("existencias", "minimo", "upe", "esperado"),
    [
        (19, 20, 10, 1),  # 29 > 20
        (10, 20, 10, 2),  # con 1 envase quedaría en 20: no supera el mínimo
        (0, 20, 10, 3),
        (4, 10, 5, 2),
        (5, 10, 5, 2),
        (1, 2, 100, 1),
    ],
)
def test_compra_01_paso6_envases_para_superar_el_minimo(
    existencias: int, minimo: int, upe: int, esperado: int
) -> None:
    """compra-01 paso 6: n envases tales que existencias + n·upe > minimo, mínimo posible."""
    n = envases_necesarios(existencias, minimo, upe)
    assert n == esperado
    assert existencias + n * upe > minimo
    assert existencias + (n - 1) * upe <= minimo or n == 1


def test_compra_01_paso6_la_cantidad_usa_las_unidades_del_producto_elegido() -> None:
    """compra-01 paso 6."""
    g = _g(1, (_p(1, "A", "3", upe=25),), existencias=0, minimo=60)
    (linea,) = sugerir([g], set()).lineas
    assert linea.envases == 3


def test_compra_01_paso7_desde_una_alerta_de_grupo_solo_ese_grupo() -> None:
    """compra-01 paso 7 (CU-009 «Inicio desde una alerta»)."""
    g1, g2 = _g(1, (_p(1, "A", "3"),)), _g(2, (_p(2, "B", "3"),))
    s = sugerir([g1, g2], {2}, solo_grupo=1)
    assert [x.producto for x in s.lineas] == ["A"]


def test_compra_01_paso7_desde_una_alerta_de_producto_solo_ese_producto() -> None:
    """compra-01 paso 7: la alerta de caducidad parte de su producto, no del stock bajo."""
    g = _g(1, (_p(1, "A", "3"), _p(2, "B", "3")))
    s = sugerir([g], {1, 2}, solo_producto=2)
    assert [x.producto for x in s.lineas] == ["B"]
    assert s.lineas[0].motivos == (Motivo.CADUCIDAD,)

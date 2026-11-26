"""cat-02 (CU-010, RQF-019, RQF-021): alta de productos y consulta de productos por marca."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import Marca, Producto
from tests.integration.helpers_catalogo import (
    alta,
    crear_grupo,
    crear_marca,
    id_grupo,
    id_marca,
    leer,
)

GRUPO = "Hojas de bisturí nº 15"


@pytest.fixture
def grupo(cliente: TestClient) -> str:
    """Id (como texto de formulario) del grupo «Hojas de bisturí nº 15», ya creado."""
    crear_grupo(cliente, GRUPO)
    return str(id_grupo(cliente, GRUPO))


def _productos(cliente: TestClient) -> list[Producto]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return list(s.scalars(select(Producto).order_by(Producto.id)))


def _num_marcas(cliente: TestClient) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(func.count()).select_from(Marca)))


def test_cat_02_paso2_alta_queda_en_su_grupo_sin_existencias_cu010(
    cliente: TestClient, grupo: str
) -> None:
    """Alta de «Hoja de bisturí nº 15» (Swann-Morton, 100 u./envase) → 303; el grupo pasa a 1
    producto, 0 u. y «Sin producto preferido»; el aviso dice «Producto registrado»."""
    crear_marca(cliente, "Swann-Morton")
    r = alta(cliente, grupo=grupo)
    assert r.status_code == 200  # el cliente sigue la redirección hasta /catalogo
    assert "Producto registrado" in r.text
    assert leer(r.text).filas["fila-grupo"] == [
        [GRUPO, "1", "0 u.", "—", "Sin producto preferido", "Sin existencias"]
    ]


def test_cat_02_paso2_sin_validez_ni_temperatura_cu010(cliente: TestClient, grupo: str) -> None:
    """El producto se guarda con sus datos y con validez y temperatura vacías."""
    alta(cliente, grupo=grupo)
    (p,) = _productos(cliente)
    assert (p.nombre, p.unidades_por_envase, p.grupo_id) == (
        "Hoja de bisturí nº 15",
        100,
        int(grupo),
    )
    assert p.validez_meses is None
    assert p.temperatura_max is None


def test_cat_02_paso3_marca_no_registrada_se_registra_cu010(
    cliente: TestClient, grupo: str
) -> None:
    """Alta con la marca nueva «Hartmann» → 303; la marca aparece en la fila de marcas y el producto
    existe, ambos creados en la misma operación."""
    r = alta(cliente, grupo=grupo, marca="Hartmann")
    assert r.status_code == 200
    assert [m["texto"] for m in leer(r.text).marcas] == ["Hartmann"]
    assert [p.nombre for p in _productos(cliente)] == ["Hoja de bisturí nº 15"]


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"nombre": " "}, "producto-nombre"),
        ({"marca": ""}, "producto-marca"),
        ({"grupo": ""}, "producto-grupo"),
        ({"unidades": "0"}, "producto-unidades"),
        ({"unidades": "-5"}, "producto-unidades"),
        ({"unidades": "2.5"}, "producto-unidades"),
        ({"unidades": "abc"}, "producto-unidades"),
        ({"unidades": ""}, "producto-unidades"),
        ({"validez": "0"}, "producto-validez"),
        ({"temperatura": "fría"}, "producto-temperatura"),
    ],
)
def test_cat_02_paso4_datos_incorrectos_no_registran_nada_cu010(
    cliente: TestClient, grupo: str, cambios: dict[str, str], campo: str
) -> None:
    """Un dato incorrecto → 422, solo ese campo lleva aria-invalid, el diálogo vuelve abierto y no
    se registra ni el producto ni una marca nueva (todo o nada)."""
    datos = {"grupo": grupo, "marca": "Marca nueva", **cambios}
    r = alta(cliente, **datos)
    assert r.status_code == 422
    assert {i for i in leer(r.text).invalidos if i.startswith("producto-")} == {campo}
    assert 'data-abierto="true"' in r.text
    assert _productos(cliente) == []
    assert _num_marcas(cliente) == 0


def test_cat_02_paso4_conserva_lo_escrito_cu010(cliente: TestClient, grupo: str) -> None:
    """Tras un error, el formulario devuelve lo escrito para corregirlo sin teclearlo otra vez."""
    r = alta(cliente, grupo=grupo, marca="Swann-Morton", unidades="0", validez="6")
    assert 'value="Hoja de bisturí nº 15"' in r.text
    assert 'value="Swann-Morton"' in r.text
    assert 'value="6"' in r.text


def test_cat_02_paso5_producto_duplicado_no_se_duplica_cu010(
    cliente: TestClient, grupo: str
) -> None:
    """Mismo nombre y marca → 422, «Ya existe ese producto» y un solo producto; el mismo nombre con
    otra marca sí se acepta."""
    alta(cliente, grupo=grupo)
    r = alta(cliente, grupo=grupo, nombre=" hoja de bisturí nº 15", marca="SWANN-MORTON")
    assert r.status_code == 422
    assert "Ya existe ese producto" in r.text
    assert len(_productos(cliente)) == 1
    assert alta(cliente, grupo=grupo, marca="Hartmann").status_code == 200
    assert len(_productos(cliente)) == 2


def test_cat_02_paso6_validez_y_temperatura_quedan_registradas_rqf021(
    cliente: TestClient, grupo: str
) -> None:
    """«Clorhexidina 2%» con 6 meses de validez y 25 °C → ambos datos guardados tal cual."""
    alta(
        cliente,
        grupo=grupo,
        nombre="Clorhexidina 2%",
        marca="Cristalmina",
        validez="6",
        temperatura="25",
    )
    (p,) = _productos(cliente)
    assert (p.validez_meses, p.temperatura_max) == (6, 25)


def test_cat_02_paso7_pulsar_marca_muestra_sus_productos_rqf019(
    cliente: TestClient, grupo: str
) -> None:
    """/catalogo?marca=<id> → tabla de productos de esa marca con su grupo funcional y existencias
    («0 u.») y la pastilla de esa marca activa; con otra marca, solo los suyos."""
    alta(cliente, grupo=grupo, nombre="Hoja de bisturí nº 15", marca="Swann-Morton")
    alta(cliente, grupo=grupo, nombre="Hoja de bisturí nº 10", marca="Swann-Morton")
    alta(cliente, grupo=grupo, nombre="Gasa estéril", marca="Hartmann")

    swann = leer(cliente.get(f"/catalogo?marca={id_marca(cliente, 'Swann-Morton')}").text)
    assert sorted(swann.filas["fila-producto"]) == [
        ["Hoja de bisturí nº 10", GRUPO, "0 u."],
        ["Hoja de bisturí nº 15", GRUPO, "0 u."],
    ]
    assert [m["texto"] for m in swann.marcas if m["actual"]] == ["Swann-Morton"]

    hartmann = leer(cliente.get(f"/catalogo?marca={id_marca(cliente, 'Hartmann')}").text)
    assert hartmann.filas["fila-producto"] == [["Gasa estéril", GRUPO, "0 u."]]
    assert [m["texto"] for m in hartmann.marcas if m["actual"]] == ["Hartmann"]


def test_cat_02_paso7_por_defecto_se_muestra_la_primera_marca_rqf019(
    cliente: TestClient, grupo: str
) -> None:
    """Sin ?marca= el Catálogo muestra la primera marca por orden alfabético, como el Figma."""
    alta(cliente, grupo=grupo, marca="Swann-Morton")
    alta(cliente, grupo=grupo, nombre="Gasa estéril", marca="Hartmann")
    pagina = leer(cliente.get("/catalogo").text)
    assert [m["texto"] for m in pagina.marcas] == ["Hartmann", "Swann-Morton"]
    assert [m["texto"] for m in pagina.marcas if m["actual"]] == ["Hartmann"]
    assert pagina.filas["fila-producto"] == [["Gasa estéril", GRUPO, "0 u."]]

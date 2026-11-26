"""inv-01 (CU-002, REGN-010): pantalla 02 · Inventario agrupado por grupo funcional."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.db.models import Envase, GrupoFuncional, Producto
from app.domain.stock import EstadoEnvase
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo, id_marca, leer


def _producto(
    cliente: TestClient,
    grupo: str,
    nombre: str,
    marca: str,
    unidades: str = "100",
    temperatura: str = "",
) -> int:
    """Crea el grupo si falta y el producto; devuelve su id."""
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        existe = s.scalar(select(GrupoFuncional.id).where(GrupoFuncional.nombre == grupo))
    if existe is None:
        crear_grupo(cliente, grupo)
    alta(
        cliente,
        nombre=nombre,
        marca=marca,
        grupo=str(id_grupo(cliente, grupo)),
        unidades=unidades,
        temperatura=temperatura,
    )
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == nombre)))


def _entrada(cliente: TestClient, producto: int, envases: int, caducidad: str) -> None:
    r = cliente.post(
        "/entradas",
        data={
            "producto": str(producto),
            "proveedor": "",
            "lote": "L1",
            "caducidad": caducidad,
            "envases": str(envases),
            "recepcion": "25/11/2026",
        },
    )
    assert r.status_code in (200, 303), r.text


def _filas(cliente: TestClient, ruta: str = "/inventario") -> dict[str, list[list[str]]]:
    r = cliente.get(ruta)
    assert r.status_code == 200
    return leer(r.text).filas


def _nombres(filas: dict[str, list[list[str]]]) -> list[str]:
    return [f[0] for f in filas.get("fila-producto", [])]


def test_inv_01_paso1_sin_productos_informa(cliente: TestClient) -> None:
    """GET /inventario sin ningún producto → «No hay ningún producto registrado» y ninguna fila
    de producto (CU-002, excepción «Sin productos registrados»)."""
    r = cliente.get("/inventario")
    assert r.status_code == 200
    assert "No hay ningún producto registrado" in r.text
    assert "fila-producto" not in r.text


def test_inv_01_paso2_fila_de_grupo_y_filas_de_producto(cliente: TestClient) -> None:
    """Grupo con mínimo 100 y dos productos (3 envases de 100 u. con caducidad 08/12/2026 y
    14/02/2027; otro sin envases) → fila de grupo «300 / 100 u.» y «Correcto»; el producto con
    stock muestra marca, «300 uds (3 env.)», su caducidad más próxima y el estado; el otro,
    «0 uds (0 env.)» y «—»."""
    a = _producto(cliente, "Gasas", "Gasa estéril", "Hartmann")
    _producto(cliente, "Gasas", "Gasa vieja", "Braun")
    grupo_id = id_grupo(cliente, "Gasas")
    cliente.post(f"/grupos/{grupo_id}/stock-minimo", data={"stock_minimo": "100"})
    _entrada(cliente, a, 2, "14/02/2027")
    _entrada(cliente, a, 1, "08/12/2026")

    filas = _filas(cliente)
    assert len(filas["fila-grupo"]) == 1
    grupo = filas["fila-grupo"][0]
    assert grupo[0] == "Gasas"
    assert grupo[2] == "300 / 100 u."
    assert grupo[4] == "Correcto"
    por_nombre = {f[0]: f for f in filas["fila-producto"]}
    con_stock = por_nombre["Gasa estéril"]
    assert con_stock[1] == "Hartmann"
    assert con_stock[2] == "300 uds (3 env.)"
    assert con_stock[3] == "08/12/2026"
    assert con_stock[4] == "13 días"  # hoy es 25/11/2026 (RelojFijo)
    sin_stock = por_nombre["Gasa vieja"]
    assert sin_stock[2] == "0 uds (0 env.)"
    assert sin_stock[3] == "—"
    assert sin_stock[4] == ""


def test_inv_01_paso2_estado_de_grupo_stock_bajo(cliente: TestClient) -> None:
    """Grupo con 100 u. y mínimo 500 → «100 / 500 u.» y estado «Stock bajo» (REGN-014)."""
    p = _producto(cliente, "Guantes", "Guante M", "Intco")
    grupo_id = id_grupo(cliente, "Guantes")
    cliente.post(f"/grupos/{grupo_id}/stock-minimo", data={"stock_minimo": "500"})
    _entrada(cliente, p, 1, "31/08/2029")
    grupo = _filas(cliente)["fila-grupo"][0]
    assert grupo[2] == "100 / 500 u."
    assert grupo[4] == "Stock bajo"


def test_inv_01_paso2_producto_correcto(cliente: TestClient) -> None:
    """Un lote con caducidad lejana → «Correcto»; los umbrales (caducado, N días) los cubren los
    unitarios."""
    p = _producto(cliente, "Vaselina", "Vaselina filante", "Acofar")
    _entrada(cliente, p, 1, "08/12/2027")
    assert _filas(cliente)["fila-producto"][0][4] == "Correcto"


def test_inv_01_paso2_grupo_sin_minimo_muestra_solo_existencias(cliente: TestClient) -> None:
    """Grupo sin stock mínimo → «100 u.» (sin «/»)."""
    p = _producto(cliente, "Vaselina", "Vaselina filante", "Acofar")
    _entrada(cliente, p, 1, "08/12/2027")
    assert _filas(cliente)["fila-grupo"][0][2] == "100 u."


def test_inv_01_paso3_temperatura_y_preferido(cliente: TestClient) -> None:
    """Producto con temperatura máxima 25 → «Máx. 25 °C» junto a su nombre; el preferido lleva
    «Preferido» y el otro no."""
    a = _producto(cliente, "Antiséptico", "Clorhexidina", "Cristalmina", temperatura="25")
    _producto(cliente, "Antiséptico", "Povidona", "Betadine")
    grupo_id = id_grupo(cliente, "Antiséptico")
    cliente.post(f"/grupos/{grupo_id}/preferido", data={"preferido": str(a)})
    nombres = _nombres(_filas(cliente))
    assert "Clorhexidina Preferido Máx. 25 °C" in nombres
    assert "Povidona" in nombres


def test_inv_01_paso4_existencias_son_envases_por_unidades(cliente: TestClient) -> None:
    """4 envases de 50 u., uno fuera de stock → 150 uds (3 env.): solo cuentan los envases en
    stock (REGN-010)."""
    p = _producto(cliente, "Hojas", "Hoja 15", "Swann", unidades="50")
    _entrada(cliente, p, 4, "31/12/2027")
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        envase = s.scalars(select(Envase)).first()
        assert envase is not None
        s.execute(
            update(Envase).where(Envase.id == envase.id).values(estado=EstadoEnvase.FUERA_DE_STOCK)
        )
        s.commit()
    filas = _filas(cliente)
    assert filas["fila-producto"][0][2] == "150 uds (3 env.)"
    assert filas["fila-grupo"][0][2] == "150 u."


@pytest.fixture
def surtido(cliente: TestClient) -> None:
    """Gasas (Hartmann y Braun) y Guantes (Intco): tres productos con stock."""
    for grupo, nombre, marca, caducidad in [
        ("Gasas", "Gasa estéril", "Hartmann", "08/12/2026"),
        ("Gasas", "Gasa vendas", "Braun", "31/12/2029"),
        ("Guantes", "Guante nitrilo", "Intco", "31/12/2029"),
    ]:
        _entrada(cliente, _producto(cliente, grupo, nombre, marca), 1, caducidad)


def test_inv_01_paso5_filtrar_por_nombre(cliente: TestClient, surtido: None) -> None:
    """q=ESTÉRIL → solo «Gasa estéril»; el grupo Guantes, sin coincidencias, se oculta."""
    filas = _filas(cliente, "/inventario?q=EST%C3%89RIL")
    assert _nombres(filas) == ["Gasa estéril"]
    assert [g[0] for g in filas["fila-grupo"]] == ["Gasas"]


def test_inv_01_paso5_filtrar_por_marca(cliente: TestClient, surtido: None) -> None:
    """marca=<Intco> → solo «Guante nitrilo»."""
    filas = _filas(cliente, f"/inventario?marca={id_marca(cliente, 'Intco')}")
    assert _nombres(filas) == ["Guante nitrilo"]


def test_inv_01_paso5_filtrar_por_estado(cliente: TestClient, surtido: None) -> None:
    """estado=proximo → solo «Gasa estéril» (caduca en 13 días); estado=correcto → los otros."""
    assert _nombres(_filas(cliente, "/inventario?estado=proximo")) == ["Gasa estéril"]
    assert sorted(_nombres(_filas(cliente, "/inventario?estado=correcto"))) == [
        "Gasa vendas",
        "Guante nitrilo",
    ]


def test_inv_01_paso5_filtros_combinados_y_sin_coincidencias(
    cliente: TestClient, surtido: None
) -> None:
    """Nombre y estado a la vez se combinan; sin coincidencias → «Ningún producto cumple el
    filtro» (y no el aviso de inventario vacío)."""
    assert _nombres(_filas(cliente, "/inventario?q=gasa&estado=correcto")) == ["Gasa vendas"]
    r = cliente.get("/inventario?q=inexistente")
    assert "Ningún producto cumple el filtro" in r.text
    assert "No hay ningún producto registrado" not in r.text
    assert "fila-producto" not in r.text


def test_inv_01_paso5_filtro_desconocido_se_ignora(cliente: TestClient, surtido: None) -> None:
    """Un estado o una marca que no existen no rompen la pantalla: salen todos los productos."""
    filas = _filas(cliente, "/inventario?estado=raro&marca=abc")
    assert len(_nombres(filas)) == 3


def test_inv_01_paso6_enlaces_a_ficha_y_a_grupo(cliente: TestClient) -> None:
    """Cada producto enlaza a /productos/{id} y cada grupo a /grupos/{id}; la opción de menú
    Inventario ya no es una página marcador."""
    p = _producto(cliente, "Gasas", "Gasa estéril", "Hartmann")
    html = cliente.get("/inventario").text
    assert f'href="/productos/{p}"' in html
    assert f'href="/grupos/{id_grupo(cliente, "Gasas")}"' in html
    assert re.search(r"<h1>\s*Inventario\s*</h1>", html)

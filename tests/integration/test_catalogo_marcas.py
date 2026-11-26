"""cat-02 (CU-019): registrar marcas desde el Catálogo."""

from fastapi.testclient import TestClient

from tests.integration.helpers_catalogo import crear_marca, leer


def _marcas(html: str) -> list[str]:
    return [str(m["texto"]) for m in leer(html).marcas]


def test_cat_02_paso1_registrar_marca_aparece_en_la_fila_cu019(cliente: TestClient) -> None:
    """POST /catalogo/marcas con «Swann-Morton» → 303; el Catálogo la muestra en la fila de
    marcas y avisa «Marca registrada» (CU-019 paso 5)."""
    r = cliente.post("/catalogo/marcas", data={"nombre": "Swann-Morton"}, follow_redirects=False)
    assert r.status_code == 303
    pagina = cliente.get(r.headers["location"]).text
    assert _marcas(pagina) == ["Swann-Morton"]
    assert "Marca registrada" in pagina
    assert "Marca registrada" not in cliente.get("/catalogo").text  # el aviso no persiste


def test_cat_02_paso1_marca_vacia_se_rechaza_cu019(cliente: TestClient) -> None:
    """Nombre vacío o solo espacios → 422, el campo lleva aria-invalid con «Indica el nombre de la
    marca» y no se registra ninguna marca."""
    for nombre in ["", "   "]:
        r = crear_marca(cliente, nombre)
        assert r.status_code == 422
        assert "marca-nombre" in leer(r.text).invalidos
        assert "Indica el nombre de la marca" in r.text
        assert 'data-abierto="true"' in r.text
    assert _marcas(cliente.get("/catalogo").text) == []


def test_cat_02_paso1_marca_duplicada_se_rechaza_cu019(cliente: TestClient) -> None:
    """«swann-morton » tras «Swann-Morton» → 422, «Ya existe una marca con ese nombre» y una sola
    marca registrada."""
    crear_marca(cliente, "Swann-Morton")
    r = crear_marca(cliente, "swann-morton ")
    assert r.status_code == 422
    assert "Ya existe una marca con ese nombre" in r.text
    assert _marcas(cliente.get("/catalogo").text) == ["Swann-Morton"]

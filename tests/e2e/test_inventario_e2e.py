"""inv-01 (CU-002): pantalla Inventario en el navegador (Figma 2:181). La app de los E2E corre con
fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _producto(page: Page, grupo_id: str, nombre: str, marca: str) -> str:
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": nombre,
            "marca": marca,
            "grupo": grupo_id,
            "unidades": "100",
            "validez": "",
            "temperatura": "25",
        },
    )
    pagina = page.request.get("/inventario").text()
    return re.search(rf'href="/productos/(\d+)">{nombre}<', pagina).group(1)  # type: ignore[union-attr]


def _entrada(page: Page, producto_id: str, caducidad: str) -> None:
    page.request.post(
        "/entradas",
        form={
            "producto": producto_id,
            "proveedor": "",
            "lote": "L-E2E",
            "caducidad": caducidad,
            "envases": "2",
            "recepcion": "25/11/2026",
        },
    )


def test_inv_01_e2e_filtrar_y_navegar(page: Page) -> None:
    """Se ven los grupos y productos con existencias y estado; filtrar por marca y por estado deja
    solo los productos que cumplen; pulsar un grupo abre su pantalla (CU-002)."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E inventario"})
    grupos = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E inventario<', grupos).group(1)  # type: ignore[union-attr]
    cerca = _producto(page, grupo_id, "Producto cercano E2E", "Marca Inv A")
    lejos = _producto(page, grupo_id, "Producto lejano E2E", "Marca Inv B")
    _entrada(page, cerca, "10/12/2026")
    _entrada(page, lejos, "31/12/2030")

    page.goto("/inventario")
    expect(page.get_by_role("heading", name="Inventario")).to_be_visible()
    fila = page.locator("tr.fila-producto", has_text="Producto cercano E2E")
    expect(fila).to_contain_text("200 uds (2 env.)")
    expect(fila).to_contain_text("10/12/2026")
    expect(fila).to_contain_text("15 días")
    expect(fila).to_contain_text("Máx. 25 °C")
    page.screenshot(path=CAPTURAS / "inv-01-inventario.png")

    page.get_by_label("Marca", exact=True).select_option(label="Marca Inv B")
    expect(page).to_have_url(re.compile(r"marca=\d+"))
    expect(page.locator("tr.fila-producto", has_text="Producto lejano E2E")).to_have_count(1)
    expect(page.locator("tr.fila-producto", has_text="Producto cercano E2E")).to_have_count(0)

    page.goto("/inventario")
    page.get_by_label("Estado", exact=True).select_option(label="Próximo")
    expect(page.locator("tr.fila-producto", has_text="Producto cercano E2E")).to_have_count(1)
    expect(page.locator("tr.fila-producto", has_text="Producto lejano E2E")).to_have_count(0)

    page.get_by_role("link", name="Grupo E2E inventario").click()
    expect(page).to_have_url(re.compile(rf"/grupos/{grupo_id}$"))

"""inv-02 (CU-002 paso 4): ficha de producto en el navegador (Figma 2:495). La app de los E2E corre
con fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_inv_02_e2e_ficha_desde_inventario(page: Page) -> None:
    """Desde Inventario, pulsar un producto abre su ficha con datos y lotes; la miga vuelve al
    Inventario."""
    page.set_viewport_size({"width": 1366, "height": 963})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E ficha"})
    grupos = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E ficha<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": "Producto ficha E2E",
            "marca": "Marca Ficha",
            "grupo": grupo_id,
            "unidades": "1",
            "validez": "6",
            "temperatura": "25",
        },
    )
    inventario = page.request.get("/inventario").text()
    producto_id = re.search(r'href="/productos/(\d+)">Producto ficha E2E<', inventario).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/entradas",
        form={
            "producto": producto_id,
            "proveedor": "",
            "lote": "L301",
            "caducidad": "28/02/2027",
            "envases": "3",
            "recepcion": "06/03/2026",
        },
    )

    page.goto("/inventario")
    page.get_by_role("link", name="Producto ficha E2E").click()
    expect(page).to_have_url(re.compile(rf"/productos/{producto_id}$"))
    expect(page.get_by_role("heading", name="Producto ficha E2E", level=1)).to_be_visible()
    expect(page.locator(".datos")).to_contain_text("Marca Ficha")
    expect(page.locator(".datos")).to_contain_text("3 u. (3 envases)")
    expect(page.locator(".datos")).to_contain_text("6 meses")
    expect(page.locator(".lote")).to_contain_text("Lote L301")
    expect(page.locator("tr.fila-envase")).to_have_count(3)
    page.screenshot(path=CAPTURAS / "inv-02-ficha.png")

    page.get_by_label("Miga de pan").get_by_role("link", name="Inventario").click()
    expect(page).to_have_url(re.compile(r"/inventario$"))

"""env-02 (CU-004): retirar un envase desde la ficha (Figma 105:1040). Fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_env_02_e2e_retirar_envase(page: Page) -> None:
    """Desde la ficha, «Retirar» abre el diálogo; al confirmar con motivo «agotado» el envase queda
    fuera de stock y las existencias bajan. (La advertencia de caducado se cubre en integración:
    el sistema no admite lotes ya caducados.)"""
    page.set_viewport_size({"width": 1366, "height": 963})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E retirada"})
    grupos = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E retirada<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": "Producto retirada E2E",
            "marca": "Marca Retirada",
            "grupo": grupo_id,
            "unidades": "100",
            "validez": "6",
            "temperatura": "25",
        },
    )
    inventario = page.request.get("/inventario").text()
    pid = re.search(r'href="/productos/(\d+)">Producto retirada E2E<', inventario).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/entradas",
        form={
            "producto": pid,
            "proveedor": "",
            "lote": "L301",
            "caducidad": "28/02/2027",
            "envases": "2",
            "recepcion": "06/03/2026",
        },
    )

    page.goto(f"/productos/{pid}")
    expect(page.get_by_text("200 u. (2 envases)")).to_be_visible()
    page.get_by_role("link", name="Retirar", exact=True).first.click()
    dialogo = page.get_by_role("dialog")
    expect(dialogo.get_by_label("Fecha de retirada")).to_have_value("25/11/2026")
    expect(dialogo).to_contain_text("Lote L301 · Envase 1")
    page.screenshot(path=CAPTURAS / "env-02-retirar.png")
    dialogo.get_by_label("Motivo de retirada").select_option("agotado")
    dialogo.get_by_role("button", name="Retirar envase").click()

    expect(page.get_by_role("status")).to_contain_text("Retirada registrada")
    expect(page.get_by_text("100 u. (1 envase)")).to_be_visible()
    fila = page.locator("tr.fila-envase").first
    expect(fila).to_contain_text("Fuera de stock")
    expect(fila).to_contain_text("25/11/2026 · agotado")
    expect(fila.get_by_role("link", name="Retirar", exact=True)).to_have_count(0)
    expect(page.get_by_role("link", name="Retirar", exact=True)).to_have_count(1)

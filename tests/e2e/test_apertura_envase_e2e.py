"""env-01 (CU-003): abrir un envase desde la ficha (Figma 105:1063). Fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_env_01_e2e_abrir_envase(page: Page) -> None:
    """Desde la ficha, «Abrir» abre el diálogo con la fecha de hoy; al confirmarlo la fila muestra
    la apertura y su nueva fecha límite, y ya no ofrece «Abrir»."""
    page.set_viewport_size({"width": 1366, "height": 963})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E apertura"})
    grupos = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E apertura<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": "Producto apertura E2E",
            "marca": "Marca Apertura",
            "grupo": grupo_id,
            "unidades": "1",
            "validez": "6",
            "temperatura": "25",
        },
    )
    inventario = page.request.get("/inventario").text()
    pid = re.search(r'href="/productos/(\d+)">Producto apertura E2E<', inventario).group(1)  # type: ignore[union-attr]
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
    page.get_by_role("link", name="Abrir", exact=True).first.click()
    dialogo = page.get_by_role("dialog")
    expect(dialogo.get_by_label("Fecha de apertura")).to_have_value("25/11/2026")
    expect(dialogo).to_contain_text("Lote L301 · Envase 1")
    page.screenshot(path=CAPTURAS / "env-01-abrir.png")
    dialogo.get_by_role("button", name="Abrir envase").click()

    expect(page.get_by_role("status")).to_contain_text("fecha límite de uso 28/02/2027")
    fila = page.locator("tr.fila-envase").first
    expect(fila).to_contain_text("25/11/2026")
    expect(fila.get_by_role("link", name="Abrir", exact=True)).to_have_count(0)
    expect(page.get_by_role("link", name="Abrir", exact=True)).to_have_count(1)

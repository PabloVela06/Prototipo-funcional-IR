"""cat-05 (CU-015, RQF-022): gestionar un grupo en el navegador (Figma 15:1147 y 105:1172)."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _grupo(page: Page, nombre: str) -> str:
    page.request.post("/catalogo/grupos", form={"nombre": nombre})
    pagina = page.request.get("/catalogo").text()
    return re.search(rf'href="/grupos/(\d+)">{nombre}<', pagina).group(1)  # type: ignore[union-attr]


def _producto(page: Page, nombre: str, marca: str, grupo_id: str) -> None:
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": nombre,
            "marca": marca,
            "grupo": grupo_id,
            "unidades": "100",
            "validez": "",
            "temperatura": "",
        },
    )


def test_cat_05_e2e_renombrar_trasladar_y_eliminar(page: Page) -> None:
    """Renombrar, añadir un producto de otro grupo, quitarlo a un destino y eliminar el grupo
    vacío con el diálogo de confirmación."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    origen = _grupo(page, "Origen E2E gestion")
    destino = _grupo(page, "Destino E2E gestion")
    _producto(page, "Producto G E2E", "Marca G", origen)

    page.goto(f"/grupos/{destino}")
    page.get_by_label("Nombre", exact=True).fill("Destino renombrado")
    page.get_by_role("button", name="Renombrar").click()
    expect(page.get_by_role("status")).to_contain_text("Grupo renombrado")
    expect(page.get_by_role("heading", name="Destino renombrado", level=1)).to_be_visible()

    page.get_by_label("Producto de otro grupo").select_option(
        label="Producto G E2E · Marca G (Origen E2E gestion)"
    )
    page.get_by_role("button", name="Añadir al grupo").click()
    expect(page.get_by_role("status")).to_contain_text("Producto trasladado")
    expect(page.locator("tr.fila-producto")).to_have_count(1)
    page.screenshot(path=CAPTURAS / "cat-05-grupo.png")

    page.get_by_label("Grupo de destino de Producto G E2E").select_option(
        label="Origen E2E gestion"
    )
    page.get_by_role("button", name="Quitar", exact=True).click()
    expect(page.locator("tr.fila-producto")).to_have_count(0)

    page.get_by_role("button", name="Eliminar grupo").click()
    expect(page.get_by_role("dialog")).to_contain_text("¿Eliminar el grupo «Destino renombrado»?")
    page.screenshot(path=CAPTURAS / "cat-05-eliminar.png")
    page.get_by_role("dialog").get_by_role("button", name="Eliminar grupo").click()
    expect(page).to_have_url(re.compile(r"/catalogo\?eliminado="))
    expect(page.get_by_role("status")).to_contain_text("Grupo funcional eliminado")
    expect(page.get_by_role("link", name="Destino renombrado")).to_have_count(0)

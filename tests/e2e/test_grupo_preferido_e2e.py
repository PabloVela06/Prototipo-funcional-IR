"""cat-04 (CU-008, REGN-006): producto preferido de un grupo en el navegador (Figma 15:1147 y
5:756)."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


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


def test_cat_04_e2e_elegir_cancelar_y_quitar_el_preferido(page: Page) -> None:
    """Se elige un preferido (aparece en la pantalla del grupo y en el Catálogo), un cambio sin
    guardar se descarta con Cancelar y «Sin producto preferido» lo quita."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E preferido"})
    pagina = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E preferido<', pagina).group(1)  # type: ignore[union-attr]
    _producto(page, "Producto A E2E", "Marca A", grupo_id)
    _producto(page, "Producto B E2E", "Marca B", grupo_id)

    page.goto("/catalogo")
    page.get_by_role("link", name="Grupo E2E preferido").click()
    selector = page.get_by_label("Producto preferido")
    selector.select_option(label="Producto A E2E · Marca A")
    page.get_by_role("button", name="Guardar preferencia").click()
    expect(page.get_by_role("status")).to_contain_text("Preferencia guardada correctamente")
    expect(selector).to_have_value(re.compile(r"\d+"))
    expect(page.locator(".etiqueta-preferido")).to_have_count(1)
    page.screenshot(path=CAPTURAS / "cat-04-grupo.png")

    selector.select_option(label="Producto B E2E · Marca B")
    page.get_by_role("link", name="Cancelar").click()
    expect(page.get_by_label("Producto preferido").locator("option:checked")).to_have_text(
        "Producto A E2E · Marca A"
    )

    page.goto("/catalogo")
    fila = page.locator("tr.fila-grupo", has_text="Grupo E2E preferido")
    expect(fila).to_contain_text("Producto A E2E · Marca A")
    page.screenshot(path=CAPTURAS / "cat-04-catalogo.png")

    fila.get_by_role("link", name="Grupo E2E preferido").click()
    page.get_by_label("Producto preferido").select_option(label="Sin producto preferido")
    page.get_by_role("button", name="Guardar preferencia").click()
    expect(page.get_by_role("status")).to_contain_text("no tiene producto preferido")
    expect(page.locator(".etiqueta-preferido")).to_have_count(0)

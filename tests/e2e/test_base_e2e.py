"""base-01: el menú y la cabecera en el navegador real (Figma 1:79 y 2:4)."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_base_01_e2e_menu_resaltado_y_navegacion(page: Page) -> None:
    """En Inicio el menú mide 240 px y resalta Inicio; al pulsar Inventario se abre /inventario con
    esa opción resaltada. Guarda capturas en var/capturas/ para compararlas con el Figma."""
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto("/")
    menu = page.get_by_role("navigation", name="Menú principal")
    expect(menu).to_be_visible()
    caja = page.get_by_role("complementary").bounding_box()  # el <aside> del menú lateral
    assert caja is not None
    assert caja["width"] == 240
    expect(menu.get_by_role("link", name="Inicio")).to_have_attribute("aria-current", "page")
    expect(page.get_by_text("Rafael Velázquez")).to_be_visible()
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=CAPTURAS / "base-01-inicio.png")

    menu.get_by_role("link", name="Inventario").click()
    expect(page).to_have_url(re.compile(r"/inventario$"))
    expect(menu.get_by_role("link", name="Inventario")).to_have_attribute("aria-current", "page")
    expect(menu.get_by_role("link", name="Inicio")).not_to_have_attribute("aria-current", "page")
    page.screenshot(path=CAPTURAS / "base-01-inventario.png")

"""cat-01 (CU-015): el diálogo «Nuevo grupo» en el navegador real (Figma 5:756 y 105:1199)."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_cat_01_paso4_cancelar_no_crea_nada_cu015(page: Page) -> None:
    """Abrir «Nuevo grupo», escribir un nombre y pulsar Cancelar → el diálogo se cierra y el
    Catálogo no muestra ningún grupo con ese nombre."""
    page.goto("/catalogo")
    page.get_by_role("button", name="Nuevo grupo").click()
    dialogo = page.get_by_role("dialog", name="Nuevo grupo")
    expect(dialogo).to_be_visible()
    dialogo.get_by_label("Nombre").fill("Fantasma")
    dialogo.get_by_role("button", name="Cancelar").click()
    expect(dialogo).to_be_hidden()
    page.reload()
    expect(page.get_by_text("Fantasma")).to_have_count(0)


def test_cat_01_e2e_crear_grupo_desde_el_dialogo_cu015(page: Page) -> None:
    """«Nuevo grupo» abre el diálogo; se escribe «Antiséptico» y «Crear grupo» lo cierra: aparece
    el aviso de creado y la fila del grupo. Un duplicado deja el diálogo abierto con el error."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.goto("/catalogo")
    page.get_by_role("button", name="Nuevo grupo").click()
    dialogo = page.get_by_role("dialog", name="Nuevo grupo")
    expect(dialogo).to_be_visible()
    page.screenshot(path=CAPTURAS / "cat-01-dialogo.png")

    dialogo.get_by_label("Nombre").fill("Antiséptico")
    dialogo.get_by_role("button", name="Crear grupo").click()
    expect(dialogo).to_be_hidden()
    expect(page.get_by_role("status")).to_contain_text("Grupo funcional creado")
    expect(page.get_by_role("row", name="Antiséptico")).to_be_visible()
    page.screenshot(path=CAPTURAS / "cat-01-catalogo.png")

    page.get_by_role("button", name="Nuevo grupo").click()
    dialogo.get_by_label("Nombre").fill("antiséptico")
    dialogo.get_by_role("button", name="Crear grupo").click()
    expect(dialogo).to_be_visible()
    expect(dialogo.get_by_role("alert")).to_contain_text("Ya existe un grupo funcional")

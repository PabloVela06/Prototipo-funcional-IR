"""cat-02 (CU-010, CU-019, RQF-019): diálogos «Nueva marca» y «Nuevo producto» en el navegador
(Figma 105:1214 y 105:1160)."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_cat_02_paso8_cancelar_no_registra_nada_cu010(page: Page) -> None:
    """Abrir «Nuevo producto», rellenar el nombre y pulsar Cancelar → el diálogo se cierra y, tras
    recargar, el Catálogo no muestra ese producto ni su marca."""
    page.goto("/catalogo")
    page.get_by_role("button", name="Nuevo producto").click()
    dialogo = page.get_by_role("dialog", name="Nuevo producto")
    expect(dialogo).to_be_visible()
    dialogo.get_by_label("Nombre").fill("Producto fantasma")
    dialogo.get_by_label("Marca").fill("Marca fantasma")
    dialogo.get_by_role("button", name="Cancelar").click()
    expect(dialogo).to_be_hidden()
    page.reload()
    expect(page.get_by_text("Producto fantasma")).to_have_count(0)
    expect(page.get_by_text("Marca fantasma")).to_have_count(0)


def test_cat_02_e2e_alta_de_marca_y_de_producto_desde_los_dialogos(page: Page) -> None:
    """«Nueva marca» registra Swann-Morton; «Nuevo grupo», el grupo; «Nuevo producto» da de alta la
    hoja de bisturí con la marca nueva «Hartmann» escrita a mano; al pulsar cada marca se ven sus
    productos con su grupo y existencias."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.goto("/catalogo")

    page.get_by_role("button", name="Nueva marca").click()
    marca = page.get_by_role("dialog", name="Nueva marca")
    expect(marca).to_be_visible()
    page.screenshot(path=CAPTURAS / "cat-02-dialogo-marca.png")
    marca.get_by_label("Nombre").fill("Swann-Morton")
    marca.get_by_role("button", name="Crear marca").click()
    expect(page.get_by_role("status")).to_contain_text("Marca registrada")
    expect(page.get_by_role("link", name="Swann-Morton")).to_be_visible()

    page.get_by_role("button", name="Nuevo grupo").click()
    grupo = page.get_by_role("dialog", name="Nuevo grupo")
    grupo.get_by_label("Nombre").fill("Hojas de bisturí nº 15")
    grupo.get_by_role("button", name="Crear grupo").click()
    expect(page.get_by_role("row", name="Hojas de bisturí nº 15")).to_be_visible()

    page.get_by_role("button", name="Nuevo producto").click()
    producto = page.get_by_role("dialog", name="Nuevo producto")
    expect(producto).to_be_visible()
    producto.get_by_label("Nombre").fill("Hoja de bisturí nº 15")
    producto.get_by_label("Marca").fill("Hartmann")
    producto.get_by_label("Grupo funcional").select_option(label="Hojas de bisturí nº 15")
    producto.get_by_label("Unidades por envase").fill("100")
    page.screenshot(path=CAPTURAS / "cat-02-dialogo-producto.png")
    producto.get_by_role("button", name="Crear producto").click()
    expect(page.get_by_role("status")).to_contain_text("Producto registrado")
    expect(
        page.get_by_role("row", name="Hoja de bisturí nº 15 Hojas de bisturí nº 15")
    ).to_be_visible()
    page.screenshot(path=CAPTURAS / "cat-02-catalogo.png")

    page.get_by_role("link", name="Swann-Morton").click()
    expect(page.get_by_text("Esta marca todavía no tiene productos")).to_be_visible()
    page.get_by_role("link", name="Hartmann").click()
    expect(
        page.get_by_role("row", name="Hoja de bisturí nº 15 Hojas de bisturí nº 15 0 u.")
    ).to_be_visible()

    page.get_by_role("button", name="Nuevo producto").click()
    producto.get_by_label("Nombre").fill("hoja de bisturí nº 15")
    producto.get_by_label("Marca").fill("Hartmann")
    producto.get_by_label("Grupo funcional").select_option(label="Hojas de bisturí nº 15")
    producto.get_by_label("Unidades por envase").fill("100")
    producto.get_by_role("button", name="Crear producto").click()
    expect(producto).to_be_visible()
    expect(producto.get_by_role("alert")).to_contain_text("Ya existe ese producto")

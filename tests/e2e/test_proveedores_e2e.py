"""prov-01 (CU-012, CU-018): diálogos «Nuevo proveedor» y «Editar proveedor» en el navegador
(Figma 4:806, 105:1249 y 105:1284)."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _alta(page: Page, nombre: str, correo: str, telefono: str, url: str) -> None:
    page.get_by_role("button", name="Nuevo proveedor").click()
    dialogo = page.get_by_role("dialog", name="Nuevo proveedor")
    expect(dialogo).to_be_visible()
    dialogo.get_by_label("Nombre").fill(nombre)
    dialogo.get_by_label("Correo").fill(correo)
    dialogo.get_by_label("Teléfono").fill(telefono)
    dialogo.get_by_label("URL").fill(url)
    dialogo.get_by_role("button", name="Crear proveedor").click()
    expect(dialogo).to_be_hidden()


def test_prov_01_e2e_alta_seleccion_y_edicion_desde_los_dialogos(page: Page) -> None:
    """«Nuevo proveedor» registra dos proveedores; al pulsar uno en la lista se ve su ficha;
    «Editar» cambia el teléfono y la ficha lo refleja. Un nombre repetido no se acepta."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.goto("/proveedores")
    page.get_by_role("button", name="Nuevo proveedor").click()
    page.screenshot(path=CAPTURAS / "prov-01-dialogo-alta.png")
    page.get_by_role("dialog", name="Nuevo proveedor").get_by_role(
        "button", name="Cancelar"
    ).click()

    _alta(
        page, "Fresco Podología", "pedidos@frescopodologia.es", "956 000 111", "frescopodologia.es"
    )
    expect(page.get_by_role("status")).to_contain_text("Proveedor registrado")
    _alta(page, "Farmacia local", "", "956 222 333", "")
    expect(page.get_by_role("status")).to_contain_text(
        "no podrá incluirse en las compras sugeridas"
    )

    page.get_by_role("link", name="Fresco Podología").click()
    ficha = page.get_by_role("region", name="Ficha del proveedor")
    expect(ficha.get_by_role("heading", name="Fresco Podología")).to_be_visible()
    expect(ficha).to_contain_text("pedidos@frescopodologia.es")
    expect(ficha).to_contain_text("956 000 111")
    page.screenshot(path=CAPTURAS / "prov-01-proveedores.png")

    ficha.get_by_role("button", name="Editar").click()
    editar = page.get_by_role("dialog", name="Editar proveedor")
    expect(editar).to_be_visible()
    expect(editar.get_by_label("Nombre")).to_have_value("Fresco Podología")
    page.screenshot(path=CAPTURAS / "prov-01-dialogo-edicion.png")
    editar.get_by_label("Teléfono").fill("956 999 888")
    editar.get_by_role("button", name="Guardar cambios").click()
    expect(editar).to_be_hidden()
    expect(page.get_by_role("status")).to_contain_text("Datos del proveedor guardados")
    expect(ficha).to_contain_text("956 999 888")

    ficha.get_by_role("button", name="Editar").click()
    editar.get_by_label("Nombre").fill("farmacia local")
    editar.get_by_role("button", name="Guardar cambios").click()
    expect(editar).to_be_visible()
    expect(editar.get_by_role("alert")).to_contain_text("Ya existe otro proveedor con ese nombre")


def test_prov_01_e2e_cancelar_no_registra_ni_modifica_nada_cu012(page: Page) -> None:
    """Cancelar el alta o la edición con datos escritos → tras recargar no hay proveedor nuevo ni
    teléfono cambiado."""
    page.goto("/proveedores")
    _alta(page, "Proveedor de prueba", "", "111 111 111", "prueba.es")

    page.get_by_role("button", name="Nuevo proveedor").click()
    alta = page.get_by_role("dialog", name="Nuevo proveedor")
    alta.get_by_label("Nombre").fill("Proveedor fantasma")
    alta.get_by_role("button", name="Cancelar").click()
    expect(alta).to_be_hidden()

    page.get_by_role("link", name="Proveedor de prueba").click()
    page.get_by_role("button", name="Editar").click()
    editar = page.get_by_role("dialog", name="Editar proveedor")
    editar.get_by_label("Teléfono").fill("999 999 999")
    editar.get_by_role("button", name="Cancelar").click()
    expect(editar).to_be_hidden()

    page.reload()
    expect(page.get_by_text("Proveedor fantasma")).to_have_count(0)
    expect(page.get_by_role("region", name="Ficha del proveedor")).to_contain_text("111 111 111")

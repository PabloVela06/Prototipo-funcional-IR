"""perfil-01 (RQF-012): pantalla Perfil en el navegador (Figma 5:1015)."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_perfil_01_e2e_guardar_y_correo_invalido(page: Page) -> None:
    """Un correo malo marca el campo; uno válido se guarda y sigue tras recargar."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.goto("/perfil")
    expect(page.get_by_text("llegan a este correo a 30, 15 y 3 días")).to_be_visible()
    page.get_by_label("Correo").fill("no-es-un-correo")
    page.get_by_role("button", name="Guardar cambios").click()
    expect(page.get_by_label("Correo")).to_have_attribute("aria-invalid", "true")
    expect(page.get_by_role("alert")).to_be_visible()

    page.get_by_label("Correo").fill("rafael@clinicadelpie.es")
    page.get_by_label("Teléfono").fill("956 123 456")
    page.get_by_label("Código postal").fill("11001")
    page.get_by_label("Dirección").fill("Calle Ancha 1")
    page.get_by_role("button", name="Guardar cambios").click()
    expect(page.get_by_role("status")).to_contain_text("Cambios guardados")
    page.screenshot(path=CAPTURAS / "perfil-01-perfil.png")
    page.reload()
    expect(page.get_by_label("Correo")).to_have_value("rafael@clinicadelpie.es")
    expect(page.get_by_label("Dirección")).to_have_value("Calle Ancha 1")

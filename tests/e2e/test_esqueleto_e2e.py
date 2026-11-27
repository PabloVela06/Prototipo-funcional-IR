import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def test_inicio_carga_en_el_navegador_con_la_fecha_fija(page: Page) -> None:
    page.goto("/")
    expect(page.get_by_role("heading", name="Inicio")).to_be_visible()
    expect(page.get_by_text("25/11/2026", exact=True)).to_be_visible()

"""cad-01 (REGN-003, RQF-009): pantalla 05 · Caducidades. Fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_cad_01_e2e_registro_de_caducidades(page: Page) -> None:
    """Un envase abierto el 14/05/2026 (validez 6 meses) tiene límite 14/11/2026: sale caducado con
    «Retirar»; el registro se filtra, se busca y se imprime sin menú lateral."""
    page.set_viewport_size({"width": 1366, "height": 963})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.request.post("/catalogo/grupos", form={"nombre": "Grupo E2E caducidades"})
    grupos = page.request.get("/catalogo").text()
    grupo_id = re.search(r'href="/grupos/(\d+)">Grupo E2E caducidades<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": "Producto caducidad E2E",
            "marca": "Marca Cad",
            "grupo": grupo_id,
            "unidades": "1",
            "validez": "6",
            "temperatura": "",
        },
    )
    inventario = page.request.get("/inventario").text()
    pid = re.search(r'href="/productos/(\d+)">Producto caducidad E2E<', inventario).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/entradas",
        form={
            "producto": pid,
            "proveedor": "",
            "lote": "LCAD1",
            "caducidad": "28/02/2027",
            "envases": "1",
            "recepcion": "06/03/2026",
        },
    )
    ficha = page.request.get(f"/productos/{pid}").text()
    eid = re.search(r"abrir=(\d+)", ficha).group(1)  # type: ignore[union-attr]
    page.request.post(f"/productos/{pid}/envases/{eid}/abrir", form={"apertura": "14/05/2026"})

    page.goto("/caducidades?vista=todos")
    expect(page.get_by_role("heading", name="Caducidades")).to_be_visible()
    fila = page.locator("tr.fila-caducidad", has_text="LCAD1")
    expect(fila).to_contain_text("14/11/2026")
    expect(fila).to_contain_text("Caducado")
    page.screenshot(path=str(CAPTURAS / "cad-01.png"), full_page=True)
    page.get_by_label("Buscar producto o lote").fill("lcad1")
    page.get_by_label("Buscar producto o lote").press("Enter")
    expect(page.locator("tr.fila-caducidad")).to_have_count(1)
    page.get_by_role("link", name="Retirar").click()
    expect(page.get_by_role("dialog")).to_contain_text("Retirar envase")

    page.goto("/caducidades?vista=caducados")
    page.emulate_media(media="print")
    expect(page.locator(".menu-lateral")).to_be_hidden()
    expect(page.locator("tr.fila-caducidad", has_text="LCAD1")).to_be_visible()

"""ped-01 (CU-013, REGN-015, REGN-017): pantalla 07 · Pedidos en el navegador. Fecha 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_ped_01_e2e_historial_con_filtro_y_lineas_desplegables(page: Page) -> None:
    page.request.post(
        "/proveedores",
        form={"nombre": "Podomed", "correo": "", "telefono": "", "url": "https://podomed.es/"},
    )
    page.request.post("/catalogo/grupos", form={"nombre": "Antisépticos"})
    grupos = page.request.get("/catalogo").text()
    gid = re.search(r'href="/grupos/(\d+)">Antisépticos<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(f"/grupos/{gid}/stock-minimo", form={"stock_minimo": "300"})
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": "Povidona yodada 125 ml",
            "marca": "Marca Compra",
            "grupo": gid,
            "unidades": "100",
            "validez": "6",
            "temperatura": "",
        },
    )
    page.goto(f"/compra-sugerida?grupo={gid}")
    page.get_by_role("button", name="Aceptar compra").click()
    expect(page.locator('[data-aviso="compra-registrada"]')).to_be_visible()

    page.goto("/pedidos")
    expect(page.get_by_role("heading", name="Pedidos")).to_be_visible()
    expect(page.locator("tr.fila-compra").first).to_contain_text("Compra del 25/11/2026")
    fila = page.locator("tr.fila-pedido").first
    expect(fila).to_contain_text("Podomed")
    expect(fila).to_contain_text("Pendiente de recibir")
    linea = page.locator("tr.fila-linea-pedido").first
    expect(linea).to_be_hidden()
    fila.get_by_role("button").click()
    expect(linea).to_be_visible()
    expect(linea).to_contain_text("Povidona yodada 125 ml")
    expect(linea).to_contain_text("Sin recibir")
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(CAPTURAS / "ped-01.png"), full_page=True)

    page.get_by_label("Buscar pedido, producto o proveedor").fill("zzz")
    page.keyboard.press("Enter")
    expect(page.get_by_text("Ningún pedido cumple el filtro")).to_be_visible()
    page.goto("/pedidos")
    page.get_by_label("Estado").select_option("entregado")
    expect(page.get_by_text("Ningún pedido cumple el filtro")).to_be_visible()

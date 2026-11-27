"""compra-01 y compra-02 (CU-009, REGN-006, REGN-007, REGN-012, REGN-008): pantalla 06 · Compra
sugerida con el catálogo de prueba (ADR-006). Fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def test_compra_01_e2e_sugiere_con_precios_del_catalogo_de_prueba(page: Page) -> None:
    page.request.post(
        "/proveedores",
        form={
            "nombre": "Podomed",
            "correo": "",
            "telefono": "",
            "url": "https://podomed.es/",
        },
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
    expect(page.get_by_role("heading", name="Compra sugerida")).to_be_visible()
    fila = page.locator("tr.fila-linea")
    expect(fila).to_have_count(1)
    expect(fila).to_contain_text("Povidona yodada 125 ml")
    expect(fila).to_contain_text("Stock bajo")
    expect(fila).to_contain_text("4,10 €")
    expect(fila.locator('[data-campo="envases"]')).to_have_value("4")
    expect(page.get_by_text("no se registra ningún pedido hasta")).to_be_visible()
    # compra-02 paso 7 (REGN-007): mínimo 100,00 € y envío 7,50 €; 4 x 4,10 € = 16,40 €
    pedido = page.locator("section.pedido")
    expect(pedido).to_have_count(1)
    expect(pedido).to_contain_text("Podomed")
    expect(pedido.locator(".progreso__relleno--ambar")).to_have_count(1)
    expect(pedido).to_contain_text("Faltan 83,60 €")
    expect(pedido).to_contain_text(re.compile(r"Gastos de envío\s*7,50 €"))
    expect(pedido).to_contain_text(re.compile(r"Total\s*23,90 €"))
    expect(page.locator("footer.pie-compra")).to_contain_text("1 pedido")
    expect(page.locator("footer.pie-compra")).to_contain_text("23,90 €")
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(CAPTURAS / "compra-02.png"), full_page=True)


def test_compra_03_e2e_modifica_y_acepta_la_compra(page: Page) -> None:
    """CU-014: cambiar envases, rechazar una cantidad no válida y aceptar (REGN-008, REGN-017)."""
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
    envases = page.locator('[data-campo="envases"]')
    expect(envases).to_have_value("4")
    expect(page.get_by_text("Nada se compra sin tu confirmación")).to_be_visible()
    envases.fill("x")
    page.get_by_role("button", name="Recalcular").click()
    expect(page.locator('[data-aviso="cantidad"]')).to_be_visible()
    expect(page.locator('[data-campo="envases"]')).to_have_value("4")
    page.locator('[data-campo="envases"]').fill("6")
    page.get_by_role("button", name="Recalcular").click()
    expect(page.locator("footer.pie-compra")).to_contain_text("32,10 €")  # 6 x 4,10 + 7,50
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(CAPTURAS / "compra-03.png"), full_page=True)
    page.get_by_role("button", name="Aceptar compra").click()
    expect(page.locator('[data-aviso="compra-registrada"]')).to_contain_text("1 pedido pendiente")
    page.screenshot(path=str(CAPTURAS / "compra-03-registrada.png"), full_page=True)

"""ent-02 (CU-001, REGN-015, ADR-007): recepción de un pedido en dos envíos, en el navegador
(Figma 3:309). La app de los E2E corre con fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _pedido_pendiente(page: Page) -> None:
    """Registra por HTTP un proveedor, un grupo con stock mínimo y un producto, y acepta la
    compra sugerida: queda un pedido pendiente."""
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


def test_ent_02_e2e_recepcion_en_dos_envios(page: Page) -> None:
    """Primer envío incompleto (aviso y confirmación) → «Recibido parcialmente»; segundo envío con
    lo que falta → el pedido ya no está pendiente. Con «Añadir otro lote» y «Quitar»."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    _pedido_pendiente(page)

    page.goto("/entradas/nueva")
    selector = page.get_by_label("Pedido pendiente")
    selector.select_option(index=selector.locator("option").count() - 1)
    expect(page.get_by_label("Fecha de recepción del envío")).to_have_value("25/11/2026")
    linea = page.locator("section[data-linea]").first
    expect(linea).to_contain_text("Povidona yodada 125 ml")
    expect(linea).to_contain_text("Sin recibir")
    pedidos = int(re.search(r"Pedidos (\d+) envase", linea.inner_text()).group(1))  # type: ignore[union-attr]
    assert pedidos >= 2

    linea.get_by_role("button", name="+ Añadir otro lote a esta línea").click()
    expect(page.locator("section[data-linea]").get_by_label("Nº de lote")).to_have_count(2)
    page.get_by_role("button", name="Quitar").last.click()
    expect(page.locator("section[data-linea]").get_by_label("Nº de lote")).to_have_count(1)

    page.locator("section[data-linea]").get_by_label("Nº de lote").fill("E2E-1")
    page.locator("section[data-linea]").get_by_label("Fecha de caducidad").fill("01/01/2028")
    page.locator("section[data-linea]").get_by_label("Envases", exact=True).fill("1")
    page.get_by_role("button", name="Confirmar recepción").click()
    expect(page.locator('[data-aviso="linea-pendiente"]')).to_contain_text("quedará pendiente por")
    page.screenshot(path=str(CAPTURAS / "ent-02.png"), full_page=True)
    page.get_by_role("button", name="Confirmar recepción").click()
    expect(page.get_by_role("status")).to_contain_text("sigue pendiente de recibir")

    page.goto("/pedidos")
    expect(page.locator("tr.fila-pedido").last).to_contain_text("Recibido parcialmente")

    page.goto("/entradas/nueva")
    selector = page.get_by_label("Pedido pendiente")
    selector.select_option(index=selector.locator("option").count() - 1)
    page.locator("section[data-linea]").get_by_label("Nº de lote").fill("E2E-2")
    page.locator("section[data-linea]").get_by_label("Fecha de caducidad").fill("01/02/2028")
    page.locator("section[data-linea]").get_by_label("Envases", exact=True).fill(str(pedidos - 1))
    page.get_by_role("button", name="Confirmar recepción").click()
    expect(page.get_by_role("status")).to_contain_text("ha quedado completo")
    page.goto("/pedidos")
    expect(page.locator("tr.fila-pedido").last).to_contain_text("Entregado")

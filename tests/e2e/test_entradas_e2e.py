"""ent-01 (CU-001, REGN-009): diálogo «Entrada sin pedido» en el navegador (Figma 3:309 y 105:1014).
La app de los E2E corre con fecha fija 25/11/2026."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _preparar(page: Page, grupo: str, producto: str, marca: str) -> str:
    """Registra por HTTP un grupo, una marca y un producto de 100 u./envase; devuelve el texto con
    el que aparece en el selector («Producto · Marca»)."""
    page.request.post("/catalogo/grupos", form={"nombre": grupo})
    grupos = page.request.get("/catalogo").text()
    grupo_id = grupos.split('value="')  # noqa: F841  (se localiza abajo con el selector)
    page.goto("/catalogo")
    page.get_by_role("button", name="Nuevo producto").click()
    dialogo = page.get_by_role("dialog", name="Nuevo producto")
    dialogo.get_by_label("Nombre").fill(producto)
    dialogo.get_by_label("Marca").fill(marca)
    dialogo.get_by_label("Grupo funcional").select_option(label=grupo)
    dialogo.get_by_label("Unidades por envase").fill("100")
    dialogo.get_by_role("button", name="Crear producto").click()
    expect(page.get_by_role("status")).to_contain_text("Producto registrado")
    return f"{producto} · {marca}"


def _rellenar(page: Page, producto: str, lote: str, caducidad: str, envases: str) -> None:
    dialogo = page.get_by_role("dialog", name="Entrada sin pedido")
    dialogo.get_by_label("Producto").select_option(label=producto)
    dialogo.get_by_label("Nº de lote").fill(lote)
    dialogo.get_by_label("Fecha de caducidad").fill(caducidad)
    dialogo.get_by_label("Nº de envases").fill(envases)


def test_ent_01_e2e_entrada_sin_pedido_con_resumen_y_confirmacion(page: Page) -> None:
    """Desde el diálogo: producto, lote, caducidad y envases → «Continuar» muestra el resumen →
    «Registrar entrada» confirma y las existencias del Catálogo pasan a 300 u.; «Escanear QR» está
    deshabilitado."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    producto = _preparar(page, "Grupo E2E entradas", "Producto E2E entradas", "Marca E2E")

    page.goto("/entradas/nueva")
    expect(page.get_by_role("button", name="Escanear QR")).to_be_disabled()
    # La BD de los E2E se comparte: otros tests pueden haber dejado pedidos pendientes (ent-02).
    sin_pedidos = page.get_by_text("No hay pedidos pendientes de recibir")
    expect(sin_pedidos.or_(page.get_by_label("Pedido pendiente"))).to_be_visible()
    page.screenshot(path=CAPTURAS / "ent-01-pantalla.png")

    page.get_by_role("button", name="Entrada sin pedido").click()
    dialogo = page.get_by_role("dialog", name="Entrada sin pedido")
    expect(dialogo).to_be_visible()
    expect(dialogo.get_by_label("Fecha de entrega")).to_have_value("25/11/2026")
    _rellenar(page, producto, "L-E2E-1", "31/12/2027", "3")
    page.screenshot(path=CAPTURAS / "ent-01-dialogo.png")
    dialogo.get_by_role("button", name="Continuar").click()
    expect(dialogo.get_by_text("Se darán de alta 3 envases en 1 lote")).to_be_visible()
    page.screenshot(path=CAPTURAS / "ent-01-resumen.png")
    dialogo.get_by_role("button", name="Registrar entrada").click()
    expect(dialogo).to_be_hidden()
    expect(page.get_by_role("status")).to_contain_text("300 u. (3 envases)")

    page.goto("/catalogo")
    expect(page.get_by_role("row", name="Grupo E2E entradas")).to_contain_text("300 u.")


def test_ent_01_e2e_lote_caducado_se_corrige_o_se_descarta_cu001(page: Page) -> None:
    """Con caducidad pasada aparece el aviso; «Descartar lote» cierra sin registrar nada; con la
    fecha corregida se llega al resumen, «Volver» conserva lo escrito y se registra."""
    producto = _preparar(page, "Grupo E2E caducados", "Producto E2E caducado", "Marca E2E")
    page.goto("/entradas/nueva")

    page.get_by_role("button", name="Entrada sin pedido").click()
    dialogo = page.get_by_role("dialog", name="Entrada sin pedido")
    _rellenar(page, producto, "L-E2E-2", "24/11/2026", "2")
    dialogo.get_by_role("button", name="Continuar").click()
    expect(dialogo.get_by_role("alert")).to_contain_text("El lote está caducado")
    dialogo.get_by_role("button", name="Descartar lote").click()
    expect(dialogo).to_be_hidden()
    page.goto("/catalogo")
    expect(page.get_by_role("row", name="Grupo E2E caducados")).to_contain_text("0 u.")

    page.goto("/entradas/nueva")
    page.get_by_role("button", name="Entrada sin pedido").click()
    _rellenar(page, producto, "L-E2E-2", "24/11/2026", "2")
    dialogo.get_by_role("button", name="Continuar").click()
    expect(dialogo.get_by_role("alert")).to_contain_text("El lote está caducado")
    dialogo.get_by_label("Fecha de caducidad").fill("31/12/2027")
    dialogo.get_by_role("button", name="Continuar").click()
    expect(dialogo.get_by_text("Se darán de alta 2 envases en 1 lote")).to_be_visible()
    dialogo.get_by_role("button", name="Volver").click()
    expect(dialogo.get_by_label("Nº de lote")).to_have_value("L-E2E-2")
    dialogo.get_by_role("button", name="Continuar").click()
    dialogo.get_by_role("button", name="Registrar entrada").click()
    expect(page.get_by_role("status")).to_contain_text("200 u. (2 envases)")

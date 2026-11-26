"""cat-03 (CU-011): stock mínimo desde la pantalla del grupo y desde el Catálogo en el navegador
(Figma 15:1147 y 5:756). La app de los E2E corre con fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _preparar(page: Page, grupo: str, producto: str, envases: int) -> None:
    """Registra por HTTP un grupo con un producto de 100 u./envase y `envases` envases en stock."""
    page.request.post("/catalogo/grupos", form={"nombre": grupo})
    pagina = page.request.get("/catalogo").text()
    grupo_id = re.search(rf'href="/grupos/(\d+)">{re.escape(grupo)}<', pagina).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": producto,
            "marca": "Marca E2E",
            "grupo": grupo_id,
            "unidades": "100",
            "validez": "",
            "temperatura": "",
        },
    )
    entrada = page.request.get("/entradas/nueva").text()
    producto_id = re.search(rf'<option value="(\d+)"[^>]*>{re.escape(producto)} ·', entrada).group(
        1
    )  # type: ignore[union-attr]
    page.request.post(
        "/entradas",
        form={
            "producto": producto_id,
            "lote": "L-E2E",
            "caducidad": "31/12/2027",
            "envases": str(envases),
            "recepcion": "25/11/2026",
        },
    )


def test_cat_03_e2e_fijar_el_stock_minimo_desde_el_grupo_y_el_catalogo(page: Page) -> None:
    """Desde el Catálogo se entra al grupo; 500 con 300 u. avisa «por debajo del mínimo» y pinta la
    barra al 60 %; un valor inválido se rechaza; y desde la fila del Catálogo (Enter) también se
    guarda."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    _preparar(page, "Grupo E2E mínimo", "Producto E2E mínimo", 3)

    page.goto("/catalogo")
    page.get_by_role("link", name="Grupo E2E mínimo").click()
    expect(page).to_have_url(re.compile(r"/grupos/\d+$"))
    expect(page.get_by_role("heading", name="Grupo E2E mínimo")).to_be_visible()
    page.get_by_label("Stock mínimo (unidades)").fill("500")
    page.get_by_role("button", name="Guardar cambios").click()
    expect(page.get_by_role("status")).to_contain_text("Stock mínimo guardado: 500 u.")
    expect(page.get_by_role("status")).to_contain_text("por debajo del mínimo")
    expect(page.get_by_role("progressbar")).to_have_attribute("aria-valuenow", "60")
    page.screenshot(path=CAPTURAS / "cat-03-grupo.png")

    page.get_by_label("Stock mínimo (unidades)").fill("2,5")
    page.get_by_role("button", name="Guardar cambios").click()
    expect(page.get_by_role("alert")).to_contain_text("La cantidad no es válida")

    page.goto("/catalogo")
    fila = page.get_by_label("Stock mínimo de Grupo E2E mínimo")
    expect(fila).to_have_value("500")
    fila.fill("250")
    fila.press("Enter")
    expect(page.get_by_role("status")).to_contain_text("Stock mínimo guardado: 250 u.")
    expect(page.get_by_label("Stock mínimo de Grupo E2E mínimo")).to_have_value("250")
    page.screenshot(path=CAPTURAS / "cat-03-catalogo.png")


def test_cat_03_paso6_cancelar_no_cambia_el_stock_minimo_cu011(page: Page) -> None:
    """Escribir 999 en el grupo y pulsar «Cancelar» → se vuelve al valor guardado (300) y tras
    recargar tampoco cambió."""
    _preparar(page, "Grupo E2E cancelar", "Producto E2E cancelar", 1)
    page.goto("/catalogo")
    page.get_by_label("Stock mínimo de Grupo E2E cancelar").fill("300")
    page.get_by_label("Stock mínimo de Grupo E2E cancelar").press("Enter")
    page.get_by_role("link", name="Grupo E2E cancelar").click()
    campo = page.get_by_label("Stock mínimo (unidades)")
    expect(campo).to_have_value("300")
    campo.fill("999")
    page.get_by_role("link", name="Cancelar").click()
    expect(campo).to_have_value("300")
    page.reload()
    expect(page.get_by_label("Stock mínimo (unidades)")).to_have_value("300")

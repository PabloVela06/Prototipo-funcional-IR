"""inicio-01 (CU-005, CU-006, CU-007, CU-004): pantalla 01 · Inicio. Fecha fija 25/11/2026."""

import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CAPTURAS = Path(__file__).resolve().parents[2] / "var" / "capturas"


def _producto(
    page: Page, nombre: str, lote: str, caducidad: str, apertura: str | None = None
) -> None:
    page.request.post("/catalogo/grupos", form={"nombre": f"Grupo {nombre}"})
    grupos = page.request.get("/catalogo").text()
    gid = re.search(rf'href="/grupos/(\d+)">Grupo {nombre}<', grupos).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/catalogo/productos",
        form={
            "nombre": nombre,
            "marca": "Marca Inicio",
            "grupo": gid,
            "unidades": "1",
            "validez": "6",
            "temperatura": "",
        },
    )
    inventario = page.request.get("/inventario").text()
    pid = re.search(rf'href="/productos/(\d+)">{nombre}<', inventario).group(1)  # type: ignore[union-attr]
    page.request.post(
        "/entradas",
        form={
            "producto": pid,
            "proveedor": "",
            "lote": lote,
            "caducidad": caducidad,
            "envases": "1",
            "recepcion": "06/03/2026",
        },
    )
    if apertura:
        ficha = page.request.get(f"/productos/{pid}").text()
        eid = re.search(r"abrir=(\d+)", ficha).group(1)  # type: ignore[union-attr]
        page.request.post(f"/productos/{pid}/envases/{eid}/abrir", form={"apertura": apertura})


def test_inicio_01_e2e_panel_de_inicio(page: Page) -> None:
    """Un envase caducado por apertura (límite 14/11/2026) y otro a 3 días salen en Inicio, y
    «Retirar envase» abre el diálogo de retirada."""
    page.set_viewport_size({"width": 1366, "height": 768})
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    _producto(page, "Povidona Inicio", "LINI1", "28/02/2027", apertura="14/05/2026")
    _producto(page, "Gasa Inicio", "LINI2", "28/11/2026")
    page.request.post(
        "/perfil",
        form={
            "nombre": "Rafael Velázquez",
            "correo": "rafael@clinica.es",
            "telefono": "",
            "codigo_postal": "",
            "direccion": "",
        },
    )

    page.goto("/")
    expect(page.get_by_role("heading", name="Inicio")).to_be_visible()
    for indicador in ("caducados", "proximos", "stock-bajo", "pedidos"):
        expect(page.locator(f'[data-indicador="{indicador}"]')).to_be_visible()
    expect(page.locator(".alerta", has_text="LINI1")).to_contain_text("Caducado")
    expect(page.locator(".alerta", has_text="LINI2")).to_contain_text("3 días")
    expect(page.get_by_text("rafael@clinica.es")).to_be_visible()
    expect(page.get_by_text("30, 15, 3 y 0 días")).to_be_visible()
    page.screenshot(path=str(CAPTURAS / "inicio-01.png"), full_page=True)

    page.locator(".alerta", has_text="LINI1").get_by_role("link", name="Retirar envase").click()
    expect(page.get_by_role("dialog")).to_contain_text("Retirar envase")

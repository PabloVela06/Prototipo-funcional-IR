"""base-01 (análisis, "Elementos comunes"): menú lateral y cabecera comunes a las pantallas."""

import re
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

# (texto del menú, ruta): orden y rutas de docs/ui.md
MENU = [
    ("Inicio", "/"),
    ("Inventario", "/inventario"),
    ("Registrar entrada", "/entradas/nueva"),
    ("Caducidades", "/caducidades"),
    ("Compra sugerida", "/compra-sugerida"),
    ("Pedidos", "/pedidos"),
    ("Proveedores", "/proveedores"),
    ("Catálogo", "/catalogo"),
    ("Perfil", "/perfil"),
]


class _Opciones(HTMLParser):
    """Recoge los enlaces del menú: <a class="menu-lateral__opcion" href=... aria-current=page>."""

    def __init__(self) -> None:
        super().__init__()
        self.opciones: list[dict[str, str | bool]] = []
        self._abierta: dict[str, str | bool] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "a" and "menu-lateral__opcion" in (a.get("class") or "").split():
            self._abierta = {
                "href": a.get("href") or "",
                "actual": a.get("aria-current") == "page",
                "texto": "",
            }

    def handle_data(self, data: str) -> None:
        if self._abierta is not None:
            self._abierta["texto"] = str(self._abierta["texto"]) + data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._abierta is not None:
            self._abierta["texto"] = " ".join(str(self._abierta["texto"]).split())
            self.opciones.append(self._abierta)
            self._abierta = None


def _opciones(html: str) -> list[dict[str, str | bool]]:
    p = _Opciones()
    p.feed(html)
    return p.opciones


def test_base_01_paso1_menu_con_las_nueve_opciones_y_la_clinica(cliente: TestClient) -> None:
    """GET / → el menú lista las 9 opciones en orden, con su ruta, y muestra el nombre de la
    clínica."""
    html = cliente.get("/").text
    assert [(o["texto"], o["href"]) for o in _opciones(html)] == MENU
    assert "Clínica del pie" in html


@pytest.mark.parametrize(("texto", "ruta"), MENU)
def test_base_01_paso2_resalta_la_opcion_actual(cliente: TestClient, texto: str, ruta: str) -> None:
    """GET de cada una de las 9 rutas → responde 200 y solo la opción de esa pantalla lleva
    aria-current="page"; el menú sigue completo."""
    r = cliente.get(ruta)
    assert r.status_code == 200
    opciones = _opciones(r.text)
    assert len(opciones) == len(MENU)
    assert [o["texto"] for o in opciones if o["actual"]] == [texto]


def test_base_01_paso3_pie_con_usuario_y_rol(cliente: TestClient) -> None:
    """GET / → el pie del menú muestra el nombre del usuario y su rol (Podólogo)."""
    html = cliente.get("/").text
    assert "Rafael Velázquez" in html
    assert "Podólogo" in html


def test_base_01_paso4_cabecera_de_inicio_con_fecha_dd_mm_aaaa(cliente: TestClient) -> None:
    """Con fecha del sistema 25/11/2026, GET / → la cabecera tiene el título Inicio y la fecha
    25/11/2026 (no la fecha larga del Figma, decisión del usuario)."""
    html = cliente.get("/").text
    cabecera = re.search(r'<header class="cabecera".*?</header>', html, re.S)
    assert cabecera is not None
    assert "Inicio" in cabecera.group(0)
    assert "25/11/2026" in cabecera.group(0)

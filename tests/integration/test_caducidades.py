"""cad-01 (REGN-003, REGN-001, RQF-009, CU-004): pantalla 05 · Caducidades. Hoy = 25/11/2026."""

import re
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from app.domain.stock import EstadoEnvase
from tests.integration.test_ficha_producto import _cambiar, _envases, _lote, _producto, _texto

RAIZ = Path(__file__).resolve().parents[2]


def _filas(html: str) -> list[list[str]]:
    filas = re.findall(r'<tr class="fila-caducidad">(.*?)</tr>', html, re.S)
    return [[_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", f, re.S)] for f in filas]


def _escenario(cliente: TestClient) -> tuple[int, list[int]]:
    """Clorhexidina (validez 6 meses) con 4 envases: límite 20/11 (caducado), 27/11, 08/12 y
    uno abierto el 14/05/2026 cuyo límite es 14/11/2026 (caducado por apertura)."""
    p = _producto(cliente)
    a = _lote(cliente, p, "L100", date(2026, 11, 20), date(2026, 1, 1), 1)
    b = _lote(cliente, p, "L200", date(2026, 11, 27), date(2026, 1, 1), 1)
    c = _lote(cliente, p, "L300", date(2026, 12, 8), date(2026, 1, 1), 1)
    d = _lote(cliente, p, "L400", date(2027, 6, 30), date(2026, 1, 1), 1)
    _cambiar(cliente, _envases(cliente, d)[0], fecha_apertura=date(2026, 5, 14))
    return p, [_envases(cliente, x)[0] for x in (a, b, c, d)]


def test_cad_01_paso1_orden_y_columnas(cliente: TestClient) -> None:
    """Orden por fecha límite de uso (el abierto, 14/11, antes que los demás) y 7 columnas."""
    _escenario(cliente)
    r = cliente.get("/caducidades?vista=todos")
    assert r.status_code == 200
    t = _texto(r.text)
    for col in (
        "Producto",
        "Lote",
        "Caducidad del lote",
        "Apertura",
        "Fecha límite de uso",
        "Plazo",
    ):
        assert col in t
    filas = _filas(r.text)
    assert [f[1] for f in filas] == ["L400", "L100", "L200", "L300"]
    assert filas[0][:5] == [
        "Clorhexidina",
        "L400",
        "30/06/2027",
        "14/05/2026",
        "14/11/2026",
    ]
    assert filas[1][3] == "—"  # sin apertura


def test_cad_01_paso2_pestañas_y_contadores(cliente: TestClient) -> None:
    _escenario(cliente)
    t = _texto(cliente.get("/caducidades").text)
    assert "Caducados y próximos (4)" in t
    assert "Solo caducados (2)" in t
    assert "Todos en stock (4)" in t
    assert len(_filas(cliente.get("/caducidades?vista=proximos").text)) == 4
    assert [f[1] for f in _filas(cliente.get("/caducidades?vista=caducados").text)] == [
        "L400",
        "L100",
    ]


def test_cad_01_paso2_fuera_de_stock_no_aparece(cliente: TestClient) -> None:
    p, ids = _escenario(cliente)
    _cambiar(cliente, ids[0], estado=EstadoEnvase.FUERA_DE_STOCK)
    assert "Todos en stock (3)" in _texto(cliente.get("/caducidades").text)
    assert p


def test_cad_01_paso3_caducado_rojo_y_urgente_rojo(cliente: TestClient) -> None:
    _escenario(cliente)
    html = cliente.get("/caducidades?vista=todos").text
    filas = re.findall(r'<tr class="fila-caducidad">(.*?)</tr>', html, re.S)
    l100 = next(f for f in filas if "L100" in f)
    l200 = next(f for f in filas if "L200" in f)
    l300 = next(f for f in filas if "L300" in f)
    assert "etiqueta--rojo" in l100 and "Caducado" in _texto(l100)
    assert "etiqueta--rojo" in l200 and "2 días" in _texto(l200)
    assert "etiqueta--ambar" in l300 and "13 días" in _texto(l300)


def test_cad_01_paso4_buscar_producto_o_lote(cliente: TestClient) -> None:
    _escenario(cliente)
    assert len(_filas(cliente.get("/caducidades?vista=todos&q=clorhex").text)) == 4
    assert [f[1] for f in _filas(cliente.get("/caducidades?vista=todos&q=l200").text)] == ["L200"]
    r = cliente.get("/caducidades?vista=todos&q=zzz")
    assert _filas(r.text) == []
    assert "Ningún envase" in _texto(r.text)


def test_cad_01_paso5_retirar_o_ver_ficha(cliente: TestClient) -> None:
    p, ids = _escenario(cliente)
    filas = re.findall(
        r'<tr class="fila-caducidad">(.*?)</tr>', cliente.get("/caducidades?vista=todos").text, re.S
    )
    l100 = next(f for f in filas if "L100" in f)
    l200 = next(f for f in filas if "L200" in f)
    assert f'href="/productos/{p}?retirar={ids[0]}"' in l100 and "Ver ficha" not in l100
    assert f'href="/productos/{p}"' in l200 and "Retirar" not in l200
    # el enlace abre el diálogo de retirada de CU-004
    r = cliente.get(f"/productos/{p}?retirar={ids[0]}")
    assert "Retirar envase" in _texto(r.text) and "dialogo-retirar-envase" in r.text


def test_cad_01_paso6_css_de_impresion() -> None:
    css = (RAIZ / "static" / "css" / "layout.css").read_text(encoding="utf-8")
    bloque = css.split("@media print", 1)[1]
    assert ".menu-lateral" in bloque and "display: none" in bloque


def test_cad_01_sin_envases(cliente: TestClient) -> None:
    r = cliente.get("/caducidades")
    assert r.status_code == 200
    assert "Todos en stock (0)" in _texto(r.text)
    assert "Ningún envase" in _texto(r.text)

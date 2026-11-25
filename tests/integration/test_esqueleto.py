from fastapi.testclient import TestClient


def test_salud_usa_el_reloj_inyectado(cliente: TestClient) -> None:
    r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "hoy": "2026-11-25"}


def test_inicio_muestra_la_fecha_en_formato_dd_mm_aaaa(cliente: TestClient) -> None:
    r = cliente.get("/")
    assert r.status_code == 200
    assert "25/11/2026" in r.text

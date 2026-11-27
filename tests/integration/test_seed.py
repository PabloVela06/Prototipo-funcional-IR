"""Datos de demostración (`make seed`): sirven para simular la compra sugerida (CU-009, ADR-006)."""

import json
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import RelojFijo
from app.db import compra as repo_compra
from app.db.models import Pedido, Producto, Proveedor
from app.db.seed import sembrar
from app.integrations.catalogo import DATOS_PRUEBA, CatalogoPrueba

HOY = date(2026, 11, 25)


def _sembrada(cliente: TestClient) -> Session:
    sesion: Session = cliente.app.state.sesiones()  # type: ignore[attr-defined]
    sembrar(sesion, RelojFijo(HOY))
    return sesion


def test_seed_los_productos_y_proveedores_estan_en_el_catalogo_de_prueba(
    cliente: TestClient,
) -> None:
    """ADR-006: las claves de los datos de demostración coinciden con las del catálogo."""
    sesion = _sembrada(cliente)
    catalogo = json.loads(DATOS_PRUEBA.read_text(encoding="utf-8"))
    claves_productos = {k for datos in catalogo.values() for k in datos["precios"]}
    assert {p.clave for p in sesion.scalars(select(Producto))} == claves_productos
    assert {p.clave for p in sesion.scalars(select(Proveedor))} == set(catalogo)


def test_seed_permite_simular_la_compra_sugerida(cliente: TestClient) -> None:
    """CU-009, REGN-012: los precios salen del catálogo (REST-003) y Sanitrade figura caído."""
    sesion = _sembrada(cliente)
    condiciones, caidos = repo_compra.consultar_proveedores(sesion, CatalogoPrueba())
    assert {c.nombre for c in condiciones} == {"Fresco podología", "Podomed"}
    assert caidos == ["Sanitrade"]
    assert len(repo_compra.precios_minimos(sesion, CatalogoPrueba())) == 3


def test_seed_la_pantalla_de_compra_propone_los_tres_productos(cliente: TestClient) -> None:
    """CU-009: stock bajo en dos grupos y un envase próximo a caducar en el tercero (REGN-012)."""
    _sembrada(cliente)
    html = cliente.get("/compra-sugerida").text
    for producto in ("Povidona yodada 125 ml", "Gasa estéril 10x10", "Hoja de bisturí nº 15"):
        assert producto in html


def test_seed_no_registra_pedidos(cliente: TestClient) -> None:
    """REGN-008: el sistema nunca registra un pedido por su cuenta."""
    sesion = _sembrada(cliente)
    assert sesion.scalar(select(func.count()).select_from(Pedido)) == 0

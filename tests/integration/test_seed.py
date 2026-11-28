"""Datos de demostración (`make seed`): sirven para simular la compra sugerida (CU-009, ADR-006)."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.clock import RelojFijo
from app.db import compra as repo_compra
from app.db.models import Pedido, Producto, Proveedor
from app.db.seed import sembrar
from app.integrations.catalogo import DATOS_PRUEBA, CatalogoPrueba
from app.main import crear_app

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


def _arrancar(tmp_path: Path, datos_demo: bool) -> TestClient:
    cfg = replace(
        config.cargar(),
        database_url=f"sqlite:///{tmp_path / 'demo.db'}",
        outbox_dir=tmp_path / "outbox",
        planificador=False,
        datos_demo=datos_demo,
    )
    return TestClient(crear_app(cfg, RelojFijo(HOY)))


def _nombres_proveedores(cliente: TestClient) -> set[str]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return set(s.scalars(select(Proveedor.nombre)))


def test_seed_al_arrancar_la_app_carga_los_datos_de_demostracion(tmp_path: Path) -> None:
    """CU-009, ADR-006: con DATOS_DEMO_AL_ARRANCAR la app arranca lista para la compra sugerida."""
    with _arrancar(tmp_path, datos_demo=True) as cliente:
        assert _nombres_proveedores(cliente) == {"Fresco podología", "Podomed", "Sanitrade"}
        assert "Povidona yodada 125 ml" in cliente.get("/compra-sugerida").text


def test_seed_cada_arranque_sobrescribe_lo_registrado_antes(tmp_path: Path) -> None:
    """ADR-006: lo creado en una sesión desaparece al volver a arrancar."""
    with _arrancar(tmp_path, datos_demo=True) as cliente:
        with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
            s.add(Proveedor(nombre="Nuevo S.L.", clave="nuevo s.l.", url="https://nuevo.example"))
            s.commit()
        assert "Nuevo S.L." in _nombres_proveedores(cliente)
    with _arrancar(tmp_path, datos_demo=True) as cliente:
        assert _nombres_proveedores(cliente) == {"Fresco podología", "Podomed", "Sanitrade"}


def test_seed_sin_datos_demo_al_arrancar_se_conservan_los_datos(tmp_path: Path) -> None:
    """Con DATOS_DEMO_AL_ARRANCAR=0 la base no se toca al arrancar (ADR-002)."""
    with _arrancar(tmp_path, datos_demo=False) as cliente:
        assert _nombres_proveedores(cliente) == set()
        with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
            s.add(Proveedor(nombre="Nuevo S.L.", clave="nuevo s.l.", url="https://nuevo.example"))
            s.commit()
    with _arrancar(tmp_path, datos_demo=False) as cliente:
        assert _nombres_proveedores(cliente) == {"Nuevo S.L."}

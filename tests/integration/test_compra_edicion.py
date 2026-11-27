"""compra-03 (CU-014, REGN-008, REGN-015, REGN-017, REST-003): modificar y aceptar la compra
sugerida (pantalla 06). Hoy = 25/11/2026 (fixture `reloj`)."""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import compra as repo_compra
from app.db.models import LineaPedido, Pedido, Producto, Proveedor
from tests.integration.test_compra_reparto import (
    _catalogo,
    _pedidos,
    _producto,
    _proveedor,
    _sesion,
    _texto,
)


def _escenario(cliente: TestClient) -> None:
    """Gasa y Venda, 2 envases cada una. Reparto inicial: Gasa en A (10 €), Venda en B (10 €);
    B vende también Gasa (11 €) y A también Venda (12 €)."""
    _proveedor(cliente, "A")
    _proveedor(cliente, "B")
    _producto(cliente, "Gasas", "Gasa", minimo=11)
    _producto(cliente, "Vendas", "Venda", minimo=11)
    _catalogo(
        cliente,
        {
            "a": ({"gasa": "10.00", "venda": "12.00"}, "0", "0"),
            "b": ({"gasa": "11.00", "venda": "10.00"}, "0", "0"),
        },
    )


def _ids(cliente: TestClient) -> dict[str, int]:
    with _sesion(cliente) as s:
        provs = {p.nombre: p.id for p in s.scalars(select(Proveedor))}
        prods = {p.nombre: p.id for p in s.scalars(select(Producto))}
    return {**provs, **prods}


def _enviar(
    cliente: TestClient,
    accion: str,
    lineas: dict[str, tuple[str, str]],
    extra: dict[str, str] | None = None,
) -> Any:
    """lineas[producto] = (texto de envases, proveedor elegido). Los «anteriores» son los del
    reparto inicial: 2 envases; Gasa en A y Venda en B."""
    ids = _ids(cliente)
    inicial = {"Gasa": "A", "Venda": "B"}
    datos: dict[str, str | list[str]] = {
        "accion": accion,
        "origen_grupo": "",
        "origen_producto": "",
        "linea": [str(ids[p]) for p in lineas],
    }
    for p, (envases, prov) in lineas.items():
        pid = ids[p]
        datos[f"envases_{pid}"] = envases
        datos[f"envases_anterior_{pid}"] = "2"
        datos[f"proveedor_{pid}"] = str(ids[prov])
        datos[f"proveedor_anterior_{pid}"] = str(ids[inicial[p]])
    datos.update(extra or {})
    return cliente.post("/compra-sugerida", data=datos)


def _pedidos_bd(cliente: TestClient) -> list[Pedido]:
    with _sesion(cliente) as s:
        pedidos = list(s.scalars(select(Pedido).order_by(Pedido.id)))
        for p in pedidos:
            _ = p.lineas
        s.expunge_all()
    return pedidos


def test_compra_03_paso1_cambiar_envases_recalcula_subtotal_importe_y_total(
    cliente: TestClient,
) -> None:
    """CU-014 pasos 2-3: Gasa de 2 a 5 envases a 10,00 € → subtotal 50,00 €, importe y total."""
    _escenario(cliente)
    r = _enviar(cliente, "actualizar", {"Gasa": ("5", "A"), "Venda": ("2", "B")})
    assert r.status_code == 200
    a = next(p for p in _pedidos(r.text) if p.startswith("A"))
    assert "Importe 50,00 €" in a and "Total 50,00 €" in a
    assert re.search(r'data-campo="envases"[^>]*value="5"', r.text)
    assert "70,00 €" in _texto(r.text)  # total de la compra: 50 + 20


def test_compra_03_paso2_cantidad_no_valida_se_rechaza_y_se_mantiene_la_anterior(
    cliente: TestClient,
) -> None:
    """0, negativa, decimal o texto: aviso y se mantiene la cantidad anterior (2)."""
    _escenario(cliente)
    for texto in ("0", "-1", "2.5", "x"):
        r = _enviar(cliente, "actualizar", {"Gasa": (texto, "A"), "Venda": ("2", "B")})
        assert 'data-aviso="cantidad"' in r.text, texto
        assert "Importe 20,00 €" in next(p for p in _pedidos(r.text) if p.startswith("A")), texto
        assert re.search(r'data-campo="envases"[^>]*value="2"', r.text), texto


def test_compra_03_paso3_solo_los_envases_son_editables(cliente: TestClient) -> None:
    """REST-003: sin campos de precio, pedido mínimo ni envío; y enviarlos no cambia nada."""
    _escenario(cliente)
    html = cliente.get("/compra-sugerida").text
    nombres = set(re.findall(r'<(?:input|select|textarea)[^>]*name="([^"]+)"', html))
    assert nombres, "debe haber un formulario"
    assert not [n for n in nombres if re.search(r"precio|minimo|envio|gastos|importe", n)]
    ids = _ids(cliente)
    r = _enviar(
        cliente,
        "actualizar",
        {"Gasa": ("2", "A"), "Venda": ("2", "B")},
        extra={
            f"precio_{ids['Gasa']}": "0.01",
            "pedido_minimo": "1",
            "gastos_envio": "99",
            "total": "1",
        },
    )
    a = next(p for p in _pedidos(r.text) if p.startswith("A"))
    assert "10,00 €" in a and "Total 20,00 €" in a


def test_compra_03_paso4_mover_linea_a_proveedor_con_el_producto(cliente: TestClient) -> None:
    """Venda pasa de B (10,00 €) a A (12,00 €): bloque de A con su precio; B desaparece."""
    _escenario(cliente)
    r = _enviar(cliente, "actualizar", {"Gasa": ("2", "A"), "Venda": ("2", "A")})
    pedidos = _pedidos(r.text)
    assert len(pedidos) == 1 and pedidos[0].startswith("A")
    assert "Venda" in pedidos[0] and "12,00 €" in pedidos[0]
    assert "Total 44,00 €" in pedidos[0]  # 2 x 10 + 2 x 12
    assert 'data-aviso="proveedor"' not in r.text


def test_compra_03_paso4_mover_a_proveedor_sin_el_producto_informa_y_mantiene(
    cliente: TestClient,
) -> None:
    """B no vende Gasa: aviso y Gasa sigue en A con su precio."""
    _proveedor(cliente, "A")
    _proveedor(cliente, "B")
    _producto(cliente, "Gasas", "Gasa", minimo=11)
    _producto(cliente, "Vendas", "Venda", minimo=11)
    _catalogo(
        cliente,
        {"a": ({"gasa": "10.00"}, "0", "0"), "b": ({"venda": "10.00"}, "0", "0")},
    )
    r = _enviar(cliente, "actualizar", {"Gasa": ("2", "B"), "Venda": ("2", "B")})
    assert 'data-aviso="proveedor"' in r.text
    a = next(p for p in _pedidos(r.text) if p.startswith("A"))
    assert "Gasa" in a and "Total 20,00 €" in a


def test_compra_03_paso5_aceptar_registra_un_pedido_por_proveedor_con_la_misma_fecha(
    cliente: TestClient,
) -> None:
    """CU-014 paso 5 (REGN-015, REGN-017): dos pedidos pendientes, fecha = hoy y precios
    congelados (un cambio posterior del catálogo no los toca)."""
    _escenario(cliente)
    r = _enviar(cliente, "aceptar", {"Gasa": ("3", "A"), "Venda": ("2", "B")})
    assert "La compra se ha registrado" in _texto(r.text)
    pedidos = _pedidos_bd(cliente)
    assert len(pedidos) == 2
    hoy = cliente.app.state.reloj.hoy()  # type: ignore[attr-defined]
    assert {p.fecha_realizacion for p in pedidos} == {hoy}
    assert all(p.fecha_entrega is None for p in pedidos)
    ids = _ids(cliente)
    gasa = {p.proveedor_id: p for p in pedidos}[ids["A"]].lineas[0]
    assert (gasa.producto_id, gasa.envases, gasa.precio_centimos) == (ids["Gasa"], 3, 1000)
    _catalogo(cliente, {"a": ({"gasa": "99.00"}, "0", "0"), "b": ({"venda": "99.00"}, "0", "0")})
    assert _pedidos_bd(cliente)[0].lineas[0].precio_centimos == 1000


def test_compra_03_paso5_aceptar_con_un_cambio_rechazado_no_registra(
    cliente: TestClient,
) -> None:
    """Conservador: si en la misma petición se rechazó un cambio, se muestra y no se registra."""
    _escenario(cliente)
    r = _enviar(cliente, "aceptar", {"Gasa": ("0", "A"), "Venda": ("2", "B")})
    assert 'data-aviso="sin-registrar"' in r.text
    assert _pedidos_bd(cliente) == []


def test_compra_03_paso6_quitar_todas_las_lineas_o_descartar_no_registra_nada(
    cliente: TestClient,
) -> None:
    """CU-014 «Compra sin líneas» y «Sugerencia descartada» (REGN-008)."""
    _escenario(cliente)
    ids = _ids(cliente)
    r = _enviar(cliente, f"quitar:{ids['Gasa']}", {"Gasa": ("2", "A"), "Venda": ("2", "B")})
    pedidos = _pedidos(r.text)
    assert len(pedidos) == 1 and pedidos[0].startswith("B")  # quitar una deja la otra
    r = _enviar(cliente, "aceptar", {})
    assert "La compra no tiene líneas" in _texto(r.text)
    r = _enviar(cliente, "descartar", {"Gasa": ("2", "A"), "Venda": ("2", "B")})
    assert "Sugerencia descartada" in _texto(r.text)
    with _sesion(cliente) as s:
        assert s.scalar(select(func.count()).select_from(Pedido)) == 0
        assert s.scalar(select(func.count()).select_from(LineaPedido)) == 0


def test_compra_03_paso6_si_falla_el_registro_no_queda_ningun_pedido(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CU-014 «Fallo al registrar los pedidos»: se informa y no queda ninguno."""
    original = repo_compra._centimos
    llamadas: list[int] = []

    def roto(importe: Any) -> int:
        llamadas.append(1)
        if len(llamadas) > 1:  # el primer pedido ya está en la sesión; el segundo falla
            raise RuntimeError("fallo")
        return original(importe)

    monkeypatch.setattr(repo_compra, "_centimos", roto)
    _escenario(cliente)
    r = _enviar(cliente, "aceptar", {"Gasa": ("2", "A"), "Venda": ("2", "B")})
    assert "No se ha podido registrar la compra" in _texto(r.text)
    assert _pedidos_bd(cliente) == []


def test_compra_03_paso7_recuerda_que_nada_se_compra_sin_confirmacion(
    cliente: TestClient,
) -> None:
    """REGN-008, REGN-017: junto a «Aceptar compra», el recordatorio."""
    _escenario(cliente)
    t = _texto(cliente.get("/compra-sugerida").text)
    assert "Aceptar compra" in t
    assert "Nada se compra sin tu confirmación" in t and "misma fecha de realización" in t

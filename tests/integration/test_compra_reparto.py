"""compra-02 (CU-009 pasos 3-6; RINT-004, REST-003, REGN-007, REGN-008, REGN-018, ADR-006):
pantalla 06 con reparto entre proveedores, pedido mínimo y gastos de envío. Hoy = 25/11/2026."""

import re
from collections.abc import Collection
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import Envase, GrupoFuncional, Lote, Marca, Producto, Proveedor
from app.integrations.catalogo import DatosProveedor, PaginaNoDisponible


class CatalogoPorProveedor:
    """datos[clave_proveedor] = (precios, pedido_minimo, gastos_envio); `consultas` registra."""

    def __init__(
        self,
        datos: dict[str, tuple[dict[str, str], str, str]],
        caidos: Collection[str] = (),
    ) -> None:
        self.datos = datos
        self.caidos = set(caidos)
        self.consultas: list[str] = []

    def consultar(self, proveedor: str, productos: Collection[str]) -> DatosProveedor:
        self.consultas.append(proveedor)
        if proveedor in self.caidos or proveedor not in self.datos:
            raise PaginaNoDisponible(proveedor)
        precios, minimo, envio = self.datos[proveedor]
        return DatosProveedor(
            {k: Decimal(v) for k, v in precios.items() if k in productos},
            Decimal(minimo),
            Decimal(envio),
        )


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _sesion(cliente: TestClient):  # type: ignore[no-untyped-def]
    return cliente.app.state.sesiones()  # type: ignore[attr-defined]


def _proveedor(cliente: TestClient, nombre: str, url: str | None = "https://p.es") -> None:
    with _sesion(cliente) as s:
        s.add(Proveedor(nombre=nombre, clave=nombre.casefold(), url=url))
        s.commit()


def _producto(cliente: TestClient, grupo: str, nombre: str, minimo: int = 1000) -> None:
    """Crea (si falta) el grupo con stock bajo y un producto de 10 uds/envase sin existencias."""
    with _sesion(cliente) as s:
        g = s.scalar(select(GrupoFuncional).where(GrupoFuncional.clave == grupo.casefold()))
        if g is None:
            g = GrupoFuncional(nombre=grupo, clave=grupo.casefold(), stock_minimo=minimo)
            s.add(g)
            s.flush()
        marca = s.scalar(select(Marca)) or Marca(nombre="M", clave="m")
        s.add(
            Producto(
                nombre=nombre,
                clave=nombre.casefold(),
                marca=marca,
                grupo_id=g.id,
                unidades_por_envase=10,
            )
        )
        s.commit()


def _catalogo(
    cliente: TestClient,
    datos: dict[str, tuple[dict[str, str], str, str]],
    caidos: Collection[str] = (),
) -> CatalogoPorProveedor:
    c = CatalogoPorProveedor(datos, caidos)
    cliente.app.state.catalogo = c  # type: ignore[attr-defined]
    return c


def _pedidos(html: str) -> list[str]:
    bloques = re.findall(r'<section class="tarjeta pedido".*?</section>', html, re.S)
    return [_texto(b) for b in bloques]


def test_compra_02_paso1_consulta_cada_proveedor_con_url_y_no_guarda_nada(
    cliente: TestClient,
) -> None:
    """RINT-004, REST-003: una consulta por proveedor con URL; sin URL no se consulta."""
    _proveedor(cliente, "A")
    _proveedor(cliente, "B")
    _proveedor(cliente, "SinWeb", url=None)
    _producto(cliente, "Gasas", "Gasa")
    c = _catalogo(cliente, {"a": ({"gasa": "3"}, "0", "0"), "b": ({"gasa": "4"}, "0", "0")})
    assert cliente.get("/compra-sugerida").status_code == 200
    assert sorted(c.consultas) == ["a", "b"]


def test_compra_02_paso2_proveedor_caido_se_indica_y_no_recibe_lineas(
    cliente: TestClient,
) -> None:
    """CU-009 «Página no disponible»: se omite y se indica; el otro proveedor compra."""
    _proveedor(cliente, "Bueno")
    _proveedor(cliente, "Caido")
    _producto(cliente, "Gasas", "Gasa")
    _catalogo(cliente, {"bueno": ({"gasa": "3"}, "0", "0")}, caidos={"caido"})
    html = cliente.get("/compra-sugerida").text
    assert "No se puede leer la página de Caido" in _texto(html)
    pedidos = _pedidos(html)
    assert len(pedidos) == 1 and "Bueno" in pedidos[0] and "Caido" not in pedidos[0]


def test_compra_02_paso2_producto_ausente_en_un_proveedor_no_se_le_asigna(
    cliente: TestClient,
) -> None:
    """El proveedor barato no tiene el segundo producto: se compra en el otro."""
    _proveedor(cliente, "Barato")
    _proveedor(cliente, "Completo")
    _producto(cliente, "Gasas", "Gasa")
    _producto(cliente, "Vendas", "Venda")
    _catalogo(
        cliente,
        {
            "barato": ({"gasa": "1"}, "0", "0"),
            "completo": ({"gasa": "5", "venda": "5"}, "0", "0"),
        },
    )
    pedidos = _pedidos(cliente.get("/compra-sugerida").text)
    barato = next(p for p in pedidos if p.startswith("Barato"))
    completo = next(p for p in pedidos if p.startswith("Completo"))
    assert "Venda" in completo and "Venda" not in barato


def test_compra_02_paso3_grupo_sin_precio_va_a_no_disponibles(cliente: TestClient) -> None:
    """REGN-018: el grupo sin precio no entra en ningún pedido y aparece con el motivo."""
    _proveedor(cliente, "A")
    _producto(cliente, "Gasas", "Gasa")
    _producto(cliente, "Vendas", "Venda")
    _catalogo(cliente, {"a": ({"gasa": "3"}, "0", "0")})
    html = cliente.get("/compra-sugerida").text
    t = _texto(html)
    assert "No disponibles para la compra" in t and "Vendas" in t
    assert "Ningún producto del grupo tiene precio" in t
    assert all("Venda" not in p for p in _pedidos(html))


def test_compra_02_paso4_nada_disponible_informa_y_no_registra(cliente: TestClient) -> None:
    """CU-009 «Nada disponible»: mensaje, sin bloques de proveedor y sin pie de compra."""
    _proveedor(cliente, "A")
    _producto(cliente, "Gasas", "Gasa")
    _catalogo(cliente, {"a": ({}, "50", "5")})
    html = cliente.get("/compra-sugerida").text
    assert "No se puede proponer ninguna compra" in _texto(html)
    assert _pedidos(html) == []
    assert "pie-compra" not in html


def test_compra_02_paso6_bloque_por_proveedor_con_lineas_y_pie(cliente: TestClient) -> None:
    """Producto, motivo, envases, precio por envase y subtotal; importe, envío y total; pie."""
    _proveedor(cliente, "A")
    _proveedor(cliente, "B")
    _producto(cliente, "Gasas", "Gasa", minimo=11)  # 0 uds, mínimo 11 → 2 envases
    _producto(cliente, "Vendas", "Venda", minimo=11)
    _catalogo(
        cliente,
        {
            "a": ({"gasa": "10.00"}, "0", "0"),
            "b": ({"venda": "10.00"}, "100", "6"),
        },
    )
    html = cliente.get("/compra-sugerida").text
    pedidos = _pedidos(html)
    assert len(pedidos) == 2
    a = next(p for p in pedidos if p.startswith("A"))
    assert "Gasa" in a and "Stock bajo" in a
    assert "10,00 €" in a and "20,00 €" in a  # precio por envase y subtotal (2 envases)
    assert "Gastos de envío 0,00 €" in a and "Total 20,00 €" in a
    b = next(p for p in pedidos if p.startswith("B"))
    assert "Importe 20,00 €" in b and "Gastos de envío 6,00 €" in b and "Total 26,00 €" in b
    assert re.search(r'data-campo="envases"[^>]*value="2"', html)
    m = re.search(r'<footer class="pie-compra[^"]*".*?</footer>', html, re.S)
    assert m is not None
    pie = _texto(m.group(0))
    assert "2 pedidos" in pie and "46,00 €" in pie


def test_compra_02_paso7_pedido_por_debajo_del_minimo_barra_ambar(cliente: TestClient) -> None:
    """REGN-007: 45,00 € con mínimo 60,00 € → ámbar, faltan 15,00 €, se suman los portes."""
    _proveedor(cliente, "A")
    _producto(cliente, "Gasas", "Gasa", minimo=89)  # 9 envases a 5 € = 45 €
    _catalogo(cliente, {"a": ({"gasa": "5.00"}, "60.00", "4.00")})
    html = cliente.get("/compra-sugerida").text
    [p] = _pedidos(html)
    assert "Importe 45,00 €" in p and "Faltan 15,00 €" in p
    assert "Gastos de envío 4,00 €" in p and "Total 49,00 €" in p
    assert "progreso__relleno--ambar" in html and "progreso__relleno--verde" not in html


def test_compra_02_paso7_pedido_que_alcanza_el_minimo_barra_verde(cliente: TestClient) -> None:
    """REGN-007: 60,00 € exactos con mínimo 60,00 € → verde y gastos de envío 0,00 €."""
    _proveedor(cliente, "A")
    _producto(cliente, "Gasas", "Gasa", minimo=119)  # 12 envases a 5 € = 60 €
    _catalogo(cliente, {"a": ({"gasa": "5.00"}, "60.00", "4.00")})
    html = cliente.get("/compra-sugerida").text
    [p] = _pedidos(html)
    assert "Gastos de envío 0,00 €" in p and "Total 60,00 €" in p and "Faltan" not in p
    assert "progreso__relleno--verde" in html and "progreso__relleno--ambar" not in html


def test_compra_02_paso8_mostrar_el_reparto_no_registra_nada(cliente: TestClient) -> None:
    """REGN-008: la base de datos queda igual."""
    _proveedor(cliente, "A")
    _producto(cliente, "Gasas", "Gasa")
    _catalogo(cliente, {"a": ({"gasa": "3"}, "50", "5")})

    def contar() -> tuple[int, ...]:
        with _sesion(cliente) as s:
            return tuple(
                int(s.scalar(select(func.count()).select_from(m)) or 0)
                for m in (Producto, Lote, Envase, Proveedor, GrupoFuncional)
            )

    antes = contar()
    r = cliente.get("/compra-sugerida")
    assert r.status_code == 200 and contar() == antes
    assert "no se registra ningún pedido" in _texto(r.text)

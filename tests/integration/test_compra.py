"""compra-01 (CU-009, REGN-006, REGN-012, REGN-018, REGN-008, ADR-006): pantalla 06 · Compra
sugerida, qué reponer y cuánto. Hoy = 25/11/2026 (fixture `reloj`). Catálogo falso con precios."""

import re
from collections.abc import Collection
from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import grupos as repo_grupos
from app.db.models import Envase, GrupoFuncional, Lote, Marca, Producto, Proveedor
from app.domain.stock import EstadoEnvase
from app.integrations.catalogo import DatosProveedor, PaginaNoDisponible


class CatalogoFalso:
    """Precios por clave de producto (nombre en minúsculas); `caidos`: proveedores sin página."""

    def __init__(self, precios: dict[str, str], caidos: Collection[str] = ()) -> None:
        self.precios = {k: Decimal(v) for k, v in precios.items()}
        self.caidos = set(caidos)

    def consultar(self, proveedor: str, productos: Collection[str]) -> DatosProveedor:
        if proveedor in self.caidos:
            raise PaginaNoDisponible(proveedor)
        return DatosProveedor(
            {k: v for k, v in self.precios.items() if k in productos}, Decimal(0), Decimal(0)
        )


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _sesion(cliente: TestClient):  # type: ignore[no-untyped-def]
    return cliente.app.state.sesiones()  # type: ignore[attr-defined]


def _proveedor(cliente: TestClient, nombre: str = "Prov", url: str | None = "https://p.es") -> None:
    with _sesion(cliente) as s:
        s.add(Proveedor(nombre=nombre, clave=nombre.casefold(), url=url))
        s.commit()


def _grupo(cliente: TestClient, nombre: str, minimo: int | None = None) -> int:
    with _sesion(cliente) as s:
        g = GrupoFuncional(nombre=nombre, clave=nombre.casefold(), stock_minimo=minimo)
        s.add(g)
        s.commit()
        return int(g.id)


def _producto(
    cliente: TestClient,
    grupo: int,
    nombre: str,
    unidades: int = 10,
    envases: int = 0,
    caduca: date = date(2030, 1, 1),
) -> int:
    with _sesion(cliente) as s:
        marca = s.scalar(select(Marca)) or Marca(nombre="M", clave="m")
        p = Producto(
            nombre=nombre,
            clave=nombre.casefold(),
            marca=marca,
            grupo_id=grupo,
            unidades_por_envase=unidades,
        )
        s.add(p)
        s.flush()
        if envases:
            s.add(
                Lote(
                    numero="L1",
                    caducidad=caduca,
                    fecha_recepcion=date(2026, 1, 1),
                    producto_id=p.id,
                    envases=[Envase(estado=EstadoEnvase.EN_STOCK) for _ in range(envases)],
                )
            )
        s.commit()
        return int(p.id)


def _preferido(cliente: TestClient, grupo: int, producto: int) -> None:
    with _sesion(cliente) as s:
        repo_grupos.fijar_preferido(s, s.get(GrupoFuncional, grupo), producto)


def _catalogo(cliente: TestClient, precios: dict[str, str], caidos: Collection[str] = ()) -> None:
    cliente.app.state.catalogo = CatalogoFalso(precios, caidos)  # type: ignore[attr-defined]


def _lineas(html: str) -> list[str]:
    return [_texto(f) for f in re.findall(r'<tr class="fila-linea".*?</tr>', html, re.S)]


def test_compra_01_paso1_nada_que_reponer(cliente: TestClient) -> None:
    """Grupo correcto y sin envases próximos → informa de que no hay nada que reponer."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=10)
    _producto(cliente, g, "Gasa", unidades=10, envases=2)
    _catalogo(cliente, {"gasa": "5"})
    r = cliente.get("/compra-sugerida")
    assert r.status_code == 200
    assert "No hay nada que reponer" in _texto(r.text)
    assert _lineas(r.text) == []


def test_compra_01_paso2_preferido_aunque_haya_otro_mas_barato(cliente: TestClient) -> None:
    """REGN-006."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=50)
    _producto(cliente, g, "Barata")
    caro = _producto(cliente, g, "Preferida")
    _preferido(cliente, g, caro)
    _catalogo(cliente, {"barata": "1", "preferida": "9"})
    t = _lineas(cliente.get("/compra-sugerida").text)
    assert len(t) == 1 and "Preferida" in t[0] and "9,00 €" in t[0] and "Stock bajo" in t[0]


def test_compra_01_paso3_envase_proximo_entra_aunque_el_grupo_no_este_bajo(
    cliente: TestClient,
) -> None:
    """REGN-012, CU-005: 30 días entra; 31 días y ya caducado no."""
    _proveedor(cliente)
    g = _grupo(cliente, "Cremas", minimo=1)
    _producto(cliente, g, "A treinta", envases=3, caduca=date(2026, 12, 25))
    _producto(cliente, g, "A treinta y uno", envases=3, caduca=date(2026, 12, 26))
    _producto(cliente, g, "Caducada", envases=3, caduca=date(2026, 11, 20))
    _catalogo(cliente, {"a treinta": "4", "a treinta y uno": "4", "caducada": "4"})
    t = _lineas(cliente.get("/compra-sugerida").text)
    assert len(t) == 1 and "A treinta" in t[0] and "Caducidad próxima" in t[0]
    assert "A treinta y uno" not in t[0]


def test_compra_01_paso4_preferido_sin_precio_se_sustituye(cliente: TestClient) -> None:
    """REGN-006, REGN-018: propone el más barato e indica que el preferido no está disponible."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=50)
    pref = _producto(cliente, g, "Preferida")
    _producto(cliente, g, "Cara")
    _producto(cliente, g, "Barata")
    _preferido(cliente, g, pref)
    _catalogo(cliente, {"cara": "8", "barata": "3"})
    t = _lineas(cliente.get("/compra-sugerida").text)
    assert len(t) == 1 and "Barata" in t[0]
    assert "Preferida, el producto preferido, no está disponible" in t[0]


def test_compra_01_paso4_proveedor_caido_deja_el_producto_sin_precio(
    cliente: TestClient,
) -> None:
    """REGN-018: ninguna página responde → grupo en «No disponibles para la compra»."""
    _proveedor(cliente, "Caido")
    g = _grupo(cliente, "Gasas", minimo=50)
    _producto(cliente, g, "Gasa")
    _catalogo(cliente, {"gasa": "3"}, caidos={"caido"})
    t = _texto(cliente.get("/compra-sugerida").text)
    assert "No disponibles para la compra" in t and "Gasas" in t
    assert "ninguno de los productos a reponer está disponible" in t


def test_compra_01_paso4_proveedor_sin_url_no_se_consulta(cliente: TestClient) -> None:
    """CU-009 precondición: solo proveedores con URL."""
    _proveedor(cliente, url=None)
    g = _grupo(cliente, "Gasas", minimo=50)
    _producto(cliente, g, "Gasa")
    _catalogo(cliente, {"gasa": "3"})
    assert _lineas(cliente.get("/compra-sugerida").text) == []


def test_compra_01_paso5_sin_preferido_el_mas_economico_entre_proveedores(
    cliente: TestClient,
) -> None:
    """ADR-006: el catálogo manda; precio mínimo entre proveedores."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=50)
    _producto(cliente, g, "Cara")
    _producto(cliente, g, "Barata")
    _catalogo(cliente, {"cara": "8", "barata": "3"})
    t = _lineas(cliente.get("/compra-sugerida").text)
    assert len(t) == 1 and "Barata" in t[0] and "3,00 €" in t[0]


def test_compra_01_paso6_cantidad_para_superar_el_minimo(cliente: TestClient) -> None:
    """Existencias 10 (1 envase de 10), mínimo 30 → 3 envases (40 ud > 30)."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=30)
    _producto(cliente, g, "Gasa", unidades=10, envases=1)
    _catalogo(cliente, {"gasa": "7"})
    html = cliente.get("/compra-sugerida").text
    assert re.search(r'data-campo="envases"[^>]*value="3"', html)


def test_compra_01_paso7_desde_una_alerta_parte_de_sus_productos(cliente: TestClient) -> None:
    """CU-009 «Inicio desde una alerta»: ?grupo= y ?producto=."""
    _proveedor(cliente)
    g1 = _grupo(cliente, "Gasas", minimo=50)
    g2 = _grupo(cliente, "Vendas", minimo=50)
    _producto(cliente, g1, "Gasa")
    _producto(cliente, g2, "Venda")
    p3 = _producto(cliente, g2, "Crema", envases=1, caduca=date(2026, 12, 1))
    _catalogo(cliente, {"gasa": "3", "venda": "3", "crema": "5"})
    assert len(_lineas(cliente.get("/compra-sugerida").text)) == 3
    solo_g1 = _lineas(cliente.get(f"/compra-sugerida?grupo={g1}").text)
    assert len(solo_g1) == 1 and "Gasa" in solo_g1[0]
    solo_p3 = _lineas(cliente.get(f"/compra-sugerida?producto={p3}").text)
    assert len(solo_p3) == 1 and "Crema" in solo_p3[0] and "Caducidad próxima" in solo_p3[0]


def test_compra_01_paso8_generar_la_sugerencia_no_registra_nada(cliente: TestClient) -> None:
    """REGN-008: la base de datos queda exactamente igual."""
    _proveedor(cliente)
    g = _grupo(cliente, "Gasas", minimo=50)
    _producto(cliente, g, "Gasa", envases=1)
    _catalogo(cliente, {"gasa": "3"})

    def contar() -> tuple[int, ...]:
        with _sesion(cliente) as s:
            return tuple(
                int(s.scalar(select(func.count()).select_from(m)) or 0)
                for m in (Producto, Lote, Envase, Proveedor, GrupoFuncional)
            )

    antes = contar()
    assert cliente.get("/compra-sugerida").status_code == 200
    assert contar() == antes
    assert "no se registra ningún pedido" in _texto(cliente.get("/compra-sugerida").text)

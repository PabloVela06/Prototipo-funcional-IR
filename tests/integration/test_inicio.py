"""inicio-01 (CU-005, CU-006, CU-007, CU-004, CU-009, CU-001, RQF-012): pantalla 01 · Inicio.
Hoy = 25/11/2026 (fixture `reloj`)."""

import re
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import grupos as repo_grupos
from app.db.models import Alerta, AlertaStock, Envase, GrupoFuncional, Lote, Producto
from app.domain.inicio import PedidoPendiente
from app.domain.stock import EstadoEnvase
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo
from tests.integration.test_perfil import VALIDO


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _producto(
    cliente: TestClient, nombre: str, unidades: int = 1, minimo: int | None = None
) -> int:
    grupo = nombre if minimo is not None else f"G {nombre}"
    crear_grupo(cliente, grupo)
    gid = id_grupo(cliente, grupo)
    if minimo is not None:
        with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
            repo_grupos.fijar_stock_minimo(s, s.get(GrupoFuncional, gid), minimo)
    alta(cliente, nombre=nombre, marca="M", grupo=str(gid), unidades=str(unidades), validez="6")
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == nombre)))


def _lote(
    cliente: TestClient, producto: int, numero: str, caducidad: date, apertura: date | None = None
) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        lote = Lote(
            numero=numero,
            caducidad=caducidad,
            fecha_recepcion=date(2026, 1, 1),
            producto_id=producto,
            envases=[Envase(estado=EstadoEnvase.EN_STOCK, fecha_apertura=apertura)],
        )
        s.add(lote)
        s.commit()
        return int(lote.envases[0].id)


def _escenario(cliente: TestClient) -> dict[str, int]:
    """1 caducado (Povidona), 3 próximos (3, 13 y 29 días) y 1 grupo con stock bajo (Bisturí)."""
    ids = {}
    povidona = _producto(cliente, "Povidona yodada 125 ml")
    ids["povidona"] = _lote(cliente, povidona, "L223", date(2026, 11, 5))
    ids["p_povidona"] = povidona
    gasa = _producto(cliente, "Gasa estéril 10x10")
    _lote(cliente, gasa, "G88", date(2026, 11, 28))
    vaselina = _producto(cliente, "Vaselina filante 100 g")
    _lote(cliente, vaselina, "V12", date(2026, 12, 8))
    clorhexidina = _producto(cliente, "Clorhexidina 2 % 250 ml")
    _lote(
        cliente, clorhexidina, "L301", date(2027, 6, 1), apertura=date(2026, 11, 1)
    )  # límite 01/05/2027
    ids["g_gasa"] = id_grupo(cliente, "G Gasa estéril 10x10")
    bisturi = _producto(cliente, "Hojas de bisturí nº 15", unidades=50, minimo=100)
    _lote(cliente, bisturi, "B1", date(2030, 1, 1))
    return ids


def _indicadores(html: str) -> dict[str, str]:
    return {
        k: _texto(v)
        for k, v in re.findall(
            r'data-indicador="([a-z-]+)">\s*<p class="indicador__titulo">.*?</p>\s*'
            r'<p class="indicador__valor">(.*?)</p>',
            html,
            re.S,
        )
    }


def test_inicio_01_paso1_cuatro_indicadores(cliente: TestClient) -> None:
    """Datos de prueba: 1 caducado, 1 próximo (Gasa a 3 días), 1 grupo bajo; 0 pedidos."""
    _escenario(cliente)
    r = cliente.get("/")
    assert r.status_code == 200
    t = _texto(r.text)
    for titulo in (
        "Envases caducados",
        "Envases que caducan en 30 días",
        "Grupos con stock bajo",
        "Pedidos pendientes de recibir",
    ):
        assert titulo in t
    assert _indicadores(r.text) == {
        "caducados": "1",
        "proximos": "2",
        "stock-bajo": "1",
        "pedidos": "0",
    }
    assert "25/11/2026" in t


def test_inicio_01_paso1_sin_datos_todo_a_cero(cliente: TestClient) -> None:
    r = cliente.get("/")
    assert _indicadores(r.text) == {
        "caducados": "0",
        "proximos": "0",
        "stock-bajo": "0",
        "pedidos": "0",
    }
    assert "No hay alertas" in _texto(r.text)


def test_inicio_01_paso2_lista_de_alertas(cliente: TestClient) -> None:
    """Etiqueta, producto o grupo, lote y fecha límite, o unidades frente al mínimo; orden por
    urgencia y grupos al final."""
    _escenario(cliente)
    html = cliente.get("/").text
    filas = [
        _texto(f)
        for f in re.findall(r'<div class="alerta">(.*?)<div class="alerta__accion">', html, re.S)
    ]
    assert filas == [
        "Caducado Povidona yodada 125 ml Lote L223 · fecha límite de uso 05/11/2026",
        "3 días Gasa estéril 10x10 Lote G88 · fecha límite de uso 28/11/2026",
        "13 días Vaselina filante 100 g Lote V12 · fecha límite de uso 08/12/2026",
        "Stock bajo Grupo Hojas de bisturí nº 15 50 de 100 unidades mínimas",
    ]


def test_inicio_01_paso2_envase_abierto_indica_la_apertura(cliente: TestClient) -> None:
    p = _producto(cliente, "Clorhexidina 2 % 250 ml")
    _lote(cliente, p, "L301", date(2027, 6, 1), apertura=date(2026, 5, 14))
    t = _texto(cliente.get("/").text)
    assert "Lote L301 · abierto el 14/05/2026 · fecha límite 14/11/2026" in t


def test_inicio_01_paso3_acciones_de_cada_alerta(cliente: TestClient) -> None:
    ids = _escenario(cliente)
    html = cliente.get("/").text
    assert html.count("Retirar envase</a>") == 1
    assert f'href="/productos/{ids["p_povidona"]}?retirar={ids["povidona"]}"' in html
    assert html.count("Sugerir compra</a>") == 3
    assert f'href="/compra-sugerida?grupo={ids["g_gasa"]}"' in html
    assert 'href="/compra-sugerida"' in html  # «Generar compra sugerida»
    # El enlace de retirada abre el diálogo de CU-004 (ficha con el envase preseleccionado).
    ficha = cliente.get(f"/productos/{ids['p_povidona']}?retirar={ids['povidona']}")
    assert ficha.status_code == 200 and "Retirar envase" in ficha.text


def test_inicio_01_paso3_envase_retirado_deja_de_alertar(cliente: TestClient) -> None:
    ids = _escenario(cliente)
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        e = s.get(Envase, ids["povidona"])
        e.estado = EstadoEnvase.FUERA_DE_STOCK
        s.commit()
    r = cliente.get("/")
    assert _indicadores(r.text)["caducados"] == "0"
    assert "Povidona" not in r.text


def test_inicio_01_paso4_pedidos_pendientes(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Proveedor, fecha de realización, líneas e importe, con «Registrar entrada» (CU-001)."""
    pedido = PedidoPendiente(
        42, "P-0042", "Fresco Podología", date(2026, 11, 10), 3, Decimal("100.30")
    )
    monkeypatch.setattr(
        "app.db.pedidos.pendientes_de_recibir", lambda sesion: [pedido], raising=True
    )
    r = cliente.get("/")
    t = _texto(r.text)
    assert "P-0042 · Fresco Podología" in t
    assert "Realizado el 10/11/2026 · 3 líneas · 100,30 €" in t
    assert 'href="/entradas/nueva?pedido=42"' in r.text
    assert "Registrar entrada" in t
    assert _indicadores(r.text)["pedidos"] == "1"


def test_inicio_01_paso4_sin_pedidos_se_indica(cliente: TestClient) -> None:
    assert "No hay pedidos pendientes de recibir" in cliente.get("/").text


def test_inicio_01_paso5_avisos_por_correo(cliente: TestClient) -> None:
    """Dirección del perfil, plazos 30, 15, 3 y 0 días y último envío."""
    cliente.post("/perfil", data=VALIDO, follow_redirects=True)
    p = _producto(cliente, "Gasa")
    envase = _lote(cliente, p, "G1", date(2026, 11, 28))
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        s.add(
            Alerta(
                envase_id=envase,
                umbral=3,
                producto="Gasa",
                lote="G1",
                fecha_limite=date(2026, 11, 28),
                dias_restantes=3,
                fecha_creacion=date(2026, 11, 24),
                fecha_envio=date(2026, 11, 24),
            )
        )
        s.commit()
    t = _texto(cliente.get("/").text)
    assert "Avisos por correo" in t
    assert VALIDO["correo"] in t
    assert "30, 15, 3 y 0 días" in t
    assert "Último envío: ayer a las 08:00" in t


def test_inicio_01_paso5_ultimo_envio_toma_el_mas_reciente(cliente: TestClient) -> None:
    crear_grupo(cliente, "G")
    g = id_grupo(cliente, "G")
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        s.add(
            AlertaStock(
                grupo_id=g,
                grupo="G",
                existencias=1,
                stock_minimo=5,
                fecha_creacion=date(2026, 11, 25),
                fecha_envio=date(2026, 11, 25),
            )
        )
        s.commit()
    assert "Último envío: hoy a las 08:00" in _texto(cliente.get("/").text)


def test_inicio_01_paso5_sin_envios_ni_perfil(cliente: TestClient) -> None:
    t = _texto(cliente.get("/").text)
    assert "Aún no se ha enviado ningún aviso" in t
    assert "Perfil" in t and "30, 15, 3 y 0 días" in t

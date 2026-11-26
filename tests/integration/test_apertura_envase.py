"""env-01 (CU-003, REGN-001, REGN-013): abrir un envase desde la ficha. Hoy = 25/11/2026."""

from datetime import date

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Envase, Producto
from app.domain.stock import EstadoEnvase
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo
from tests.integration.test_ficha_producto import (
    _cambiar,
    _envases,
    _filas_envase,
    _lote,
    _texto,
)


def _producto(cliente: TestClient, validez: str = "6") -> int:
    crear_grupo(cliente, "Antiséptico")
    alta(
        cliente,
        nombre="Clorhexidina",
        marca="Cristalmina",
        grupo=str(id_grupo(cliente, "Antiséptico")),
        unidades="1",
        validez=validez,
        temperatura="25",
    )
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == "Clorhexidina")))


def _abrir(cliente: TestClient, p: int, e: int, **form: str) -> httpx.Response:
    return cliente.post(f"/productos/{p}/envases/{e}/abrir", data=form, follow_redirects=True)


def _apertura(cliente: TestClient, envase: int) -> date | None:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return s.get(Envase, envase).fecha_apertura  # type: ignore[union-attr,no-any-return]


def test_env_01_paso1_apertura_con_validez(cliente: TestClient) -> None:
    """Validez 6 meses, lote 31/12/2027, envase abierto el 01/11/2026 → límite 01/05/2027."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    r = _abrir(cliente, p, e, apertura="01/11/2026")
    assert r.status_code == 200
    assert _filas_envase(r.text)[0][:4] == ["Envase 1", "En stock", "01/11/2026", "01/05/2027"]


def test_env_01_paso2_gana_la_caducidad_del_lote(cliente: TestClient) -> None:
    """Lote que caduca el 15/02/2027, abierto el 01/11/2026 → límite 15/02/2027."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 15), date(2026, 3, 6), 1))
    r = _abrir(cliente, p, e, apertura="01/11/2026")
    assert _filas_envase(r.text)[0][2:4] == ["01/11/2026", "15/02/2027"]


def test_env_01_paso3_sin_validez(cliente: TestClient) -> None:
    """Producto sin validez tras apertura → el límite sigue siendo la caducidad del lote."""
    p = _producto(cliente, validez="")
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    r = _abrir(cliente, p, e, apertura="01/11/2026")
    assert _filas_envase(r.text)[0][2:4] == ["01/11/2026", "31/12/2027"]
    assert _apertura(cliente, e) == date(2026, 11, 1)


def test_env_01_paso4_fecha_por_defecto_hoy(cliente: TestClient) -> None:
    """El diálogo propone la fecha de hoy (25/11/2026) y menciona el envase y su lote."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 3)
    e3 = _envases(cliente, lote)[2]
    html = cliente.get(f"/productos/{p}?abrir={e3}").text
    assert 'name="apertura"' in html and 'value="25/11/2026"' in html
    assert 'data-abierto="true"' in html
    t = _texto(html)
    assert "Lote L301 · Envase 3 · caduca el 28/02/2027" in t
    assert "validez tras apertura (6 meses)" in t


def test_env_01_paso4_fecha_futura_rechazada(cliente: TestClient) -> None:
    """Fecha posterior a hoy → 422, se pide corregirla y el envase sigue sin abrir."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    r = cliente.post(f"/productos/{p}/envases/{e}/abrir", data={"apertura": "26/11/2026"})
    assert r.status_code == 422
    assert "no puede ser posterior a hoy" in _texto(r.text)
    assert 'value="26/11/2026"' in r.text
    assert _apertura(cliente, e) is None


def test_env_01_paso4_fecha_invalida(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    r = cliente.post(f"/productos/{p}/envases/{e}/abrir", data={"apertura": "ayer"})
    assert r.status_code == 422
    assert "Indica la fecha de apertura (dd/mm/aaaa)" in _texto(r.text)
    assert _apertura(cliente, e) is None


def test_env_01_paso5_otro_abierto_advierte_y_confirma(cliente: TestClient) -> None:
    """REGN-013: con otro envase abierto del mismo producto el diálogo avisa; sin confirmar no se
    abre; confirmando se abre."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 2)
    primero, segundo = _envases(cliente, lote)
    _cambiar(cliente, primero, fecha_apertura=date(2026, 10, 1))
    aviso = "ya hay otro envase abierto de este producto"
    assert aviso in _texto(cliente.get(f"/productos/{p}?abrir={segundo}").text)
    r = cliente.post(f"/productos/{p}/envases/{segundo}/abrir", data={"apertura": "25/11/2026"})
    assert r.status_code == 200
    assert aviso in _texto(r.text)
    assert _apertura(cliente, segundo) is None
    r = _abrir(cliente, p, segundo, apertura="25/11/2026", confirmar="1")
    assert r.status_code == 200
    assert _apertura(cliente, segundo) == date(2026, 11, 25)


def test_env_01_sin_otro_abierto_no_hay_aviso(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    assert "otro envase abierto" not in cliente.get(f"/productos/{p}?abrir={e}").text


def test_env_01_paso6_abierto_no_ofrece_abrir(cliente: TestClient) -> None:
    """Un envase abierto (o fuera de stock) no ofrece «Abrir»; uno sin abrir sí."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 3)
    abierto, fuera, libre = _envases(cliente, lote)
    _cambiar(cliente, abierto, fecha_apertura=date(2026, 10, 1))
    _cambiar(cliente, fuera, estado=EstadoEnvase.FUERA_DE_STOCK)
    html = cliente.get(f"/productos/{p}").text
    assert f'href="/productos/{p}?abrir={libre}"' in html
    assert f"abrir={abierto}" not in html
    assert f"abrir={fuera}" not in html


def test_env_01_abrir_envase_ya_abierto_409(cliente: TestClient) -> None:
    """Abrir un envase ya abierto o fuera de stock da 409; ajeno o inexistente, 404."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 2)
    abierto, fuera = _envases(cliente, lote)
    _cambiar(cliente, abierto, fecha_apertura=date(2026, 10, 1))
    _cambiar(cliente, fuera, estado=EstadoEnvase.FUERA_DE_STOCK)
    for e in (abierto, fuera):
        r = cliente.post(f"/productos/{p}/envases/{e}/abrir", data={"apertura": "25/11/2026"})
        assert r.status_code == 409
    assert _apertura(cliente, abierto) == date(2026, 10, 1)
    assert cliente.post(f"/productos/{p}/envases/9999/abrir", data={}).status_code == 404
    assert cliente.post(f"/productos/9999/envases/{abierto}/abrir", data={}).status_code == 404
    assert cliente.get(f"/productos/{p}?abrir=9999").status_code == 200  # se ignora


def test_env_01_paso7_ficha_muestra_nueva_fecha_limite(cliente: TestClient) -> None:
    """Tras abrir, la ficha da el aviso con la nueva fecha límite y la fila la muestra."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 12, 31), date(2026, 3, 6), 1))
    r = _abrir(cliente, p, e, apertura="25/11/2026")
    assert "Envase abierto" in _texto(r.text)
    assert "fecha límite de uso 25/05/2027" in _texto(r.text)
    assert _filas_envase(r.text)[0][3].startswith("25/05/2027")
    assert "abrir=" not in r.text

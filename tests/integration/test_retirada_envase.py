"""env-02 (CU-004, REGN-004, REGN-005, REGN-010): retirar un envase desde la ficha.
Hoy = 25/11/2026."""

from datetime import date

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Envase, Producto
from app.domain.stock import EstadoEnvase, MotivoRetirada
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo
from tests.integration.test_ficha_producto import _cambiar, _envases, _filas_envase, _lote, _texto


def _producto(cliente: TestClient, unidades: str = "100") -> int:
    crear_grupo(cliente, "Antiséptico")
    alta(
        cliente,
        nombre="Clorhexidina",
        marca="Cristalmina",
        grupo=str(id_grupo(cliente, "Antiséptico")),
        unidades=unidades,
        validez="6",
        temperatura="25",
    )
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == "Clorhexidina")))


def _retirar(cliente: TestClient, p: int, e: int, **form: str) -> httpx.Response:
    return cliente.post(f"/productos/{p}/envases/{e}/retirar", data=form, follow_redirects=True)


def _envase(cliente: TestClient, e: int) -> Envase:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        envase = s.get(Envase, e)
        s.expunge(envase)
        return envase  # type: ignore[no-any-return]


def test_env_02_paso1_retirar_agotado(cliente: TestClient) -> None:
    """Envase de 100 u. de un producto con 300 → fuera de stock con fecha y motivo; quedan 200."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 3)
    e1 = _envases(cliente, lote)[0]
    assert "Existencias 300 u. (3 envases)" in _texto(cliente.get(f"/productos/{p}").text)
    r = _retirar(cliente, p, e1, motivo="agotado", retirada="25/11/2026")
    assert r.status_code == 200
    t = _texto(r.text)
    assert "Existencias 200 u. (2 envases)" in t
    assert "Retirada registrada" in t
    e = _envase(cliente, e1)
    assert e.estado == EstadoEnvase.FUERA_DE_STOCK
    assert e.motivo_retirada == MotivoRetirada.AGOTADO
    assert e.fecha_retirada == date(2026, 11, 25)


def test_env_02_paso2_motivos_exactos_y_fecha_hoy(cliente: TestClient) -> None:
    """El diálogo ofrece exactamente los tres motivos y propone hoy."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 1))
    html = cliente.get(f"/productos/{p}?retirar={e}").text
    assert 'data-abierto="true"' in html
    assert 'name="retirada"' in html and 'value="25/11/2026"' in html
    opciones = html.split('name="motivo"')[1].split("</select>")[0]
    assert opciones.count("<option") == 4  # vacía + 3
    for m in ("agotado", "caducado", "deterioro"):
        assert f'value="{m}"' in opciones
    assert "Lote L1 · Envase 1 · límite de uso 28/02/2027" in _texto(html)


def test_env_02_paso2_datos_incorrectos(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 1))
    casos = [
        ({"motivo": "", "retirada": "25/11/2026"}, "Indica el motivo de la retirada"),
        ({"motivo": "perdido", "retirada": "25/11/2026"}, "Indica el motivo de la retirada"),
        ({"motivo": "agotado", "retirada": "ayer"}, "Indica la fecha de retirada (dd/mm/aaaa)"),
        ({"motivo": "agotado", "retirada": "26/11/2026"}, "no puede ser posterior a hoy"),
    ]
    for form, mensaje in casos:
        r = cliente.post(f"/productos/{p}/envases/{e}/retirar", data=form)
        assert r.status_code == 422
        assert mensaje in _texto(r.text)
        assert _envase(cliente, e).estado == EstadoEnvase.EN_STOCK


def test_env_02_paso3_deterioro_con_limite_pasado_propone_caducado(cliente: TestClient) -> None:
    """Límite 14/11/2026 y motivo deterioro → advierte y propone caducado; no registra hasta
    confirmar."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L301", date(2026, 11, 14), date(2026, 3, 6), 1))
    r = cliente.post(
        f"/productos/{p}/envases/{e}/retirar",
        data={"motivo": "deterioro", "retirada": "25/11/2026"},
    )
    assert r.status_code == 200
    assert "ha caducado" in _texto(r.text) and "«caducado»" in _texto(r.text)
    assert '<option value="caducado" selected>' in r.text
    assert 'name="confirmar" value="1"' in r.text
    assert _envase(cliente, e).estado == EstadoEnvase.EN_STOCK
    # Acepta la propuesta
    _retirar(cliente, p, e, motivo="caducado", retirada="25/11/2026", confirmar="1")
    assert _envase(cliente, e).motivo_retirada == MotivoRetirada.CADUCADO


def test_env_02_paso3_mantener_deterioro_tras_el_aviso(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2026, 11, 14), date(2026, 3, 6), 1))
    _retirar(cliente, p, e, motivo="deterioro", retirada="25/11/2026", confirmar="1")
    assert _envase(cliente, e).motivo_retirada == MotivoRetirada.DETERIORO


def test_env_02_paso3_limite_vigente_sin_aviso(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 1))
    r = _retirar(cliente, p, e, motivo="deterioro", retirada="25/11/2026")
    assert "ha caducado" not in _texto(r.text)
    assert _envase(cliente, e).motivo_retirada == MotivoRetirada.DETERIORO


def test_env_02_paso4_no_confirmar_no_registra(cliente: TestClient) -> None:
    """Abrir el diálogo (GET) no cambia nada y «Cancelar» vuelve a la ficha."""
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 1))
    html = cliente.get(f"/productos/{p}?retirar={e}").text
    assert f'<a class="boton boton--secundario" href="/productos/{p}">Cancelar</a>' in html
    cliente.get(f"/productos/{p}")
    envase = _envase(cliente, e)
    assert envase.estado == EstadoEnvase.EN_STOCK
    assert envase.motivo_retirada is None and envase.fecha_retirada is None


def test_env_02_paso5_fuera_de_stock_sin_retirar_ni_existencias(cliente: TestClient) -> None:
    p = _producto(cliente)
    lote = _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 2)
    fuera, activo = _envases(cliente, lote)
    _retirar(cliente, p, fuera, motivo="agotado", retirada="20/11/2026")
    html = cliente.get(f"/productos/{p}").text
    assert f"retirar={fuera}" not in html
    assert f"retirar={activo}" in html
    assert _filas_envase(html)[0][1] == "Fuera de stock"
    assert _filas_envase(html)[0][4] == "20/11/2026 · agotado"
    assert "Existencias 100 u. (1 envase)" in _texto(html)
    assert 'data-abierto="true"' not in cliente.get(f"/productos/{p}?retirar={fuera}").text


def test_env_02_retirar_fuera_de_stock_409(cliente: TestClient) -> None:
    p = _producto(cliente)
    (e,) = _envases(cliente, _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 1))
    _retirar(cliente, p, e, motivo="agotado", retirada="25/11/2026")
    r = cliente.post(
        f"/productos/{p}/envases/{e}/retirar", data={"motivo": "agotado", "retirada": "25/11/2026"}
    )
    assert r.status_code == 409


def test_env_02_retirar_envase_inexistente_404(cliente: TestClient) -> None:
    p = _producto(cliente)
    r = cliente.post(f"/productos/{p}/envases/999/retirar", data={"motivo": "agotado"})
    assert r.status_code == 404


def test_env_02_paso6_retirar_en_cada_envase_en_stock(cliente: TestClient) -> None:
    """Cada envase en stock (abierto o no) ofrece «Retirar»."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L1", date(2027, 2, 28), date(2026, 3, 6), 2)
    abierto, libre = _envases(cliente, lote)
    _cambiar(cliente, abierto, fecha_apertura=date(2026, 10, 1))
    html = cliente.get(f"/productos/{p}").text
    assert f'href="/productos/{p}?retirar={abierto}"' in html
    assert f'href="/productos/{p}?retirar={libre}"' in html

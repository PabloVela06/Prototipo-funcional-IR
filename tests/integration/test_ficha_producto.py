"""inv-02 (CU-002 paso 4, REGN-001): pantalla 03 · Ficha de producto."""

import re
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Envase, Lote, Producto
from app.domain.stock import EstadoEnvase, MotivoRetirada
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo


def _texto(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def _producto(cliente: TestClient, validez: str = "6", temperatura: str = "25") -> int:
    crear_grupo(cliente, "Antiséptico")
    alta(
        cliente,
        nombre="Clorhexidina",
        marca="Cristalmina",
        grupo=str(id_grupo(cliente, "Antiséptico")),
        unidades="1",
        validez=validez,
        temperatura=temperatura,
    )
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == "Clorhexidina")))


def _lote(
    cliente: TestClient, producto: int, numero: str, caducidad: date, recepcion: date, n: int
) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        lote = Lote(
            numero=numero,
            caducidad=caducidad,
            fecha_recepcion=recepcion,
            producto_id=producto,
            envases=[Envase(estado=EstadoEnvase.EN_STOCK) for _ in range(n)],
        )
        s.add(lote)
        s.commit()
        return lote.id


def _envases(cliente: TestClient, lote: int) -> list[int]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return list(s.scalars(select(Envase.id).where(Envase.lote_id == lote).order_by(Envase.id)))


def _cambiar(cliente: TestClient, envase: int, **campos: object) -> None:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        e = s.get(Envase, envase)
        for k, v in campos.items():
            setattr(e, k, v)
        s.commit()


def _filas_envase(html: str) -> list[list[str]]:
    filas = re.findall(r'<tr class="fila-envase">(.*?)</tr>', html, re.S)
    return [[_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", f, re.S)] for f in filas]


def test_inv_02_paso1_datos_del_producto(cliente: TestClient) -> None:
    """Clorhexidina (Cristalmina, grupo Antiséptico, 1 ud/envase, validez 6, 25 °C) con 3 envases
    en stock → la ficha muestra marca, grupo, unidades, «3 u. (3 envases)», «6 meses», «25 °C»."""
    p = _producto(cliente)
    _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 3)
    r = cliente.get(f"/productos/{p}")
    assert r.status_code == 200
    t = _texto(r.text)
    assert "Clorhexidina" in t
    assert "Marca Cristalmina" in t
    assert "Grupo funcional Antiséptico" in t
    assert "Unidades por envase 1" in t
    assert "Existencias 3 u. (3 envases)" in t
    assert "Validez tras apertura 6 meses" in t
    assert "Temperatura máxima 25 °C" in t


def test_inv_02_paso1_sin_validez_ni_temperatura(cliente: TestClient) -> None:
    """Sin validez ni temperatura → «—» en ambos."""
    p = _producto(cliente, validez="", temperatura="")
    t = _texto(cliente.get(f"/productos/{p}").text)
    assert "Validez tras apertura —" in t
    assert "Temperatura máxima —" in t
    assert "Existencias 0 u. (0 envases)" in t


def test_inv_02_producto_inexistente_404(cliente: TestClient) -> None:
    """GET /productos/999 → 404."""
    assert cliente.get("/productos/999").status_code == 404


def test_inv_02_paso2_bloque_por_lote_con_sus_envases(cliente: TestClient) -> None:
    """Dos lotes (L301 con 2 envases, L188 con 1) → un bloque por lote con su caducidad y sus
    envases numerados."""
    p = _producto(cliente)
    _lote(cliente, p, "L188", date(2026, 9, 30), date(2026, 3, 1), 1)
    _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 2)
    html = cliente.get(f"/productos/{p}").text
    bloques = html.split('class="lote"')[1:]
    assert len(bloques) == 2
    t1, t2 = _texto(bloques[0]), _texto(bloques[1])
    assert "Lote L301" in t1 and "Caduca el 28/02/2027" in t1  # el más reciente primero
    assert "Envase 1" in t1 and "Envase 2" in t1 and "Envase 3" not in t1
    assert "Lote L188" in t2 and "Caduca el 30/09/2026" in t2 and "Envase 1" in t2


def test_inv_02_paso2_envase_abierto_y_fecha_limite(cliente: TestClient) -> None:
    """Envase abierto 30/06/2026 (validez 6 meses, lote que caduca 28/02/2027) → apertura
    30/06/2026 y límite 30/12/2026 (REGN-001); el envase sin abrir → «—» y límite = caducidad."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 2)
    abierto, _ = _envases(cliente, lote)
    _cambiar(cliente, abierto, fecha_apertura=date(2026, 6, 30))
    f1, f2 = _filas_envase(cliente.get(f"/productos/{p}").text)
    assert f1[:4] == ["Envase 1", "En stock", "30/06/2026", "30/12/2026"]
    assert f2[:4] == ["Envase 2", "En stock", "—", "28/02/2027"]


def test_inv_02_paso2_envase_retirado_muestra_fecha_y_motivo(cliente: TestClient) -> None:
    """Envase fuera de stock retirado el 13/05/2026 por agotado → «Fuera de stock» y
    «13/05/2026 · agotado»; el envase en stock → «—» en retirada."""
    p = _producto(cliente)
    lote = _lote(cliente, p, "L301", date(2027, 2, 28), date(2026, 3, 6), 2)
    retirado, _ = _envases(cliente, lote)
    _cambiar(
        cliente,
        retirado,
        estado=EstadoEnvase.FUERA_DE_STOCK,
        motivo_retirada=MotivoRetirada.AGOTADO,
        fecha_retirada=date(2026, 5, 13),
        fecha_apertura=date(2026, 3, 6),
    )
    html = cliente.get(f"/productos/{p}").text
    f1, f2 = _filas_envase(html)
    assert f1[1] == "Fuera de stock"
    assert f1[4] == "13/05/2026 · agotado"
    assert f2[4] == "—"
    assert "Existencias 1 u. (1 envase)" in _texto(html)


def test_inv_02_paso3_miga_vuelve_al_inventario(cliente: TestClient) -> None:
    """La miga tiene «Inventario» → /inventario y el grupo → /grupos/{id}; el inventario enlaza
    a la ficha."""
    p = _producto(cliente)
    grupo = id_grupo(cliente, "Antiséptico")
    html = cliente.get(f"/productos/{p}").text
    miga = html.split('aria-label="Miga de pan"')[1].split("</nav>")[0]
    assert 'href="/inventario">Inventario<' in miga
    assert f'href="/grupos/{grupo}">Antiséptico<' in miga
    assert f'href="/productos/{p}"' in cliente.get("/inventario").text

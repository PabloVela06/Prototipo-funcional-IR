"""alert-03 (CU-007, RQF-013, REGN-014, REGN-010): revisión diaria con avisos de stock bajo.
Hoy = 25/11/2026 (fixture `reloj`)."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import grupos as repo_grupos
from app.db.models import AlertaStock, Envase, GrupoFuncional, Lote, Producto
from app.domain.stock import EstadoEnvase
from app.jobs.revision_diaria import revisar
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo
from tests.integration.test_revision_diaria import DESTINO, HOY, _Buzon, _con_perfil, _sesion

LEJOS = date(2030, 1, 1)


def _grupo(cliente: TestClient, minimo: int | None, nombre: str = "Antiséptico") -> int:
    crear_grupo(cliente, nombre)
    gid = id_grupo(cliente, nombre)
    if minimo is not None:
        with _sesion(cliente) as s:
            grupo = s.get(GrupoFuncional, gid)
            assert grupo is not None
            repo_grupos.fijar_stock_minimo(s, grupo, minimo)
    return gid


def _producto(cliente: TestClient, nombre: str, gid: int, unidades: int) -> int:
    alta(cliente, nombre=nombre, marca="M", grupo=str(gid), unidades=str(unidades))
    with _sesion(cliente) as s:
        return int(s.scalar(select(Producto.id).where(Producto.nombre == nombre)))


def _envases(cliente: TestClient, producto: int, n: int) -> None:
    with _sesion(cliente) as s:
        s.add(
            Lote(
                numero="L",
                caducidad=LEJOS,
                fecha_recepcion=date(2026, 1, 1),
                producto_id=producto,
                envases=[Envase(estado=EstadoEnvase.EN_STOCK) for _ in range(n)],
            )
        )
        s.commit()


def _retirar_todo(cliente: TestClient) -> None:
    with _sesion(cliente) as s:
        for e in s.scalars(select(Envase)):
            e.estado = EstadoEnvase.FUERA_DE_STOCK
        s.commit()


def _revisar(cliente: TestClient, buzon: _Buzon):  # type: ignore[no-untyped-def]
    with _sesion(cliente) as s:
        return revisar(s, HOY, buzon)


def _alertas(cliente: TestClient) -> list[AlertaStock]:
    with _sesion(cliente) as s:
        return list(s.scalars(select(AlertaStock).order_by(AlertaStock.id)))


def _bajo(cliente: TestClient) -> _Buzon:
    """Grupo con mínimo 500 y 300 unidades (3 envases de 100)."""
    _con_perfil(cliente)
    gid = _grupo(cliente, 500)
    _envases(cliente, _producto(cliente, "Clorhexidina", gid, 100), 3)
    return _Buzon()


def test_alert_03_s1_alerta_y_correo(cliente: TestClient) -> None:
    buzon = _bajo(cliente)
    r = _revisar(cliente, buzon)
    assert (r.nuevas_stock, r.enviadas_stock) == (1, 1)
    (a,) = _alertas(cliente)
    assert (a.grupo, a.existencias, a.stock_minimo, a.fecha_envio) == ("Antiséptico", 300, 500, HOY)
    ((destino, asunto, cuerpo),) = buzon.enviados
    assert destino == DESTINO and "stock" in asunto.lower()
    assert "Antiséptico" in cuerpo and "300" in cuerpo and "500" in cuerpo


def test_alert_03_s2_repetir_no_avisa(cliente: TestClient) -> None:
    buzon = _bajo(cliente)
    _revisar(cliente, buzon)
    r = _revisar(cliente, buzon)
    assert (r.nuevas_stock, r.enviadas_stock) == (0, 0)
    assert len(_alertas(cliente)) == 1 and len(buzon.enviados) == 1


def test_alert_03_s2_fallo_de_correo_mantiene_y_reintenta(cliente: TestClient) -> None:
    _bajo(cliente)
    r = _revisar(cliente, _Buzon(falla=True))
    assert r.enviadas_stock == 0 and r.error
    (a,) = _alertas(cliente)
    assert a.fecha_envio is None
    buzon = _Buzon()
    r = _revisar(cliente, buzon)
    assert (r.nuevas_stock, r.enviadas_stock) == (0, 1) and len(buzon.enviados) == 1
    assert _alertas(cliente)[0].fecha_envio == HOY


def test_alert_03_s3_repone_y_vuelve_a_bajar_avisa_de_nuevo(cliente: TestClient) -> None:
    buzon = _bajo(cliente)
    _revisar(cliente, buzon)
    with _sesion(cliente) as s:
        pid = int(s.scalar(select(Producto.id)))
    _envases(cliente, pid, 3)  # 600 >= 500
    r = _revisar(cliente, buzon)
    assert r.nuevas_stock == 0 and len(buzon.enviados) == 1
    _retirar_todo(cliente)
    _envases(cliente, pid, 1)  # 100 < 500
    r = _revisar(cliente, buzon)
    assert (r.nuevas_stock, r.enviadas_stock) == (1, 1) and len(buzon.enviados) == 2
    assert [a.existencias for a in _alertas(cliente)] == [300, 100]


def test_alert_03_s4_minimo_0_o_sin_minimo_no_avisa(cliente: TestClient) -> None:
    _con_perfil(cliente)
    for nombre, minimo in (("Sin mínimo", None), ("Mínimo cero", 0)):
        gid = _grupo(cliente, minimo, nombre)
        _producto(cliente, f"P {nombre}", gid, 10)  # sin envases: 0 existencias
    buzon = _Buzon()
    r = _revisar(cliente, buzon)
    assert (r.nuevas_stock, r.enviadas_stock) == (0, 0)
    assert _alertas(cliente) == [] and buzon.enviados == []


def test_alert_03_s5_existencias_suma_de_todos_los_productos(cliente: TestClient) -> None:
    _con_perfil(cliente)
    gid = _grupo(cliente, 500)
    _envases(cliente, _producto(cliente, "Pequeño", gid, 100), 2)  # 200
    _envases(cliente, _producto(cliente, "Grande", gid, 250), 1)  # 250
    _revisar(cliente, _Buzon())
    (a,) = _alertas(cliente)
    assert a.existencias == 450  # 450 < 500

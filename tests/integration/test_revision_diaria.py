"""alert-01 (CU-005, RQF-012, RQNF-001, RINT-001) y alert-02 (CU-006, RQF-006, REGN-005):
revisión diaria con base de datos y correo. Hoy = 25/11/2026 (fixture `reloj`)."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import perfil as repo_perfil
from app.db.models import Alerta
from app.domain.perfil import DatosPerfil
from app.domain.stock import EstadoEnvase
from app.integrations.email import ErrorCorreo
from app.jobs.revision_diaria import revisar
from tests.integration.test_ficha_producto import _cambiar, _envases, _lote, _producto

HOY = date(2026, 11, 25)
DESTINO = "rafael@clinicadelpie.es"


class _Buzon:
    def __init__(self, falla: bool = False) -> None:
        self.enviados: list[tuple[str, str, str]] = []
        self.falla = falla

    def enviar(self, destinatario: str, asunto: str, cuerpo: str) -> None:
        if self.falla:
            raise ErrorCorreo("servidor caído")
        self.enviados.append((destinatario, asunto, cuerpo))


def _sesion(cliente: TestClient) -> Session:
    return cliente.app.state.sesiones()  # type: ignore[attr-defined,no-any-return]


def _con_perfil(cliente: TestClient) -> None:
    with _sesion(cliente) as s:
        repo_perfil.guardar(s, DatosPerfil(None, DESTINO, None, None, None))


def _envase_a(cliente: TestClient, dias: int, numero: str = "L1") -> int:
    p = _producto(cliente) if numero == "L1" else _producto_existente(cliente)
    lote = _lote(cliente, p, numero, HOY + timedelta(days=dias), date(2026, 1, 1), 1)
    return _envases(cliente, lote)[0]


def _producto_existente(cliente: TestClient) -> int:
    from app.db.models import Producto

    with _sesion(cliente) as s:
        return int(s.scalar(select(Producto.id)))


def _revisar(cliente: TestClient, buzon: _Buzon, hoy: date = HOY):  # type: ignore[no-untyped-def]
    with _sesion(cliente) as s:
        return revisar(s, hoy, buzon)


def _alertas(cliente: TestClient) -> list[Alerta]:
    with _sesion(cliente) as s:
        return list(s.scalars(select(Alerta).order_by(Alerta.id)))


def test_alert_01_s1_alerta_del_umbral_30(cliente: TestClient) -> None:
    """Paso 1: límite 25/12/2026 (30 días) → alerta del umbral 30 con sus datos."""
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    r = _revisar(cliente, _Buzon())
    assert r.nuevas == 1
    (a,) = _alertas(cliente)
    assert (a.umbral, a.producto, a.lote, a.fecha_limite, a.dias_restantes) == (
        30,
        "Clorhexidina",
        "L1",
        date(2026, 12, 25),
        30,
    )


def test_alert_01_s2_repetir_la_revision_no_repite_ni_envia(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    buzon = _Buzon()
    _revisar(cliente, buzon)
    _revisar(cliente, buzon)
    r = _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert (r.nuevas, r.enviadas) == (0, 0)
    assert len(_alertas(cliente)) == 1 and len(buzon.enviados) == 1


def test_alert_01_s3_umbrales_15_y_3_con_prioridad_alta(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    buzon = _Buzon()
    _revisar(cliente, buzon)
    _revisar(cliente, buzon, HOY + timedelta(days=15))  # quedan 15
    _revisar(cliente, buzon, HOY + timedelta(days=27))  # quedan 3
    assert [a.umbral for a in _alertas(cliente)] == [30, 15, 3]
    assert "[PRIORIDAD ALTA]" in buzon.enviados[-1][2]
    assert "[PRIORIDAD ALTA]" not in buzon.enviados[1][2]


def test_alert_01_s4_salto_de_umbrales_solo_el_mas_proximo(cliente: TestClient) -> None:
    """Paso 4: de más de 30 días a menos de 15 sin revisiones intermedias → solo la de 15."""
    _con_perfil(cliente)
    _envase_a(cliente, 40)
    _revisar(cliente, _Buzon(), HOY + timedelta(days=-5))  # 45 días: nada
    _revisar(cliente, _Buzon(), HOY + timedelta(days=30))  # quedan 10
    assert [a.umbral for a in _alertas(cliente)] == [15]


def test_alert_01_s5_sin_umbral_nuevo_no_hay_correo(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, 90)
    buzon = _Buzon()
    r = _revisar(cliente, buzon)
    assert (r.nuevas, r.enviadas) == (0, 0) and buzon.enviados == [] and _alertas(cliente) == []


def test_alert_01_s6_un_unico_correo_al_perfil_con_todas(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    _envase_a(cliente, 2, "L2")
    buzon = _Buzon()
    r = _revisar(cliente, buzon)
    assert (r.nuevas, r.enviadas) == (2, 2)
    ((destino, asunto, cuerpo),) = buzon.enviados
    assert destino == DESTINO and "2 alertas" in asunto
    assert "lote L1" in cuerpo and "lote L2" in cuerpo
    assert all(a.fecha_envio == HOY for a in _alertas(cliente))


def test_alert_01_s6_el_backend_file_deja_un_eml(cliente: TestClient, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from app.integrations.email import EnviadorArchivo

    _con_perfil(cliente)
    _envase_a(cliente, 30)
    with _sesion(cliente) as s:
        revisar(s, HOY, EnviadorArchivo(tmp_path / "salida"))
    (eml,) = (tmp_path / "salida").glob("*.eml")
    assert DESTINO in eml.read_text(encoding="utf-8")


def test_alert_01_s7_si_el_correo_falla_se_mantiene_y_se_reintenta(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    r = _revisar(cliente, _Buzon(falla=True))
    assert r.nuevas == 1 and r.enviadas == 0 and r.error
    (a,) = _alertas(cliente)
    assert a.fecha_envio is None  # sigue en el panel de Inicio como pendiente
    buzon = _Buzon()
    r = _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert (r.nuevas, r.enviadas) == (0, 1) and len(buzon.enviados) == 1
    assert _alertas(cliente)[0].fecha_envio == HOY + timedelta(days=1)


def test_alert_01_s8_envases_fuera_de_stock_no_generan_alertas(cliente: TestClient) -> None:
    _con_perfil(cliente)
    e = _envase_a(cliente, 30)
    _cambiar(cliente, e, estado=EstadoEnvase.FUERA_DE_STOCK)
    r = _revisar(cliente, _Buzon())
    assert r.nuevas == 0 and _alertas(cliente) == []


def test_alert_01_s8_pendiente_de_envase_retirado_no_se_envia(cliente: TestClient) -> None:
    _con_perfil(cliente)
    e = _envase_a(cliente, 30)
    _revisar(cliente, _Buzon(falla=True))
    _cambiar(cliente, e, estado=EstadoEnvase.FUERA_DE_STOCK)
    buzon = _Buzon()
    _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert buzon.enviados == []


def test_alert_01_s5_s7_reintento_solo_si_hay_pendiente(cliente: TestClient) -> None:
    """Decisión: tras un fallo, la siguiente revisión reenvía lo pendiente aunque no haya
    umbrales nuevos; la posterior, sin nada pendiente, no envía ningún correo."""
    _con_perfil(cliente)
    _envase_a(cliente, 30)
    _revisar(cliente, _Buzon(falla=True))
    buzon = _Buzon()
    r2 = _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert (r2.nuevas, r2.enviadas, len(buzon.enviados)) == (0, 1, 1)
    r3 = _revisar(cliente, buzon, HOY + timedelta(days=2))
    assert (r3.nuevas, r3.enviadas, len(buzon.enviados)) == (0, 0, 1)


def test_alert_02_s1_caducado_genera_alerta_umbral_0_y_correo(cliente: TestClient) -> None:
    """CU-006 paso 1: límite 24/11/2026, hoy 25/11 → caducado, incluido en el correo."""
    _con_perfil(cliente)
    _envase_a(cliente, -1)
    buzon = _Buzon()
    r = _revisar(cliente, buzon)
    assert (r.nuevas, r.enviadas) == (1, 1)
    (a,) = _alertas(cliente)
    assert (a.umbral, a.fecha_limite, a.dias_restantes) == (0, date(2026, 11, 24), -1)
    ((destino, _asunto, cuerpo),) = buzon.enviados
    assert destino == DESTINO and "[CADUCADO]" in cuerpo and "lote L1" in cuerpo


def test_alert_02_s2_el_caducado_sigue_en_stock(cliente: TestClient) -> None:
    """CU-006 paso 2 (REGN-004): la revisión no retira el envase."""
    from app.db import stock as repo_stock

    _con_perfil(cliente)
    e = _envase_a(cliente, -1)
    _revisar(cliente, _Buzon())
    with _sesion(cliente) as s:
        assert e in [x.id for x in repo_stock.envases_en_stock(s)]


def test_alert_02_s3_sin_caducados_nuevos_no_hay_correo(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, -1)
    _revisar(cliente, _Buzon())
    buzon = _Buzon()
    r = _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert (r.nuevas, r.enviadas) == (0, 0) and buzon.enviados == [] and len(_alertas(cliente)) == 1


def test_alert_02_s4_si_el_correo_falla_se_mantiene_y_se_reintenta(cliente: TestClient) -> None:
    _con_perfil(cliente)
    _envase_a(cliente, -1)
    r = _revisar(cliente, _Buzon(falla=True))
    assert r.nuevas == 1 and r.enviadas == 0 and r.error
    assert _alertas(cliente)[0].fecha_envio is None
    buzon = _Buzon()
    r = _revisar(cliente, buzon, HOY + timedelta(days=1))
    assert (r.nuevas, r.enviadas) == (0, 1) and "[CADUCADO]" in buzon.enviados[0][2]

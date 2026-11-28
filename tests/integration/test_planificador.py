"""alert-04 (RQNF-004, REST-004; CU-005): la revisión diaria se ejecuta sola.
Hoy = 25/11/2026 (fixture `reloj`)."""

import logging
from dataclasses import replace
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import config
from app.clock import RelojFijo
from app.db import perfil as repo_perfil
from app.db.models import Alerta
from app.domain.perfil import DatosPerfil
from app.jobs import planificador
from app.jobs.revision_diaria import main as main_revision
from app.jobs.revision_diaria import revisar
from app.main import crear_app
from tests.integration.test_revision_diaria import DESTINO, HOY, _Buzon, _envase_a, _sesion


def _cfg(cliente: TestClient) -> config.Config:
    return replace(cliente.app.state.config, alertas_hora=6)  # type: ignore[attr-defined,no-any-return]


def test_alert_04_s1_trabajo_programado_a_la_hora_configurada(cliente: TestClient) -> None:
    """RQNF-004: un trabajo cron diario a la hora de la configuración."""
    plan = planificador.crear_planificador(_cfg(cliente), RelojFijo(HOY))
    (trabajo,) = plan.get_jobs()
    campos = {c.name: str(c) for c in trabajo.trigger.fields}
    assert campos["hour"] == "6"
    assert campos["minute"] == "0"


def test_alert_04_s1_el_trabajo_ejecuta_la_revision(cliente: TestClient) -> None:
    """REST-004: sin intervención del usuario, se crean las alertas y se envía el correo."""
    with _sesion(cliente) as s:
        repo_perfil.guardar(s, DatosPerfil(None, DESTINO, None, None, None))
    _envase_a(cliente, 10)
    planificador.revision_programada(_cfg(cliente), RelojFijo(HOY))
    ficheros = list(cliente.app.state.config.outbox_dir.glob("*.eml"))  # type: ignore[attr-defined]
    assert len(ficheros) == 1
    with _sesion(cliente) as s:
        assert len(list(s.scalars(select(Alerta)))) == 1


def test_alert_04_s1_arranca_y_para_con_la_app(tmp_path) -> None:  # type: ignore[no-untyped-def]
    cfg = replace(
        config.cargar(),
        database_url=f"sqlite:///{tmp_path / 'p.db'}",
        outbox_dir=tmp_path / "o",
        planificador=True,
        datos_demo=False,
    )
    app = crear_app(cfg, RelojFijo(HOY))
    with TestClient(app):
        plan = app.state.planificador
        assert plan.running
    assert not plan.running
    app2 = crear_app(replace(cfg, planificador=False), RelojFijo(HOY))
    with TestClient(app2):
        assert app2.state.planificador is None


def test_alert_04_s1_un_fallo_no_mata_el_trabajo(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falla(cfg: config.Config, hoy: object) -> None:
        raise RuntimeError("bd bloqueada")

    monkeypatch.setattr(planificador, "ejecutar", falla)
    with caplog.at_level(logging.ERROR):
        planificador.revision_programada(_cfg(cliente), RelojFijo(HOY))
    assert "bd bloqueada" in caplog.text


def test_alert_04_s2_tras_apagado_solo_umbral_mas_proximo(cliente: TestClient) -> None:
    """CU-005: el equipo no revisó durante 25 días; avisa solo del umbral 15, no del 30."""
    buzon = _Buzon()
    with _sesion(cliente) as s:
        repo_perfil.guardar(s, DatosPerfil(None, DESTINO, None, None, None))
    _envase_a(cliente, 35)
    with _sesion(cliente) as s:
        assert revisar(s, HOY, buzon).nuevas == 0
    with _sesion(cliente) as s:
        assert revisar(s, HOY + timedelta(days=25), buzon).nuevas == 1
    with _sesion(cliente) as s:
        assert [a.umbral for a in s.scalars(select(Alerta))] == [15]
    assert len(buzon.enviados) == 1


def test_alert_04_s3_revision_manual_de_fecha_concreta(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg = cliente.app.state.config  # type: ignore[attr-defined]
    monkeypatch.setenv("DATABASE_URL", cfg.database_url)
    monkeypatch.setenv("OUTBOX_DIR", str(cfg.outbox_dir))
    monkeypatch.setattr("sys.argv", ["revision", "--fecha", "2026-12-20"])
    _envase_a(cliente, 10)  # caduca el 5/12/2026: el 20/12 está caducado
    main_revision()
    assert "nuevas=1" in capsys.readouterr().out
    with _sesion(cliente) as s:
        (alerta,) = s.scalars(select(Alerta))
        assert alerta.fecha_creacion.isoformat() == "2026-12-20"

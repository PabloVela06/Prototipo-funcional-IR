from collections.abc import Iterator
from dataclasses import replace
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import config
from app.clock import RelojFijo
from app.main import crear_app

HOY = date(2026, 11, 25)


@pytest.fixture
def reloj() -> RelojFijo:
    return RelojFijo(HOY)


@pytest.fixture
def cliente(tmp_path, reloj: RelojFijo) -> Iterator[TestClient]:  # type: ignore[no-untyped-def]
    cfg = replace(
        config.cargar(),
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        outbox_dir=tmp_path / "outbox",
        email_backend="file",
        planificador=False,
        datos_demo=False,
    )
    with TestClient(crear_app(cfg, reloj)) as c:
        yield c

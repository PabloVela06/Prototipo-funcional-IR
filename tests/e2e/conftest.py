"""E2E: levanta la app real en un puerto libre, con BD temporal y fecha fija (ADR-003)."""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

RAIZ = Path(__file__).resolve().parents[2]
FECHA_E2E = "2026-11-25"


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="session")
def app_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    datos = tmp_path_factory.mktemp("e2e")
    puerto = _puerto_libre()
    entorno = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{(datos / 'e2e.db').as_posix()}",
        "OUTBOX_DIR": str(datos / "outbox"),
        "EMAIL_BACKEND": "file",
        "FECHA_FIJA": FECHA_E2E,
        "DATOS_DEMO_AL_ARRANCAR": "0",  # los E2E crean sus propios datos sobre una BD vacía
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:crear_app", "--factory", "--port", str(puerto)],
        cwd=RAIZ,
        env=entorno,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    url = f"http://127.0.0.1:{puerto}"
    try:
        for _ in range(50):
            try:
                if httpx.get(f"{url}/salud", timeout=0.5).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.2)
        else:
            raise RuntimeError("La app no arrancó para los E2E")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="session")
def base_url(app_url: str) -> str:
    """pytest-playwright usa base_url para page.goto('/...')."""
    return app_url

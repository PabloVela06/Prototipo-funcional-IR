"""perfil-01 (RQF-012, REST-008, RINT-001): pantalla Perfil, guardado y recuadro de alertas."""

import re
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

CAMPOS = ("nombre", "correo", "telefono", "codigo_postal", "direccion")
VALIDO = {
    "nombre": "Rafael Velázquez",
    "correo": "rafael@clinicadelpie.es",
    "telefono": "956 123 456",
    "codigo_postal": "11001",
    "direccion": "Calle Ancha 1, Cádiz",
}


class _Pantalla(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.valores: dict[str, str] = {}
        self.invalidos: set[str] = set()
        self.acciones: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "form" and a.get("action"):
            self.acciones.append(str(a["action"]))
        if tag == "input" and a.get("name"):
            self.valores[str(a["name"])] = a.get("value") or ""
            if a.get("aria-invalid") == "true":
                self.invalidos.add(str(a["name"]))


def _leer(html: str) -> _Pantalla:
    p = _Pantalla()
    p.feed(html)
    return p


def _texto(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_perfil_01_muestra_los_cinco_campos(cliente: TestClient) -> None:
    """Paso 1: el formulario tiene nombre, correo, teléfono, código postal y dirección."""
    r = cliente.get("/perfil")
    assert r.status_code == 200
    p = _leer(r.text)
    assert set(p.valores) == set(CAMPOS)
    assert p.valores["nombre"] == "Rafael Velázquez"
    assert p.valores["correo"] == ""
    assert "/perfil" in p.acciones


def test_perfil_01_guardar_persiste_los_cinco_campos(cliente: TestClient) -> None:
    """Paso 1: al guardar se redirige, se avisa y los datos quedan al recargar."""
    r = cliente.post("/perfil", data=VALIDO, follow_redirects=False)
    assert r.status_code == 303
    r = cliente.get(r.headers["location"])
    assert "Cambios guardados" in r.text
    assert _leer(r.text).valores == VALIDO
    otra = cliente.post(
        "/perfil", data={**VALIDO, "telefono": "600 000 000"}, follow_redirects=True
    )
    assert _leer(otra.text).valores["telefono"] == "600 000 000"
    assert _leer(cliente.get("/perfil").text).valores["telefono"] == "600 000 000"


@pytest.mark.parametrize("correo", ["", "sin-arroba", "a@b", "a b@c.es"])
def test_perfil_01_correo_invalido_se_rechaza_y_se_marca(cliente: TestClient, correo: str) -> None:
    """Paso 2: 422, el campo correo marcado, lo escrito se conserva y nada se guarda."""
    cliente.post("/perfil", data=VALIDO)
    r = cliente.post("/perfil", data={**VALIDO, "correo": correo, "telefono": "111"})
    assert r.status_code == 422
    p = _leer(r.text)
    assert p.invalidos == {"correo"}
    assert p.valores["telefono"] == "111"
    guardado = _leer(cliente.get("/perfil").text).valores
    assert guardado["correo"] == VALIDO["correo"] and guardado["telefono"] == VALIDO["telefono"]


def test_perfil_01_recuadro_de_alertas(cliente: TestClient) -> None:
    """Paso 3 (RQF-012, REST-008): el recuadro explica los plazos de aviso."""
    texto = _texto(cliente.get("/perfil").text)
    assert (
        "Las alertas de caducidad llegan a este correo a 30, 15 y 3 días de la fecha límite de uso "
        "y el día en que se alcanza." in texto
    )

"""prov-01 (CU-012, CU-018, RQF-014, REST-003): proveedores, su ficha y su edición."""

import re
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Proveedor


class _Pantalla(HTMLParser):
    """Lee de /proveedores la lista, la ficha (elementos con data-campo), los campos inválidos y
    los nombres de campo de cada formulario."""

    def __init__(self) -> None:
        super().__init__()
        self.lista: list[dict[str, str | bool]] = []
        self.ficha: dict[str, str] = {}
        self.invalidos: set[str] = set()
        self.formularios: dict[str, set[str]] = {}
        self._enlace: dict[str, str | bool] | None = None
        self._campo: tuple[str, str] | None = None
        self._buffer: list[str] = []
        self._accion: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        clases = (a.get("class") or "").split()
        if a.get("aria-invalid") == "true" and a.get("id"):
            self.invalidos.add(str(a["id"]))
        if tag == "form" and a.get("action"):
            self._accion = str(a["action"])
            self.formularios[self._accion] = set()
        elif tag in ("input", "select") and self._accion and a.get("name"):
            self.formularios[self._accion].add(str(a["name"]))
        elif tag == "a" and "proveedor" in clases:
            self._enlace = {"texto": "", "actual": a.get("aria-current") == "true"}
        if a.get("data-campo"):
            self._campo = (str(a["data-campo"]), tag)
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._enlace is not None:
            self._enlace["texto"] = str(self._enlace["texto"]) + data
        if self._campo is not None:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self._accion = None
        elif tag == "a" and self._enlace is not None:
            self._enlace["texto"] = " ".join(str(self._enlace["texto"]).split())
            self.lista.append(self._enlace)
            self._enlace = None
        if self._campo is not None and tag == self._campo[1]:
            self.ficha[self._campo[0]] = " ".join("".join(self._buffer).split())
            self._campo = None


def _leer(html: str) -> _Pantalla:
    p = _Pantalla()
    p.feed(html)
    return p


def _aviso(html: str) -> str:
    m = re.search(r'role="status">(.*?)</div>', html, re.S)
    return " ".join(m.group(1).split()) if m else ""


def _alta(cliente: TestClient, **campos: str):  # type: ignore[no-untyped-def]
    datos = {
        "nombre": "Fresco S.L.",
        "correo": "pedidos@fresco.es",
        "telefono": "956 000 111",
        "url": "fresco.es",
        **campos,
    }
    return cliente.post("/proveedores", data=datos)


def _editar(cliente: TestClient, proveedor_id: int, **campos: str):  # type: ignore[no-untyped-def]
    datos = {
        "nombre": "Fresco S.L.",
        "correo": "pedidos@fresco.es",
        "telefono": "956 000 111",
        "url": "fresco.es",
        **campos,
    }
    return cliente.post(f"/proveedores/{proveedor_id}", data=datos)


def _proveedores(cliente: TestClient) -> list[Proveedor]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return list(s.scalars(select(Proveedor).order_by(Proveedor.id)))


def _id(cliente: TestClient, nombre: str) -> int:
    return next(p.id for p in _proveedores(cliente) if p.nombre == nombre)


def _nombres(html: str) -> list[str]:
    return [str(o["texto"]) for o in _leer(html).lista]


def test_prov_01_paso1_alta_aparece_en_la_lista_cu012(cliente: TestClient) -> None:
    """POST /proveedores con «Fresco S.L.», correo, teléfono y URL → 303; la lista lo muestra, queda
    seleccionado con su ficha (URL sin esquema) y sale el aviso «Proveedor registrado»."""
    r = _alta(cliente).history[0]
    assert r.status_code == 303
    pagina = cliente.get(r.headers["location"]).text
    assert _nombres(pagina) == ["Fresco S.L."]
    assert _leer(pagina).ficha == {
        "nombre": "Fresco S.L.",
        "correo": "pedidos@fresco.es",
        "telefono": "956 000 111",
        "url": "fresco.es",
    }
    assert "Proveedor registrado" in _aviso(pagina)
    assert _proveedores(cliente)[0].url == "https://fresco.es"  # se guarda con esquema
    assert 'href="https://fresco.es"' in pagina  # y la ficha la enlaza
    assert _aviso(cliente.get("/proveedores").text) == ""  # el aviso no persiste


def test_prov_01_paso2_sin_correo_ni_telefono_queda_en_blanco_cu012(
    cliente: TestClient,
) -> None:
    """Alta solo con nombre y URL → correo y teléfono guardados vacíos; la ficha muestra «—»."""
    r = _alta(cliente, correo="", telefono="")
    ficha = _leer(r.text).ficha
    assert (ficha["correo"], ficha["telefono"]) == ("—", "—")
    (p,) = _proveedores(cliente)
    assert (p.correo, p.telefono) == (None, None)


def test_prov_01_paso2_sin_url_avisa_que_no_entra_en_compras_cu012(
    cliente: TestClient,
) -> None:
    """Alta sin URL → se registra y el aviso dice «no podrá incluirse en las compras sugeridas»; con
    URL ese aviso no aparece."""
    r = _alta(cliente, nombre="Sin web", url="")
    assert r.status_code == 200
    assert "no podrá incluirse en las compras sugeridas" in _aviso(r.text)
    assert _leer(r.text).ficha["url"] == "—"
    assert _proveedores(cliente)[0].url is None
    con_url = _alta(cliente, nombre="Con web")
    assert "no podrá incluirse" not in _aviso(con_url.text)


def test_prov_01_paso3_los_formularios_no_piden_precios_rest003(cliente: TestClient) -> None:
    """Los formularios de alta y de edición solo tienen nombre, correo, teléfono y URL (ni pedido
    mínimo, ni gastos de envío, ni precios) y la pantalla incluye la nota de REST-003."""
    pagina = _alta(cliente).text
    pantalla = _leer(pagina)
    esperado = {"nombre", "correo", "telefono", "url"}
    assert pantalla.formularios == {
        "/proveedores": esperado,
        f"/proveedores/{_id(cliente, 'Fresco S.L.')}": esperado,
    }
    assert "se leen de la página web del proveedor" in pagina


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"nombre": " "}, "proveedor-nombre"),
        ({"correo": "sin-arroba"}, "proveedor-correo"),
        ({"correo": "a@b"}, "proveedor-correo"),
        ({"url": "no es una url"}, "proveedor-url"),
        ({"url": "ftp://x.es"}, "proveedor-url"),
        ({"url": "http://"}, "proveedor-url"),
        ({"url": "localhost"}, "proveedor-url"),
    ],
)
def test_prov_01_paso4_datos_incorrectos_no_registran_nada_cu012(
    cliente: TestClient, cambios: dict[str, str], campo: str
) -> None:
    """Un dato incorrecto → 422, solo ese campo del alta lleva aria-invalid, el diálogo vuelve
    abierto con lo escrito y no se registra ningún proveedor."""
    r = _alta(cliente, **cambios)
    assert r.status_code == 422
    marcados = {i for i in _leer(r.text).invalidos if i.startswith("proveedor-")}
    assert marcados == {campo}
    assert 'data-abierto="true"' in r.text
    assert _proveedores(cliente) == []
    escrito = next(iter(cambios.values())).strip()
    if escrito:
        assert f'value="{escrito}"' in r.text


def test_prov_01_paso5_proveedor_duplicado_no_se_duplica_cu012(cliente: TestClient) -> None:
    """«fresco s.l. » tras «Fresco S.L.» → 422, «Ya existe ese proveedor» y un solo proveedor."""
    _alta(cliente)
    r = _alta(cliente, nombre=" fresco  s.l. ")
    assert r.status_code == 422
    assert "Ya existe ese proveedor" in r.text
    assert len(_proveedores(cliente)) == 1


def test_prov_01_paso6_seleccionar_muestra_su_ficha_cu018(cliente: TestClient) -> None:
    """/proveedores?proveedor=<id> → ficha con correo, teléfono y URL de ese proveedor y su fila
    activa; sin parámetro se muestra el primero por orden alfabético."""
    _alta(cliente, nombre="Podoservice", correo="info@podoservice.es", telefono="911", url="po.es")
    _alta(cliente, nombre="Farmacia local", correo="", telefono="956 222 333", url="")
    pagina = cliente.get(f"/proveedores?proveedor={_id(cliente, 'Podoservice')}").text
    assert _nombres(pagina) == ["Farmacia local", "Podoservice"]
    assert [o["texto"] for o in _leer(pagina).lista if o["actual"]] == ["Podoservice"]
    assert _leer(pagina).ficha == {
        "nombre": "Podoservice",
        "correo": "info@podoservice.es",
        "telefono": "911",
        "url": "po.es",
    }
    por_defecto = _leer(cliente.get("/proveedores").text)
    assert [o["texto"] for o in por_defecto.lista if o["actual"]] == ["Farmacia local"]
    assert por_defecto.ficha["telefono"] == "956 222 333"


def test_prov_01_paso7_editar_telefono_actualiza_la_ficha_cu018(cliente: TestClient) -> None:
    """POST /proveedores/<id> con teléfono nuevo → la ficha lo muestra, el resto no cambia y avisa
    «Datos del proveedor guardados»."""
    _alta(cliente)
    r = _editar(cliente, _id(cliente, "Fresco S.L."), telefono="956 999 888")
    assert _leer(r.text).ficha["telefono"] == "956 999 888"
    assert _leer(r.text).ficha["correo"] == "pedidos@fresco.es"
    assert "Datos del proveedor guardados" in _aviso(r.text)
    assert cliente.get("/proveedores").text.count("956 999 888") >= 1  # persiste


def test_prov_01_paso7_nombre_de_otro_proveedor_se_rechaza_cu018(cliente: TestClient) -> None:
    """Renombrar a un nombre ya usado → 422, «Ya existe otro proveedor con ese nombre» y los datos
    anteriores intactos."""
    _alta(cliente)
    _alta(cliente, nombre="Farmacia local", url="farmacia.es")
    r = _editar(cliente, _id(cliente, "Fresco S.L."), nombre="farmacia LOCAL", telefono="000")
    assert r.status_code == 422
    assert "Ya existe otro proveedor con ese nombre" in r.text
    assert 'data-abierto="true"' in r.text
    fresco = next(p for p in _proveedores(cliente) if p.nombre == "Fresco S.L.")
    assert (fresco.nombre, fresco.telefono) == ("Fresco S.L.", "956 000 111")
    assert _leer(r.text).ficha["nombre"] == "Fresco S.L."  # la ficha mantiene lo anterior


def test_prov_01_paso7_edicion_con_datos_incorrectos_no_cambia_nada_cu018(
    cliente: TestClient,
) -> None:
    """Correo inválido al editar → 422, el campo del diálogo de edición marcado y datos anteriores;
    cambiar solo las mayúsculas del propio nombre sí se acepta."""
    _alta(cliente)
    proveedor_id = _id(cliente, "Fresco S.L.")
    r = _editar(cliente, proveedor_id, correo="roto", telefono="000")
    assert r.status_code == 422
    marcados = {i for i in _leer(r.text).invalidos if i.startswith("editar-proveedor-")}
    assert marcados == {"editar-proveedor-correo"}
    assert _proveedores(cliente)[0].telefono == "956 000 111"
    assert _editar(cliente, proveedor_id, nombre="FRESCO S.L.").status_code == 200
    assert _proveedores(cliente)[0].nombre == "FRESCO S.L."


def test_prov_01_editar_un_proveedor_que_no_existe_cu018(cliente: TestClient) -> None:
    """POST /proveedores/999 → 404 y no se crea nada."""
    assert _editar(cliente, 999).status_code == 404
    assert _proveedores(cliente) == []

"""ent-01 (CU-001, REGN-009, REGN-010, REGN-011): entrada sin pedido de lotes y envases."""

import re
from datetime import date
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import Envase, Lote, Producto
from app.domain.stock import EstadoEnvase
from tests.integration.helpers_catalogo import alta, crear_grupo, leer

GRUPO = "Hojas de bisturí nº 15"
PRODUCTO = "Hoja de bisturí nº 15"
HOY = date(2026, 11, 25)  # el RelojFijo de conftest.py


class _Pantalla(HTMLParser):
    """Lee de /entradas/nueva los botones (con su estado), el paso del diálogo, los campos
    inválidos y el texto del resumen."""

    def __init__(self) -> None:
        super().__init__()
        self.botones: list[tuple[str, bool]] = []
        self.invalidos: set[str] = set()
        self.paso: str | None = None
        self.abierto = False
        self._boton: tuple[list[str], bool] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if a.get("aria-invalid") == "true" and a.get("id"):
            self.invalidos.add(str(a["id"]))
        if tag == "dialog" and a.get("id") == "dialogo-entrada-sin-pedido":
            self.paso = a.get("data-paso")
            self.abierto = a.get("data-abierto") == "true"
        if tag == "button":
            self._boton = ([], "disabled" in a)

    def handle_data(self, data: str) -> None:
        if self._boton is not None:
            self._boton[0].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "button" and self._boton is not None:
            self.botones.append((" ".join("".join(self._boton[0]).split()), self._boton[1]))
            self._boton = None


def _leer(html: str) -> _Pantalla:
    p = _Pantalla()
    p.feed(html)
    return p


def _texto(html: str, clase: str) -> str:
    """Texto del primer elemento con esa clase (resumen, aviso…), sin etiquetas."""
    m = re.search(rf'class="{clase}[^"]*"[^>]*>(.*?)</div>', html, re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split()) if m else ""


def _aviso(html: str) -> str:
    m = re.search(r'role="status">(.*?)</div>', html, re.S)
    return " ".join(m.group(1).split()) if m else ""


@pytest.fixture
def producto(cliente: TestClient) -> int:
    """Id de «Hoja de bisturí nº 15» (Swann-Morton, 100 u./envase), registrada en su grupo."""
    crear_grupo(cliente, GRUPO)
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        from app.db.models import GrupoFuncional

        grupo = s.scalar(select(GrupoFuncional.id).where(GrupoFuncional.nombre == GRUPO))
    alta(cliente, nombre=PRODUCTO, marca="Swann-Morton", grupo=str(grupo), unidades="100")
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == PRODUCTO)))


def _datos(producto_id: int, **cambios: str) -> dict[str, str]:
    return {
        "producto": str(producto_id),
        "proveedor": "",
        "lote": "L123",
        "caducidad": "31/12/2027",
        "envases": "3",
        "recepcion": "25/11/2026",
        **cambios,
    }


def _revisar(cliente: TestClient, datos: dict[str, str]):  # type: ignore[no-untyped-def]
    return cliente.post("/entradas/revisar", data=datos)


def _registrar(cliente: TestClient, datos: dict[str, str]):  # type: ignore[no-untyped-def]
    return cliente.post("/entradas", data=datos)


def _lotes(cliente: TestClient) -> list[Lote]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return list(s.scalars(select(Lote).order_by(Lote.id)))


def _envases(cliente: TestClient) -> list[Envase]:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return list(s.scalars(select(Envase).order_by(Envase.id)))


def _existencias_grupo(cliente: TestClient) -> list[str]:
    return leer(cliente.get("/catalogo").text).filas["fila-grupo"][0]


def _proveedor(cliente: TestClient, nombre: str = "Fresco S.L.") -> int:
    cliente.post("/proveedores", data={"nombre": nombre, "url": "fresco.es"})
    from app.db.models import Proveedor

    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Proveedor.id).where(Proveedor.nombre == nombre)))


# --- Pantalla 04 -----------------------------------------------------------------------------


def test_ent_01_sin_pedidos_pendientes_cu001(cliente: TestClient) -> None:
    """GET /entradas/nueva → «No hay pedidos pendientes de recibir» y el botón «Entrada sin
    pedido» (CU-001, excepción «Sin pedidos pendientes»)."""
    r = cliente.get("/entradas/nueva")
    assert r.status_code == 200
    assert "No hay pedidos pendientes de recibir" in r.text
    assert ("Entrada sin pedido", False) in _leer(r.text).botones


def test_ent_01_paso6_escanear_qr_esta_deshabilitado_regn009(cliente: TestClient) -> None:
    """GET /entradas/nueva → el botón «Escanear QR» existe y lleva `disabled` (fuera del MVP)."""
    assert ("Escanear QR", True) in _leer(cliente.get("/entradas/nueva").text).botones


def test_ent_01_la_fecha_de_entrega_es_hoy_por_defecto_cu001(cliente: TestClient) -> None:
    """El diálogo se llama «Fecha de entrega» (como el Figma) y llega con la fecha de hoy
    (25/11/2026) escrita dd/mm/aaaa (CU-001 paso 3)."""
    html = cliente.get("/entradas/nueva").text
    assert "Fecha de entrega" in html
    assert re.search(r'id="entrada-recepcion"[^>]*value="25/11/2026"', html)


def test_ent_01_sin_productos_pide_registrar_uno_primero_cu001(cliente: TestClient) -> None:
    """Sin productos registrados el diálogo indica que hay que registrar uno primero."""
    assert "Registra primero un producto" in cliente.get("/entradas/nueva").text


# --- Paso 1 ----------------------------------------------------------------------------------


def test_ent_01_paso1_confirmar_crea_lote_y_envases_en_stock_cu001(
    cliente: TestClient, producto: int
) -> None:
    """Entrada de la hoja nº 15 (L123, 31/12/2027, 3 envases) → 1 lote con esos datos y la fecha de
    entrega de hoy, y 3 envases «en stock»."""
    r = _registrar(cliente, _datos(producto))
    assert r.status_code == 200  # el cliente sigue la redirección hasta /entradas/nueva
    (lote,) = _lotes(cliente)
    assert (lote.numero, lote.caducidad, lote.fecha_recepcion) == (
        "L123",
        date(2027, 12, 31),
        HOY,
    )
    assert (lote.producto_id, lote.proveedor_id) == (producto, None)
    envases = _envases(cliente)
    assert len(envases) == 3
    assert {e.lote_id for e in envases} == {lote.id}
    assert {e.estado for e in envases} == {EstadoEnvase.EN_STOCK}
    assert {(e.fecha_apertura, e.motivo_retirada) for e in envases} == {(None, None)}


def test_ent_01_paso1_las_existencias_pasan_de_0_a_300_regn010(
    cliente: TestClient, producto: int
) -> None:
    """Antes el Catálogo muestra «0 u.»; después, «300 u.» en el grupo y en los productos de la
    marca, y el aviso dice «300 u. (3 envases)»."""
    assert _existencias_grupo(cliente)[2] == "0 u."
    r = _registrar(cliente, _datos(producto))
    assert "300 u. (3 envases)" in _aviso(r.text)
    assert _aviso(cliente.get("/entradas/nueva").text) == ""  # el aviso no persiste
    grupo = _existencias_grupo(cliente)
    assert (grupo[2], grupo[5]) == ("300 u.", "Correcto")
    pagina = leer(cliente.get("/catalogo").text)
    assert pagina.filas["fila-producto"] == [[PRODUCTO, GRUPO, "300 u."]]


def test_ent_01_el_aviso_indica_producto_y_envases_cu001(
    cliente: TestClient, producto: int
) -> None:
    """CU-001 paso 8: el aviso informa de que la entrada se ha registrado y de qué producto."""
    aviso = _aviso(_registrar(cliente, _datos(producto, envases="1")).text)
    assert "Entrada registrada" in aviso
    assert PRODUCTO in aviso
    assert "100 u. (1 envase)" in aviso


# --- Paso 2 ----------------------------------------------------------------------------------


def test_ent_01_paso2_dos_lotes_son_lotes_separados_regn011(
    cliente: TestClient, producto: int
) -> None:
    """Dos entradas del mismo producto (L123 con 31/12/2027 y L124 con 30/06/2028) → 2 lotes con
    sus fechas, 5 envases y 500 u."""
    _registrar(cliente, _datos(producto))
    _registrar(cliente, _datos(producto, lote="L124", caducidad="30/06/2028", envases="2"))
    lotes = _lotes(cliente)
    assert [(x.numero, x.caducidad) for x in lotes] == [
        ("L123", date(2027, 12, 31)),
        ("L124", date(2028, 6, 30)),
    ]
    assert len(_envases(cliente)) == 5
    assert _existencias_grupo(cliente)[2] == "500 u."


def test_ent_01_el_mismo_numero_de_lote_en_dos_envios_crea_dos_lotes_adr007(
    cliente: TestClient, producto: int
) -> None:
    """Sin unicidad por número de lote (plan): cada envío es su propio lote con su fecha."""
    _registrar(cliente, _datos(producto, recepcion="20/11/2026"))
    _registrar(cliente, _datos(producto, recepcion="25/11/2026"))
    assert [x.fecha_recepcion for x in _lotes(cliente)] == [date(2026, 11, 20), HOY]


# --- Paso 3 ----------------------------------------------------------------------------------


def test_ent_01_paso3_lote_caducado_avisa_y_no_registra_cu001(
    cliente: TestClient, producto: int
) -> None:
    """Caducidad de ayer → 422, aviso «El lote está caducado» con corregir o «Descartar lote»,
    el formulario con lo escrito y nada registrado."""
    r = _revisar(cliente, _datos(producto, caducidad="24/11/2026"))
    assert r.status_code == 422
    assert "El lote está caducado" in r.text
    assert ("Descartar lote", False) in _leer(r.text).botones
    pantalla = _leer(r.text)
    assert (pantalla.paso, pantalla.abierto) == ("formulario", True)
    assert 'value="L123"' in r.text
    assert 'value="24/11/2026"' in r.text
    assert _lotes(cliente) == []
    assert _envases(cliente) == []


def test_ent_01_paso3_corregir_la_fecha_permite_registrar_cu001(
    cliente: TestClient, producto: int
) -> None:
    """Reenviar con la fecha corregida —futura o la de hoy— pasa al resumen y se registra."""
    for caducidad in ["31/12/2027", "25/11/2026"]:
        r = _revisar(cliente, _datos(producto, caducidad=caducidad))
        assert r.status_code == 200
        assert _leer(r.text).paso == "resumen"
    assert _registrar(cliente, _datos(producto, caducidad="25/11/2026")).status_code == 200
    assert [x.caducidad for x in _lotes(cliente)] == [HOY]


# --- Paso 4 ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"producto": ""}, "entrada-producto"),
        ({"producto": "999"}, "entrada-producto"),
        ({"lote": " "}, "entrada-lote"),
        ({"caducidad": ""}, "entrada-caducidad"),
        ({"caducidad": "31/02/2027"}, "entrada-caducidad"),
        ({"caducidad": "2027-12-31"}, "entrada-caducidad"),
        ({"envases": "0"}, "entrada-envases"),
        ({"envases": "-3"}, "entrada-envases"),
        ({"envases": "2.5"}, "entrada-envases"),
        ({"envases": "abc"}, "entrada-envases"),
        ({"envases": ""}, "entrada-envases"),
        ({"recepcion": ""}, "entrada-recepcion"),
        ({"recepcion": "hoy"}, "entrada-recepcion"),
        ({"proveedor": "999"}, "entrada-proveedor"),
    ],
)
def test_ent_01_paso4_datos_incorrectos_no_registran_nada_cu001(
    cliente: TestClient, producto: int, cambios: dict[str, str], campo: str
) -> None:
    """Un dato incorrecto → 422, solo ese campo lleva aria-invalid, el diálogo vuelve abierto en el
    primer paso y no se registra ningún lote ni envase."""
    r = _revisar(cliente, _datos(producto, **cambios))
    assert r.status_code == 422
    pantalla = _leer(r.text)
    assert {i for i in pantalla.invalidos if i.startswith("entrada-")} == {campo}
    assert (pantalla.paso, pantalla.abierto) == ("formulario", True)
    assert _lotes(cliente) == []
    assert _envases(cliente) == []


@pytest.mark.parametrize(
    "cambios", [{"envases": "0"}, {"caducidad": "24/11/2026"}, {"lote": ""}, {"proveedor": "999"}]
)
def test_ent_01_registrar_revalida_y_es_todo_o_nada_cu001(
    cliente: TestClient, producto: int, cambios: dict[str, str]
) -> None:
    """POST directo a /entradas (sin pasar por el resumen) con datos incorrectos o lote caducado →
    422 y ningún lote ni envase creado."""
    r = _registrar(cliente, _datos(producto, **cambios))
    assert r.status_code == 422
    assert _lotes(cliente) == []
    assert _envases(cliente) == []


# --- Paso 5 ----------------------------------------------------------------------------------


def test_ent_01_paso5_resumen_antes_de_confirmar_cu001(cliente: TestClient, producto: int) -> None:
    """«Continuar» con datos válidos → resumen «Se darán de alta 3 envases en 1 lote» con producto,
    lote y caducidad, botones «Registrar entrada» y «Volver», y nada registrado todavía."""
    r = _revisar(cliente, _datos(producto))
    assert r.status_code == 200
    pantalla = _leer(r.text)
    assert (pantalla.paso, pantalla.abierto) == ("resumen", True)
    resumen = _texto(r.text, "resumen")
    assert "Se darán de alta 3 envases en 1 lote" in resumen
    for dato in [PRODUCTO, "L123", "31/12/2027"]:
        assert dato in resumen
    assert ("Registrar entrada", False) in pantalla.botones
    assert ("Volver", False) in pantalla.botones
    assert _lotes(cliente) == []


def test_ent_01_paso5_el_resumen_usa_singular_con_un_envase_cu001(
    cliente: TestClient, producto: int
) -> None:
    """Con 1 envase el resumen dice «1 envase en 1 lote»."""
    resumen = _texto(_revisar(cliente, _datos(producto, envases="1")).text, "resumen")
    assert "Se darán de alta 1 envase en 1 lote" in resumen


def test_ent_01_paso5_volver_reabre_el_formulario_con_lo_escrito_cu001(
    cliente: TestClient, producto: int
) -> None:
    """«Volver» desde el resumen → el primer paso con lo escrito y nada registrado."""
    r = cliente.post("/entradas/corregir", data=_datos(producto))
    pantalla = _leer(r.text)
    assert r.status_code == 200
    assert (pantalla.paso, pantalla.abierto) == ("formulario", True)
    assert 'value="L123"' in r.text
    assert _lotes(cliente) == []


# --- Proveedor opcional (decisión del usuario) -----------------------------------------------


def test_ent_01_el_proveedor_es_opcional_y_se_guarda_cu001(
    cliente: TestClient, producto: int
) -> None:
    """Sin proveedor la entrada se registra; con uno, el lote lo guarda y el resumen lo muestra."""
    proveedor = _proveedor(cliente)
    resumen = _texto(_revisar(cliente, _datos(producto, proveedor=str(proveedor))).text, "resumen")
    assert "Fresco S.L." in resumen
    assert "Fresco S.L." not in _texto(_revisar(cliente, _datos(producto)).text, "resumen")
    _registrar(cliente, _datos(producto, lote="L1"))
    _registrar(cliente, _datos(producto, lote="L2", proveedor=str(proveedor)))
    assert [x.proveedor_id for x in _lotes(cliente)] == [None, proveedor]


def test_ent_01_el_selector_de_producto_y_de_proveedor_listan_los_existentes_cu001(
    cliente: TestClient, producto: int
) -> None:
    """El diálogo ofrece «Nombre · Marca» de cada producto y los proveedores registrados."""
    _proveedor(cliente)
    html = cliente.get("/entradas/nueva").text
    assert f"{PRODUCTO} · Swann-Morton" in html
    assert "Fresco S.L." in html

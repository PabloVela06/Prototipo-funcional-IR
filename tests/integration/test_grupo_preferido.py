"""cat-04 (CU-008, REGN-006): producto preferido de un grupo funcional (pantalla 11 y Catálogo)."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import GrupoFuncional, Producto
from tests.integration.helpers_catalogo import alta, crear_grupo, leer

GRUPO = "Antiséptico"
OTRO = "Gasas"


def _grupo_id(cliente: TestClient, nombre: str) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(GrupoFuncional.id).where(GrupoFuncional.nombre == nombre)))


def _producto_id(cliente: TestClient, nombre: str) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == nombre)))


def _preferido_guardado(cliente: TestClient, grupo: int) -> int | None:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return s.scalar(
            select(GrupoFuncional.producto_preferido_id).where(GrupoFuncional.id == grupo)
        )


@pytest.fixture
def grupo(cliente: TestClient) -> int:
    """El grupo «Antiséptico» con dos productos (Povidona/Betadine y Clorhexidina/Cristalmina) y
    el grupo «Gasas» con uno."""
    crear_grupo(cliente, GRUPO)
    crear_grupo(cliente, OTRO)
    g = _grupo_id(cliente, GRUPO)
    alta(cliente, nombre="Povidona", marca="Betadine", grupo=str(g), unidades="100")
    alta(cliente, nombre="Clorhexidina", marca="Cristalmina", grupo=str(g), unidades="50")
    alta(
        cliente,
        nombre="Gasa estéril",
        marca="Hartmann",
        grupo=str(_grupo_id(cliente, OTRO)),
        unidades="20",
    )
    return g


def _elegir(cliente: TestClient, grupo: int, valor: str):  # type: ignore[no-untyped-def]
    return cliente.post(f"/grupos/{grupo}/preferido", data={"preferido": valor})


def _aviso(html: str) -> str:
    m = re.search(r'role="(?:status|alert)">(.*?)</div>', html, re.S)
    return " ".join(m.group(1).split()) if m else ""


def _preferido_catalogo(cliente: TestClient, nombre: str = GRUPO) -> str:
    for fila in leer(cliente.get("/catalogo").text).filas["fila-grupo"]:
        if fila[0] == nombre:
            return fila[4]
    raise AssertionError(nombre)


def _selector(html: str) -> str:
    m = re.search(r'<select id="grupo-preferido".*?</select>', html, re.S)
    assert m
    return m.group(0)


def _seleccionado(html: str) -> str:
    """Texto de la opción seleccionada del selector «Producto preferido»."""
    m = re.search(r"<option[^>]*selected[^>]*>(.*?)</option>", _selector(html), re.S)
    return " ".join(m.group(1).split()) if m else ""


def _opciones(html: str) -> list[str]:
    ops = re.findall(r"<option[^>]*>(.*?)</option>", _selector(html), re.S)
    return [" ".join(o.split()) for o in ops]


# --- Paso 1 ----------------------------------------------------------------------------------


def test_cat_04_paso1_elegir_preferido_lo_muestran_catalogo_y_grupo(
    cliente: TestClient, grupo: int
) -> None:
    """POST → 303 con aviso «Preferencia guardada»; el Catálogo dice «Povidona · Betadine»; la
    pantalla del grupo selecciona ese producto y solo él lleva la etiqueta «Preferido»."""
    p = _producto_id(cliente, "Povidona")
    r = _elegir(cliente, grupo, str(p))
    assert r.history and r.history[0].status_code == 303
    assert "Preferencia guardada" in _aviso(r.text)
    assert _preferido_guardado(cliente, grupo) == p
    assert _preferido_catalogo(cliente) == "Povidona · Betadine"
    html = cliente.get(f"/grupos/{grupo}").text
    assert _seleccionado(html) == "Povidona · Betadine"
    assert html.count("Preferido</span>") == 1
    filas = [f[0] for f in leer(html).filas["fila-producto"]]
    assert [f for f in filas if "Preferido" in f] == [f for f in filas if f.startswith("Povidona")]


def test_cat_04_paso1_cambiar_de_preferido_sustituye_al_anterior(
    cliente: TestClient, grupo: int
) -> None:
    """Elegir A y luego B deja solo B como preferido."""
    _elegir(cliente, grupo, str(_producto_id(cliente, "Povidona")))
    _elegir(cliente, grupo, str(_producto_id(cliente, "Clorhexidina")))
    assert _preferido_catalogo(cliente) == "Clorhexidina · Cristalmina"
    assert cliente.get(f"/grupos/{grupo}").text.count("Preferido</span>") == 1


def test_cat_04_paso1_por_defecto_no_hay_preferido(cliente: TestClient, grupo: int) -> None:
    """Un grupo recién creado: «Sin producto preferido» en el Catálogo y en el selector."""
    assert _preferido_catalogo(cliente) == "Sin producto preferido"
    assert _seleccionado(cliente.get(f"/grupos/{grupo}").text) == "Sin producto preferido"


# --- Paso 2 ----------------------------------------------------------------------------------


def test_cat_04_paso2_sin_preferencia_deja_el_grupo_sin_preferido(
    cliente: TestClient, grupo: int
) -> None:
    """Con un preferido, enviar «sin preferencia» (vacío) → sin preferido en BD, Catálogo, grupo."""
    _elegir(cliente, grupo, str(_producto_id(cliente, "Povidona")))
    r = _elegir(cliente, grupo, "")
    assert r.history and r.history[0].status_code == 303
    assert "no tiene producto preferido" in _aviso(r.text)
    assert _preferido_guardado(cliente, grupo) is None
    assert _preferido_catalogo(cliente) == "Sin producto preferido"
    html = cliente.get(f"/grupos/{grupo}").text
    assert _seleccionado(html) == "Sin producto preferido"
    assert "Preferido</span>" not in html


# --- Paso 3 (REGN-006) -----------------------------------------------------------------------


def test_cat_04_paso3_producto_de_otro_grupo_se_rechaza_regn006(
    cliente: TestClient, grupo: int
) -> None:
    """Un producto de «Gasas» no puede ser preferido de «Antiséptico»: 422, error en el selector y
    la preferencia anterior no cambia."""
    previo = _producto_id(cliente, "Povidona")
    _elegir(cliente, grupo, str(previo))
    r = _elegir(cliente, grupo, str(_producto_id(cliente, "Gasa estéril")))
    assert r.status_code == 422
    assert "Selecciona un producto de este grupo" in r.text
    assert 'aria-invalid="true"' in _selector(r.text)
    assert _preferido_guardado(cliente, grupo) == previo


@pytest.mark.parametrize("valor", ["99999", "abc", "-1", "1.5"])
def test_cat_04_paso3_valores_no_validos_se_rechazan(
    cliente: TestClient, grupo: int, valor: str
) -> None:
    """Un id inexistente o no numérico → 422 y no se guarda nada."""
    r = _elegir(cliente, grupo, valor)
    assert r.status_code == 422
    assert _preferido_guardado(cliente, grupo) is None


def test_cat_04_paso3_el_selector_solo_ofrece_productos_del_grupo(
    cliente: TestClient, grupo: int
) -> None:
    """Las opciones son «sin preferido» y los dos productos de «Antiséptico», no el de «Gasas»."""
    ops = _opciones(cliente.get(f"/grupos/{grupo}").text)
    assert ops == ["Sin producto preferido", "Clorhexidina · Cristalmina", "Povidona · Betadine"]


def test_cat_04_paso3_grupo_inexistente_da_404(cliente: TestClient, grupo: int) -> None:
    assert _elegir(cliente, 9999, "").status_code == 404


# --- Paso 4 ----------------------------------------------------------------------------------


def test_cat_04_paso4_cancelar_no_cambia_la_preferencia(cliente: TestClient, grupo: int) -> None:
    """«Cancelar» es un enlace a la pantalla del grupo (GET): seguirlo no modifica nada."""
    p = _producto_id(cliente, "Povidona")
    _elegir(cliente, grupo, str(p))
    html = cliente.get(f"/grupos/{grupo}").text
    assert html.count(f'href="/grupos/{grupo}">Cancelar</a>') == 1
    assert cliente.get(f"/grupos/{grupo}").status_code == 200
    assert _preferido_guardado(cliente, grupo) == p

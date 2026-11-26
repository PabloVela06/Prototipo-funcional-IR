"""cat-03 (CU-011, REGN-014): stock mínimo de un grupo y pantalla del grupo (pantalla 11)."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import GrupoFuncional, Producto
from tests.integration.helpers_catalogo import alta, crear_grupo, leer

GRUPO = "Antiséptico"


def _grupo_id(cliente: TestClient, nombre: str = GRUPO) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(GrupoFuncional.id).where(GrupoFuncional.nombre == nombre)))


def _minimo_guardado(cliente: TestClient, nombre: str = GRUPO) -> int | None:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return s.scalar(select(GrupoFuncional.stock_minimo).where(GrupoFuncional.nombre == nombre))


def _producto(cliente: TestClient, nombre: str, marca: str, unidades: str, envases: int) -> None:
    """Da de alta el producto en el grupo y registra una entrada de `envases` envases."""
    alta(cliente, nombre=nombre, marca=marca, grupo=str(_grupo_id(cliente)), unidades=unidades)
    if envases:
        with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
            producto_id = s.scalar(select(Producto.id).where(Producto.nombre == nombre))
        cliente.post(
            "/entradas",
            data={
                "producto": str(producto_id),
                "lote": "L1",
                "caducidad": "31/12/2027",
                "envases": str(envases),
                "recepcion": "25/11/2026",
            },
        )


@pytest.fixture
def grupo(cliente: TestClient) -> int:
    """El grupo «Antiséptico», sin productos ni stock mínimo."""
    crear_grupo(cliente, GRUPO)
    return _grupo_id(cliente)


def _fijar(cliente: TestClient, grupo: int, valor: str, **extra: str):  # type: ignore[no-untyped-def]
    return cliente.post(f"/grupos/{grupo}/stock-minimo", data={"stock_minimo": valor, **extra})


def _aviso(html: str) -> str:
    m = re.search(r'role="(?:status|alert)">(.*?)</div>', html, re.S)
    return " ".join(m.group(1).split()) if m else ""


def _fila_catalogo(cliente: TestClient) -> list[str]:
    return leer(cliente.get("/catalogo").text).filas["fila-grupo"][0]


# --- Paso 1 ----------------------------------------------------------------------------------


def test_cat_03_paso1_fijar_500_lo_muestran_el_catalogo_y_el_grupo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """POST /grupos/<id>/stock-minimo con 500 → 303; el Catálogo muestra 500 en su fila y la
    pantalla del grupo, el campo 500 y «de 500 u. mínimas», con el aviso «Stock mínimo guardado»."""
    r = _fijar(cliente, grupo, "500", origen="grupo")
    assert r.history and r.history[0].status_code == 303
    assert "Stock mínimo guardado: 500 u." in _aviso(r.text)
    assert _fila_catalogo(cliente)[3] == "500"
    pagina = cliente.get(f"/grupos/{grupo}").text
    assert re.search(r'id="grupo-stock-minimo"[^>]*value="500"', pagina)
    assert "de 500 u. mínimas" in pagina
    assert _minimo_guardado(cliente) == 500


def test_cat_03_paso1_desde_el_catalogo_vuelve_al_catalogo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """El mismo POST desde la tabla del Catálogo (origen=catalogo) → 303 de vuelta a /catalogo, con
    el aviso, y el campo de la fila ya muestra 500."""
    r = _fijar(cliente, grupo, "500", origen="catalogo")
    assert r.history[0].headers["location"].startswith("/catalogo")
    assert "Stock mínimo guardado: 500 u." in _aviso(r.text)
    assert _fila_catalogo(cliente)[3] == "500"


# --- Paso 2 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("valor", ["-1", "2,5", "2.5", "abc", ""])
def test_cat_03_paso2_cantidad_no_valida_mantiene_el_valor_anterior_cu011(
    cliente: TestClient, grupo: int, valor: str
) -> None:
    """Con 100 guardado, un valor inválido → 422, «La cantidad no es válida», campo marcado con lo
    escrito, y el mínimo guardado sigue siendo 100 (también en el Catálogo)."""
    _fijar(cliente, grupo, "100")
    r = _fijar(cliente, grupo, valor, origen="grupo")
    assert r.status_code == 422
    assert "La cantidad no es válida" in r.text
    assert "grupo-stock-minimo" in leer(r.text).invalidos
    assert _minimo_guardado(cliente) == 100
    assert _fila_catalogo(cliente)[3] == "100"


def test_cat_03_paso2_cantidad_no_valida_desde_el_catalogo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """Un valor inválido escrito en la fila del Catálogo → 422 en el Catálogo, aviso de error, fila
    marcada y el mínimo anterior intacto."""
    _fijar(cliente, grupo, "100")
    r = _fijar(cliente, grupo, "-1", origen="catalogo")
    assert r.status_code == 422
    assert "La cantidad no es válida" in _aviso(r.text)
    assert any(i.startswith("catalogo-stock-minimo-") for i in leer(r.text).invalidos)
    assert _minimo_guardado(cliente) == 100


# --- Paso 3 ----------------------------------------------------------------------------------


def test_cat_03_paso3_cero_se_guarda_y_no_hay_stock_bajo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """0 → se guarda (el Catálogo muestra 0, no «—»), con pocas existencias no sale «Stock bajo» y
    se informa de que el grupo no generará avisos."""
    _producto(cliente, "Povidona", "Betadine", "100", 1)
    r = _fijar(cliente, grupo, "0", origen="grupo")
    assert "no generará avisos de stock bajo" in _aviso(r.text)
    fila = _fila_catalogo(cliente)
    assert (fila[3], fila[5]) == ("0", "Correcto")
    assert _minimo_guardado(cliente) == 0


# --- Paso 4 ----------------------------------------------------------------------------------


def test_cat_03_paso4_por_debajo_del_minimo_advierte_sin_enviar_correo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """300 u. y mínimo 500 → aviso «por debajo del mínimo… siguiente revisión diaria», estado «Stock
    bajo» y ningún correo escrito en la carpeta de correos."""
    _producto(cliente, "Povidona", "Betadine", "100", 3)
    r = _fijar(cliente, grupo, "500", origen="grupo")
    aviso = _aviso(r.text)
    assert "por debajo del mínimo" in aviso and "siguiente revisión diaria" in aviso
    assert _fila_catalogo(cliente)[5] == "Stock bajo"
    outbox = cliente.app.state.config.outbox_dir  # type: ignore[attr-defined]
    assert not outbox.exists() or not any(outbox.iterdir())


def test_cat_03_paso4_sin_advertencia_si_las_existencias_alcanzan_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """300 u. y mínimo 200 → se guarda sin advertencia de stock bajo."""
    _producto(cliente, "Povidona", "Betadine", "100", 3)
    r = _fijar(cliente, grupo, "200", origen="grupo")
    assert "Stock mínimo guardado: 200 u." in _aviso(r.text)
    assert "por debajo" not in _aviso(r.text)


# --- Paso 5 ----------------------------------------------------------------------------------


def test_cat_03_paso5_la_pantalla_del_grupo_muestra_sus_datos_y_productos_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """Nombre, mínimo, «Sin producto preferido», «300 u.» de «500 u. mínimas», barra al 60 %, estado
    «Stock bajo» y los productos con marca, unidades por envase, existencias y estado."""
    _producto(cliente, "Povidona 125 ml", "Betadine", "100", 3)
    _producto(cliente, "Clorhexidina 2 %", "Cristalmina", "50", 0)
    _fijar(cliente, grupo, "500")
    html = cliente.get(f"/grupos/{grupo}").text
    assert f"<h1>{GRUPO}</h1>" in html
    assert re.search(r'id="grupo-stock-minimo"[^>]*value="500"', html)
    assert "Sin producto preferido" in html
    assert "300 u." in html and "de 500 u. mínimas" in html
    assert re.search(r'role="progressbar"[^>]*aria-valuenow="60"', html)
    assert "Stock bajo" in html
    filas = sorted(leer(html).filas["fila-producto"])
    assert filas == [
        [
            "Clorhexidina 2 % Cristalmina · 50 u. por envase",
            "0 u. · 0 env.",
            "Sin existencias",
            "Grupo de destino Quitar",
        ],
        [
            "Povidona 125 ml Betadine · 100 u. por envase",
            "300 u. · 3 env.",
            "En stock",
            "Grupo de destino Quitar",
        ],
    ]


def test_cat_03_paso5_sin_minimo_no_hay_barra_cu011(cliente: TestClient, grupo: int) -> None:
    """Un grupo sin mínimo muestra «Sin stock mínimo» y no pinta la barra."""
    html = cliente.get(f"/grupos/{grupo}").text
    assert "Sin stock mínimo" in html
    assert 'role="progressbar"' not in html


def test_cat_03_paso5_el_nombre_enlaza_a_la_pantalla_y_un_id_inexistente_da_404_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """El Catálogo enlaza cada grupo a /grupos/<id>; un id que no existe → 404."""
    assert f'href="/grupos/{grupo}"' in cliente.get("/catalogo").text
    assert cliente.get("/grupos/9999").status_code == 404
    assert _fijar(cliente, 9999, "5").status_code == 404


def test_cat_03_el_formulario_solo_pide_el_stock_minimo_cu011(
    cliente: TestClient, grupo: int
) -> None:
    """El formulario del mínimo solo envía el stock mínimo: el nombre (cat-05) y el preferido
    (cat-04) son campos de otros formularios (atributo form=)."""
    html = cliente.get(f"/grupos/{grupo}").text
    formulario = re.search(
        rf'<form[^>]*action="/grupos/{grupo}/stock-minimo".*?</form>', html, re.S
    )
    assert formulario is not None
    propios = [i for i in re.findall(r"<input[^>]*>", formulario.group(0)) if " form=" not in i]
    assert [re.search(r'name="([^"]+)"', i).group(1) for i in propios] == ["stock_minimo"]  # type: ignore[union-attr]


def test_cat_03_etiquetas_de_estado_con_su_punto_de_color(cliente: TestClient, grupo: int) -> None:
    """«Sin existencias» lleva el punto gris y «Correcto» o «En stock», el verde (Figma 15:1147)."""
    assert "etiqueta--gris" in cliente.get("/catalogo").text
    _producto(cliente, "Povidona", "Betadine", "100", 1)
    html = cliente.get(f"/grupos/{grupo}").text
    assert "etiqueta--verde" in html
    assert "etiqueta--gris" not in html

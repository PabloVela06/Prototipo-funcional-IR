"""cat-05 (CU-015, RQF-022): renombrar, trasladar productos y eliminar grupos funcionales."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import GrupoFuncional, Producto
from tests.integration.helpers_catalogo import alta, crear_grupo, id_grupo, leer

A = "Antiséptico"
B = "Gasas"


def _producto_id(cliente: TestClient, nombre: str) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.id).where(Producto.nombre == nombre)))


def _grupo_de(cliente: TestClient, nombre: str) -> int:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Producto.grupo_id).where(Producto.nombre == nombre)))


def _existe(cliente: TestClient, grupo: int) -> bool:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return s.get(GrupoFuncional, grupo) is not None


def _preferido(cliente: TestClient, grupo: int) -> int | None:
    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return s.scalar(
            select(GrupoFuncional.producto_preferido_id).where(GrupoFuncional.id == grupo)
        )


def _aviso(html: str) -> str:
    m = re.search(r'role="(?:status|alert)">(.*?)</div>', html, re.S)
    return " ".join(m.group(1).split()) if m else ""


def _fila_catalogo(cliente: TestClient, nombre: str) -> list[str]:
    for fila in leer(cliente.get("/catalogo").text).filas["fila-grupo"]:
        if fila[0] == nombre:
            return fila
    raise AssertionError(nombre)


@pytest.fixture
def grupos(cliente: TestClient) -> tuple[int, int]:
    """«Antiséptico» (Povidona 100 u./env. y Clorhexidina 50) y «Gasas» (Gasa estéril, 20)."""
    crear_grupo(cliente, A)
    crear_grupo(cliente, B)
    a, b = id_grupo(cliente, A), id_grupo(cliente, B)
    alta(cliente, nombre="Povidona", marca="Betadine", grupo=str(a), unidades="100")
    alta(cliente, nombre="Clorhexidina", marca="Cristalmina", grupo=str(a), unidades="50")
    alta(cliente, nombre="Gasa estéril", marca="Hartmann", grupo=str(b), unidades="20")
    return a, b


def _entrada(cliente: TestClient, producto: str, envases: int) -> None:
    r = cliente.post(
        "/entradas",
        data={
            "producto": str(_producto_id(cliente, producto)),
            "proveedor": "",
            "lote": "L1",
            "caducidad": "31/12/2027",
            "envases": str(envases),
            "recepcion": "25/11/2026",
        },
    )
    assert r.status_code in (200, 303)


# --- Paso 1: renombrar ----------------------------------------------------------------------


def test_cat_05_paso1_renombrar_con_nombre_libre(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Renombrar»: nombre libre → 303, aviso, nuevo título y nuevo nombre en el Catálogo."""
    a, _ = grupos
    r = cliente.post(f"/grupos/{a}/nombre", data={"nombre": "  Desinfectantes  "})
    assert r.history and r.history[0].status_code == 303
    assert "Desinfectantes" in _aviso(r.text)
    assert "<h1>Desinfectantes</h1>" in r.text
    assert _fila_catalogo(cliente, "Desinfectantes")[1] == "2"
    nombres = [f[0] for f in leer(cliente.get("/catalogo").text).filas["fila-grupo"]]
    assert A not in nombres


def test_cat_05_paso1_renombrar_con_el_nombre_de_otro_grupo_se_rechaza(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 paso 4: nombre de otro grupo (sin distinguir mayúsculas) → 422, error en el campo
    y el nombre no cambia."""
    a, _ = grupos
    r = cliente.post(f"/grupos/{a}/nombre", data={"nombre": "gasas"})
    assert r.status_code == 422
    assert "Ya existe un grupo funcional con ese nombre" in r.text
    assert 'aria-invalid="true"' in r.text
    assert id_grupo(cliente, A) == a


def test_cat_05_paso1_renombrar_vacio_se_rechaza(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015: el grupo necesita un nombre."""
    a, _ = grupos
    r = cliente.post(f"/grupos/{a}/nombre", data={"nombre": "   "})
    assert r.status_code == 422
    assert "Indica el nombre del grupo" in r.text
    assert id_grupo(cliente, A) == a


def test_cat_05_paso1_cambiar_solo_las_mayusculas_del_propio_nombre_es_valido(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015: el grupo no choca consigo mismo."""
    a, _ = grupos
    r = cliente.post(f"/grupos/{a}/nombre", data={"nombre": "ANTISÉPTICO"})
    assert r.history and r.history[0].status_code == 303
    assert _fila_catalogo(cliente, "ANTISÉPTICO")


def test_cat_05_paso1_grupo_inexistente_da_404(cliente: TestClient) -> None:
    """CU-015: renombrar un grupo que no existe."""
    assert cliente.post("/grupos/999/nombre", data={"nombre": "X"}).status_code == 404


# --- Paso 2: añadir un producto de otro grupo ------------------------------------------------


def test_cat_05_paso2_anadir_producto_de_otro_grupo_recalcula_existencias(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Añadir»: el producto de A pasa a B; las existencias de A y B se recalculan
    (REGN-010: 3 envases de Povidona = 300 u.)."""
    a, b = grupos
    _entrada(cliente, "Povidona", 3)
    assert _fila_catalogo(cliente, A)[2] == "300 u."
    assert _fila_catalogo(cliente, B)[2] == "0 u."
    html = cliente.get(f"/grupos/{b}").text
    assert "Povidona · Betadine (Antiséptico)" in html  # ofrece los productos de los demás grupos
    p = _producto_id(cliente, "Povidona")
    r = cliente.post(f"/grupos/{b}/productos", data={"producto": str(p)})
    assert r.history and r.history[0].status_code == 303
    assert "Povidona" in _aviso(r.text) and B in _aviso(r.text)
    assert _grupo_de(cliente, "Povidona") == b
    assert _grupo_de(cliente, "Clorhexidina") == a
    assert _fila_catalogo(cliente, A)[1:3] == ["1", "0 u."]
    assert _fila_catalogo(cliente, B)[1:3] == ["2", "300 u."]


def test_cat_05_paso2_producto_del_propio_grupo_o_inexistente_se_rechaza(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Añadir»: solo productos de los demás grupos; nada cambia."""
    a, _ = grupos
    for valor in (str(_producto_id(cliente, "Povidona")), "999", "abc", ""):
        r = cliente.post(f"/grupos/{a}/productos", data={"producto": valor})
        assert r.status_code == 422
        assert "Selecciona un producto de otro grupo" in r.text
    assert _grupo_de(cliente, "Povidona") == a


# --- Paso 3: trasladar el preferido ----------------------------------------------------------


def test_cat_05_paso3_trasladar_el_preferido_vacia_la_preferencia_del_origen(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 / REGN-006: al trasladar el producto preferido, el grupo de origen queda sin
    preferido (BD y Catálogo)."""
    a, b = grupos
    pov = _producto_id(cliente, "Povidona")
    cliente.post(f"/grupos/{a}/preferido", data={"preferido": str(pov)})
    assert _fila_catalogo(cliente, A)[4] == "Povidona · Betadine"
    cliente.post(f"/grupos/{b}/productos", data={"producto": str(pov)})
    assert _preferido(cliente, a) is None
    assert _fila_catalogo(cliente, A)[4] == "Sin producto preferido"


def test_cat_05_paso3_trasladar_otro_producto_conserva_la_preferencia(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """REGN-006: solo se vacía si el trasladado era el preferido."""
    a, b = grupos
    pov = _producto_id(cliente, "Povidona")
    cliente.post(f"/grupos/{a}/preferido", data={"preferido": str(pov)})
    clo = _producto_id(cliente, "Clorhexidina")
    cliente.post(f"/grupos/{b}/productos", data={"producto": str(clo)})
    assert _preferido(cliente, a) == pov


# --- Paso 4: quitar un producto --------------------------------------------------------------


def test_cat_05_paso4_quitar_pide_el_grupo_de_destino(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Quitar»: cada producto ofrece los demás grupos como destino, nunca el propio."""
    a, _ = grupos
    html = cliente.get(f"/grupos/{a}").text
    selectores = re.findall(r'<select id="destino-\d+".*?</select>', html, re.S)
    assert len(selectores) == 2
    for s in selectores:
        opciones = [
            " ".join(o.split()) for o in re.findall(r"<option[^>]*>(.*?)</option>", s, re.S)
        ]
        assert opciones == ["Grupo de destino", B]


def test_cat_05_paso4_quitar_con_destino_lo_traslada(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Quitar»: con destino, el producto pasa a ese grupo y se recalculan existencias."""
    a, b = grupos
    _entrada(cliente, "Clorhexidina", 2)
    p = _producto_id(cliente, "Clorhexidina")
    r = cliente.post(f"/grupos/{a}/productos/{p}/quitar", data={"destino": str(b)})
    assert r.history and r.history[0].status_code == 303
    assert "Clorhexidina" in _aviso(r.text) and B in _aviso(r.text)
    assert _grupo_de(cliente, "Clorhexidina") == b
    assert _fila_catalogo(cliente, B)[2] == "100 u."
    assert _fila_catalogo(cliente, A)[2] == "0 u."


@pytest.mark.parametrize("destino", ["", "999", "abc", "ORIGEN"])
def test_cat_05_paso4_destino_no_valido_no_mueve_el_producto(
    cliente: TestClient, grupos: tuple[int, int], destino: str
) -> None:
    """CU-015: sin destino válido (vacío, inexistente o el mismo grupo) el producto nunca queda
    sin grupo: 422 y sigue donde estaba."""
    a, _ = grupos
    p = _producto_id(cliente, "Povidona")
    valor = str(a) if destino == "ORIGEN" else destino
    r = cliente.post(f"/grupos/{a}/productos/{p}/quitar", data={"destino": valor})
    assert r.status_code == 422
    assert "Indica el grupo al que pasa el producto" in _aviso(r.text)
    assert _grupo_de(cliente, "Povidona") == a


def test_cat_05_paso4_quitar_un_producto_que_no_es_del_grupo_da_404(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015: el producto debe pertenecer al grupo de la ruta."""
    a, b = grupos
    p = _producto_id(cliente, "Gasa estéril")
    r = cliente.post(f"/grupos/{a}/productos/{p}/quitar", data={"destino": str(b)})
    assert r.status_code == 404


# --- Pasos 5 y 6: eliminar -------------------------------------------------------------------


def test_cat_05_paso5_eliminar_sin_productos_pide_confirmacion_y_elimina(
    cliente: TestClient,
) -> None:
    """CU-015 «Eliminar un grupo sin productos»: la pantalla trae el diálogo de confirmación;
    sin confirmar no se elimina; confirmado → 303 al Catálogo con aviso y el grupo desaparece."""
    crear_grupo(cliente, "Vacío")
    g = id_grupo(cliente, "Vacío")
    html = cliente.get(f"/grupos/{g}").text
    assert 'id="dialogo-eliminar"' in html and "¿Eliminar el grupo «Vacío»?" in html
    cliente.post(f"/grupos/{g}/eliminar", data={})
    assert _existe(cliente, g)
    r = cliente.post(f"/grupos/{g}/eliminar", data={"confirmar": "1"})
    assert r.history and r.history[0].status_code == 303
    assert "Grupo funcional eliminado: «Vacío»" in _aviso(r.text)
    assert not _existe(cliente, g)
    assert cliente.get(f"/grupos/{g}").status_code == 404


def test_cat_05_paso6_eliminar_con_productos_se_rechaza(
    cliente: TestClient, grupos: tuple[int, int]
) -> None:
    """CU-015 «Eliminar un grupo con productos»: informa de que hay que trasladarlos antes y no
    elimina ni el grupo ni sus productos."""
    a, _ = grupos
    r = cliente.post(f"/grupos/{a}/eliminar", data={"confirmar": "1"})
    assert r.status_code == 422
    assert "traslada antes sus productos" in _aviso(r.text)
    assert _existe(cliente, a)
    assert _grupo_de(cliente, "Povidona") == a and _grupo_de(cliente, "Clorhexidina") == a


def test_cat_05_eliminar_grupo_inexistente_da_404(cliente: TestClient) -> None:
    """CU-015: eliminar un grupo que no existe."""
    assert cliente.post("/grupos/999/eliminar", data={"confirmar": "1"}).status_code == 404

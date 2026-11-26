"""cat-01 (CU-015, RQF-022): crear grupos funcionales y consultarlos en el Catálogo."""

from html.parser import HTMLParser

from fastapi.testclient import TestClient


class _Filas(HTMLParser):
    """Filas de la tabla de grupos: <tr class="fila-grupo"> con el texto de cada <td>."""

    def __init__(self) -> None:
        super().__init__()
        self.filas: list[list[str]] = []
        self._fila: list[str] | None = None
        self._celda: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        clases = (dict(attrs).get("class") or "").split()
        if tag == "tr" and "fila-grupo" in clases:
            self._fila = []
        elif tag == "td" and self._fila is not None:
            self._celda = []
        elif tag == "input" and self._celda is not None and dict(attrs).get("type") != "hidden":
            # La celda del stock mínimo es un campo editable: cuenta con su valor o su «—».
            self._celda.append(dict(attrs).get("value") or dict(attrs).get("placeholder") or "")

    def handle_data(self, data: str) -> None:
        if self._celda is not None:
            self._celda.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._fila is not None and self._celda is not None:
            self._fila.append(" ".join("".join(self._celda).split()))
            self._celda = None
        elif tag == "tr" and self._fila is not None:
            self.filas.append(self._fila)
            self._fila = None


def _filas(html: str) -> list[list[str]]:
    p = _Filas()
    p.feed(html)
    return p.filas


def _crear(cliente: TestClient, nombre: str):  # type: ignore[no-untyped-def]
    return cliente.post("/catalogo/grupos", data={"nombre": nombre})


def test_cat_01_paso1_crear_grupo_lo_muestra_vacio_cu015(cliente: TestClient) -> None:
    """POST /catalogo/grupos con «Antiséptico» → el Catálogo lista una fila con 0 productos,
    0 u., stock mínimo «—», «Sin producto preferido» y estado «Sin existencias»."""
    r = _crear(cliente, "Antiséptico")
    assert r.status_code == 200  # el cliente sigue la redirección hasta /catalogo
    assert _filas(r.text) == [
        ["Antiséptico", "0", "0 u.", "—", "Sin producto preferido", "Sin existencias"]
    ]


def test_cat_01_paso1_responde_con_redireccion_post_redirect_get_cu015(
    cliente: TestClient,
) -> None:
    """POST válido → 303 hacia /catalogo, para que recargar la página no cree otro grupo."""
    r = cliente.post("/catalogo/grupos", data={"nombre": "Gasas"}, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/catalogo")


def test_cat_01_paso1_informa_de_que_se_ha_creado_cu015(cliente: TestClient) -> None:
    """CU-015 paso 6: tras crear, el Catálogo muestra el aviso «Grupo funcional creado»."""
    assert "Grupo funcional creado" in _crear(cliente, "Antiséptico").text
    assert "Grupo funcional creado" not in cliente.get("/catalogo").text  # el aviso no persiste


def test_cat_01_grupo_persiste_entre_peticiones_cu015(cliente: TestClient) -> None:
    """Un grupo creado sigue en el Catálogo en una petición posterior e independiente."""
    _crear(cliente, "Antiséptico")
    _crear(cliente, "Gasas")
    nombres = [fila[0] for fila in _filas(cliente.get("/catalogo").text)]
    assert sorted(nombres) == ["Antiséptico", "Gasas"]


def test_cat_01_paso2_nombre_duplicado_no_crea_segundo_cu015(cliente: TestClient) -> None:
    """Crear «Antiséptico» dos veces → mensaje «Ya existe un grupo funcional con ese nombre»,
    campo marcado y una sola fila."""
    _crear(cliente, "Antiséptico")
    r = _crear(cliente, "Antiséptico")
    assert r.status_code == 422
    assert "Ya existe un grupo funcional con ese nombre" in r.text
    assert 'aria-invalid="true"' in r.text
    assert len(_filas(cliente.get("/catalogo").text)) == 1


def test_cat_01_paso2_duplicado_ignora_mayusculas_y_espacios_cu015(cliente: TestClient) -> None:
    """«  antiséptico » tras «Antiséptico» → rechazado; «Antiseptico» (sin tilde) → creado."""
    _crear(cliente, "Antiséptico")
    assert _crear(cliente, "  antiséptico ").status_code == 422
    assert _crear(cliente, "Antiseptico").status_code == 200
    assert len(_filas(cliente.get("/catalogo").text)) == 2


def test_cat_01_paso3_nombre_vacio_marca_el_campo_cu015(cliente: TestClient) -> None:
    """Nombre vacío o solo espacios → 422, el campo lleva aria-invalid="true" con su mensaje y
    no se crea ningún grupo."""
    for nombre in ["", "   "]:
        r = _crear(cliente, nombre)
        assert r.status_code == 422
        assert 'aria-invalid="true"' in r.text
        assert "Indica el nombre del grupo" in r.text
    assert _filas(cliente.get("/catalogo").text) == []


def test_cat_01_error_conserva_lo_escrito_y_reabre_el_dialogo_cu015(cliente: TestClient) -> None:
    """Tras un duplicado, el formulario vuelve con el nombre escrito y el diálogo marcado como
    abierto para que el podólogo lo corrija."""
    _crear(cliente, "Antiséptico")
    r = _crear(cliente, "antiséptico")
    assert 'value="antiséptico"' in r.text
    assert 'data-abierto="true"' in r.text

"""Utilidades para leer el HTML del Catálogo en los tests de integración de cat-01 y cat-02."""

from html.parser import HTMLParser

from fastapi.testclient import TestClient


class _Catalogo(HTMLParser):
    """Recoge filas de tablas (por clase de <tr>), pastillas de marca y campos inválidos."""

    def __init__(self) -> None:
        super().__init__()
        self.filas: dict[str, list[list[str]]] = {}
        self.marcas: list[dict[str, str | bool]] = []
        self.invalidos: set[str] = set()
        self._clase_fila: str | None = None
        self._fila: list[str] | None = None
        self._celda: list[str] | None = None
        self._marca: dict[str, str | bool] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        clases = (a.get("class") or "").split()
        if a.get("aria-invalid") == "true" and a.get("id"):
            self.invalidos.add(str(a["id"]))
        if tag == "tr" and any(c.startswith("fila-") for c in clases):
            self._clase_fila = next(c for c in clases if c.startswith("fila-"))
            self._fila = []
        elif tag == "td" and self._fila is not None:
            self._celda = []
        elif tag == "input" and self._celda is not None and a.get("type") != "hidden":
            # Una celda editable cuenta con su valor (o, vacía, con su marca de posición: «—»).
            self._celda.append(a.get("value") or a.get("placeholder") or "")
        elif tag == "a" and "marca" in clases:
            self._marca = {"texto": "", "actual": a.get("aria-current") == "true"}

    def handle_data(self, data: str) -> None:
        if self._celda is not None:
            self._celda.append(data)
        if self._marca is not None:
            self._marca["texto"] = str(self._marca["texto"]) + data

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._fila is not None and self._celda is not None:
            self._fila.append(" ".join("".join(self._celda).split()))
            self._celda = None
        elif tag == "tr" and self._fila is not None and self._clase_fila is not None:
            self.filas.setdefault(self._clase_fila, []).append(self._fila)
            self._fila = None
            self._clase_fila = None
        elif tag == "a" and self._marca is not None:
            self._marca["texto"] = " ".join(str(self._marca["texto"]).split())
            self.marcas.append(self._marca)
            self._marca = None


def leer(html: str) -> _Catalogo:
    p = _Catalogo()
    p.feed(html)
    return p


def crear_grupo(cliente: TestClient, nombre: str):  # type: ignore[no-untyped-def]
    return cliente.post("/catalogo/grupos", data={"nombre": nombre})


def crear_marca(cliente: TestClient, nombre: str):  # type: ignore[no-untyped-def]
    return cliente.post("/catalogo/marcas", data={"nombre": nombre})


def id_grupo(cliente: TestClient, nombre: str) -> int:
    """Id de un grupo ya creado, leído de la base de datos de la app de pruebas."""
    from sqlalchemy import select

    from app.db.models import GrupoFuncional

    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(GrupoFuncional.id).where(GrupoFuncional.nombre == nombre)))


def id_marca(cliente: TestClient, nombre: str) -> int:
    from sqlalchemy import select

    from app.db.models import Marca

    with cliente.app.state.sesiones() as s:  # type: ignore[attr-defined]
        return int(s.scalar(select(Marca.id).where(Marca.nombre == nombre)))


def alta(cliente: TestClient, **campos: str):  # type: ignore[no-untyped-def]
    """POST del alta de producto; por defecto, la «Hoja de bisturí nº 15» del paso 2."""
    datos = {
        "nombre": "Hoja de bisturí nº 15",
        "marca": "Swann-Morton",
        "grupo": "",
        "unidades": "100",
        "validez": "",
        "temperatura": "",
        **campos,
    }
    return cliente.post("/catalogo/productos", data=datos)

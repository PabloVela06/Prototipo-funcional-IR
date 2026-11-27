"""Páginas marcador de las pantallas que aún no existen (base-01, paso 2).

Cada funcionalidad sustituye su marcador por la pantalla real: al hacerlo, añade la clave de su
opción de menú (app/web/navegacion.py) a PANTALLAS_REALES y registra su propio router.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.web.navegacion import MENU
from app.web.plantillas import plantillas_de

router = APIRouter()

# Opciones de menú cuya pantalla ya existe; el resto se muestra como pendiente.
PANTALLAS_REALES = {
    "inicio",
    "inventario",
    "catalogo",
    "proveedores",
    "entradas",
    "caducidades",
    "compra",
    "pedidos",
    "perfil",
}
MARCADORES = tuple(o for o in MENU if o.clave not in PANTALLAS_REALES)


def _registrar(clave: str, titulo: str, ruta: str) -> None:
    @router.get(ruta, response_class=HTMLResponse, name=f"marcador_{clave}")
    def marcador(request: Request) -> HTMLResponse:
        return plantillas_de(request).TemplateResponse(
            request, "marcador.html", {"activa": clave, "titulo": titulo}
        )


for _o in MARCADORES:
    _registrar(_o.clave, _o.texto, _o.ruta)

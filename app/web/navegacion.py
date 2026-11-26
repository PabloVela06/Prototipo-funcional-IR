"""Opciones del menú lateral: orden, rutas y nodos de Figma en docs/ui.md."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Opcion:
    clave: str  # identifica la pantalla actual (lo que pasa cada router como `activa`)
    texto: str
    ruta: str
    icono: str  # static/icons/<icono>.svg


MENU: tuple[Opcion, ...] = (
    Opcion("inicio", "Inicio", "/", "home"),
    Opcion("inventario", "Inventario", "/inventario", "box"),
    Opcion("entradas", "Registrar entrada", "/entradas/nueva", "import"),
    Opcion("caducidades", "Caducidades", "/caducidades", "calendar"),
    Opcion("compra", "Compra sugerida", "/compra-sugerida", "cart"),
    Opcion("pedidos", "Pedidos", "/pedidos", "receipt"),
    Opcion("proveedores", "Proveedores", "/proveedores", "truck"),
    Opcion("catalogo", "Catálogo", "/catalogo", "category"),
    Opcion("perfil", "Perfil", "/perfil", "user"),
)

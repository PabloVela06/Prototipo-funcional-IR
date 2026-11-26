"""Textos de aviso compartidos por varias pantallas (presentación)."""

from sqlalchemy.orm import Session

from app.db.models import GrupoFuncional, Producto
from app.domain.grupos import stock_bajo

ERROR_CANTIDAD = "La cantidad no es válida: indica un número entero mayor o igual que cero."
ERROR_PREFERIDO = "Selecciona un producto de este grupo."
ERROR_ANADIR = "Selecciona un producto de otro grupo."
ERROR_DESTINO = "Indica el grupo al que pasa el producto."


def aviso_trasladado(producto: Producto) -> str:
    """CU-015 «Añadir»/«Quitar»: confirma el traslado de un producto a su nuevo grupo."""
    return (
        f"Producto trasladado: «{producto.nombre}» ({producto.marca.nombre}) "
        f"está ahora en «{producto.grupo.nombre}»."
    )


def aviso_preferido_guardado(sesion: Session, grupo: GrupoFuncional) -> str:
    """CU-008 paso 7: confirma la preferencia guardada (o que el grupo quedó sin ella)."""
    if grupo.producto_preferido_id is None:
        return "Preferencia guardada correctamente: el grupo no tiene producto preferido."
    p = sesion.get(Producto, grupo.producto_preferido_id)
    assert p is not None
    return f"Preferencia guardada correctamente: «{p.nombre}» ({p.marca.nombre})."


def aviso_stock_guardado(minimo: int, existencias: int) -> str:
    """CU-011 pasos 6-7: confirma el mínimo guardado y advierte si las existencias están por
    debajo (el correo lo envía la siguiente revisión diaria, CU-007) o si el mínimo es 0."""
    texto = f"Stock mínimo guardado: {minimo} u."
    if stock_bajo(existencias, minimo):
        texto += (
            f" Atención: las existencias ({existencias} u.) están por debajo del mínimo; "
            "el aviso por correo se enviará en la siguiente revisión diaria."
        )
    if minimo == 0:
        texto += " Este grupo no generará avisos de stock bajo."
    return texto

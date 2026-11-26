"""Textos de aviso compartidos por varias pantallas (presentación)."""

from app.domain.grupos import stock_bajo

ERROR_CANTIDAD = "La cantidad no es válida: indica un número entero mayor o igual que cero."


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

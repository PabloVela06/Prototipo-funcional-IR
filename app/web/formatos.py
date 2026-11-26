"""Formatos de presentación comunes (análisis, "Elementos comunes"): importes y fechas.

Son de presentación, no reglas de negocio: por eso viven aquí y no en app/domain/.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal


def euros(valor: Decimal | int | float | str) -> str:
    """12,5 → "12,50 €": coma decimal, dos decimales, sin separador de millar."""
    importe = Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{importe:.2f}".replace(".", ",") + " €"


def fecha(valor: date) -> str:
    """date(2026, 11, 25) → "25/11/2026"."""
    return valor.strftime("%d/%m/%Y")

"""Formatos de presentación comunes (análisis, "Elementos comunes"): importes y fechas.

Son de presentación, no reglas de negocio: por eso viven aquí y no en app/domain/.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal


def euros(valor: Decimal | int | float | str) -> str:
    """12,5 → "12,50 €": coma decimal, dos decimales, sin separador de millar."""
    importe = Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{importe:.2f}".replace(".", ",") + " €"


def url_corta(url: str) -> str:
    """ "https://frescopodologia.es/" → "frescopodologia.es": la URL sin esquema ni barra final."""
    sin_esquema = url.split("://", 1)[-1]
    return sin_esquema.rstrip("/")


def existencias_texto(unidades: int, envases: int) -> str:
    """300, 3 → "300 u. (3 envases)"; 100, 1 → "100 u. (1 envase)" (REGN-010)."""
    return f"{unidades} u. ({envases} envase{'' if envases == 1 else 's'})"


def fecha(valor: date) -> str:
    """date(2026, 11, 25) → "25/11/2026"."""
    return valor.strftime("%d/%m/%Y")


def existencias_compacto(unidades: int, envases: int) -> str:
    """300, 3 → "300 uds (3 env.)": las existencias de una fila del Inventario (CU-002)."""
    return f"{unidades} uds ({envases} env.)"


def euros_centimos(centimos: int) -> str:
    """1230 → "12,30 €": importes en céntimos enteros (pedidos)."""
    return euros(Decimal(centimos) / 100)

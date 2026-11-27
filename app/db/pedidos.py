"""Acceso a datos de los pedidos pendientes de recibir (pantalla 01).

Los pedidos aún no existen en el modelo: los crea la compra sugerida (CU-014). Hasta entonces no
hay ninguno pendiente; esta función es el punto donde se leerán.
"""

from sqlalchemy.orm import Session

from app.domain.inicio import PedidoPendiente


def pendientes_de_recibir(sesion: Session) -> list[PedidoPendiente]:
    return []

"""Acceso a datos de lotes y envases (CU-001)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Envase, Lote
from app.domain.stock import DatosEntrada, EstadoEnvase


def registrar_entrada(sesion: Session, datos: DatosEntrada) -> Lote:
    """CU-001 paso 7: crea el lote y sus envases «en stock» en una sola transacción."""
    lote = Lote(
        numero=datos.lote,
        caducidad=datos.caducidad,
        fecha_recepcion=datos.recepcion,
        producto_id=datos.producto_id,
        proveedor_id=datos.proveedor_id,
        envases=[Envase(estado=EstadoEnvase.EN_STOCK) for _ in range(datos.envases)],
    )
    sesion.add(lote)
    sesion.commit()
    return lote


def obtener_lote(sesion: Session, lote_id: int) -> Lote | None:
    return sesion.get(Lote, lote_id)


def envases_en_stock_por_producto(sesion: Session) -> dict[int, int]:
    """Envases en stock de cada producto (los productos sin envases en stock no aparecen)."""
    filas = sesion.execute(
        select(Lote.producto_id, func.count(Envase.id))
        .join(Envase, Envase.lote_id == Lote.id)
        .where(Envase.estado == EstadoEnvase.EN_STOCK)
        .group_by(Lote.producto_id)
    )
    return {producto_id: n for producto_id, n in filas}

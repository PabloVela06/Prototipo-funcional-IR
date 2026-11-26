"""Acceso a datos de las alertas de caducidad (CU-005)."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Alerta, Envase
from app.domain.alertas import AlertaNueva
from app.domain.stock import EstadoEnvase


def umbral_avisado_por_envase(sesion: Session) -> dict[int, int]:
    """El umbral más próximo (menor) del que ya se ha avisado, por envase."""
    filas = sesion.execute(
        select(Alerta.envase_id, func.min(Alerta.umbral)).group_by(Alerta.envase_id)
    )
    return {envase_id: umbral for envase_id, umbral in filas}


def crear_alertas(sesion: Session, nuevas: list[AlertaNueva], hoy: date) -> None:
    sesion.add_all(
        Alerta(
            envase_id=a.envase_id,
            umbral=a.umbral,
            producto=a.producto,
            lote=a.lote,
            fecha_limite=a.fecha_limite,
            dias_restantes=a.dias_restantes,
            fecha_creacion=hoy,
        )
        for a in nuevas
    )
    sesion.commit()


def pendientes_de_envio(sesion: Session) -> list[Alerta]:
    """Alertas sin enviar de envases aún en stock (CU-005 pasos 5-6)."""
    return list(
        sesion.scalars(
            select(Alerta)
            .join(Envase, Envase.id == Alerta.envase_id)
            .where(Alerta.fecha_envio.is_(None), Envase.estado == EstadoEnvase.EN_STOCK)
            .order_by(Alerta.id)
        )
    )


def marcar_enviadas(sesion: Session, alertas: list[Alerta], hoy: date) -> None:
    for a in alertas:
        a.fecha_envio = hoy
    sesion.commit()

"""Acceso a datos de las alertas de caducidad (CU-005)."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import stock as repo_stock
from app.db.models import Alerta, AlertaStock, Envase, GrupoFuncional, Producto
from app.domain.alertas import AlertaNueva, AlertaStockNueva, GrupoRevisable
from app.domain.stock import EstadoEnvase, existencias, existencias_de_grupo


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


def grupos_revisables(sesion: Session) -> list[GrupoRevisable]:
    """Todos los grupos con la suma de las existencias de sus productos (REGN-010, REGN-014)."""
    en_stock = repo_stock.envases_en_stock_por_producto(sesion)
    por_grupo: dict[int, list[int]] = {}
    for p in sesion.scalars(select(Producto)):
        por_grupo.setdefault(p.grupo_id, []).append(
            existencias(en_stock.get(p.id, 0), p.unidades_por_envase)
        )
    return [
        GrupoRevisable(
            g.id, g.nombre, existencias_de_grupo(por_grupo.get(g.id, [])), g.stock_minimo
        )
        for g in sesion.scalars(select(GrupoFuncional).order_by(GrupoFuncional.id))
    ]


def grupos_con_alerta_abierta(sesion: Session) -> set[int]:
    return set(
        sesion.scalars(select(AlertaStock.grupo_id).where(AlertaStock.fecha_resolucion.is_(None)))
    )


def crear_alertas_stock(sesion: Session, nuevas: list[AlertaStockNueva], hoy: date) -> None:
    sesion.add_all(
        AlertaStock(
            grupo_id=a.grupo_id,
            grupo=a.grupo,
            existencias=a.existencias,
            stock_minimo=a.stock_minimo,
            fecha_creacion=hoy,
        )
        for a in nuevas
    )
    sesion.commit()


def resolver_alertas_stock(sesion: Session, grupos: set[int], hoy: date) -> None:
    """El grupo se ha repuesto: cierra sus alertas abiertas."""
    if not grupos:
        return
    for a in sesion.scalars(
        select(AlertaStock).where(
            AlertaStock.grupo_id.in_(grupos), AlertaStock.fecha_resolucion.is_(None)
        )
    ):
        a.fecha_resolucion = hoy
    sesion.commit()


def pendientes_de_envio_stock(sesion: Session) -> list[AlertaStock]:
    """Alertas de stock bajo abiertas y sin enviar (CU-007 pasos 5-6)."""
    return list(
        sesion.scalars(
            select(AlertaStock)
            .where(AlertaStock.fecha_envio.is_(None), AlertaStock.fecha_resolucion.is_(None))
            .order_by(AlertaStock.id)
        )
    )


def marcar_enviadas_stock(sesion: Session, alertas: list[AlertaStock], hoy: date) -> None:
    for a in alertas:
        a.fecha_envio = hoy
    sesion.commit()


def ultimo_envio(sesion: Session) -> date | None:
    """Fecha del último aviso enviado (de caducidad o de stock bajo); None si no ha habido."""
    fechas = [
        sesion.scalar(select(func.max(Alerta.fecha_envio))),
        sesion.scalar(select(func.max(AlertaStock.fecha_envio))),
    ]
    return max((f for f in fechas if f is not None), default=None)

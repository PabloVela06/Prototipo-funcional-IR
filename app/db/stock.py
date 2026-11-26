"""Acceso a datos de lotes y envases (CU-001)."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Envase, Lote, Producto
from app.domain.stock import (
    DatosEntrada,
    DatosRetirada,
    EstadoEnvase,
    existencias,
    existencias_de_grupo,
)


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


def caducidades_en_stock_por_producto(sesion: Session) -> dict[int, list[date]]:
    """Caducidad del lote de cada envase en stock, por producto (CU-002: próxima fecha límite)."""
    filas = sesion.execute(
        select(Lote.producto_id, Lote.caducidad)
        .join(Envase, Envase.lote_id == Lote.id)
        .where(Envase.estado == EstadoEnvase.EN_STOCK)
    )
    resultado: dict[int, list[date]] = {}
    for producto_id, caducidad in filas:
        resultado.setdefault(producto_id, []).append(caducidad)
    return resultado


def existencias_del_grupo(sesion: Session, grupo_id: int) -> int:
    """Existencias de un grupo: la suma de las de sus productos (REGN-010, REGN-014)."""
    en_stock = envases_en_stock_por_producto(sesion)
    productos = sesion.scalars(select(Producto).where(Producto.grupo_id == grupo_id))
    return existencias_de_grupo(
        existencias(en_stock.get(p.id, 0), p.unidades_por_envase) for p in productos
    )


def lotes_de_producto(sesion: Session, producto_id: int) -> list[Lote]:
    """CU-002 paso 4: los lotes de un producto, del más reciente al más antiguo (recepción, id);
    cada lote con sus envases por orden de creación."""
    lotes = sesion.scalars(
        select(Lote)
        .where(Lote.producto_id == producto_id)
        .order_by(Lote.fecha_recepcion.desc(), Lote.id.desc())
    )
    return list(lotes)


def obtener_envase(sesion: Session, envase_id: int) -> Envase | None:
    return sesion.get(Envase, envase_id)


def hay_otro_envase_abierto(sesion: Session, producto_id: int, excepto_id: int) -> bool:
    """REGN-013: otro envase del producto, en stock y con fecha de apertura."""
    n = sesion.scalar(
        select(func.count(Envase.id))
        .join(Lote, Envase.lote_id == Lote.id)
        .where(
            Lote.producto_id == producto_id,
            Envase.id != excepto_id,
            Envase.estado == EstadoEnvase.EN_STOCK,
            Envase.fecha_apertura.is_not(None),
        )
    )
    return bool(n)


def registrar_apertura(sesion: Session, envase: Envase, apertura: date) -> None:
    """CU-003 paso 4: guarda la fecha de apertura del envase."""
    envase.fecha_apertura = apertura
    sesion.commit()


def registrar_retirada(sesion: Session, envase: Envase, datos: DatosRetirada) -> None:
    """CU-004 paso 6: el envase pasa a «fuera de stock» con la fecha y el motivo de la retirada."""
    envase.estado = EstadoEnvase.FUERA_DE_STOCK
    envase.fecha_retirada = datos.fecha
    envase.motivo_retirada = datos.motivo
    sesion.commit()


def envases_en_stock(sesion: Session) -> list[Envase]:
    """REGN-003: todos los envases en stock (con su lote y producto cargables por relación)."""
    return list(sesion.scalars(select(Envase).where(Envase.estado == EstadoEnvase.EN_STOCK)))

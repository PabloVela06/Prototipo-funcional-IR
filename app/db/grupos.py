"""Acceso a datos de los grupos funcionales (CU-015)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GrupoFuncional
from app.domain.grupos import clave_nombre


def listar(sesion: Session) -> list[GrupoFuncional]:
    return list(sesion.scalars(select(GrupoFuncional).order_by(GrupoFuncional.clave)))


def obtener(sesion: Session, grupo_id: int) -> GrupoFuncional | None:
    return sesion.get(GrupoFuncional, grupo_id)


def crear(sesion: Session, nombre: str) -> GrupoFuncional:
    """CU-015 paso 5: registra el grupo sin productos, sin stock mínimo y sin producto preferido.
    `nombre` llega ya validado y normalizado por app.domain.grupos."""
    grupo = GrupoFuncional(nombre=nombre, clave=clave_nombre(nombre))
    sesion.add(grupo)
    sesion.commit()
    return grupo


def fijar_stock_minimo(sesion: Session, grupo: GrupoFuncional, valor: int) -> None:
    """CU-011 paso 6: registra el stock mínimo (unidades) ya validado."""
    grupo.stock_minimo = valor
    sesion.commit()


def fijar_preferido(sesion: Session, grupo: GrupoFuncional, producto_id: int | None) -> None:
    """CU-008 paso 6: registra el producto preferido ya validado (None = sin preferencia)."""
    grupo.producto_preferido_id = producto_id
    sesion.commit()

"""Modelos de persistencia (clases del modelo conceptual del análisis)."""

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GrupoFuncional(Base):
    __tablename__ = "grupos_funcionales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    # Nombre normalizado y en minúsculas: garantiza en la base de datos que no hay dos grupos con
    # el mismo nombre (CU-015 paso 4), también si dos peticiones coinciden.
    clave: Mapped[str] = mapped_column(unique=True)
    stock_minimo: Mapped[int | None] = mapped_column(default=None)  # unidades (REGN-014)


class Marca(Base):
    __tablename__ = "marcas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    clave: Mapped[str] = mapped_column(unique=True)  # como GrupoFuncional.clave (CU-019 paso 4)


class Proveedor(Base):
    __tablename__ = "proveedores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    clave: Mapped[str] = mapped_column(unique=True)  # como GrupoFuncional.clave (CU-012 paso 4)
    correo: Mapped[str | None] = mapped_column(default=None)
    telefono: Mapped[str | None] = mapped_column(default=None)
    url: Mapped[str | None] = mapped_column(default=None)  # su web: de ella se leen los precios


class Producto(Base):
    __tablename__ = "productos"
    # No hay dos productos con el mismo nombre y la misma marca (CU-010 paso 4).
    __table_args__ = (UniqueConstraint("clave", "marca_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    clave: Mapped[str]
    marca_id: Mapped[int] = mapped_column(ForeignKey("marcas.id"))
    grupo_id: Mapped[int] = mapped_column(ForeignKey("grupos_funcionales.id"))
    unidades_por_envase: Mapped[int]
    validez_meses: Mapped[int | None] = mapped_column(default=None)  # tras la apertura (RQF-004)
    temperatura_max: Mapped[int | None] = mapped_column(default=None)  # °C (RQF-021)

    marca: Mapped[Marca] = relationship()
    grupo: Mapped[GrupoFuncional] = relationship()

"""Modelos de persistencia (clases del modelo conceptual del análisis)."""

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GrupoFuncional(Base):
    __tablename__ = "grupos_funcionales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    # Nombre normalizado y en minúsculas: garantiza en la base de datos que no hay dos grupos con
    # el mismo nombre (CU-015 paso 4), también si dos peticiones coinciden.
    clave: Mapped[str] = mapped_column(unique=True)
    stock_minimo: Mapped[int | None] = mapped_column(default=None)  # unidades (REGN-014)

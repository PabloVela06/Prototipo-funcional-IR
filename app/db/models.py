"""Modelos de persistencia (clases del modelo conceptual del análisis)."""

from datetime import date

from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.domain.stock import EstadoEnvase, MotivoRetirada


class GrupoFuncional(Base):
    __tablename__ = "grupos_funcionales"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    # Nombre normalizado y en minúsculas: garantiza en la base de datos que no hay dos grupos con
    # el mismo nombre (CU-015 paso 4), también si dos peticiones coinciden.
    clave: Mapped[str] = mapped_column(unique=True)
    stock_minimo: Mapped[int | None] = mapped_column(default=None)  # unidades (REGN-014)
    # Producto preferido (CU-008): debe ser de este grupo (REGN-006, lo valida app.domain.grupos).
    # `use_alter` porque grupos y productos se referencian entre sí.
    producto_preferido_id: Mapped[int | None] = mapped_column(
        ForeignKey("productos.id", use_alter=True, name="fk_grupo_producto_preferido"),
        default=None,
    )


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


class Perfil(Base):
    """Perfil del usuario único (ACT-001): una sola fila, id=1. `correo` recibe las alertas."""

    __tablename__ = "perfil"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str | None] = mapped_column(default=None)
    correo: Mapped[str]
    telefono: Mapped[str | None] = mapped_column(default=None)
    codigo_postal: Mapped[str | None] = mapped_column(default=None)
    direccion: Mapped[str | None] = mapped_column(default=None)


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
    grupo: Mapped[GrupoFuncional] = relationship(foreign_keys=[grupo_id])


class Lote(Base):
    """Un envío de un producto con su fecha de caducidad (REGN-011, RQI-006). Cada entrada crea su
    propio lote, con su fecha de recepción: no hay unicidad por número de lote (ADR-007)."""

    __tablename__ = "lotes"

    id: Mapped[int] = mapped_column(primary_key=True)
    numero: Mapped[str]
    caducidad: Mapped[date]
    fecha_recepcion: Mapped[date]
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    # Opcional: en una entrada sin pedido el podólogo puede indicar el proveedor (CU-001).
    proveedor_id: Mapped[int | None] = mapped_column(ForeignKey("proveedores.id"), default=None)
    # Línea del pedido por la que llegó (CU-001, REGN-016); vacía en una entrada sin pedido.
    linea_id: Mapped[int | None] = mapped_column(ForeignKey("lineas_pedido.id"), default=None)

    producto: Mapped[Producto] = relationship()
    proveedor: Mapped[Proveedor | None] = relationship()
    linea: Mapped["LineaPedido | None"] = relationship()
    envases: Mapped[list["Envase"]] = relationship(back_populates="lote", order_by="Envase.id")


class Envase(Base):
    """Un envase de un lote (RQI-005). `fecha_apertura` y `motivo_retirada` quedan vacíos hasta
    CU-003 y CU-004; se crean ya porque ADR-002 no tiene migraciones."""

    __tablename__ = "envases"

    id: Mapped[int] = mapped_column(primary_key=True)
    lote_id: Mapped[int] = mapped_column(ForeignKey("lotes.id"))
    estado: Mapped[EstadoEnvase] = mapped_column(Enum(EstadoEnvase), default=EstadoEnvase.EN_STOCK)
    fecha_apertura: Mapped[date | None] = mapped_column(default=None)
    motivo_retirada: Mapped[MotivoRetirada | None] = mapped_column(
        Enum(MotivoRetirada), default=None
    )
    fecha_retirada: Mapped[date | None] = mapped_column(default=None)  # la rellenará CU-004

    lote: Mapped[Lote] = relationship(back_populates="envases")


class Alerta(Base):
    """Aviso de proximidad de caducidad de un envase (CU-005). `fecha_envio` vacía = el correo aún
    no ha salido: la alerta sigue en el panel y se reenvía en la siguiente revisión."""

    __tablename__ = "alertas"

    id: Mapped[int] = mapped_column(primary_key=True)
    envase_id: Mapped[int] = mapped_column(ForeignKey("envases.id"))
    umbral: Mapped[int]  # 30, 15 o 3 días
    producto: Mapped[str]
    lote: Mapped[str]
    fecha_limite: Mapped[date]
    dias_restantes: Mapped[int]
    fecha_creacion: Mapped[date]
    fecha_envio: Mapped[date | None] = mapped_column(default=None)


class AlertaStock(Base):
    """Aviso de stock bajo de un grupo funcional (CU-007). Abierta mientras `fecha_resolucion` está
    vacía (el grupo sigue bajo su mínimo: no se avisa otra vez). `fecha_envio` vacía = el correo aún
    no ha salido y se reintenta en la siguiente revisión."""

    __tablename__ = "alertas_stock"

    id: Mapped[int] = mapped_column(primary_key=True)
    grupo_id: Mapped[int] = mapped_column(ForeignKey("grupos_funcionales.id"))
    grupo: Mapped[str]
    existencias: Mapped[int]
    stock_minimo: Mapped[int]
    fecha_creacion: Mapped[date]
    fecha_envio: Mapped[date | None] = mapped_column(default=None)
    fecha_resolucion: Mapped[date | None] = mapped_column(default=None)


class Pedido(Base):
    """Pedido registrado al aceptar la compra sugerida, uno por proveedor (CU-014, REGN-015). Los
    pedidos aceptados a la vez comparten `fecha_realizacion` y forman una compra (REGN-017).
    `fecha_entrega` vacía = pendiente de recibir. Importes en céntimos enteros."""

    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    proveedor_id: Mapped[int] = mapped_column(ForeignKey("proveedores.id"))
    fecha_realizacion: Mapped[date]
    fecha_entrega: Mapped[date | None] = mapped_column(default=None)
    gastos_centimos: Mapped[int]  # gastos de envío aplicados al aceptar (REGN-007)

    proveedor: Mapped[Proveedor] = relationship()
    lineas: Mapped[list["LineaPedido"]] = relationship(
        back_populates="pedido", order_by="LineaPedido.id"
    )


class LineaPedido(Base):
    """Línea de un pedido: `precio_centimos` por envase queda congelado al registrar (REGN-015)."""

    __tablename__ = "lineas_pedido"

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    envases: Mapped[int]
    precio_centimos: Mapped[int]
    # Envases recibidos hasta ahora (REGN-015); los incrementa el registro de entrada del pedido.
    envases_recibidos: Mapped[int] = mapped_column(default=0)

    pedido: Mapped[Pedido] = relationship(back_populates="lineas")
    producto: Mapped[Producto] = relationship()

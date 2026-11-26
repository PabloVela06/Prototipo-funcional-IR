"""Acceso a datos de marcas y productos (CU-010, CU-019, RQF-019)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Marca, Producto
from app.domain.grupos import clave_nombre
from app.domain.productos import DatosProducto


def listar_marcas(sesion: Session) -> list[Marca]:
    return list(sesion.scalars(select(Marca).order_by(Marca.clave)))


def obtener_marca(sesion: Session, marca_id: int) -> Marca | None:
    return sesion.get(Marca, marca_id)


def crear_marca(sesion: Session, nombre: str) -> Marca:
    """CU-019 paso 4: registra la marca. `nombre` llega validado y normalizado."""
    marca = Marca(nombre=nombre, clave=clave_nombre(nombre))
    sesion.add(marca)
    sesion.commit()
    return marca


def listar_productos(sesion: Session) -> list[Producto]:
    return list(sesion.scalars(select(Producto).order_by(Producto.id)))


def obtener_producto(sesion: Session, producto_id: int) -> Producto | None:
    return sesion.get(Producto, producto_id)


def productos_de_marca(sesion: Session, marca_id: int) -> list[Producto]:
    """RQF-019: los productos de una marca (cada uno con su grupo funcional)."""
    return list(
        sesion.scalars(
            select(Producto).where(Producto.marca_id == marca_id).order_by(Producto.clave)
        )
    )


def productos_por_grupo(sesion: Session) -> dict[int, int]:
    """Número de productos de cada grupo funcional (los grupos sin productos no aparecen)."""
    filas = sesion.execute(select(Producto.grupo_id, func.count()).group_by(Producto.grupo_id))
    return {grupo_id: n for grupo_id, n in filas}


def crear_producto(sesion: Session, datos: DatosProducto) -> Producto:
    """CU-010 pasos 3 y 6: registra el producto y, si la marca no estaba registrada, también la
    marca, en una sola transacción (si algo falla no queda nada)."""
    clave_marca = clave_nombre(datos.marca)
    marca = sesion.scalar(select(Marca).where(Marca.clave == clave_marca))
    if marca is None:
        marca = Marca(nombre=datos.marca, clave=clave_marca)
        sesion.add(marca)
    producto = Producto(
        nombre=datos.nombre,
        clave=clave_nombre(datos.nombre),
        marca=marca,
        grupo_id=datos.grupo_id,
        unidades_por_envase=datos.unidades_por_envase,
        validez_meses=datos.validez_meses,
        temperatura_max=datos.temperatura_max,
    )
    sesion.add(producto)
    sesion.commit()
    return producto

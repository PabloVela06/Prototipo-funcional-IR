"""Acceso a datos de los proveedores (CU-012, CU-018)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Proveedor
from app.domain.grupos import clave_nombre
from app.domain.proveedores import DatosProveedor


def listar(sesion: Session) -> list[Proveedor]:
    return list(sesion.scalars(select(Proveedor).order_by(Proveedor.clave)))


def obtener(sesion: Session, proveedor_id: int) -> Proveedor | None:
    return sesion.get(Proveedor, proveedor_id)


def crear(sesion: Session, datos: DatosProveedor) -> Proveedor:
    """CU-012 paso 6: registra el proveedor con los datos ya validados."""
    proveedor = Proveedor(
        nombre=datos.nombre,
        clave=clave_nombre(datos.nombre),
        correo=datos.correo,
        telefono=datos.telefono,
        url=datos.url,
    )
    sesion.add(proveedor)
    sesion.commit()
    return proveedor


def actualizar(sesion: Session, proveedor: Proveedor, datos: DatosProveedor) -> None:
    """CU-018 paso 6: guarda los datos de contacto nuevos."""
    proveedor.nombre = datos.nombre
    proveedor.clave = clave_nombre(datos.nombre)
    proveedor.correo = datos.correo
    proveedor.telefono = datos.telefono
    proveedor.url = datos.url
    sesion.commit()

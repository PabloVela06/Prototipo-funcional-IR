"""Acceso a datos de los grupos funcionales (CU-015)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GrupoFuncional, Producto
from app.domain.grupos import clave_nombre, preferido_tras_traslado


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


def renombrar(sesion: Session, grupo: GrupoFuncional, nombre: str) -> None:
    """CU-015 «Renombrar»: `nombre` llega validado y normalizado por app.domain.grupos."""
    grupo.nombre = nombre
    grupo.clave = clave_nombre(nombre)
    sesion.commit()


def trasladar_producto(sesion: Session, producto: Producto, destino: GrupoFuncional) -> None:
    """CU-015 «Añadir»/«Quitar»: el producto pasa al grupo de destino. Si era el preferido de su
    grupo anterior, éste queda sin preferido (REGN-006). Las existencias se calculan por grupo."""
    origen = sesion.get(GrupoFuncional, producto.grupo_id)
    if origen is not None:
        origen.producto_preferido_id = preferido_tras_traslado(
            origen.producto_preferido_id, producto.id
        )
    producto.grupo_id = destino.id
    sesion.commit()


def eliminar(sesion: Session, grupo: GrupoFuncional) -> None:
    """CU-015 «Eliminar»: borra el grupo (ya comprobado que no tiene productos)."""
    sesion.delete(grupo)
    sesion.commit()

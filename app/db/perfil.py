"""Acceso a datos del perfil del usuario único (ACT-001)."""

from sqlalchemy.orm import Session

from app.db.models import Perfil
from app.domain.perfil import DatosPerfil

PERFIL_ID = 1


def obtener(sesion: Session) -> Perfil | None:
    return sesion.get(Perfil, PERFIL_ID)


def guardar(sesion: Session, datos: DatosPerfil) -> None:
    """Crea la fila del perfil la primera vez y la actualiza después."""
    perfil = obtener(sesion) or Perfil(id=PERFIL_ID, correo=datos.correo)
    perfil.nombre = datos.nombre
    perfil.correo = datos.correo
    perfil.telefono = datos.telefono
    perfil.codigo_postal = datos.codigo_postal
    perfil.direccion = datos.direccion
    sesion.add(perfil)
    sesion.commit()

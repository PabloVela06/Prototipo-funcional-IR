"""Perfil del usuario (ACT-001): datos de contacto y correo de las alertas (RQF-012, RINT-001).

Solo el correo es obligatorio y debe tener formato válido; el resto son texto libre. Funciones
puras: no conocen la base de datos ni la web.
"""

from dataclasses import dataclass

from app.domain.errores import DatosIncorrectos
from app.domain.grupos import normalizar_nombre
from app.domain.proveedores import correo_valido

__all__ = ["DatosIncorrectos", "DatosPerfil", "validar_perfil"]


@dataclass(frozen=True)
class DatosPerfil:
    nombre: str | None
    correo: str
    telefono: str | None
    codigo_postal: str | None
    direccion: str | None


def validar_perfil(
    *, nombre: str, correo: str, telefono: str, codigo_postal: str, direccion: str
) -> DatosPerfil:
    """Lanza DatosIncorrectos(["correo"]) si el correo falta o no tiene forma nombre@dominio.ext."""
    correo_ok = correo.strip()
    if not correo_valido(correo_ok):
        raise DatosIncorrectos(["correo"])
    return DatosPerfil(
        nombre=normalizar_nombre(nombre) or None,
        correo=correo_ok,
        telefono=normalizar_nombre(telefono) or None,
        codigo_postal=normalizar_nombre(codigo_postal) or None,
        direccion=normalizar_nombre(direccion) or None,
    )

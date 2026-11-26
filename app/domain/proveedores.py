"""Proveedores (SUBS proveedores): reglas de los datos de contacto.

CU-012 (registrar un proveedor), CU-018 (modificar un proveedor), RQF-014 y REST-003: solo se
guardan nombre, correo, teléfono y URL; precios, pedido mínimo y gastos de envío se leen de la web
del proveedor (ADR-006). Funciones puras: no conocen la base de datos ni la web.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from app.domain.errores import DatosIncorrectos
from app.domain.grupos import clave_nombre, normalizar_nombre

__all__ = [
    "DatosIncorrectos",
    "DatosProveedor",
    "ProveedorDuplicado",
    "comprobar_nombre_libre",
    "correo_valido",
    "validar_proveedor",
]

_CORREO = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
# Esquema http(s) opcional, dominio con al menos un punto, puerto y ruta opcionales, sin espacios.
_URL = re.compile(
    r"(?P<esquema>https?://)?[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+(:[0-9]+)?(/\S*)?",
    re.IGNORECASE,
)


def correo_valido(correo: str) -> bool:
    """True si el texto tiene forma nombre@dominio.ext (sin espacios)."""
    return _CORREO.fullmatch(correo) is not None


class ProveedorDuplicado(ValueError):
    """CU-012 paso 4 / CU-018 paso 6: ya existe un proveedor con ese nombre."""


@dataclass(frozen=True)
class DatosProveedor:
    nombre: str
    correo: str | None
    telefono: str | None
    url: str | None  # siempre con esquema (https:// si no se escribió)


def validar_proveedor(*, nombre: str, correo: str, telefono: str, url: str) -> DatosProveedor:
    """Valida los datos del formulario de alta o de edición.

    Obligatorio: nombre. Opcionales: correo (si se escribe, con forma nombre@dominio.ext), teléfono
    (texto libre) y URL (con o sin esquema; se guarda con https:// si falta). Lanza DatosIncorrectos
    con los campos incorrectos, en el orden del formulario.
    """
    incorrectos: list[str] = []
    nombre_ok = normalizar_nombre(nombre)
    correo_ok = correo.strip()
    url_ok = url.strip()

    if not nombre_ok:
        incorrectos.append("nombre")
    if correo_ok and not correo_valido(correo_ok):
        incorrectos.append("correo")
    if url_ok and not _URL.fullmatch(url_ok):
        incorrectos.append("url")
    if incorrectos:
        raise DatosIncorrectos(incorrectos)

    if url_ok and not re.match(r"https?://", url_ok, re.IGNORECASE):
        url_ok = "https://" + url_ok
    return DatosProveedor(
        nombre=nombre_ok,
        correo=correo_ok or None,
        telefono=normalizar_nombre(telefono) or None,
        url=url_ok or None,
    )


def comprobar_nombre_libre(nombre: str, otros: Iterable[str]) -> None:
    """Lanza ProveedorDuplicado si `otros` ya incluye ese nombre (sin distinguir mayúsculas ni
    espacios de más; los acentos cuentan). En una edición, `otros` excluye al propio proveedor."""
    if clave_nombre(nombre) in {clave_nombre(o) for o in otros}:
        raise ProveedorDuplicado

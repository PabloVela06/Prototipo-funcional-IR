"""Grupos funcionales (SUBS productos): reglas del nombre y estado de un grupo.

CU-015 (gestionar los grupos funcionales), RQF-022 y REGN-014 (stock mínimo por grupo).
Funciones puras: no conocen la base de datos ni la web.
"""

from collections.abc import Iterable
from enum import Enum


class NombreVacio(ValueError):
    """CU-015: el grupo necesita un nombre."""


class NombreDuplicado(ValueError):
    """CU-015 paso 4: ya existe un grupo funcional con ese nombre."""


class EstadoGrupo(Enum):
    SIN_EXISTENCIAS = "Sin existencias"
    STOCK_BAJO = "Stock bajo"
    CORRECTO = "Correcto"


def normalizar_nombre(nombre: str) -> str:
    """Quita los espacios de los bordes y reduce los espacios seguidos a uno."""
    return " ".join(nombre.split())


def clave_nombre(nombre: str) -> str:
    """Clave de comparación: sin distinguir mayúsculas ni espacios de más; los acentos cuentan
    (decisión del usuario, 2026-11-26)."""
    return normalizar_nombre(nombre).casefold()


def validar_nuevo(nombre: str, existentes: Iterable[str]) -> str:
    """Devuelve el nombre normalizado de un grupo nuevo o lanza NombreVacio / NombreDuplicado."""
    limpio = normalizar_nombre(nombre)
    if not limpio:
        raise NombreVacio
    if clave_nombre(limpio) in {clave_nombre(e) for e in existentes}:
        raise NombreDuplicado
    return limpio


def estado_grupo(existencias: int, stock_minimo: int | None) -> EstadoGrupo:
    """Sin existencias (0 unidades) | Stock bajo (la suma baja del mínimo, REGN-014) | Correcto."""
    if existencias == 0:
        return EstadoGrupo.SIN_EXISTENCIAS
    if stock_minimo is not None and existencias < stock_minimo:
        return EstadoGrupo.STOCK_BAJO
    return EstadoGrupo.CORRECTO

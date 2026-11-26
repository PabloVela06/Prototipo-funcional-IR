"""Grupos funcionales (SUBS productos): reglas del nombre y estado de un grupo.

CU-015 (gestionar los grupos funcionales), RQF-022 y REGN-014 (stock mínimo por grupo).
Funciones puras: no conocen la base de datos ni la web.
"""

from collections.abc import Collection, Iterable
from enum import Enum

from app.domain.valores import entero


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


class StockMinimoNoValido(ValueError):
    """CU-011 «Cantidad no válida»: el stock mínimo no es un entero mayor o igual que cero."""


def validar_stock_minimo(texto: str) -> int:
    """CU-011 paso 5: un entero ≥ 0 (0 = sin avisos de stock bajo); si no, StockMinimoNoValido."""
    valor = entero(texto)
    if valor is None or valor < 0:
        raise StockMinimoNoValido
    return valor


def stock_bajo(existencias: int, stock_minimo: int | None) -> bool:
    """REGN-014: stock bajo cuando la suma de las existencias baja del mínimo. Sin mínimo, o con 0,
    nunca lo hay."""
    return stock_minimo is not None and existencias < stock_minimo


def progreso(existencias: int, stock_minimo: int | None) -> float | None:
    """Fracción (0 a 1, con tope) de existencias frente al mínimo; None sin mínimo o con 0."""
    if not stock_minimo:
        return None
    return min(1.0, existencias / stock_minimo)


class PreferidoNoValido(ValueError):
    """REGN-006: el producto preferido debe pertenecer al propio grupo funcional."""


def validar_preferido(texto: str, productos_del_grupo: Collection[int]) -> int | None:
    """CU-008 paso 5: «sin preferencia» (vacío) → None; un producto del grupo → su id; cualquier
    otra cosa (otro grupo, inexistente, no numérico) → PreferidoNoValido (REGN-006)."""
    if not texto.strip():
        return None
    valor = entero(texto)
    if valor is None or valor not in productos_del_grupo:
        raise PreferidoNoValido
    return valor

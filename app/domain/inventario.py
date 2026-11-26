"""Inventario (CU-002): próxima fecha límite de uso, estado por caducidad y filtros.

Funciones puras: reciben `hoy` del Reloj (ADR-003). Los umbrales son los de los avisos
(ADR-005: 30, 15, 3 y 0 días).
"""

import calendar
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import Enum

from app.domain.grupos import clave_nombre

DIAS_URGENTE = 3
DIAS_PROXIMO = 30


class CategoriaCaducidad(Enum):
    CADUCADO = "caducado"
    URGENTE = "urgente"
    PROXIMO = "proximo"
    CORRECTO = "correcto"


@dataclass(frozen=True)
class EstadoCaducidad:
    categoria: CategoriaCaducidad
    texto: str  # «Caducado», «3 días» o «Correcto»


def proxima_fecha_limite(caducidades: Iterable[date]) -> date | None:
    """CU-002 paso 2: la fecha límite más cercana de los envases en stock (su caducidad de lote;
    la fecha de apertura se tendrá en cuenta con CU-003)."""
    return min(caducidades, default=None)


def sumar_meses(fecha: date, meses: int) -> date:
    """La misma fecha `meses` después; si el día no existe en el mes final, el último día de ese mes
    (31/08 + 6 meses = 28/02)."""
    total = fecha.year * 12 + fecha.month - 1 + meses
    anio, mes = divmod(total, 12)
    mes += 1
    dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
    return date(anio, mes, dia)


def fecha_limite_uso(caducidad: date, apertura: date | None, validez_meses: int | None) -> date:
    """REGN-001: la más próxima entre la caducidad del lote y la apertura más la validez tras la
    apertura; sin apertura o sin validez, la caducidad."""
    if apertura is None or validez_meses is None:
        return caducidad
    return min(caducidad, sumar_meses(apertura, validez_meses))


def estado_caducidad(fecha: date | None, hoy: date) -> EstadoCaducidad | None:
    """Estado de un producto según su próxima fecha límite; None si no tiene (sin existencias).
    Hoy todavía es válido (como en CU-001): «Caducado» es solo una fecha anterior a hoy."""
    if fecha is None:
        return None
    dias = (fecha - hoy).days
    if dias < 0:
        return EstadoCaducidad(CategoriaCaducidad.CADUCADO, "Caducado")
    if dias <= DIAS_PROXIMO:
        texto = f"{dias} día{'' if dias == 1 else 's'}"
        urgente = dias <= DIAS_URGENTE
        categoria = CategoriaCaducidad.URGENTE if urgente else CategoriaCaducidad.PROXIMO
        return EstadoCaducidad(categoria, texto)
    return EstadoCaducidad(CategoriaCaducidad.CORRECTO, "Correcto")


def coincide(
    nombre: str,
    marca_id: int,
    categoria: CategoriaCaducidad | None,
    *,
    buscar: str = "",
    marca_filtro: int | None = None,
    estado: CategoriaCaducidad | None = None,
) -> bool:
    """CU-002: un producto cumple el filtro si cumple todos los criterios indicados (nombre
    contiene el texto, marca igual, estado igual). Sin existencias no cumple ningún estado."""
    if buscar.strip() and clave_nombre(buscar) not in clave_nombre(nombre):
        return False
    if marca_filtro is not None and marca_id != marca_filtro:
        return False
    return estado is None or categoria == estado


class VistaCaducidad(Enum):
    """Pestañas de la pantalla de caducidades (RQF-009)."""

    PROXIMOS = "proximos"  # caducados y próximos (≤ DIAS_PROXIMO)
    CADUCADOS = "caducados"
    TODOS = "todos"


def en_vista(categoria: CategoriaCaducidad, vista: VistaCaducidad) -> bool:
    """¿Un envase con esa categoría de caducidad aparece en la pestaña?"""
    if vista == VistaCaducidad.TODOS:
        return True
    if vista == VistaCaducidad.CADUCADOS:
        return categoria == CategoriaCaducidad.CADUCADO
    return categoria != CategoriaCaducidad.CORRECTO


def coincide_envase(producto: str, lote: str, buscar: str) -> bool:
    """La búsqueda (sin mayúsculas) está en el nombre del producto o en el número de lote."""
    if not buscar.strip():
        return True
    clave = clave_nombre(buscar)
    return clave in clave_nombre(producto) or clave in clave_nombre(lote)

"""Marcas y alta de productos (SUBS productos): reglas del alta.

CU-010 (dar de alta un producto), CU-019 (registrar una marca), RQF-021 (temperatura máxima).
Funciones puras: no conocen la base de datos ni la web. Reciben el texto tal como llega del
formulario y devuelven datos ya validados.
"""

import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass

from app.domain.grupos import NombreVacio, clave_nombre, normalizar_nombre


class MarcaDuplicada(ValueError):
    """CU-019 paso 4: ya existe una marca con ese nombre."""


class ProductoDuplicado(ValueError):
    """CU-010 paso 4: ya existe un producto con el mismo nombre y la misma marca."""


class DatosIncorrectos(ValueError):
    """CU-010 paso 4: faltan datos obligatorios o alguno no es válido. `campos` los nombra."""

    def __init__(self, campos: list[str]) -> None:
        super().__init__(", ".join(campos))
        self.campos = campos


@dataclass(frozen=True)
class DatosProducto:
    nombre: str
    marca: str
    grupo_id: int
    unidades_por_envase: int
    validez_meses: int | None  # opcional (RQF-004)
    temperatura_max: int | None  # °C, opcional (RQF-021, REST-009)


def validar_marca(nombre: str, existentes: Iterable[str]) -> str:
    """Devuelve el nombre normalizado de una marca nueva o lanza NombreVacio / MarcaDuplicada."""
    limpio = normalizar_nombre(nombre)
    if not limpio:
        raise NombreVacio
    if clave_nombre(limpio) in {clave_nombre(e) for e in existentes}:
        raise MarcaDuplicada
    return limpio


def _entero(texto: str) -> int | None:
    """Un número entero (con signo opcional) o None si el texto no lo es."""
    t = texto.strip()
    return int(t) if re.fullmatch(r"-?[0-9]+", t) else None


def validar_producto(
    *,
    nombre: str,
    marca: str,
    grupo: str,
    unidades: str,
    validez: str,
    temperatura: str,
    grupos_validos: Collection[int],
) -> DatosProducto:
    """Valida los datos del formulario de alta (CU-010 pasos 3-4).

    Obligatorios: nombre, marca, grupo funcional existente y unidades por envase (entero > 0).
    Opcionales: validez tras la apertura (entero > 0, en meses) y temperatura máxima (entero, °C).
    Lanza DatosIncorrectos con todos los campos incorrectos, en el orden del formulario.
    """
    incorrectos: list[str] = []
    nombre_ok = normalizar_nombre(nombre)
    marca_ok = normalizar_nombre(marca)
    grupo_id = _entero(grupo)
    n_unidades = _entero(unidades)
    n_validez = _entero(validez) if validez.strip() else None
    n_temperatura = _entero(temperatura) if temperatura.strip() else None

    if not nombre_ok:
        incorrectos.append("nombre")
    if not marca_ok:
        incorrectos.append("marca")
    if grupo_id is None or grupo_id not in grupos_validos:
        incorrectos.append("grupo")
    if n_unidades is None or n_unidades <= 0:
        incorrectos.append("unidades")
    if validez.strip() and (n_validez is None or n_validez <= 0):
        incorrectos.append("validez")
    if temperatura.strip() and n_temperatura is None:
        incorrectos.append("temperatura")
    if incorrectos:
        raise DatosIncorrectos(incorrectos)

    assert grupo_id is not None and n_unidades is not None
    return DatosProducto(nombre_ok, marca_ok, grupo_id, n_unidades, n_validez, n_temperatura)


def comprobar_producto_nuevo(datos: DatosProducto, existentes: Iterable[tuple[str, str]]) -> None:
    """Lanza ProductoDuplicado si ya hay un producto con el mismo nombre y marca.

    `existentes` son pares (nombre, marca). Se comparan sin distinguir mayúsculas ni espacios de
    más; los acentos cuentan.
    """
    clave = (clave_nombre(datos.nombre), clave_nombre(datos.marca))
    if clave in {(clave_nombre(n), clave_nombre(m)) for n, m in existentes}:
        raise ProductoDuplicado

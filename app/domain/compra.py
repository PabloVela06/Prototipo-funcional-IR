"""Compra sugerida: qué reponer y cuánto (CU-009 pasos 2 y 4; REGN-006, REGN-012, REGN-018).

Funciones puras: reciben los datos ya leídos (grupos, productos con su precio del catálogo y
productos con envases próximos a caducar) y devuelven la sugerencia. No registran nada (REGN-008).
`precio` es el precio por envase más barato entre los proveedores; `None` = el producto no tiene
precio en ningún proveedor, es decir, no está disponible para la compra (REGN-018).
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import Enum

from app.domain.grupos import stock_bajo


class Motivo(Enum):
    STOCK_BAJO = "Stock bajo"
    CADUCIDAD = "Caducidad próxima"


@dataclass(frozen=True)
class ProductoDeGrupo:
    producto_id: int
    nombre: str
    unidades_por_envase: int
    precio: Decimal | None


@dataclass(frozen=True)
class GrupoParaCompra:
    grupo_id: int
    nombre: str
    existencias: int  # unidades (REGN-010)
    stock_minimo: int | None
    preferido_id: int | None
    productos: tuple[ProductoDeGrupo, ...]


@dataclass(frozen=True)
class LineaSugerida:
    producto_id: int
    producto: str
    grupo_id: int
    grupo: str
    envases: int
    precio: Decimal  # por envase
    motivos: tuple[Motivo, ...]
    sustituye_a: str | None  # nombre del preferido no disponible al que sustituye (REGN-006)


@dataclass(frozen=True)
class NoDisponible:
    nombre: str  # el grupo o el producto
    motivo: str


@dataclass(frozen=True)
class Sugerencia:
    lineas: list[LineaSugerida]
    no_disponibles: list[NoDisponible]
    hay_seleccion: bool  # algún grupo con stock bajo o producto próximo a caducar

    @property
    def nada_que_reponer(self) -> bool:
        """CU-009 «Nada que reponer»."""
        return not self.hay_seleccion

    @property
    def nada_disponible(self) -> bool:
        """CU-009 «Nada disponible para comprar»: hay qué reponer pero nada tiene precio."""
        return self.hay_seleccion and not self.lineas


def envases_necesarios(existencias: int, stock_minimo: int, unidades_por_envase: int) -> int:
    """Envases para que el grupo supere (estrictamente) su stock mínimo; al menos uno."""
    return max(1, (stock_minimo - existencias) // unidades_por_envase + 1)


def _elegir(grupo: GrupoParaCompra) -> tuple[ProductoDeGrupo | None, str | None]:
    """CU-009 paso 4: el preferido si está disponible; si no, el disponible más económico (y el
    nombre del preferido no disponible). Sin ninguno disponible → (None, None)."""
    disponibles = [p for p in grupo.productos if p.precio is not None]
    if not disponibles:
        return None, None
    preferido = next((p for p in grupo.productos if p.producto_id == grupo.preferido_id), None)
    if preferido is not None and preferido.precio is not None:
        return preferido, None
    barato = min(disponibles, key=lambda p: (p.precio, p.nombre.casefold(), p.producto_id))
    return barato, preferido.nombre if preferido is not None else None


def sugerir(
    grupos: Iterable[GrupoParaCompra],
    proximos: Collection[int],
    solo_grupo: int | None = None,
    solo_producto: int | None = None,
) -> Sugerencia:
    """CU-009 pasos 2 y 4 (REGN-012). `proximos`: productos con algún envase en stock que ha
    alcanzado un umbral de aviso (CU-005). `solo_grupo` / `solo_producto`: la sugerencia se inició
    desde una alerta y parte de sus productos; son solo un filtro."""
    lineas: dict[int, LineaSugerida] = {}
    no_disponibles: list[NoDisponible] = []
    hay_seleccion = False
    for g in sorted(grupos, key=lambda g: (g.nombre.casefold(), g.grupo_id)):
        if solo_grupo is not None and g.grupo_id != solo_grupo:
            continue
        if solo_producto is None and stock_bajo(g.existencias, g.stock_minimo):
            hay_seleccion = True
            elegido, sustituye = _elegir(g)
            if elegido is None or elegido.precio is None:
                motivo = (
                    "Ningún producto del grupo tiene precio en los proveedores"
                    if g.productos
                    else "El grupo no tiene productos"
                )
                no_disponibles.append(NoDisponible(g.nombre, motivo))
            else:
                assert g.stock_minimo is not None  # stock_bajo lo garantiza
                n = envases_necesarios(g.existencias, g.stock_minimo, elegido.unidades_por_envase)
                lineas[elegido.producto_id] = LineaSugerida(
                    elegido.producto_id,
                    elegido.nombre,
                    g.grupo_id,
                    g.nombre,
                    n,
                    elegido.precio,
                    (Motivo.STOCK_BAJO,),
                    sustituye,
                )
        for p in sorted(g.productos, key=lambda p: (p.nombre.casefold(), p.producto_id)):
            if p.producto_id not in proximos:
                continue
            if solo_producto is not None and p.producto_id != solo_producto:
                continue
            hay_seleccion = True
            existente = lineas.get(p.producto_id)
            if existente is not None:
                lineas[p.producto_id] = replace(
                    existente, motivos=(*existente.motivos, Motivo.CADUCIDAD)
                )
            elif p.precio is None:
                no_disponibles.append(NoDisponible(p.nombre, "Sin precio en ningún proveedor"))
            else:
                lineas[p.producto_id] = LineaSugerida(
                    p.producto_id,
                    p.nombre,
                    g.grupo_id,
                    g.nombre,
                    1,
                    p.precio,
                    (Motivo.CADUCIDAD,),
                    None,
                )
    return Sugerencia(list(lineas.values()), no_disponibles, hay_seleccion)

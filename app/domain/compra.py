"""Compra sugerida: qué reponer, cuánto y a quién (CU-009 pasos 2 a 6; REGN-006, REGN-007,
REGN-012, REGN-018).

Funciones puras: reciben los datos ya leídos (grupos, productos con su precio del catálogo y
productos con envases próximos a caducar) y devuelven la sugerencia. No registran nada (REGN-008).
`precio` es el precio por envase más barato entre los proveedores; `None` = el producto no tiene
precio en ningún proveedor, es decir, no está disponible para la compra (REGN-018).
"""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from decimal import Decimal
from enum import Enum
from itertools import combinations

from app.domain.grupos import stock_bajo
from app.domain.valores import entero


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

    @property
    def subtotal(self) -> Decimal:
        return self.precio * self.envases


@dataclass(frozen=True)
class NoDisponible:
    nombre: str  # el grupo o el producto
    motivo: str


@dataclass(frozen=True)
class CondicionesProveedor:
    """Lo que publica un proveedor (catálogo, ADR-006): nunca se pide a mano ni se guarda."""

    proveedor_id: int
    nombre: str
    pedido_minimo: Decimal
    gastos_envio: Decimal
    precios: Mapping[int, Decimal]  # por envase y por id de producto; ausente = no disponible


@dataclass(frozen=True)
class Pedido:
    """Pedido propuesto a un proveedor (CU-009 paso 6). No es un pedido registrado (REGN-008)."""

    proveedor_id: int
    proveedor: str
    lineas: tuple[LineaSugerida, ...]  # `precio` es el del proveedor
    pedido_minimo: Decimal
    gastos_envio_proveedor: Decimal

    @property
    def importe(self) -> Decimal:
        return sum((x.subtotal for x in self.lineas), Decimal(0))

    @property
    def alcanza_minimo(self) -> bool:
        return self.importe >= self.pedido_minimo

    @property
    def falta(self) -> Decimal:
        """Importe que falta para el pedido mínimo (REGN-007)."""
        return max(Decimal(0), self.pedido_minimo - self.importe)

    @property
    def gastos(self) -> Decimal:
        """Gastos de envío: 0 si alcanza el pedido mínimo (REGN-007)."""
        return Decimal(0) if self.alcanza_minimo else self.gastos_envio_proveedor

    @property
    def total(self) -> Decimal:
        return self.importe + self.gastos

    @property
    def progreso(self) -> int:
        """Porcentaje hacia el pedido mínimo, con tope 100."""
        if self.alcanza_minimo:
            return 100
        return int(self.importe * 100 / self.pedido_minimo)


def precio_minimo(proveedores: Iterable[CondicionesProveedor]) -> dict[int, Decimal]:
    """Precio por envase más barato de cada producto entre los proveedores (compra-01)."""
    resultado: dict[int, Decimal] = {}
    for prov in proveedores:
        for producto_id, precio in prov.precios.items():
            if producto_id not in resultado or precio < resultado[producto_id]:
                resultado[producto_id] = precio
    return resultado


def repartir(
    lineas: Sequence[LineaSugerida], proveedores: Sequence[CondicionesProveedor]
) -> list[Pedido]:
    """CU-009 paso 5: reparte las líneas buscando el menor precio total (con los gastos de envío
    de los pedidos que no alcanzan su mínimo, REGN-007) y, a igual coste, el menor número de
    proveedores. Exacto: prueba cada conjunto de proveedores que cubre todas las líneas y asigna
    cada línea al más barato del conjunto. Desempata por nombre (determinista)."""
    if not lineas:
        return []
    utiles = sorted(
        (p for p in proveedores if any(x.producto_id in p.precios for x in lineas)),
        key=lambda p: (p.nombre.casefold(), p.proveedor_id),
    )
    mejor: tuple[tuple[Decimal, int, tuple[str, ...]], list[Pedido]] | None = None
    for n in range(1, len(utiles) + 1):
        for conjunto in combinations(utiles, n):
            pedidos = _asignar(lineas, conjunto)
            if pedidos is None:
                continue
            clave = (
                sum((p.total for p in pedidos), Decimal(0)),
                len(pedidos),
                tuple(p.proveedor.casefold() for p in pedidos),
            )
            if mejor is None or clave < mejor[0]:
                mejor = (clave, pedidos)
    return mejor[1] if mejor is not None else []


def _asignar(
    lineas: Sequence[LineaSugerida], conjunto: Sequence[CondicionesProveedor]
) -> list[Pedido] | None:
    """Cada línea al más barato del conjunto (empate: el primero por nombre). `None` si alguna
    línea no está en ninguno; los proveedores sin líneas no cuentan (otro conjunto los cubre)."""
    por_proveedor: dict[int, list[LineaSugerida]] = {}
    for linea in lineas:
        ofertas = [p for p in conjunto if linea.producto_id in p.precios]
        if not ofertas:
            return None
        elegido = min(ofertas, key=lambda p: p.precios[linea.producto_id])
        por_proveedor.setdefault(elegido.proveedor_id, []).append(
            replace(linea, precio=elegido.precios[linea.producto_id])
        )
    return [
        Pedido(
            p.proveedor_id,
            p.nombre,
            tuple(por_proveedor[p.proveedor_id]),
            p.pedido_minimo,
            p.gastos_envio,
        )
        for p in conjunto
        if p.proveedor_id in por_proveedor
    ]


@dataclass(frozen=True)
class Sugerencia:
    lineas: list[LineaSugerida]
    no_disponibles: list[NoDisponible]
    hay_seleccion: bool  # algún grupo con stock bajo o producto próximo a caducar
    pedidos: list[Pedido] = field(default_factory=list)  # CU-009 paso 5-6
    proveedores_caidos: list[str] = field(default_factory=list)  # CU-009 paso 3

    @property
    def num_pedidos(self) -> int:
        return len(self.pedidos)

    @property
    def total(self) -> Decimal:
        """Total de la compra: suma de los pedidos con sus gastos de envío."""
        return sum((p.total for p in self.pedidos), Decimal(0))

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


def con_reparto(
    sugerencia: Sugerencia, proveedores: Sequence[CondicionesProveedor], caidos: Sequence[str]
) -> Sugerencia:
    """Añade a la sugerencia su reparto en pedidos y los proveedores cuya página no se pudo leer."""
    return replace(
        sugerencia,
        pedidos=repartir(sugerencia.lineas, proveedores),
        proveedores_caidos=list(caidos),
    )


@dataclass(frozen=True)
class CambioLinea:
    """Lo que el formulario trae de una línea (CU-014 paso 2): `envases` es el texto escrito,
    `proveedor_id` el elegido y los dos «anteriores» los últimos valores válidos mostrados."""

    producto_id: int
    envases: str
    envases_anterior: int
    proveedor_id: int | None
    proveedor_anterior: int


@dataclass(frozen=True)
class Aviso:
    codigo: str  # "cantidad" | "proveedor"
    texto: str


def editar(
    base: Sequence[LineaSugerida],
    proveedores: Sequence[CondicionesProveedor],
    cambios: Sequence[CambioLinea],
) -> tuple[list[Pedido], list[Aviso]]:
    """CU-014 pasos 2-3: aplica las cantidades y los proveedores indicados a las líneas de la
    sugerencia (`base`). Solo cambian los envases y el proveedor: el precio es siempre el que
    publica el proveedor (REGN-018, REST-003). Una cantidad que no es un entero mayor que cero o
    un proveedor sin precio del producto se rechazan con un aviso y se mantiene lo anterior. Las
    líneas de `base` ausentes de `cambios` se consideran quitadas. Los importes, el pedido mínimo
    y los gastos de envío se recalculan en `Pedido`."""
    por_producto = {x.producto_id: x for x in base}
    por_proveedor = {p.proveedor_id: p for p in proveedores}
    avisos: list[Aviso] = []
    asignadas: dict[int, list[LineaSugerida]] = {}
    for cambio in cambios:
        linea = por_producto.get(cambio.producto_id)
        if linea is None:
            continue
        anterior = cambio.envases_anterior if cambio.envases_anterior > 0 else linea.envases
        nuevo = entero(cambio.envases)
        if nuevo is None or nuevo <= 0:
            avisos.append(
                Aviso(
                    "cantidad",
                    f"La cantidad de {linea.producto} no es válida: indica un número entero de "
                    f"envases mayor que cero. Se mantiene {anterior}.",
                )
            )
            nuevo = anterior
        destino = por_proveedor.get(cambio.proveedor_id) if cambio.proveedor_id else None
        previo = por_proveedor.get(cambio.proveedor_anterior)
        if previo is not None and cambio.producto_id not in previo.precios:
            previo = None
        if destino is None or cambio.producto_id not in destino.precios:
            if destino is not None and previo is not None:
                avisos.append(
                    Aviso(
                        "proveedor",
                        f"{destino.nombre} no tiene precio de {linea.producto}: se mantiene "
                        f"{previo.nombre}. El precio siempre es el que publica el proveedor.",
                    )
                )
            destino = previo
        if destino is None:  # sin proveedor válido: el más barato que lo tenga
            ofertas = [p for p in proveedores if cambio.producto_id in p.precios]
            if not ofertas:
                continue
            destino = min(
                ofertas,
                key=lambda p: (p.precios[cambio.producto_id], p.nombre.casefold(), p.proveedor_id),
            )
        asignadas.setdefault(destino.proveedor_id, []).append(
            replace(linea, envases=nuevo, precio=destino.precios[cambio.producto_id])
        )
    pedidos = [
        Pedido(
            p.proveedor_id,
            p.nombre,
            tuple(asignadas[p.proveedor_id]),
            p.pedido_minimo,
            p.gastos_envio,
        )
        for p in sorted(proveedores, key=lambda p: (p.nombre.casefold(), p.proveedor_id))
        if p.proveedor_id in asignadas
    ]
    return pedidos, avisos


def con_edicion(
    sugerencia: Sugerencia,
    proveedores: Sequence[CondicionesProveedor],
    cambios: Sequence[CambioLinea],
) -> tuple[Sugerencia, list[Aviso]]:
    """La sugerencia con las modificaciones del podólogo (CU-014); no registra nada (REGN-008)."""
    pedidos, avisos = editar(sugerencia.lineas, proveedores, cambios)
    lineas = [x for p in pedidos for x in p.lineas]
    return replace(sugerencia, lineas=lineas, pedidos=pedidos), avisos

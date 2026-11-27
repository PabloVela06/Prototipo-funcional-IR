"""Recepción de pedidos (CU-001 con pedido; REGN-015, REGN-016, ADR-007).

Un pedido puede llegar en varios envíos. Funciones puras: reciben las líneas ya leídas y lo que el
podólogo ha escrito, y devuelven los lotes válidos o lanzan el error del caso de uso.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from app.domain.errores import DatosIncorrectos
from app.domain.stock import LoteCaducado, parse_fecha
from app.domain.valores import entero


@dataclass(frozen=True)
class LineaPorRecibir:
    id: int
    producto_id: int
    pedidos: int  # envases pedidos
    recibidos: int  # envases recibidos en envíos anteriores

    @property
    def pendientes(self) -> int:
        return max(0, self.pedidos - self.recibidos)


@dataclass(frozen=True)
class LoteEscrito:
    """Una fila de lote tal como se escribió en el formulario, sin interpretar."""

    numero: str = ""
    caducidad: str = ""
    envases: str = ""

    @property
    def vacio(self) -> bool:
        return not (self.numero.strip() or self.caducidad.strip() or self.envases.strip())


@dataclass(frozen=True)
class LoteRecibido:
    linea_id: int
    producto_id: int  # REGN-016: el del producto de la línea
    numero: str
    caducidad: date
    envases: int


@dataclass(frozen=True)
class Diferencia:
    """Una línea que, con este envío, queda con envases sin recibir."""

    linea_id: int
    pendientes: int


@dataclass(frozen=True)
class Recepcion:
    fecha: date
    lotes: Sequence[LoteRecibido]
    diferencias: Sequence[Diferencia]

    @property
    def envases(self) -> int:
        return sum(x.envases for x in self.lotes)

    @property
    def completa(self) -> bool:
        return not self.diferencias


class ExcesoDeEnvases(ValueError):
    """Los envases escritos en una línea superan los que faltan por recibir. `campos` lleva las
    claves de fila (`linea:posición`) que se pasan."""

    def __init__(self, filas: list[str]) -> None:
        super().__init__(", ".join(filas))
        self.filas = filas


class SinLotes(ValueError):
    """No se ha escrito ningún lote en ninguna línea."""


def clave_fila(linea_id: int, posicion: int) -> str:
    return f"{linea_id}:{posicion}"


def texto_recibidos(recibidos: int, pedidos: int) -> str:
    """«3 de 5 envases», «5 de 5 envases» o «Sin recibir» (pantalla 04)."""
    if recibidos <= 0:
        return "Sin recibir"
    return f"{recibidos} de {pedidos} envase{'' if pedidos == 1 else 's'}"


def validar_recepcion(
    lineas: Sequence[LineaPorRecibir],
    escrito: Mapping[int, Sequence[LoteEscrito]],
    recepcion: str,
    hoy: date,
    *,
    exigir_lotes: bool = True,
) -> Recepcion:
    """Valida un envío (CU-001 pasos 3-6).

    Las filas totalmente vacías se ignoran: una línea sin lotes queda sin recibir en este envío.
    Lanza DatosIncorrectos con `recepcion` o con claves `campo:línea:posición` (`lote`, `caducidad`,
    `envases`); ExcesoDeEnvases si una fila pasa de lo que falta (acumulado por línea); SinLotes si
    no hay ningún lote (salvo `exigir_lotes=False`, para cerrar sin recibir); y, solo si todo es
    correcto, LoteCaducado con la clave de la primera fila caducada (hoy todavía es válido).
    """
    incorrectos: list[str] = []
    fecha_recepcion = parse_fecha(recepcion)
    if fecha_recepcion is None:
        incorrectos.append("recepcion")
    lotes: list[LoteRecibido] = []
    for linea in lineas:
        for pos, fila in enumerate(escrito.get(linea.id, [])):
            if fila.vacio:
                continue
            clave = clave_fila(linea.id, pos)
            numero = " ".join(fila.numero.split())
            caducidad = parse_fecha(fila.caducidad)
            n = entero(fila.envases)
            if not numero:
                incorrectos.append(f"lote:{clave}")
            if caducidad is None:
                incorrectos.append(f"caducidad:{clave}")
            if n is None or n <= 0:
                incorrectos.append(f"envases:{clave}")
            if numero and caducidad is not None and n is not None and n > 0:
                lotes.append(LoteRecibido(linea.id, linea.producto_id, numero, caducidad, n))
    if incorrectos:
        raise DatosIncorrectos(incorrectos)
    assert fecha_recepcion is not None

    exceso: list[str] = []
    diferencias: list[Diferencia] = []
    for linea in lineas:
        acumulado = 0
        for pos, fila in enumerate(escrito.get(linea.id, [])):
            if fila.vacio:
                continue
            acumulado += entero(fila.envases) or 0
            if acumulado > linea.pendientes:
                exceso.append(clave_fila(linea.id, pos))
        faltan = linea.pendientes - acumulado
        if faltan > 0:
            diferencias.append(Diferencia(linea.id, faltan))
    if exceso:
        raise ExcesoDeEnvases(exceso)
    if exigir_lotes and not lotes:
        raise SinLotes
    for lote in lotes:
        if lote.caducidad < hoy:
            raise LoteCaducado(clave_fila(lote.linea_id, _posicion(escrito, lote)))
    return Recepcion(fecha_recepcion, lotes, diferencias)


def _posicion(escrito: Mapping[int, Sequence[LoteEscrito]], lote: LoteRecibido) -> int:
    """Posición de la fila que originó `lote` (la primera con su número y caducidad)."""
    for pos, fila in enumerate(escrito.get(lote.linea_id, [])):
        if " ".join(fila.numero.split()) == lote.numero and parse_fecha(fila.caducidad) == (
            lote.caducidad
        ):
            return pos
    return 0

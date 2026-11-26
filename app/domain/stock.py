"""Stock (SUBS stock): existencias y entrada de lotes y envases.

CU-001 (registrar la entrada), REGN-010 (existencias en unidades), REGN-011 (trazabilidad por lote),
REGN-009 (el QR es opcional). Funciones puras: no conocen la base de datos ni la web; reciben `hoy`
del Reloj (ADR-003).
"""

import re
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

from app.domain.errores import DatosIncorrectos
from app.domain.grupos import normalizar_nombre
from app.domain.valores import entero


class EstadoEnvase(Enum):
    EN_STOCK = "en_stock"
    FUERA_DE_STOCK = "fuera_de_stock"


class MotivoRetirada(Enum):
    CADUCADO = "caducado"
    AGOTADO = "agotado"
    DETERIORO = "deterioro"


class EstadoProducto(Enum):
    EN_STOCK = "En stock"
    SIN_EXISTENCIAS = "Sin existencias"


class LoteCaducado(ValueError):
    """CU-001 «Lote caducado»: la caducidad del lote es anterior a la fecha actual."""


class AperturaFutura(ValueError):
    """CU-003 «Fecha de apertura futura»: la fecha es posterior a la fecha actual."""


class OtroEnvaseAbierto(ValueError):
    """CU-003 «Otro envase abierto» (REGN-013): hay otro envase abierto del mismo producto."""


class RetiradaFutura(ValueError):
    """CU-004: la fecha de retirada es posterior a la fecha actual."""


class MotivoNoCaducado(ValueError):
    """CU-004 «Motivo distinto de caducado»: el envase ha superado su fecha límite de uso (REGN-005)
    y el motivo elegido no es «caducado»; el sistema propone «caducado»."""


@dataclass(frozen=True)
class DatosRetirada:
    motivo: MotivoRetirada
    fecha: date


@dataclass(frozen=True)
class DatosEntrada:
    producto_id: int
    proveedor_id: int | None  # opcional en la entrada sin pedido
    lote: str
    caducidad: date
    envases: int
    recepcion: date  # fecha de entrega que escribe el podólogo (Lote.fecha_recepcion)


def existencias(envases_en_stock: int, unidades_por_envase: int) -> int:
    """REGN-010: envases en stock × unidades por envase; nunca negativas."""
    return max(0, envases_en_stock * unidades_por_envase)


def estado_producto(existencias_del_producto: int) -> EstadoProducto:
    """Pantalla 11: «En stock» si tiene unidades; «Sin existencias» si no."""
    if existencias_del_producto > 0:
        return EstadoProducto.EN_STOCK
    return EstadoProducto.SIN_EXISTENCIAS


def existencias_de_grupo(existencias_de_sus_productos: Iterable[int]) -> int:
    """REGN-014: las existencias de un grupo son la suma de las de sus productos."""
    return sum(existencias_de_sus_productos)


def parse_fecha(texto: str) -> date | None:
    """Una fecha escrita dd/mm/aaaa (dos cifras de día y mes, cuatro de año) o None."""
    t = texto.strip()
    if not re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", t):
        return None
    try:
        return datetime.strptime(t, "%d/%m/%Y").date()
    except ValueError:  # p. ej. 31/02/2027
        return None


def validar_entrada(
    *,
    producto: str,
    proveedor: str,
    lote: str,
    caducidad: str,
    envases: str,
    recepcion: str,
    productos_validos: Collection[int],
    proveedores_validos: Collection[int],
    hoy: date,
) -> DatosEntrada:
    """Valida los datos de una entrada sin pedido (CU-001 paso 5).

    Obligatorios: producto existente, número de lote, caducidad (dd/mm/aaaa), envases (entero > 0) y
    fecha de entrega (dd/mm/aaaa). Opcional: proveedor, que si se indica debe existir.
    Lanza DatosIncorrectos con los campos incorrectos, en el orden del formulario, y solo si todo es
    correcto, LoteCaducado cuando la caducidad es anterior a `hoy` (hoy todavía es válido).
    """
    incorrectos: list[str] = []
    producto_id = entero(producto)
    proveedor_id = entero(proveedor) if proveedor.strip() else None
    lote_ok = normalizar_nombre(lote)
    fecha_caducidad = parse_fecha(caducidad)
    n_envases = entero(envases)
    fecha_recepcion = parse_fecha(recepcion)

    if producto_id is None or producto_id not in productos_validos:
        incorrectos.append("producto")
    if proveedor.strip() and (proveedor_id is None or proveedor_id not in proveedores_validos):
        incorrectos.append("proveedor")
    if not lote_ok:
        incorrectos.append("lote")
    if fecha_caducidad is None:
        incorrectos.append("caducidad")
    if n_envases is None or n_envases <= 0:
        incorrectos.append("envases")
    if fecha_recepcion is None:
        incorrectos.append("recepcion")
    if incorrectos:
        raise DatosIncorrectos(incorrectos)

    assert producto_id is not None and fecha_caducidad is not None
    assert n_envases is not None and fecha_recepcion is not None
    if fecha_caducidad < hoy:
        raise LoteCaducado
    return DatosEntrada(
        producto_id, proveedor_id, lote_ok, fecha_caducidad, n_envases, fecha_recepcion
    )


def validar_apertura(texto: str, hoy: date, *, otro_abierto: bool, confirmado: bool) -> date:
    """Valida la fecha de apertura de un envase (CU-003 paso 3, REGN-013).

    Lanza DatosIncorrectos(["apertura"]) si no es una fecha dd/mm/aaaa, AperturaFutura si es
    posterior a `hoy` (hoy es válido) y OtroEnvaseAbierto si hay otro envase abierto del mismo
    producto y no se ha confirmado (REGN-013 avisa, pero no prohíbe abrir el segundo).
    """
    fecha = parse_fecha(texto)
    if fecha is None:
        raise DatosIncorrectos(["apertura"])
    if fecha > hoy:
        raise AperturaFutura
    if otro_abierto and not confirmado:
        raise OtroEnvaseAbierto
    return fecha


def validar_retirada(
    motivo: str, texto_fecha: str, hoy: date, limite: date, *, confirmado: bool
) -> DatosRetirada:
    """Valida la retirada de un envase (CU-004 pasos 3-5, REGN-004, REGN-005).

    Lanza DatosIncorrectos con «motivo» y/o «retirada», RetiradaFutura si la fecha es posterior a
    `hoy` (hoy es válido) y MotivoNoCaducado si el envase ha caducado (`limite` < `hoy`), el motivo
    no es «caducado» y no se ha confirmado (el CU continúa tras el aviso).
    """
    try:
        elegido: MotivoRetirada | None = MotivoRetirada(motivo)
    except ValueError:
        elegido = None
    fecha = parse_fecha(texto_fecha)
    incorrectos = []
    if elegido is None:
        incorrectos.append("motivo")
    if fecha is None:
        incorrectos.append("retirada")
    if incorrectos:
        raise DatosIncorrectos(incorrectos)
    assert elegido is not None and fecha is not None
    if fecha > hoy:
        raise RetiradaFutura
    if limite < hoy and elegido != MotivoRetirada.CADUCADO and not confirmado:
        raise MotivoNoCaducado
    return DatosRetirada(elegido, fecha)

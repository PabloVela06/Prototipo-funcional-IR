"""Panel de Inicio (pantalla 01): indicadores y alertas vigentes (CU-005, CU-006, CU-007).

Funciones puras: reciben `hoy` del Reloj (ADR-003) y los datos ya leídos; no tocan la base de datos.
Las alertas se calculan en vivo sobre el inventario (no dependen de que la revisión diaria haya
corrido), con las mismas reglas que ella: `fecha_limite_uso` (REGN-001) y `stock_bajo` (REGN-014).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum

from app.domain.alertas import UMBRAL_CADUCADO, UMBRALES, EnvaseRevisable, GrupoRevisable
from app.domain.grupos import stock_bajo
from app.domain.inventario import CategoriaCaducidad, estado_caducidad, fecha_limite_uso


class Accion(Enum):
    RETIRAR = "retirar"  # envase caducado (CU-004)
    SUGERIR = "sugerir"  # caducidad próxima o stock bajo (CU-009)


@dataclass(frozen=True)
class EnvaseInicio:
    """Un envase en stock con lo necesario para decidir si merece una alerta."""

    base: EnvaseRevisable
    producto_id: int
    grupo_id: int


@dataclass(frozen=True)
class AlertaInicio:
    etiqueta: str  # «Caducado», «3 días», «Stock bajo»
    tono: str  # «rojo» o «ambar»
    titulo: str
    detalle: str
    accion: Accion
    producto_id: int | None  # solo en alertas de envase
    envase_id: int | None
    grupo_id: int


@dataclass(frozen=True)
class PedidoPendiente:
    """Pedido registrado y aún sin recibir (la funcionalidad de pedidos lo proporcionará)."""

    id: int
    codigo: str  # «P-0042»
    proveedor: str
    fecha: date
    lineas: int
    importe: Decimal


@dataclass(frozen=True)
class PanelInicio:
    caducados: int
    proximos: int  # envases que caducan en los próximos 30 días (aún no caducados)
    grupos_stock_bajo: int
    alertas: list[AlertaInicio]


def _detalle_envase(e: EnvaseRevisable, limite: date) -> str:
    if e.apertura is not None and limite < e.caducidad:
        return f"Lote {e.lote} · abierto el {e.apertura:%d/%m/%Y} · fecha límite {limite:%d/%m/%Y}"
    return f"Lote {e.lote} · fecha límite de uso {limite:%d/%m/%Y}"


def panel(
    envases: Iterable[EnvaseInicio], grupos: Iterable[GrupoRevisable], hoy: date
) -> PanelInicio:
    """Indicadores y lista de alertas: primero los envases (más próxima fecha límite primero) y
    después los grupos con stock bajo (por nombre)."""
    de_envase: list[tuple[date, str, str, AlertaInicio]] = []
    caducados = proximos = 0
    for item in envases:
        e = item.base
        limite = fecha_limite_uso(e.caducidad, e.apertura, e.validez_meses)
        estado = estado_caducidad(limite, hoy)
        assert estado is not None
        if estado.categoria == CategoriaCaducidad.CORRECTO:
            continue
        es_caducado = estado.categoria == CategoriaCaducidad.CADUCADO
        caducados += es_caducado
        proximos += not es_caducado
        tono = "ambar" if estado.categoria == CategoriaCaducidad.PROXIMO else "rojo"
        alerta = AlertaInicio(
            estado.texto,
            tono,
            e.producto,
            _detalle_envase(e, limite),
            Accion.RETIRAR if es_caducado else Accion.SUGERIR,
            item.producto_id,
            e.envase_id,
            item.grupo_id,
        )
        de_envase.append((limite, e.producto.casefold(), e.lote, alerta))
    de_envase.sort(key=lambda t: (t[0], t[1], t[2], t[3].envase_id or 0))

    bajos = sorted(
        (
            g
            for g in grupos
            if g.stock_minimo is not None and stock_bajo(g.existencias, g.stock_minimo)
        ),
        key=lambda g: g.grupo.casefold(),
    )
    de_grupo = [
        AlertaInicio(
            "Stock bajo",
            "ambar",
            f"Grupo {g.grupo}",
            f"{g.existencias} de {g.stock_minimo} unidades mínimas",
            Accion.SUGERIR,
            None,
            None,
            g.grupo_id,
        )
        for g in bajos
    ]
    return PanelInicio(caducados, proximos, len(bajos), [t[3] for t in de_envase] + de_grupo)


def texto_plazos() -> str:
    """«30, 15, 3 y 0 días»: los plazos de los avisos por correo (REST-008)."""
    dias = [*UMBRALES, UMBRAL_CADUCADO]
    return ", ".join(str(d) for d in dias[:-1]) + f" y {dias[-1]} días"


def texto_ultimo_envio(ultimo: date | None, hoy: date, hora: int) -> str:
    """«Último envío: hoy a las 08:00». Solo se guarda la fecha del envío: la hora es la de la
    revisión diaria programada."""
    if ultimo is None:
        return "Aún no se ha enviado ningún aviso"
    dias = (hoy - ultimo).days
    cuando = "hoy" if dias == 0 else "ayer" if dias == 1 else f"el {ultimo:%d/%m/%Y}"
    return f"Último envío: {cuando} a las {hora:02d}:00"

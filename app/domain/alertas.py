"""Alertas de proximidad de caducidad (CU-005, REST-008, RQNF-001) y de caducado (CU-006).

Funciones puras: reciben `hoy` del Reloj (ADR-003) y lo ya avisado; no tocan la base de datos.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date

from app.domain.inventario import fecha_limite_uso

UMBRALES = (30, 15, 3)  # días hasta la fecha límite de uso (CU-005)
UMBRAL_CADUCADO = 0  # CU-006: la fecha límite ya ha pasado
UMBRAL_PRIORIDAD_ALTA = 3


@dataclass(frozen=True)
class EnvaseRevisable:
    envase_id: int
    producto: str
    lote: str
    caducidad: date
    apertura: date | None
    validez_meses: int | None


@dataclass(frozen=True)
class AlertaNueva:
    envase_id: int
    umbral: int
    producto: str
    lote: str
    fecha_limite: date
    dias_restantes: int

    @property
    def prioridad_alta(self) -> bool:
        return self.umbral <= UMBRAL_PRIORIDAD_ALTA


def umbral_alcanzado(dias_restantes: int) -> int | None:
    """CU-005 paso 3: el umbral más próximo a la fecha límite que se ha alcanzado (30, 15 o 3).
    None si aún faltan más de 30 días o si ya se alcanzó el día 0 (caducado: CU-006)."""
    if dias_restantes <= 0:
        return None
    return next((u for u in reversed(UMBRALES) if dias_restantes <= u), None)


def alertas_nuevas(
    envases: Iterable[EnvaseRevisable], hoy: date, avisado: Mapping[int, int]
) -> list[AlertaNueva]:
    """CU-005 pasos 2-4: una alerta por envase que ha alcanzado un umbral del que aún no se ha
    avisado. `avisado` da, por envase, el umbral más próximo ya avisado; solo se avisa de uno
    más próximo (menor), nunca se repite ni se retrocede."""
    resultado: list[AlertaNueva] = []
    for e in envases:
        limite = fecha_limite_uso(e.caducidad, e.apertura, e.validez_meses)
        dias = (limite - hoy).days
        umbral = UMBRAL_CADUCADO if dias < 0 else umbral_alcanzado(dias)  # CU-006: límite pasado
        if umbral is None or umbral >= avisado.get(e.envase_id, UMBRALES[0] + 1):
            continue
        resultado.append(AlertaNueva(e.envase_id, umbral, e.producto, e.lote, limite, dias))
    return resultado


def redactar_correo(alertas: Iterable[AlertaNueva]) -> tuple[str, str]:
    """CU-005 paso 5 y CU-006 paso 4: asunto y cuerpo de un único correo con todas las alertas
    (más urgentes primero)."""
    ordenadas = sorted(alertas, key=lambda a: (a.dias_restantes, a.producto, a.lote))
    lineas = []
    for a in ordenadas:
        base = f"{a.producto} · lote {a.lote} · fecha límite de uso {a.fecha_limite:%d/%m/%Y}"
        if a.umbral == UMBRAL_CADUCADO:
            atras = -a.dias_restantes
            lineas.append(
                f"- [CADUCADO] {base} · caducado hace {atras} día{'' if atras == 1 else 's'}"
                " · retirar del inventario"
            )
            continue
        marca = "[PRIORIDAD ALTA] " if a.prioridad_alta else ""
        dias = f"{a.dias_restantes} día{'' if a.dias_restantes == 1 else 's'}"
        lineas.append(f"- {marca}{base} · quedan {dias}")
    n = len(ordenadas)
    asunto = f"Caducidades: {n} alerta{'' if n == 1 else 's'}"
    cuerpo = (
        "Envases que se acercan a su fecha límite de uso o ya la han superado "
        "(los caducados deben retirarse):\n\n" + "\n".join(lineas) + "\n"
    )
    return asunto, cuerpo

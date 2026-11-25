"""Reloj inyectable (ADR-003).

Toda la lógica que dependa de "hoy" (fecha límite de uso, umbrales de alerta 30/15/3 días,
caducados) debe pedir la fecha a un `Reloj`, nunca llamar a `date.today()` directamente.
Así las alertas (RQNF-001) se prueban de forma determinista.
"""

from datetime import date
from typing import Protocol


class Reloj(Protocol):
    def hoy(self) -> date: ...


class RelojSistema:
    def hoy(self) -> date:
        return date.today()


class RelojFijo:
    def __init__(self, fecha: date) -> None:
        self.fecha = fecha

    def hoy(self) -> date:
        return self.fecha


def desde_config(fecha_fija: str | None) -> Reloj:
    if fecha_fija:
        return RelojFijo(date.fromisoformat(fecha_fija))
    return RelojSistema()

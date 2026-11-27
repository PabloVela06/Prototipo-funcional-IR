"""Catálogo de proveedores (RINT-004, ADR-006): precio y disponibilidad de cada producto, pedido
mínimo y gastos de envío. Nada de esto se pide a mano ni se guarda (REST-003).

`CatalogoPrueba` lee datos de prueba versionados; la versión definitiva (un agente de IA que lee la
web de cada proveedor) implementará la misma interfaz sin cambiar el dominio.
"""

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Protocol

DATOS_PRUEBA = Path(__file__).with_name("catalogo_prueba.json")


class PaginaNoDisponible(Exception):
    """CU-009 «Página de proveedor no disponible»: no responde o no puede leerse."""


@dataclass(frozen=True)
class DatosProveedor:
    precios: Mapping[str, Decimal]  # por clave de producto; ausente = no disponible en él
    pedido_minimo: Decimal
    gastos_envio: Decimal


class CatalogoProveedores(Protocol):
    def consultar(self, proveedor: str, productos: Collection[str]) -> DatosProveedor:
        """`proveedor` y `productos` son las claves de comparación (`clave`) de cada uno. Lanza
        PaginaNoDisponible si la página del proveedor no responde o no puede leerse."""
        ...


class CatalogoPrueba:
    def __init__(self, ruta: Path = DATOS_PRUEBA) -> None:
        self._datos: dict[str, dict[str, object]] = json.loads(ruta.read_text(encoding="utf-8"))

    def consultar(self, proveedor: str, productos: Collection[str]) -> DatosProveedor:
        datos = self._datos.get(proveedor)
        if datos is None or not datos.get("disponible", True):
            raise PaginaNoDisponible(proveedor)
        precios = datos.get("precios", {})
        assert isinstance(precios, dict)
        return DatosProveedor(
            precios={k: Decimal(str(v)) for k, v in precios.items() if k in productos},
            pedido_minimo=Decimal(str(datos.get("pedido_minimo", "0"))),
            gastos_envio=Decimal(str(datos.get("gastos_envio", "0"))),
        )

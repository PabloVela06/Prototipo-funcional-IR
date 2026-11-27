"""Lectura de lo que necesita la compra sugerida (CU-009 paso 2)."""

from collections.abc import Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import alertas as repo_alertas
from app.db import stock as repo_stock
from app.db.models import GrupoFuncional, LineaPedido, Pedido, Producto, Proveedor
from app.domain.alertas import umbral_alcanzado
from app.domain.compra import (
    CondicionesProveedor,
    GrupoParaCompra,
    ProductoDeGrupo,
    precio_minimo,
)
from app.domain.compra import (
    Pedido as PedidoPropuesto,
)
from app.domain.inventario import fecha_limite_uso
from app.integrations.catalogo import CatalogoProveedores, PaginaNoDisponible


def productos_proximos(sesion: Session, hoy: date) -> set[int]:
    """Productos con algún envase en stock que ha alcanzado un umbral de aviso (CU-005)."""
    resultado: set[int] = set()
    for e in repo_stock.envases_en_stock(sesion):
        p = e.lote.producto
        limite = fecha_limite_uso(e.lote.caducidad, e.fecha_apertura, p.validez_meses)
        if umbral_alcanzado((limite - hoy).days) is not None:
            resultado.add(p.id)
    return resultado


def consultar_proveedores(
    sesion: Session, catalogo: CatalogoProveedores
) -> tuple[list[CondicionesProveedor], list[str]]:
    """Consulta el catálogo de cada proveedor con URL (CU-009 paso 3, RINT-004). Devuelve sus
    condiciones (precio por envase de cada producto disponible, pedido mínimo y gastos de envío) y
    los nombres de los que no responden, que se omiten. Nada se guarda (REST-003)."""
    productos = list(sesion.scalars(select(Producto)))
    claves = {p.clave for p in productos}
    condiciones: list[CondicionesProveedor] = []
    caidos: list[str] = []
    for prov in sesion.scalars(
        select(Proveedor).where(Proveedor.url.is_not(None)).order_by(Proveedor.nombre, Proveedor.id)
    ):
        try:
            datos = catalogo.consultar(prov.clave, claves)
        except PaginaNoDisponible:
            caidos.append(prov.nombre)
            continue
        precios = {p.id: datos.precios[p.clave] for p in productos if p.clave in datos.precios}
        condiciones.append(
            CondicionesProveedor(
                prov.id, prov.nombre, datos.pedido_minimo, datos.gastos_envio, precios
            )
        )
    return condiciones, caidos


def precios_minimos(sesion: Session, catalogo: CatalogoProveedores) -> dict[int, Decimal]:
    """Precio por envase más barato de cada producto entre los proveedores con URL. Un proveedor
    cuya página no responde se omite; un producto sin precio no aparece (REGN-018)."""
    return precio_minimo(consultar_proveedores(sesion, catalogo)[0])


def grupos_para_compra(sesion: Session, precios: dict[int, Decimal]) -> list[GrupoParaCompra]:
    existencias = {g.grupo_id: g.existencias for g in repo_alertas.grupos_revisables(sesion)}
    por_grupo: dict[int, list[ProductoDeGrupo]] = {}
    for p in sesion.scalars(select(Producto)):
        por_grupo.setdefault(p.grupo_id, []).append(
            ProductoDeGrupo(p.id, p.nombre, p.unidades_por_envase, precios.get(p.id))
        )
    return [
        GrupoParaCompra(
            g.id,
            g.nombre,
            existencias.get(g.id, 0),
            g.stock_minimo,
            g.producto_preferido_id,
            tuple(por_grupo.get(g.id, [])),
        )
        for g in sesion.scalars(select(GrupoFuncional))
    ]


def _centimos(importe: Decimal) -> int:
    return int((importe * 100).to_integral_value(ROUND_HALF_UP))


def registrar_compra(sesion: Session, propuestos: Sequence[PedidoPropuesto], fecha: date) -> int:
    """CU-014 paso 5: un pedido por proveedor, todos con la misma fecha de realización (REGN-017)
    y el precio de cada línea congelado, pendientes de recibir (REGN-015). Todo o nada: en una sola
    transacción; si algo falla no queda ninguno. Devuelve cuántos registra."""
    try:
        for p in propuestos:
            sesion.add(
                Pedido(
                    proveedor_id=p.proveedor_id,
                    fecha_realizacion=fecha,
                    gastos_centimos=_centimos(p.gastos),
                    lineas=[
                        LineaPedido(
                            producto_id=x.producto_id,
                            envases=x.envases,
                            precio_centimos=_centimos(x.precio),
                        )
                        for x in p.lineas
                    ],
                )
            )
        sesion.commit()
    except Exception:
        sesion.rollback()
        raise
    return len(propuestos)

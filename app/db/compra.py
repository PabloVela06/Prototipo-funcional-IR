"""Lectura de lo que necesita la compra sugerida (CU-009 paso 2)."""

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import alertas as repo_alertas
from app.db import stock as repo_stock
from app.db.models import GrupoFuncional, Producto, Proveedor
from app.domain.alertas import umbral_alcanzado
from app.domain.compra import GrupoParaCompra, ProductoDeGrupo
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


def precios_minimos(sesion: Session, catalogo: CatalogoProveedores) -> dict[int, Decimal]:
    """Precio por envase más barato de cada producto entre los proveedores con URL. Un proveedor
    cuya página no responde se omite; un producto sin precio no aparece (REGN-018)."""
    productos = list(sesion.scalars(select(Producto)))
    claves = {p.clave for p in productos}
    por_clave: dict[str, Decimal] = {}
    for prov in sesion.scalars(select(Proveedor).where(Proveedor.url.is_not(None))):
        try:
            datos = catalogo.consultar(prov.clave, claves)
        except PaginaNoDisponible:
            continue
        for clave, precio in datos.precios.items():
            if clave not in por_clave or precio < por_clave[clave]:
                por_clave[clave] = precio
    return {p.id: por_clave[p.clave] for p in productos if p.clave in por_clave}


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

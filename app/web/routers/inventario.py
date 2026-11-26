"""Pantalla 02 · Inventario: productos agrupados por grupo funcional (CU-002), con filtros por
nombre, marca y estado."""

from dataclasses import dataclass
from datetime import date

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.db import grupos as repo_grupos
from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.domain.grupos import estado_grupo
from app.domain.inventario import (
    CategoriaCaducidad,
    EstadoCaducidad,
    coincide,
    estado_caducidad,
    proxima_fecha_limite,
)
from app.domain.stock import existencias, existencias_de_grupo
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

# Opciones del filtro de estado: (valor del formulario, texto).
OPCIONES_ESTADO = [
    (CategoriaCaducidad.CADUCADO, "Caducado"),
    (CategoriaCaducidad.URGENTE, "Urgente"),
    (CategoriaCaducidad.PROXIMO, "Próximo"),
    (CategoriaCaducidad.CORRECTO, "Correcto"),
]
TONOS = {
    CategoriaCaducidad.CADUCADO: "rojo",
    CategoriaCaducidad.URGENTE: "rojo",
    CategoriaCaducidad.PROXIMO: "ambar",
    CategoriaCaducidad.CORRECTO: "verde",
}


@dataclass(frozen=True)
class FilaProducto:
    id: int
    nombre: str
    marca: str
    unidades: int
    envases: int
    fecha: date | None
    estado: EstadoCaducidad | None
    preferido: bool
    temperatura: int | None


@dataclass(frozen=True)
class FilaGrupo:
    id: int
    nombre: str
    unidades: int
    stock_minimo: int | None
    estado: str
    productos: list[FilaProducto]


def _entero(texto: str) -> int | None:
    return int(texto) if texto.strip().isdecimal() else None


@router.get("/inventario", response_class=HTMLResponse)
def inventario(request: Request, q: str = "", marca: str = "", estado: str = "") -> HTMLResponse:
    hoy = reloj_de(request).hoy()
    marca_filtro = _entero(marca)
    categoria = next((c for c, _ in OPCIONES_ESTADO if c.value == estado), None)
    hay_filtro = bool(q.strip()) or marca_filtro is not None or categoria is not None
    with sesiones_de(request)() as sesion:
        en_stock = repo_stock.envases_en_stock_por_producto(sesion)
        caducidades = repo_stock.caducidades_en_stock_por_producto(sesion)
        todos = repo_productos.listar_productos(sesion)
        grupos = []
        for g in repo_grupos.listar(sesion):
            del_grupo = sorted(
                (p for p in todos if p.grupo_id == g.id), key=lambda p: p.nombre.casefold()
            )
            unidades = {
                p.id: existencias(en_stock.get(p.id, 0), p.unidades_por_envase) for p in del_grupo
            }
            total = existencias_de_grupo(unidades.values())
            filas = []
            for p in del_grupo:
                fecha = proxima_fecha_limite(caducidades.get(p.id, []))
                estado_p = estado_caducidad(fecha, hoy)
                if not coincide(
                    p.nombre,
                    p.marca_id,
                    None if estado_p is None else estado_p.categoria,
                    buscar=q,
                    marca_filtro=marca_filtro,
                    estado=categoria,
                ):
                    continue
                filas.append(
                    FilaProducto(
                        p.id,
                        p.nombre,
                        p.marca.nombre,
                        unidades[p.id],
                        en_stock.get(p.id, 0),
                        fecha,
                        estado_p,
                        p.id == g.producto_preferido_id,
                        p.temperatura_max,
                    )
                )
            if hay_filtro and not filas:
                continue
            grupos.append(
                FilaGrupo(
                    g.id,
                    g.nombre,
                    total,
                    g.stock_minimo,
                    estado_grupo(total, g.stock_minimo).value,
                    filas,
                )
            )
        contexto = {
            "activa": "inventario",
            "grupos": grupos,
            "n_grupos": len(repo_grupos.listar(sesion)),
            "n_productos": len(todos),
            "n_visibles": sum(len(g.productos) for g in grupos),
            "marcas": [(m.id, m.nombre) for m in repo_productos.listar_marcas(sesion)],
            "estados": [(c.value, texto) for c, texto in OPCIONES_ESTADO],
            "tonos": {c.value: t for c, t in TONOS.items()},
            "q": q,
            "marca_actual": "" if marca_filtro is None else marca_filtro,
            "estado_actual": "" if categoria is None else categoria.value,
        }
    return plantillas_de(request).TemplateResponse(request, "inventario.html", contexto)

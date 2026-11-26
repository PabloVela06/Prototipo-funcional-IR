"""Pantalla 03 · Ficha de producto: datos, lotes y envases (CU-002 paso 4)."""

from dataclasses import dataclass
from datetime import date

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.domain.inventario import (
    CategoriaCaducidad,
    EstadoCaducidad,
    estado_caducidad,
    fecha_limite_uso,
)
from app.domain.stock import EstadoEnvase, existencias
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

TONOS = {
    CategoriaCaducidad.CADUCADO.value: "rojo",
    CategoriaCaducidad.URGENTE.value: "rojo",
    CategoriaCaducidad.PROXIMO.value: "ambar",
}


@dataclass(frozen=True)
class FilaEnvase:
    numero: int
    en_stock: bool
    apertura: date | None
    limite: date
    estado: EstadoCaducidad | None  # solo envases en stock con plazo próximo
    retirada: str | None  # «13/05/2026 · agotado»


@dataclass(frozen=True)
class BloqueLote:
    numero: str
    caducidad: date
    recepcion: date
    envases: list[FilaEnvase]


@router.get("/productos/{producto_id}", response_class=HTMLResponse)
def ficha(request: Request, producto_id: int) -> HTMLResponse:
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        p = repo_productos.obtener_producto(sesion, producto_id)
        if p is None:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        lotes = []
        en_stock = 0
        for lote in repo_stock.lotes_de_producto(sesion, p.id):
            filas = []
            for n, e in enumerate(lote.envases, start=1):
                activo = e.estado == EstadoEnvase.EN_STOCK
                en_stock += activo
                limite = fecha_limite_uso(lote.caducidad, e.fecha_apertura, p.validez_meses)
                estado = estado_caducidad(limite, hoy) if activo else None
                if estado is not None and estado.categoria == CategoriaCaducidad.CORRECTO:
                    estado = None
                retirada = None
                if e.fecha_retirada is not None or e.motivo_retirada is not None:
                    partes = [e.fecha_retirada.strftime("%d/%m/%Y")] if e.fecha_retirada else []
                    partes += [e.motivo_retirada.value] if e.motivo_retirada else []
                    retirada = " · ".join(partes)
                filas.append(FilaEnvase(n, activo, e.fecha_apertura, limite, estado, retirada))
            lotes.append(BloqueLote(lote.numero, lote.caducidad, lote.fecha_recepcion, filas))
        contexto = {
            "activa": "inventario",
            "producto": p,
            "marca": p.marca.nombre,
            "grupo": p.grupo,
            "preferido": p.grupo.producto_preferido_id == p.id,
            "unidades": existencias(en_stock, p.unidades_por_envase),
            "envases": en_stock,
            "lotes": lotes,
            "tonos": TONOS,
        }
    return plantillas_de(request).TemplateResponse(request, "producto.html", contexto)

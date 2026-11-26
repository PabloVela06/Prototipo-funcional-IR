"""Pantalla 05 · Caducidades: registro de control de caducidad (REGN-003, RQF-009)."""

from dataclasses import dataclass
from datetime import date

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.db import stock as repo_stock
from app.domain.inventario import (
    CategoriaCaducidad,
    EstadoCaducidad,
    VistaCaducidad,
    coincide_envase,
    en_vista,
    estado_caducidad,
    fecha_limite_uso,
)
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

PESTANAS = [
    (VistaCaducidad.PROXIMOS, "Caducados y próximos"),
    (VistaCaducidad.CADUCADOS, "Solo caducados"),
    (VistaCaducidad.TODOS, "Todos en stock"),
]
TONOS = {
    CategoriaCaducidad.CADUCADO: "rojo",
    CategoriaCaducidad.URGENTE: "rojo",
    CategoriaCaducidad.PROXIMO: "ambar",
    CategoriaCaducidad.CORRECTO: "verde",
}


@dataclass(frozen=True)
class FilaCaducidad:
    envase: int
    producto_id: int
    producto: str
    lote: str
    caducidad: date
    apertura: date | None
    limite: date
    estado: EstadoCaducidad
    tono: str
    caducado: bool


@router.get("/caducidades", response_class=HTMLResponse)
def caducidades(request: Request, vista: str = "", q: str = "") -> HTMLResponse:
    hoy = reloj_de(request).hoy()
    actual = next((v for v, _ in PESTANAS if v.value == vista), VistaCaducidad.PROXIMOS)
    with sesiones_de(request)() as sesion:
        todas: list[FilaCaducidad] = []
        for e in repo_stock.envases_en_stock(sesion):
            p = e.lote.producto
            limite = fecha_limite_uso(e.lote.caducidad, e.fecha_apertura, p.validez_meses)
            estado = estado_caducidad(limite, hoy)
            assert estado is not None
            todas.append(
                FilaCaducidad(
                    e.id,
                    p.id,
                    p.nombre,
                    e.lote.numero,
                    e.lote.caducidad,
                    e.fecha_apertura,
                    limite,
                    estado,
                    TONOS[estado.categoria],
                    estado.categoria == CategoriaCaducidad.CADUCADO,
                )
            )
    todas.sort(key=lambda f: (f.limite, f.producto.casefold(), f.lote, f.envase))
    cuentas = {v: sum(en_vista(f.estado.categoria, v) for f in todas) for v, _ in PESTANAS}
    filas = [
        f
        for f in todas
        if en_vista(f.estado.categoria, actual) and coincide_envase(f.producto, f.lote, q)
    ]
    contexto = {
        "activa": "caducidades",
        "filas": filas,
        "n_stock": len(todas),
        "pestanas": [(v.value, texto, cuentas[v]) for v, texto in PESTANAS],
        "vista": actual.value,
        "q": q,
    }
    return plantillas_de(request).TemplateResponse(request, "caducidades.html", contexto)

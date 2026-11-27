"""Pantalla 03 · Ficha de producto: datos, lotes y envases (CU-002 paso 4) y apertura de un envase
(CU-003)."""

from dataclasses import dataclass
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import pedidos as repo_pedidos
from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.domain.errores import DatosIncorrectos
from app.domain.inventario import (
    CategoriaCaducidad,
    EstadoCaducidad,
    estado_caducidad,
    fecha_limite_uso,
)
from app.domain.stock import (
    AperturaFutura,
    EstadoEnvase,
    MotivoNoCaducado,
    MotivoRetirada,
    OtroEnvaseAbierto,
    RetiradaFutura,
    existencias,
    validar_apertura,
    validar_retirada,
)
from app.web.deps import reloj_de, sesiones_de
from app.web.formatos import euros_centimos, fecha
from app.web.plantillas import plantillas_de

router = APIRouter()

TONOS = {
    CategoriaCaducidad.CADUCADO.value: "rojo",
    CategoriaCaducidad.URGENTE.value: "rojo",
    CategoriaCaducidad.PROXIMO.value: "ambar",
}
ERROR_APERTURA = "Indica la fecha de apertura (dd/mm/aaaa)"
ERROR_FUTURA = "La fecha de apertura no puede ser posterior a hoy: corrígela"
ERROR_MOTIVO = "Indica el motivo de la retirada"
ERROR_RETIRADA = "Indica la fecha de retirada (dd/mm/aaaa)"
ERROR_RETIRADA_FUTURA = "La fecha de retirada no puede ser posterior a hoy: corrígela"
MOTIVOS = [(m.value, m.value.capitalize()) for m in MotivoRetirada]


@dataclass(frozen=True)
class FilaEnvase:
    id: int
    numero: int
    en_stock: bool
    apertura: date | None
    limite: date
    estado: EstadoCaducidad | None  # solo envases en stock con plazo próximo
    retirada: str | None  # «13/05/2026 · agotado»
    abrible: bool  # en stock y sin abrir (CU-003): ofrece «Abrir»
    retirable: bool  # en stock (CU-004): ofrece «Retirar»


@dataclass(frozen=True)
class BloqueLote:
    numero: str
    caducidad: date
    recepcion: date
    envases: list[FilaEnvase]
    pedido: str | None = None  # «P-0001» si llegó por un pedido (CU-001)


def _pagina(
    request: Request,
    producto_id: int,
    *,
    abrir: int | None = None,
    retirar: int | None = None,
    status: int = 200,
    aviso: str | None = None,
    escrito: str | None = None,
    error: str | None = None,
    motivo: str = "",
    errores_retirada: dict[str, str] | None = None,
    envase_caducado: bool = False,
) -> Response:
    """Pinta la ficha. Con `abrir` (id de un envase abrible) el diálogo «Abrir envase» llega
    abierto, con la fecha de hoy o con `escrito` si se intentó otra. Con `retirar` (id de un
    envase en stock) llega abierto el de «Retirar envase» (CU-004), con el `motivo` y la fecha
    escritos."""
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        p = repo_productos.obtener_producto(sesion, producto_id)
        if p is None:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        lotes = []
        en_stock = 0
        dialogo = None
        retiro = None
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
                abrible = activo and e.fecha_apertura is None
                fila = FilaEnvase(
                    e.id, n, activo, e.fecha_apertura, limite, estado, retirada, abrible, activo
                )
                filas.append(fila)
                if abrible and e.id == abrir:
                    dialogo = {
                        "envase": e.id,
                        "producto": f"{p.nombre} {p.marca.nombre}",
                        "detalle": f"Lote {lote.numero} · Envase {n} · caduca el "
                        f"{fecha(lote.caducidad)}",
                        "valor": escrito if escrito is not None else fecha(hoy),
                        "error": error,
                        "otro_abierto": repo_stock.hay_otro_envase_abierto(sesion, p.id, e.id),
                    }
                if activo and e.id == retirar:
                    retiro = {
                        "envase": e.id,
                        "producto": f"{p.nombre} {p.marca.nombre}",
                        "detalle": f"Lote {lote.numero} · Envase {n} · límite de uso "
                        f"{fecha(limite)}",
                        "motivo": motivo,
                        "fecha": escrito if escrito is not None else fecha(hoy),
                        "errores": errores_retirada or {},
                        "caducado": envase_caducado,
                        "limite": fecha(limite),
                    }
            codigo = f"P-{lote.linea.pedido_id:04d}" if lote.linea is not None else None
            lotes.append(
                BloqueLote(lote.numero, lote.caducidad, lote.fecha_recepcion, filas, codigo)
            )
        contexto = {
            "activa": "inventario",
            "producto": p,
            "marca": p.marca.nombre,
            "grupo": p.grupo,
            "preferido": p.grupo.producto_preferido_id == p.id,
            "unidades": existencias(en_stock, p.unidades_por_envase),
            "envases": en_stock,
            "lotes": lotes,
            "pedidos": [
                {
                    "codigo": ped.codigo,
                    "proveedor": ped.proveedor,
                    "envases": linea.envases,
                    "precio": euros_centimos(linea.precio_centimos),
                    "entrega": ped.fecha_entrega,
                }
                for ped, linea in repo_pedidos.pedidos_de_producto(sesion, p.id)
            ],
            "tonos": TONOS,
            "aviso": aviso,
            "dialogo": dialogo,
            "retiro": retiro,
            "motivos": MOTIVOS,
        }
    return plantillas_de(request).TemplateResponse(
        request, "producto.html", contexto, status_code=status
    )


@router.get("/productos/{producto_id}", response_class=HTMLResponse)
def ficha(
    request: Request,
    producto_id: int,
    abrir: int | None = None,
    abierto: int | None = None,
    retirar: int | None = None,
    retirado: int | None = None,
) -> Response:
    aviso = None
    if retirado is not None:
        with sesiones_de(request)() as sesion:
            r = repo_stock.obtener_envase(sesion, retirado)
            if (
                r is not None
                and r.motivo_retirada is not None
                and r.lote.producto_id == producto_id
            ):
                aviso = (
                    "Retirada registrada: el envase ha pasado a fuera de stock "
                    f"({r.motivo_retirada.value})."
                )
    if abierto is not None:
        with sesiones_de(request)() as sesion:
            e = repo_stock.obtener_envase(sesion, abierto)
            if e is not None and e.fecha_apertura is not None and e.lote.producto_id == producto_id:
                limite = fecha_limite_uso(
                    e.lote.caducidad, e.fecha_apertura, e.lote.producto.validez_meses
                )
                aviso = f"Envase abierto: fecha límite de uso {fecha(limite)}."
    return _pagina(request, producto_id, abrir=abrir, retirar=retirar, aviso=aviso)


@router.post("/productos/{producto_id}/envases/{envase_id}/abrir")
def abrir_envase(
    request: Request,
    producto_id: int,
    envase_id: int,
    apertura: Annotated[str, Form()] = "",
    confirmar: Annotated[str, Form()] = "",
) -> Response:
    """CU-003 pasos 3-5: valida la fecha, avisa si hay otro envase abierto (REGN-013) y registra."""
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        envase = repo_stock.obtener_envase(sesion, envase_id)
        if envase is None or envase.lote.producto_id != producto_id:
            raise HTTPException(status_code=404, detail="Envase no encontrado")
        if envase.estado != EstadoEnvase.EN_STOCK or envase.fecha_apertura is not None:
            raise HTTPException(status_code=409, detail="El envase no se puede abrir")
        otro = repo_stock.hay_otro_envase_abierto(sesion, producto_id, envase_id)
        try:
            fecha_apertura = validar_apertura(
                apertura, hoy, otro_abierto=otro, confirmado=bool(confirmar)
            )
        except (DatosIncorrectos, AperturaFutura) as e:
            error = ERROR_APERTURA if isinstance(e, DatosIncorrectos) else ERROR_FUTURA
            return _pagina(
                request, producto_id, abrir=envase_id, status=422, escrito=apertura, error=error
            )
        except OtroEnvaseAbierto:
            return _pagina(request, producto_id, abrir=envase_id, escrito=apertura)
        repo_stock.registrar_apertura(sesion, envase, fecha_apertura)
    return RedirectResponse(f"/productos/{producto_id}?abierto={envase_id}", status_code=303)


@router.post("/productos/{producto_id}/envases/{envase_id}/retirar")
def retirar_envase(
    request: Request,
    producto_id: int,
    envase_id: int,
    motivo: Annotated[str, Form()] = "",
    retirada: Annotated[str, Form()] = "",
    confirmar: Annotated[str, Form()] = "",
) -> Response:
    """CU-004 pasos 3-6: valida motivo y fecha, advierte si el envase ha caducado y registra."""
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        envase = repo_stock.obtener_envase(sesion, envase_id)
        if envase is None or envase.lote.producto_id != producto_id:
            raise HTTPException(status_code=404, detail="Envase no encontrado")
        if envase.estado != EstadoEnvase.EN_STOCK:
            raise HTTPException(status_code=409, detail="El envase ya está fuera de stock")
        limite = fecha_limite_uso(
            envase.lote.caducidad, envase.fecha_apertura, envase.lote.producto.validez_meses
        )
        try:
            datos = validar_retirada(motivo, retirada, hoy, limite, confirmado=bool(confirmar))
        except DatosIncorrectos as e:
            errores = {}
            if "motivo" in e.campos:
                errores["motivo"] = ERROR_MOTIVO
            if "retirada" in e.campos:
                errores["retirada"] = ERROR_RETIRADA
            return _pagina(
                request,
                producto_id,
                retirar=envase_id,
                status=422,
                escrito=retirada,
                motivo=motivo,
                errores_retirada=errores,
            )
        except RetiradaFutura:
            return _pagina(
                request,
                producto_id,
                retirar=envase_id,
                status=422,
                escrito=retirada,
                motivo=motivo,
                errores_retirada={"retirada": ERROR_RETIRADA_FUTURA},
            )
        except MotivoNoCaducado:
            return _pagina(
                request,
                producto_id,
                retirar=envase_id,
                escrito=retirada,
                motivo=MotivoRetirada.CADUCADO.value,
                envase_caducado=True,
            )
        repo_stock.registrar_retirada(sesion, envase, datos)
    return RedirectResponse(f"/productos/{producto_id}?retirado={envase_id}", status_code=303)

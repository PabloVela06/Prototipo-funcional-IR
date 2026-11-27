"""Pantalla 06 · Compra sugerida: CU-009 (qué reponer, cuánto y a quién) y CU-014 (modificar y
aceptar). Solo al aceptar se registran pedidos (REGN-008, REGN-015)."""

from datetime import date

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.db import compra as repo_compra
from app.domain.compra import (
    Aviso,
    CambioLinea,
    CondicionesProveedor,
    Sugerencia,
    con_edicion,
    con_reparto,
    precio_minimo,
    sugerir,
)
from app.domain.valores import entero
from app.integrations.catalogo import CatalogoProveedores
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()


def _consultar(
    request: Request, sesion: Session, grupo: str, producto: str
) -> tuple[Sugerencia, list[CondicionesProveedor]]:
    """La sugerencia base y los proveedores consultados; no escribe nada."""
    catalogo: CatalogoProveedores = request.app.state.catalogo
    proveedores, caidos = repo_compra.consultar_proveedores(sesion, catalogo)
    sugerencia = sugerir(
        repo_compra.grupos_para_compra(sesion, precio_minimo(proveedores)),
        repo_compra.productos_proximos(sesion, reloj_de(request).hoy()),
        solo_grupo=entero(grupo),
        solo_producto=entero(producto),
    )
    return con_reparto(sugerencia, proveedores, caidos), proveedores


def _pagina(
    request: Request,
    sugerencia: Sugerencia,
    proveedores: list[CondicionesProveedor],
    *,
    grupo: str,
    producto: str,
    estado: str | None = None,
    avisos: list[Aviso] | None = None,
    intento_aceptar: bool = False,
    fecha_realizacion: date | None = None,
) -> HTMLResponse:
    contexto = {
        "activa": "compra",
        "sugerencia": sugerencia,
        "desde_alerta": bool(grupo or producto),
        "origen_grupo": grupo,
        "origen_producto": producto,
        "opciones": [(p.proveedor_id, p.nombre) for p in proveedores],
        "estado": estado,
        "avisos": avisos or [],
        "intento_aceptar": intento_aceptar,
        "fecha_realizacion": fecha_realizacion,
    }
    return plantillas_de(request).TemplateResponse(request, "compra.html", contexto)


@router.get("/compra-sugerida", response_class=HTMLResponse)
def compra_sugerida(request: Request, grupo: str = "", producto: str = "") -> HTMLResponse:
    """Genera la sugerencia en cada visita; no escribe nada. `?grupo=` / `?producto=`: la
    sugerencia se inició desde una alerta de stock bajo / de caducidad."""
    with sesiones_de(request)() as sesion:
        sugerencia, proveedores = _consultar(request, sesion, grupo, producto)
    return _pagina(request, sugerencia, proveedores, grupo=grupo, producto=producto)


@router.post("/compra-sugerida", response_class=HTMLResponse)
async def modificar_compra(request: Request) -> HTMLResponse:
    """CU-014: recibe el estado de la compra en el formulario (la sugerencia no se guarda), aplica
    la acción (`actualizar`, `quitar:<id>`, `descartar`, `aceptar`) y responde con la página.
    Solo `aceptar`, sin cambios rechazados, registra pedidos."""
    form = await request.form()
    accion = str(form.get("accion", ""))
    grupo = str(form.get("origen_grupo", ""))
    producto = str(form.get("origen_producto", ""))
    quitada = entero(accion.removeprefix("quitar:")) if accion.startswith("quitar:") else None
    cambios: list[CambioLinea] = []
    for valor in form.getlist("linea"):
        pid = entero(str(valor))
        if pid is None or pid == quitada:
            continue
        cambios.append(
            CambioLinea(
                pid,
                str(form.get(f"envases_{pid}", "")),
                entero(str(form.get(f"envases_anterior_{pid}", ""))) or 0,
                entero(str(form.get(f"proveedor_{pid}", ""))),
                entero(str(form.get(f"proveedor_anterior_{pid}", ""))) or 0,
            )
        )
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        base, proveedores = _consultar(request, sesion, grupo, producto)
        if accion == "descartar":
            return _pagina(
                request, base, proveedores, estado="descartada", grupo=grupo, producto=producto
            )
        sugerencia, avisos = con_edicion(base, proveedores, cambios)
        if not sugerencia.lineas:
            return _pagina(
                request,
                sugerencia,
                proveedores,
                estado="sin-lineas",
                grupo=grupo,
                producto=producto,
            )
        if accion != "aceptar" or avisos:
            return _pagina(
                request,
                sugerencia,
                proveedores,
                avisos=avisos,
                intento_aceptar=accion == "aceptar",
                grupo=grupo,
                producto=producto,
            )
        try:
            repo_compra.registrar_compra(sesion, sugerencia.pedidos, hoy)
        except Exception:
            return _pagina(
                request, sugerencia, proveedores, estado="fallo", grupo=grupo, producto=producto
            )
        return _pagina(
            request,
            sugerencia,
            proveedores,
            estado="registrada",
            fecha_realizacion=hoy,
            grupo=grupo,
            producto=producto,
        )

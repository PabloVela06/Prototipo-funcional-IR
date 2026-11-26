"""Pantalla 04 · Registrar entrada: entrada sin pedido (CU-001, excepción «Sin pedidos pendientes»).

El diálogo «Entrada sin pedido» tiene dos pasos: el formulario y el resumen previo a confirmar.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import productos as repo_productos
from app.db import proveedores as repo_proveedores
from app.db import stock as repo_stock
from app.domain.errores import DatosIncorrectos
from app.domain.stock import DatosEntrada, LoteCaducado, existencias, validar_entrada
from app.web.deps import reloj_de, sesiones_de
from app.web.formatos import existencias_texto, fecha
from app.web.plantillas import plantillas_de

router = APIRouter()

ERRORES = {
    "producto": "Selecciona un producto",
    "proveedor": "Selecciona un proveedor de la lista",
    "lote": "Indica el número de lote",
    "caducidad": "Indica la fecha de caducidad (dd/mm/aaaa)",
    "envases": "Indica un número entero de envases mayor que cero",
    "recepcion": "Indica la fecha de entrega (dd/mm/aaaa)",
}
CADUCADO = "El lote está caducado: corrige la fecha de caducidad o descarta el lote"


def entrada_escrita(
    producto: Annotated[str, Form()] = "",
    proveedor: Annotated[str, Form()] = "",
    lote: Annotated[str, Form()] = "",
    caducidad: Annotated[str, Form()] = "",
    envases: Annotated[str, Form()] = "",
    recepcion: Annotated[str, Form()] = "",
) -> dict[str, str]:
    """Lo que llega del formulario (o de los campos ocultos del resumen), sin interpretar."""
    return {
        "producto": producto,
        "proveedor": proveedor,
        "lote": lote,
        "caducidad": caducidad,
        "envases": envases,
        "recepcion": recepcion,
    }


Escrito = Annotated[dict[str, str], Depends(entrada_escrita)]


def _validar(
    request: Request, escrito: dict[str, str]
) -> tuple[DatosEntrada | None, dict[str, str]]:
    """Valida con el dominio. Devuelve los datos válidos o, si no, los textos de error por campo."""
    with sesiones_de(request)() as sesion:
        productos = {p.id for p in repo_productos.listar_productos(sesion)}
        proveedores = {p.id for p in repo_proveedores.listar(sesion)}
    try:
        datos = validar_entrada(
            **escrito,
            productos_validos=productos,
            proveedores_validos=proveedores,
            hoy=reloj_de(request).hoy(),
        )
    except DatosIncorrectos as e:
        return None, {c: ERRORES[c] for c in e.campos}
    except LoteCaducado:
        return None, {"caducidad": CADUCADO}
    return datos, {}


def _pagina(
    request: Request,
    *,
    status: int = 200,
    aviso: str | None = None,
    paso: str = "formulario",
    escrito: dict[str, str] | None = None,
    errores: dict[str, str] | None = None,
    datos: DatosEntrada | None = None,
) -> Response:
    """Pinta la pantalla 04. `paso` "formulario" o "resumen"; en el resumen, `datos` ya validados.
    Con `escrito` el diálogo llega abierto (con errores o en el resumen)."""
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        productos = repo_productos.listar_productos(sesion)
        proveedores = repo_proveedores.listar(sesion)
        resumen = None
        if datos is not None:
            producto = next(p for p in productos if p.id == datos.producto_id)
            proveedor = next((p for p in proveedores if p.id == datos.proveedor_id), None)
            resumen = {
                "envases": datos.envases,
                "producto": f"{producto.nombre} · {producto.marca.nombre}",
                "proveedor": proveedor.nombre if proveedor else None,
                "lote": datos.lote,
                "caducidad": fecha(datos.caducidad),
                "recepcion": fecha(datos.recepcion),
            }
        contexto = {
            "activa": "entradas",
            "aviso": aviso,
            "productos": [(p.id, f"{p.nombre} · {p.marca.nombre}") for p in productos],
            "proveedores": [(p.id, p.nombre) for p in proveedores],
            "abrir": escrito is not None,
            "paso": paso,
            "valores": escrito if escrito is not None else {"recepcion": fecha(hoy)},
            "errores": errores or {},
            "caducado": (errores or {}).get("caducidad") == CADUCADO,  # ofrece «Descartar lote»
            "resumen": resumen,
        }
    return plantillas_de(request).TemplateResponse(
        request, "entradas.html", contexto, status_code=status
    )


@router.get("/entradas/nueva", response_class=HTMLResponse)
def entradas_nueva(request: Request, registrada: int | None = None) -> Response:
    aviso = None
    if registrada is not None:
        with sesiones_de(request)() as sesion:
            lote = repo_stock.obtener_lote(sesion, registrada)
            if lote is not None:
                en_stock = repo_stock.envases_en_stock_por_producto(sesion).get(lote.producto_id, 0)
                unidades = existencias(en_stock, lote.producto.unidades_por_envase)
                n = len(lote.envases)
                actuales = existencias_texto(unidades, en_stock)
                aviso = (
                    f"Entrada registrada: {n} envase{'' if n == 1 else 's'} de "
                    f"«{lote.producto.nombre}». Existencias: {actuales}."
                )
    return _pagina(request, aviso=aviso)


@router.post("/entradas/revisar")
def revisar_entrada(request: Request, escrito: Escrito) -> Response:
    """Paso 1 → 2: valida y muestra el resumen sin registrar nada (CU-001 paso 6)."""
    datos, errores = _validar(request, escrito)
    if datos is None:
        return _pagina(request, status=422, escrito=escrito, errores=errores)
    return _pagina(request, paso="resumen", escrito=escrito, datos=datos)


@router.post("/entradas/corregir")
def corregir_entrada(request: Request, escrito: Escrito) -> Response:
    """«Volver» desde el resumen: reabre el formulario con lo escrito."""
    return _pagina(request, escrito=escrito)


@router.post("/entradas")
def registrar_entrada(request: Request, escrito: Escrito) -> Response:
    """Confirma la entrada. Revalida: no se fía del resumen (los datos viajan en campos ocultos)."""
    datos, errores = _validar(request, escrito)
    if datos is None:
        return _pagina(request, status=422, escrito=escrito, errores=errores)
    with sesiones_de(request)() as sesion:
        lote = repo_stock.registrar_entrada(sesion, datos)
        return RedirectResponse(f"/entradas/nueva?registrada={lote.id}", status_code=303)

"""Pantalla 11 · Grupo funcional: stock mínimo (CU-011), producto preferido (CU-008), existencias,
productos del grupo y su gestión (CU-015: renombrar, trasladar productos y eliminar)."""

from dataclasses import dataclass
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import grupos as repo_grupos
from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.domain.grupos import (
    DestinoNoValido,
    GrupoConProductos,
    NombreDuplicado,
    NombreVacio,
    PreferidoNoValido,
    StockMinimoNoValido,
    comprobar_eliminable,
    estado_grupo,
    progreso,
    stock_bajo,
    validar_destino,
    validar_nuevo,
    validar_preferido,
    validar_stock_minimo,
)
from app.domain.stock import estado_producto, existencias, existencias_de_grupo
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de
from app.web.routers.catalogo import pagina_catalogo
from app.web.textos import (
    ERROR_ANADIR,
    ERROR_CANTIDAD,
    ERROR_DESTINO,
    ERROR_PREFERIDO,
    aviso_preferido_guardado,
    aviso_stock_guardado,
    aviso_trasladado,
)

router = APIRouter()


@dataclass(frozen=True)
class FilaProductoGrupo:
    id: int
    nombre: str
    marca: str
    unidades: int
    existencias: int
    envases: int
    estado: str
    preferido: bool


def _pagina(
    request: Request,
    grupo_id: int,
    *,
    status: int = 200,
    guardado: bool = False,
    escrito: str | None = None,
    error: str | None = None,
    aviso_preferido: str | None = None,
    preferido_escrito: str | None = None,
    error_preferido: str | None = None,
    aviso_extra: str | None = None,
    aviso_error: str | None = None,
    nombre_escrito: str | None = None,
    error_nombre: str | None = None,
    error_anadir: str | None = None,
) -> Response:
    """Pinta la pantalla del grupo. Con `escrito`, el campo del mínimo lleva lo que se intentó
    guardar (si no, el valor guardado)."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        en_stock = repo_stock.envases_en_stock_por_producto(sesion)
        filas = []
        opciones: list[tuple[int, str]] = []
        candidatos: list[tuple[int, str]] = []
        for p in repo_productos.listar_productos(sesion):
            if p.grupo_id != grupo.id:
                candidatos.append((p.id, f"{p.nombre} · {p.marca.nombre} ({p.grupo.nombre})"))
                continue
            envases = en_stock.get(p.id, 0)
            unidades = existencias(envases, p.unidades_por_envase)
            opciones.append((p.id, f"{p.nombre} · {p.marca.nombre}"))
            filas.append(
                FilaProductoGrupo(
                    p.id,
                    p.nombre,
                    p.marca.nombre,
                    p.unidades_por_envase,
                    unidades,
                    envases,
                    estado_producto(unidades).value,
                    p.id == grupo.producto_preferido_id,
                )
            )
        total = existencias_de_grupo(f.existencias for f in filas)
        minimo = grupo.stock_minimo
        fraccion = progreso(total, minimo)
        contexto = {
            "activa": "catalogo",
            "grupo": grupo,
            "total": total,
            "estado": estado_grupo(total, minimo).value,
            "porcentaje": None if fraccion is None else round(fraccion * 100),
            "color": "ambar" if stock_bajo(total, minimo) else "verde",
            "filas": filas,
            "valor": escrito if escrito is not None else ("" if minimo is None else str(minimo)),
            "error": error,
            "aviso": aviso_extra
            or aviso_preferido
            or (aviso_stock_guardado(minimo, total) if guardado and minimo is not None else None),
            "opciones_preferido": sorted(opciones, key=lambda o: o[1].casefold()),
            "preferido": (
                preferido_escrito
                if preferido_escrito is not None
                else ("" if grupo.producto_preferido_id is None else grupo.producto_preferido_id)
            ),
            "error_preferido": error_preferido,
            "aviso_error": aviso_error,
            "nombre": grupo.nombre if nombre_escrito is None else nombre_escrito,
            "error_nombre": error_nombre,
            "opciones_anadir": sorted(candidatos, key=lambda o: o[1].casefold()),
            "error_anadir": error_anadir,
            "destinos": [(g.id, g.nombre) for g in repo_grupos.listar(sesion) if g.id != grupo.id],
        }
    return plantillas_de(request).TemplateResponse(
        request, "grupo.html", contexto, status_code=status
    )


@router.get("/grupos/{grupo_id}", response_class=HTMLResponse)
def grupo(
    request: Request,
    grupo_id: int,
    guardado: int | None = None,
    preferido: int | None = None,
    renombrado: int | None = None,
    trasladado: int | None = None,
) -> Response:
    aviso = None
    with sesiones_de(request)() as sesion:
        g = repo_grupos.obtener(sesion, grupo_id)
        if g is not None and preferido is not None:
            aviso = aviso_preferido_guardado(sesion, g)
        elif g is not None and renombrado is not None:
            aviso = f"Grupo renombrado: «{g.nombre}»."
        elif g is not None and trasladado is not None:
            p = repo_productos.obtener_producto(sesion, trasladado)
            if p is not None:
                aviso = aviso_trasladado(p)
    return _pagina(request, grupo_id, guardado=guardado is not None, aviso_extra=aviso)


@router.post("/grupos/{grupo_id}/stock-minimo")
def fijar_stock_minimo(
    request: Request,
    grupo_id: int,
    stock_minimo: Annotated[str, Form()] = "",
    origen: Annotated[str, Form()] = "grupo",
) -> Response:
    """CU-011: guarda el mínimo desde la pantalla del grupo o desde la fila del Catálogo."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        try:
            valor = validar_stock_minimo(stock_minimo)
        except StockMinimoNoValido:
            valido = False
        else:
            repo_grupos.fijar_stock_minimo(sesion, grupo, valor)
            valido = True
    if valido:
        destino = (
            f"/catalogo?stock_guardado={grupo_id}"
            if origen == "catalogo"
            else f"/grupos/{grupo_id}?guardado=1"
        )
        return RedirectResponse(destino, status_code=303)
    if origen == "catalogo":
        return pagina_catalogo(
            request, status=422, aviso_error=ERROR_CANTIDAD, error_stock=(grupo_id, stock_minimo)
        )
    return _pagina(request, grupo_id, status=422, escrito=stock_minimo, error=ERROR_CANTIDAD)


@router.post("/grupos/{grupo_id}/preferido")
def fijar_preferido(
    request: Request, grupo_id: int, preferido: Annotated[str, Form()] = ""
) -> Response:
    """CU-008: guarda el producto preferido del grupo, o «sin preferencia» si llega vacío."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        propios = {p.id for p in repo_productos.listar_productos(sesion) if p.grupo_id == grupo.id}
        try:
            producto_id = validar_preferido(preferido, propios)
        except PreferidoNoValido:
            valido = False
        else:
            repo_grupos.fijar_preferido(sesion, grupo, producto_id)
            valido = True
    if valido:
        return RedirectResponse(f"/grupos/{grupo_id}?preferido=1", status_code=303)
    return _pagina(
        request, grupo_id, status=422, preferido_escrito=preferido, error_preferido=ERROR_PREFERIDO
    )


@router.post("/grupos/{grupo_id}/nombre")
def renombrar(request: Request, grupo_id: int, nombre: Annotated[str, Form()] = "") -> Response:
    """CU-015 «Renombrar un grupo»: el nombre no puede estar en uso por otro grupo (paso 4)."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        otros = [g.nombre for g in repo_grupos.listar(sesion) if g.id != grupo.id]
        try:
            limpio = validar_nuevo(nombre, otros)
        except NombreVacio:
            error = "Indica el nombre del grupo"
        except NombreDuplicado:
            error = "Ya existe un grupo funcional con ese nombre"
        else:
            repo_grupos.renombrar(sesion, grupo, limpio)
            return RedirectResponse(f"/grupos/{grupo_id}?renombrado=1", status_code=303)
    return _pagina(request, grupo_id, status=422, nombre_escrito=nombre, error_nombre=error)


@router.post("/grupos/{grupo_id}/productos")
def anadir_producto(
    request: Request, grupo_id: int, producto: Annotated[str, Form()] = ""
) -> Response:
    """CU-015 «Añadir un producto a un grupo»: uno de los productos de los demás grupos."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        ajenos = {p.id for p in repo_productos.listar_productos(sesion) if p.grupo_id != grupo.id}
        try:
            producto_id = validar_destino(producto, ajenos)
        except DestinoNoValido:
            valido = False
        else:
            elegido = repo_productos.obtener_producto(sesion, producto_id)
            assert elegido is not None
            repo_grupos.trasladar_producto(sesion, elegido, grupo)
            valido = True
    if valido:
        return RedirectResponse(f"/grupos/{grupo_id}?trasladado={producto_id}", status_code=303)
    return _pagina(request, grupo_id, status=422, error_anadir=ERROR_ANADIR)


@router.post("/grupos/{grupo_id}/productos/{producto_id}/quitar")
def quitar_producto(
    request: Request, grupo_id: int, producto_id: int, destino: Annotated[str, Form()] = ""
) -> Response:
    """CU-015 «Quitar un producto de un grupo»: pide el grupo de destino; el producto nunca queda
    sin grupo."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        elegido = repo_productos.obtener_producto(sesion, producto_id)
        if grupo is None or elegido is None or elegido.grupo_id != grupo.id:
            raise HTTPException(status_code=404, detail="Producto no encontrado en el grupo")
        otros = {g.id for g in repo_grupos.listar(sesion) if g.id != grupo.id}
        try:
            destino_id = validar_destino(destino, otros)
        except DestinoNoValido:
            valido = False
        else:
            nuevo = repo_grupos.obtener(sesion, destino_id)
            assert nuevo is not None
            repo_grupos.trasladar_producto(sesion, elegido, nuevo)
            valido = True
    if valido:
        return RedirectResponse(f"/grupos/{grupo_id}?trasladado={producto_id}", status_code=303)
    return _pagina(request, grupo_id, status=422, aviso_error=ERROR_DESTINO)


@router.post("/grupos/{grupo_id}/eliminar")
def eliminar(request: Request, grupo_id: int, confirmar: Annotated[str, Form()] = "") -> Response:
    """CU-015 «Eliminar un grupo»: solo sin productos y tras confirmarlo."""
    with sesiones_de(request)() as sesion:
        grupo = repo_grupos.obtener(sesion, grupo_id)
        if grupo is None:
            raise HTTPException(status_code=404, detail="Grupo no encontrado")
        if confirmar != "1":
            return RedirectResponse(f"/grupos/{grupo_id}", status_code=303)
        propios = [p for p in repo_productos.listar_productos(sesion) if p.grupo_id == grupo.id]
        try:
            comprobar_eliminable(len(propios))
        except GrupoConProductos:
            aviso = (
                f"No se puede eliminar «{grupo.nombre}»: traslada antes sus productos a otro grupo."
            )
        else:
            nombre = grupo.nombre
            repo_grupos.eliminar(sesion, grupo)
            destino = "/catalogo?" + urlencode({"eliminado": nombre})
            return RedirectResponse(destino, status_code=303)
    return _pagina(request, grupo_id, status=422, aviso_error=aviso)

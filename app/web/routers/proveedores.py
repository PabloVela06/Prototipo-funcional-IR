"""Pantalla 08 · Proveedores: lista, ficha, alta (CU-012) y edición (CU-018)."""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import pedidos as repo_pedidos
from app.db import proveedores as repo
from app.db.models import Proveedor
from app.domain.errores import DatosIncorrectos
from app.domain.pedidos import ultimos_precios
from app.domain.proveedores import (
    ProveedorDuplicado,
    comprobar_nombre_libre,
    validar_proveedor,
)
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

# Textos de error por campo (CU-012 y CU-018, «Datos incorrectos»).
ERRORES = {
    "nombre": "Indica el nombre del proveedor",
    "correo": "Indica un correo válido (nombre@dominio.es)",
    "url": "Indica una URL válida (por ejemplo, frescopodologia.es)",
}
SIN_URL = "Como no tiene URL, no podrá incluirse en las compras sugeridas."
CAMPOS = ("nombre", "correo", "telefono", "url")


def _valores(p: Proveedor) -> dict[str, str]:
    return {
        "nombre": p.nombre,
        "correo": p.correo or "",
        "telefono": p.telefono or "",
        "url": p.url or "",
    }


def _pagina(
    request: Request,
    *,
    status: int = 200,
    aviso: str | None = None,
    proveedor_id: int | None = None,
    abrir: str | None = None,
    alta: dict[str, str] | None = None,
    edicion: dict[str, str] | None = None,
    errores_alta: dict[str, str] | None = None,
    errores_edicion: dict[str, str] | None = None,
) -> Response:
    """Pinta la pantalla. `abrir` ("alta" o "edicion") deja ese diálogo abierto; `alta` y `edicion`
    traen lo escrito (si no, la edición se rellena con los datos guardados)."""
    with sesiones_de(request)() as sesion:
        todos = repo.listar(sesion)
        actual = next((p for p in todos if p.id == proveedor_id), todos[0] if todos else None)
        suyos = repo_pedidos.historial(sesion, actual.id) if actual else []
        contexto = {
            "activa": "proveedores",
            "pedidos": sorted(suyos, key=lambda p: (p.fecha_realizacion, p.id), reverse=True),
            "precios": ultimos_precios(suyos),
            "lista": [(p.id, p.nombre) for p in todos],
            "actual": actual,
            "ficha": _valores(actual) if actual else {},
            "recuento": len(todos),
            "aviso": aviso,
            "abrir": abrir,
            "alta": alta or {},
            "edicion": edicion or (_valores(actual) if actual else {}),
            "errores_alta": errores_alta or {},
            "errores_edicion": errores_edicion or {},
        }
    return plantillas_de(request).TemplateResponse(
        request, "proveedores.html", contexto, status_code=status
    )


@router.get("/proveedores", response_class=HTMLResponse)
def proveedores(
    request: Request,
    proveedor: int | None = None,
    creado: int | None = None,
    guardado: int | None = None,
) -> Response:
    aviso = None
    with sesiones_de(request)() as sesion:
        if creado is not None and (p := repo.obtener(sesion, creado)):
            aviso = f"Proveedor registrado: «{p.nombre}»."
            if not p.url:
                aviso += " " + SIN_URL
        elif guardado is not None and repo.obtener(sesion, guardado):
            aviso = "Datos del proveedor guardados."
    return _pagina(request, aviso=aviso, proveedor_id=proveedor)


@router.post("/proveedores")
def crear_proveedor(
    request: Request,
    nombre: Annotated[str, Form()] = "",
    correo: Annotated[str, Form()] = "",
    telefono: Annotated[str, Form()] = "",
    url: Annotated[str, Form()] = "",
) -> Response:
    escrito = {"nombre": nombre, "correo": correo, "telefono": telefono, "url": url}
    with sesiones_de(request)() as sesion:
        try:
            datos = validar_proveedor(nombre=nombre, correo=correo, telefono=telefono, url=url)
            comprobar_nombre_libre(datos.nombre, [p.nombre for p in repo.listar(sesion)])
        except DatosIncorrectos as e:
            errores = {c: ERRORES[c] for c in e.campos}
        except ProveedorDuplicado:
            errores = {"nombre": "Ya existe ese proveedor"}
        else:
            proveedor = repo.crear(sesion, datos)
            return RedirectResponse(
                f"/proveedores?proveedor={proveedor.id}&creado={proveedor.id}", status_code=303
            )
    return _pagina(request, status=422, abrir="alta", alta=escrito, errores_alta=errores)


@router.post("/proveedores/{proveedor_id}")
def modificar_proveedor(
    request: Request,
    proveedor_id: int,
    nombre: Annotated[str, Form()] = "",
    correo: Annotated[str, Form()] = "",
    telefono: Annotated[str, Form()] = "",
    url: Annotated[str, Form()] = "",
) -> Response:
    escrito = {"nombre": nombre, "correo": correo, "telefono": telefono, "url": url}
    with sesiones_de(request)() as sesion:
        proveedor = repo.obtener(sesion, proveedor_id)
        if proveedor is None:
            raise HTTPException(status_code=404, detail="Proveedor no encontrado")
        try:
            datos = validar_proveedor(nombre=nombre, correo=correo, telefono=telefono, url=url)
            otros = [p.nombre for p in repo.listar(sesion) if p.id != proveedor_id]
            comprobar_nombre_libre(datos.nombre, otros)
        except DatosIncorrectos as e:
            errores = {c: ERRORES[c] for c in e.campos}
        except ProveedorDuplicado:
            errores = {"nombre": "Ya existe otro proveedor con ese nombre"}
        else:
            repo.actualizar(sesion, proveedor, datos)
            return RedirectResponse(
                f"/proveedores?proveedor={proveedor_id}&guardado={proveedor_id}", status_code=303
            )
    return _pagina(
        request,
        status=422,
        proveedor_id=proveedor_id,
        abrir="edicion",
        edicion=escrito,
        errores_edicion=errores,
    )

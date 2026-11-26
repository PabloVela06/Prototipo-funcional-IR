"""Pantalla 09 · Catálogo: grupos funcionales (CU-015), marcas (CU-019) y alta de productos
(CU-010), con la consulta de productos por marca (RQF-019)."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import grupos as repo_grupos
from app.db import productos as repo_productos
from app.db import stock as repo_stock
from app.db.models import Producto
from app.domain.errores import DatosIncorrectos
from app.domain.grupos import NombreDuplicado, NombreVacio, estado_grupo, validar_nuevo
from app.domain.productos import (
    MarcaDuplicada,
    ProductoDuplicado,
    comprobar_producto_nuevo,
    validar_marca,
    validar_producto,
)
from app.domain.stock import existencias, existencias_de_grupo
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de
from app.web.textos import aviso_stock_guardado

router = APIRouter()

# Textos de error del formulario de alta de producto, por campo (CU-010 «Datos incorrectos»).
ERRORES_PRODUCTO = {
    "nombre": "Indica el nombre del producto",
    "marca": "Indica la marca",
    "grupo": "Selecciona un grupo funcional",
    "unidades": "Indica un número entero mayor que cero",
    "validez": "Indica un número entero de meses mayor que cero",
    "temperatura": "Indica la temperatura en grados, como número entero",
}


@dataclass(frozen=True)
class FilaGrupo:
    id: int
    nombre: str
    productos: int
    existencias: int
    stock_minimo: int | None
    preferido: str | None
    estado: str


@dataclass(frozen=True)
class FilaProducto:
    nombre: str
    grupo: str
    existencias: int


def _nombre_preferido(producto: Producto | None) -> str | None:
    """«Producto · Marca» (la preferencia es de marca, CU-008) o None si no hay preferido."""
    return None if producto is None else f"{producto.nombre} · {producto.marca.nombre}"


def pagina_catalogo(
    request: Request,
    *,
    status: int = 200,
    aviso: str | None = None,
    marca_id: int | None = None,
    abrir: str | None = None,
    valores: dict[str, str] | None = None,
    errores: dict[str, str] | None = None,
    aviso_error: str | None = None,
    error_stock: tuple[int, str] | None = None,
) -> Response:
    """Pinta el Catálogo. `abrir` ("grupo", "marca" o "producto") deja ese diálogo abierto, con
    `valores` en sus campos y `errores` junto a los campos incorrectos."""
    with sesiones_de(request)() as sesion:
        grupos = repo_grupos.listar(sesion)
        n_productos = repo_productos.productos_por_grupo(sesion)
        en_stock = repo_stock.envases_en_stock_por_producto(sesion)
        # Existencias de cada producto (REGN-010) y, sumadas, de cada grupo (REGN-014).
        por_producto = {
            p.id: existencias(en_stock.get(p.id, 0), p.unidades_por_envase)
            for p in repo_productos.listar_productos(sesion)
        }
        por_grupo = {
            g.id: existencias_de_grupo(
                por_producto[p.id]
                for p in repo_productos.listar_productos(sesion)
                if p.grupo_id == g.id
            )
            for g in grupos
        }
        productos_por_id = {p.id: p for p in repo_productos.listar_productos(sesion)}
        filas = [
            FilaGrupo(
                g.id,
                g.nombre,
                n_productos.get(g.id, 0),
                por_grupo[g.id],
                g.stock_minimo,
                _nombre_preferido(productos_por_id.get(g.producto_preferido_id or 0)),
                estado_grupo(por_grupo[g.id], g.stock_minimo).value,
            )
            for g in grupos
        ]
        marcas = repo_productos.listar_marcas(sesion)
        seleccionada = next((m for m in marcas if m.id == marca_id), marcas[0] if marcas else None)
        productos = (
            [
                FilaProducto(p.nombre, p.grupo.nombre, por_producto[p.id])
                for p in repo_productos.productos_de_marca(sesion, seleccionada.id)
            ]
            if seleccionada
            else []
        )
        contexto = {
            "activa": "catalogo",
            "filas": filas,
            "marcas": [(m.id, m.nombre) for m in marcas],
            "marca_actual": (seleccionada.id, seleccionada.nombre) if seleccionada else None,
            "productos": productos,
            "opciones_grupo": [(g.id, g.nombre) for g in grupos],
            "aviso": aviso,
            "aviso_error": aviso_error,
            "error_stock": error_stock,  # (id del grupo, lo escrito) si el mínimo no era válido
            "abrir": abrir,
            "valores": valores or {},
            "errores": errores or {},
        }
    return plantillas_de(request).TemplateResponse(
        request, "catalogo.html", contexto, status_code=status
    )


@router.get("/catalogo", response_class=HTMLResponse)
def catalogo(
    request: Request,
    creado: int | None = None,
    marca_creada: int | None = None,
    producto_creado: int | None = None,
    marca: int | None = None,
    stock_guardado: int | None = None,
    eliminado: str | None = None,
) -> Response:
    aviso = None
    with sesiones_de(request)() as sesion:
        if eliminado is not None:
            aviso = f"Grupo funcional eliminado: «{eliminado}»"
        elif creado is not None and (g := repo_grupos.obtener(sesion, creado)):
            aviso = f"Grupo funcional creado: «{g.nombre}»"
        elif (
            stock_guardado is not None
            and (g := repo_grupos.obtener(sesion, stock_guardado))
            and g.stock_minimo is not None
        ):
            aviso = aviso_stock_guardado(
                g.stock_minimo, repo_stock.existencias_del_grupo(sesion, g.id)
            )
        elif marca_creada is not None and (m := repo_productos.obtener_marca(sesion, marca_creada)):
            aviso = f"Marca registrada: «{m.nombre}»"
        elif producto_creado is not None and (
            p := repo_productos.obtener_producto(sesion, producto_creado)
        ):
            aviso = f"Producto registrado: «{p.nombre}»"
    return pagina_catalogo(request, aviso=aviso, marca_id=marca)


@router.post("/catalogo/grupos")
def crear_grupo(request: Request, nombre: Annotated[str, Form()] = "") -> Response:
    with sesiones_de(request)() as sesion:
        try:
            limpio = validar_nuevo(nombre, [g.nombre for g in repo_grupos.listar(sesion)])
        except NombreVacio:
            error = "Indica el nombre del grupo"
        except NombreDuplicado:
            error = "Ya existe un grupo funcional con ese nombre"
        else:
            grupo = repo_grupos.crear(sesion, limpio)
            return RedirectResponse(f"/catalogo?creado={grupo.id}", status_code=303)
    return pagina_catalogo(
        request,
        status=422,
        abrir="grupo",
        valores={"grupo_nombre": nombre},
        errores={"grupo_nombre": error},
    )


@router.post("/catalogo/marcas")
def crear_marca(request: Request, nombre: Annotated[str, Form()] = "") -> Response:
    with sesiones_de(request)() as sesion:
        try:
            limpio = validar_marca(nombre, [m.nombre for m in repo_productos.listar_marcas(sesion)])
        except NombreVacio:
            error = "Indica el nombre de la marca"
        except MarcaDuplicada:
            error = "Ya existe una marca con ese nombre"
        else:
            marca = repo_productos.crear_marca(sesion, limpio)
            return RedirectResponse(f"/catalogo?marca_creada={marca.id}", status_code=303)
    return pagina_catalogo(
        request,
        status=422,
        abrir="marca",
        valores={"marca_nombre": nombre},
        errores={"marca_nombre": error},
    )


@router.post("/catalogo/productos")
def crear_producto(
    request: Request,
    nombre: Annotated[str, Form()] = "",
    marca: Annotated[str, Form()] = "",
    grupo: Annotated[str, Form()] = "",
    unidades: Annotated[str, Form()] = "",
    validez: Annotated[str, Form()] = "",
    temperatura: Annotated[str, Form()] = "",
) -> Response:
    escrito = {
        "producto_nombre": nombre,
        "producto_marca": marca,
        "producto_grupo": grupo,
        "producto_unidades": unidades,
        "producto_validez": validez,
        "producto_temperatura": temperatura,
    }
    with sesiones_de(request)() as sesion:
        try:
            datos = validar_producto(
                nombre=nombre,
                marca=marca,
                grupo=grupo,
                unidades=unidades,
                validez=validez,
                temperatura=temperatura,
                grupos_validos={g.id for g in repo_grupos.listar(sesion)},
            )
            comprobar_producto_nuevo(
                datos, [(p.nombre, p.marca.nombre) for p in repo_productos.listar_productos(sesion)]
            )
        except DatosIncorrectos as e:
            errores = {f"producto_{c}": ERRORES_PRODUCTO[c] for c in e.campos}
        except ProductoDuplicado:
            errores = {"producto_nombre": "Ya existe ese producto"}
        else:
            producto = repo_productos.crear_producto(sesion, datos)
            return RedirectResponse(
                f"/catalogo?producto_creado={producto.id}&marca={producto.marca_id}",
                status_code=303,
            )
    return pagina_catalogo(request, status=422, abrir="producto", valores=escrito, errores=errores)

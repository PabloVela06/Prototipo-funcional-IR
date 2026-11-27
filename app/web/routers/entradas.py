"""Pantalla 04 · Registrar entrada (CU-001).

Con pedido (ent-02): se elige un pedido pendiente, se indican los lotes de cada línea y se confirma;
puede llegar en varios envíos o cerrarse como incompleto (REGN-015, ADR-007). Sin pedido (ent-01,
excepción «Sin pedidos pendientes»): el diálogo «Entrada sin pedido», con formulario y resumen.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.db import pedidos as repo_pedidos
from app.db import productos as repo_productos
from app.db import proveedores as repo_proveedores
from app.db import stock as repo_stock
from app.db.models import Pedido
from app.domain.errores import DatosIncorrectos
from app.domain.pedidos import estado_pedido
from app.domain.recepcion import (
    ExcesoDeEnvases,
    LineaPorRecibir,
    LoteEscrito,
    Recepcion,
    SinLotes,
    texto_recibidos,
    validar_recepcion,
)
from app.domain.stock import DatosEntrada, LoteCaducado, existencias, validar_entrada
from app.web.deps import reloj_de, sesiones_de
from app.web.formatos import euros_centimos, existencias_texto, fecha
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
            "pendientes": [
                (p.id, f"{p.codigo} · {p.proveedor} · {fecha(p.fecha)}")
                for p in repo_pedidos.pendientes_de_recibir(sesion)
            ],
            "recepcion": None,
        }
    return plantillas_de(request).TemplateResponse(
        request, "entradas.html", contexto, status_code=status
    )


@router.get("/entradas/nueva", response_class=HTMLResponse)
def entradas_nueva(
    request: Request,
    registrada: int | None = None,
    pedido: int | None = None,
    recibido: int | None = None,
) -> Response:
    aviso = None
    if pedido is not None:
        return _pagina_pedido(request, pedido)
    if recibido is not None:
        with sesiones_de(request)() as sesion:
            r = sesion.get(Pedido, recibido)
            if r is not None:
                aviso = _aviso_recepcion(r)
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


# --- Entrada con pedido (CU-001, ent-02) ---

ERR_LOTE = "Indica el número de lote"
ERR_CADUCIDAD = "Indica la fecha de caducidad (dd/mm/aaaa)"
ERR_ENVASES = "Indica un número entero de envases mayor que cero"
ERR_RECEPCION = "Indica la fecha de recepción (dd/mm/aaaa)"
ERR_CADUCADO = "El lote está caducado: corrige la fecha de caducidad o quítalo"
ERR_EXCESO = "No puedes recibir más envases de los que faltan"
CAMPOS = {"lote": ERR_LOTE, "caducidad": ERR_CADUCIDAD, "envases": ERR_ENVASES}
ETIQUETAS_ESTADO = {
    "pendiente": "sigue pendiente de recibir",
    "parcial": "sigue pendiente de recibir lo que falta",
    "entregado": "ha quedado completo",
    "cerrado": "se ha cerrado como incompleto",
}


def _aviso_recepcion(p: Pedido) -> str:
    recibidos = sum(x.envases_recibidos for x in p.lineas)
    pedidos = sum(x.envases for x in p.lineas)
    estado = estado_pedido(p.fecha_entrega, recibidos, pedidos)
    return f"Entrada registrada. El pedido P-{p.id:04d} {ETIQUETAS_ESTADO[estado.value]}."


def _leer_filas(formulario: Any, lineas: list[LineaPorRecibir]) -> dict[int, list[LoteEscrito]]:
    """Las filas de lote escritas, por línea (siempre al menos una fila por línea)."""
    escrito: dict[int, list[LoteEscrito]] = {}
    for x in lineas:
        numeros = formulario.getlist(f"lote_{x.id}")
        caducidades = formulario.getlist(f"caducidad_{x.id}")
        envases = formulario.getlist(f"envases_{x.id}")
        n = max(len(numeros), len(caducidades), len(envases), 1)
        escrito[x.id] = [
            LoteEscrito(
                str(numeros[i]) if i < len(numeros) else "",
                str(caducidades[i]) if i < len(caducidades) else "",
                str(envases[i]) if i < len(envases) else "",
            )
            for i in range(n)
        ]
    return escrito


def _lineas_por_recibir(pedido: Pedido) -> list[LineaPorRecibir]:
    return [
        LineaPorRecibir(x.id, x.producto_id, x.envases, x.envases_recibidos) for x in pedido.lineas
    ]


def _pagina_pedido(
    request: Request,
    pedido_id: int,
    *,
    status: int = 200,
    escrito: dict[int, list[LoteEscrito]] | None = None,
    recepcion: str | None = None,
    errores: dict[str, str] | None = None,
    error_general: str | None = None,
    resumen: Recepcion | None = None,
) -> Response:
    """Pinta la pantalla 04 con el pedido elegido: sus líneas y, por línea, las filas de lote.
    `errores` se indexa por «campo:línea:posición» (o «recepcion»). Con `resumen` (ya validado),
    la barra de confirmación muestra lo que se dará de alta y la diferencia de cada línea."""
    hoy = reloj_de(request).hoy()
    errores = errores or {}
    with sesiones_de(request)() as sesion:
        pedido = repo_pedidos.obtener_pendiente(sesion, pedido_id)
        if pedido is None:
            raise HTTPException(status_code=404, detail="Pedido pendiente no encontrado")
        lineas = _lineas_por_recibir(pedido)
        filas = escrito if escrito is not None else {x.id: [LoteEscrito()] for x in lineas}
        faltan = {d.linea_id: d.pendientes for d in resumen.diferencias} if resumen else {}
        vista: list[dict[str, Any]] = []
        for x, por_recibir in zip(pedido.lineas, lineas, strict=True):
            vista.append(
                {
                    "id": x.id,
                    "producto": x.producto.nombre,
                    "pedidos": x.envases,
                    "recibidos": x.envases_recibidos,
                    "pendientes": por_recibir.pendientes,
                    "precio": euros_centimos(x.precio_centimos),
                    "texto": texto_recibidos(x.envases_recibidos, x.envases),
                    "completa": por_recibir.pendientes == 0,
                    "filas": [
                        {
                            "pos": i,
                            "valor": f,
                            "errores": {
                                c: errores[f"{c}:{x.id}:{i}"]
                                for c in CAMPOS
                                if f"{c}:{x.id}:{i}" in errores
                            },
                        }
                        for i, f in enumerate(filas[x.id])
                    ],
                }
            )
        resumen_vista = None
        if resumen is not None:
            resumen_vista = {
                "envases": resumen.envases,
                "lotes": len(resumen.lotes),
                "pendientes": [
                    {
                        "producto": v["producto"],
                        "falta": faltan[v["id"]],
                        "recibes": sum(
                            lt.envases for lt in resumen.lotes if lt.linea_id == v["id"]
                        ),
                    }
                    for v in vista
                    if v["id"] in faltan
                ],
            }
        productos = repo_productos.listar_productos(sesion)
        proveedores = repo_proveedores.listar(sesion)
        contexto = {
            "activa": "entradas",
            "aviso": None,
            "productos": [(p.id, f"{p.nombre} · {p.marca.nombre}") for p in productos],
            "proveedores": [(p.id, p.nombre) for p in proveedores],
            "abrir": False,
            "paso": "formulario",
            "valores": {"recepcion": fecha(hoy)},
            "errores": {},
            "caducado": False,
            "resumen": None,
            "pendientes": [
                (p.id, f"{p.codigo} · {p.proveedor} · {fecha(p.fecha)}")
                for p in repo_pedidos.pendientes_de_recibir(sesion)
            ],
            "recepcion": {
                "pedido": pedido.id,
                "codigo": f"P-{pedido.id:04d}",
                "fecha": recepcion if recepcion is not None else fecha(hoy),
                "error_fecha": errores.get("recepcion"),
                "error_general": error_general,
                "lineas": vista,
                "resumen": resumen_vista,
                "hay_pendientes": any(not v["completa"] for v in vista),
            },
        }
    return plantillas_de(request).TemplateResponse(
        request, "entradas.html", contexto, status_code=status
    )


@router.post("/entradas/pedido")
async def recibir_pedido(request: Request) -> Response:
    """Acciones del formulario de recepción: `anadir:<línea>`, `quitar:<línea>:<fila>`,
    `actualizar` (Enter), `confirmar` (CU-001 paso 6; pide confirmación si queda algo pendiente) y
    `cerrar` («Cerrar como incompleto»). Revalida siempre: no se fía de lo que viaja oculto."""
    formulario = await request.form()
    try:
        pedido_id = int(str(formulario.get("pedido", "")))
    except ValueError:
        raise HTTPException(status_code=404, detail="Pedido no encontrado") from None
    accion = str(formulario.get("accion", "actualizar"))
    texto_fecha = str(formulario.get("recepcion", ""))
    confirmado = bool(formulario.get("confirmado"))
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        pedido = repo_pedidos.obtener_pendiente(sesion, pedido_id)
        if pedido is None:
            raise HTTPException(status_code=404, detail="Pedido pendiente no encontrado")
        lineas = _lineas_por_recibir(pedido)
        escrito = _leer_filas(formulario, lineas)

        def repintar(**kw: Any) -> Response:
            return _pagina_pedido(request, pedido_id, escrito=escrito, recepcion=texto_fecha, **kw)

        if accion.startswith("anadir:"):
            linea_id = int(accion.split(":")[1])
            if linea_id in escrito:
                escrito[linea_id].append(LoteEscrito())
            return repintar()
        if accion.startswith("quitar:"):
            _, linea_txt, pos_txt = accion.split(":")
            filas = escrito.get(int(linea_txt))
            if filas is not None and 0 <= int(pos_txt) < len(filas):
                del filas[int(pos_txt)]
                if not filas:
                    filas.append(LoteEscrito())
            return repintar()
        if accion not in ("confirmar", "cerrar"):
            return repintar()

        cerrar = accion == "cerrar"
        errores: dict[str, str] = {}
        general = None
        recepcion = None
        try:
            recepcion = validar_recepcion(
                lineas, escrito, texto_fecha, hoy, exigir_lotes=not cerrar
            )
        except DatosIncorrectos as e:
            for c in e.campos:
                errores[c] = ERR_RECEPCION if c == "recepcion" else CAMPOS[c.split(":")[0]]
        except ExcesoDeEnvases as e:
            for clave in e.filas:
                errores[f"envases:{clave}"] = ERR_EXCESO
        except SinLotes:
            general = "Indica al menos un lote para registrar la recepción"
        except LoteCaducado as e:
            errores[f"caducidad:{e.args[0]}"] = ERR_CADUCADO
        if recepcion is None:
            return repintar(status=422, errores=errores, error_general=general)
        if not cerrar and not recepcion.completa and not confirmado:
            return repintar(resumen=recepcion)
        repo_pedidos.registrar_recepcion(sesion, pedido, recepcion, cerrar=cerrar)
        return RedirectResponse(f"/entradas/nueva?recibido={pedido_id}", status_code=303)

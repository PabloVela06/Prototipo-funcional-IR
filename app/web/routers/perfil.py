"""Pantalla 10 · Perfil: datos del usuario y correo de las alertas (RQF-012)."""

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app import config
from app.db import perfil as repo
from app.domain.errores import DatosIncorrectos
from app.domain.perfil import validar_perfil
from app.web.deps import sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()

ERRORES = {"correo": "Indica un correo válido (nombre@dominio.es)"}


def _pagina(
    request: Request,
    valores: dict[str, str],
    *,
    status: int = 200,
    errores: dict[str, str] | None = None,
    aviso: str | None = None,
) -> Response:
    return plantillas_de(request).TemplateResponse(
        request,
        "perfil.html",
        {"activa": "perfil", "valores": valores, "errores": errores or {}, "aviso": aviso},
        status_code=status,
    )


@router.get("/perfil", response_class=HTMLResponse)
def perfil(request: Request, guardado: int | None = None) -> Response:
    with sesiones_de(request)() as sesion:
        p = repo.obtener(sesion)
        valores = {
            "nombre": p.nombre if p else config.USUARIO.nombre,
            "correo": p.correo if p else "",
            "telefono": p.telefono if p else "",
            "codigo_postal": p.codigo_postal if p else "",
            "direccion": p.direccion if p else "",
        }
    aviso = "Cambios guardados." if guardado else None
    return _pagina(request, {k: v or "" for k, v in valores.items()}, aviso=aviso)


@router.post("/perfil")
def guardar_perfil(
    request: Request,
    nombre: Annotated[str, Form()] = "",
    correo: Annotated[str, Form()] = "",
    telefono: Annotated[str, Form()] = "",
    codigo_postal: Annotated[str, Form()] = "",
    direccion: Annotated[str, Form()] = "",
) -> Response:
    escrito = {
        "nombre": nombre,
        "correo": correo,
        "telefono": telefono,
        "codigo_postal": codigo_postal,
        "direccion": direccion,
    }
    try:
        datos = validar_perfil(**escrito)
    except DatosIncorrectos as e:
        return _pagina(request, escrito, status=422, errores={c: ERRORES[c] for c in e.campos})
    with sesiones_de(request)() as sesion:
        repo.guardar(sesion, datos)
    return RedirectResponse("/perfil?guardado=1", status_code=303)

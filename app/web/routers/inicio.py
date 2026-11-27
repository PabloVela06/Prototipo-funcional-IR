"""Pantalla 01 · Inicio: indicadores, alertas vigentes, pedidos pendientes y avisos por correo."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.db import alertas as repo_alertas
from app.db import pedidos as repo_pedidos
from app.db import perfil as repo_perfil
from app.db import stock as repo_stock
from app.domain.alertas import EnvaseRevisable
from app.domain.inicio import EnvaseInicio, panel, texto_plazos, texto_ultimo_envio
from app.web.deps import reloj_de, sesiones_de
from app.web.plantillas import plantillas_de

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request) -> HTMLResponse:
    hoy = reloj_de(request).hoy()
    with sesiones_de(request)() as sesion:
        envases = [
            EnvaseInicio(
                EnvaseRevisable(
                    e.id,
                    e.lote.producto.nombre,
                    e.lote.numero,
                    e.lote.caducidad,
                    e.fecha_apertura,
                    e.lote.producto.validez_meses,
                ),
                e.lote.producto_id,
                e.lote.producto.grupo_id,
            )
            for e in repo_stock.envases_en_stock(sesion)
        ]
        resumen = panel(envases, repo_alertas.grupos_revisables(sesion), hoy)
        pedidos = repo_pedidos.pendientes_de_recibir(sesion)
        perfil = repo_perfil.obtener(sesion)
        ultimo = repo_alertas.ultimo_envio(sesion)
    hora = request.app.state.config.alertas_hora
    contexto = {
        "activa": "inicio",
        "hoy": hoy,
        "resumen": resumen,
        "pedidos": pedidos,
        "correo": perfil.correo if perfil else None,
        "plazos": texto_plazos(),
        "ultimo_envio": texto_ultimo_envio(ultimo, hoy, hora),
    }
    return plantillas_de(request).TemplateResponse(request, "inicio.html", contexto)

"""Revisión diaria del inventario (actor Tiempo, ACT-002; CU-005).

A mano: `uv run python -m app.jobs.revision_diaria --fecha AAAA-MM-DD`.
"""

import argparse
import sys
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app import clock, config
from app.db import alertas as repo_alertas
from app.db import perfil as repo_perfil
from app.db import stock as repo_stock
from app.db.base import crear_engine, crear_sesiones
from app.domain.alertas import (
    AlertaNueva,
    AlertaStockNueva,
    EnvaseRevisable,
    alertas_nuevas,
    grupos_con_stock_bajo_nuevo,
    grupos_repuestos,
    redactar_correo,
    redactar_correo_stock,
)
from app.integrations.email import EnviadorCorreo, ErrorCorreo, crear_enviador


@dataclass(frozen=True)
class ResultadoRevision:
    nuevas: int
    enviadas: int
    error: str | None = None
    nuevas_stock: int = 0
    enviadas_stock: int = 0


@dataclass(frozen=True)
class _Parcial:
    nuevas: int
    enviadas: int
    error: str | None = None


def revisar(sesion: Session, hoy: date, enviador: EnviadorCorreo) -> ResultadoRevision:
    """Revisión diaria: caducidades (CU-005, CU-006) y stock bajo por grupo (CU-007). Cada tipo
    envía su propio correo con todas sus alertas pendientes (las nuevas y las que fallaron)."""
    perfil = repo_perfil.obtener(sesion)
    destino = perfil.correo if perfil is not None else None
    cad = _revisar_caducidades(sesion, hoy, enviador, destino)
    stock = _revisar_stock(sesion, hoy, enviador, destino)
    return ResultadoRevision(
        cad.nuevas, cad.enviadas, cad.error or stock.error, stock.nuevas, stock.enviadas
    )


def _revisar_caducidades(
    sesion: Session, hoy: date, enviador: EnviadorCorreo, destino: str | None
) -> _Parcial:
    envases = [
        EnvaseRevisable(
            e.id,
            e.lote.producto.nombre,
            e.lote.numero,
            e.lote.caducidad,
            e.fecha_apertura,
            e.lote.producto.validez_meses,
        )
        for e in repo_stock.envases_en_stock(sesion)
    ]
    nuevas = alertas_nuevas(envases, hoy, repo_alertas.umbral_avisado_por_envase(sesion))
    repo_alertas.crear_alertas(sesion, nuevas, hoy)

    pendientes = repo_alertas.pendientes_de_envio(sesion)
    if not pendientes or destino is None:  # «Sin umbrales nuevos» o sin correo registrado
        return _Parcial(len(nuevas), 0)
    asunto, cuerpo = redactar_correo(
        AlertaNueva(a.envase_id, a.umbral, a.producto, a.lote, a.fecha_limite, a.dias_restantes)
        for a in pendientes
    )
    try:
        enviador.enviar(destino, asunto, cuerpo)
    except ErrorCorreo as e:  # las alertas se mantienen y se reintentan en la siguiente revisión
        return _Parcial(len(nuevas), 0, str(e))
    repo_alertas.marcar_enviadas(sesion, pendientes, hoy)
    return _Parcial(len(nuevas), len(pendientes))


def _revisar_stock(
    sesion: Session, hoy: date, enviador: EnviadorCorreo, destino: str | None
) -> _Parcial:
    grupos = repo_alertas.grupos_revisables(sesion)
    abiertos = repo_alertas.grupos_con_alerta_abierta(sesion)
    repo_alertas.resolver_alertas_stock(sesion, grupos_repuestos(grupos, abiertos), hoy)
    nuevas = grupos_con_stock_bajo_nuevo(grupos, abiertos)
    repo_alertas.crear_alertas_stock(sesion, nuevas, hoy)

    pendientes = repo_alertas.pendientes_de_envio_stock(sesion)
    if not pendientes or destino is None:  # «Sin stock bajo nuevo» o sin correo registrado
        return _Parcial(len(nuevas), 0)
    asunto, cuerpo = redactar_correo_stock(
        AlertaStockNueva(a.grupo_id, a.grupo, a.existencias, a.stock_minimo) for a in pendientes
    )
    try:
        enviador.enviar(destino, asunto, cuerpo)
    except ErrorCorreo as e:
        return _Parcial(len(nuevas), 0, str(e))
    repo_alertas.marcar_enviadas_stock(sesion, pendientes, hoy)
    return _Parcial(len(nuevas), len(pendientes))


def ejecutar(cfg: config.Config, hoy: date) -> ResultadoRevision:
    sesiones = crear_sesiones(crear_engine(cfg.database_url))
    with sesiones() as sesion:
        return revisar(sesion, hoy, crear_enviador(cfg))


def main() -> None:
    ap = argparse.ArgumentParser(description="Revisión diaria de caducidades (CU-005)")
    ap.add_argument("--fecha", help="AAAA-MM-DD; por defecto, el reloj de la aplicación")
    args = ap.parse_args()
    cfg = config.cargar()
    hoy = date.fromisoformat(args.fecha) if args.fecha else clock.desde_config(cfg.fecha_fija).hoy()
    sys.stdout.write(f"{ejecutar(cfg, hoy)}\n")


if __name__ == "__main__":
    main()

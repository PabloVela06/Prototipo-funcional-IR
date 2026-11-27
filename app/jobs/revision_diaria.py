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
from app.domain.alertas import AlertaNueva, EnvaseRevisable, alertas_nuevas, redactar_correo
from app.integrations.email import EnviadorCorreo, ErrorCorreo, crear_enviador


@dataclass(frozen=True)
class ResultadoRevision:
    nuevas: int
    enviadas: int
    error: str | None = None


def revisar(sesion: Session, hoy: date, enviador: EnviadorCorreo) -> ResultadoRevision:
    """CU-005: genera las alertas de umbrales nuevos y envía un único correo con todas las
    pendientes (las nuevas y las que fallaron en una revisión anterior)."""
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
    perfil = repo_perfil.obtener(sesion)
    if not pendientes or perfil is None:  # «Sin umbrales nuevos» o sin correo registrado
        return ResultadoRevision(len(nuevas), 0)
    asunto, cuerpo = redactar_correo(
        AlertaNueva(a.envase_id, a.umbral, a.producto, a.lote, a.fecha_limite, a.dias_restantes)
        for a in pendientes
    )
    try:
        enviador.enviar(perfil.correo, asunto, cuerpo)
    except ErrorCorreo as e:  # las alertas se mantienen y se reintentan en la siguiente revisión
        return ResultadoRevision(len(nuevas), 0, str(e))
    repo_alertas.marcar_enviadas(sesion, pendientes, hoy)
    return ResultadoRevision(len(nuevas), len(pendientes))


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

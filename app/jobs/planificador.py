"""Planificador de la revisión diaria (actor Tiempo, ACT-002; RQNF-004, REST-004).

APScheduler dentro del proceso: un trabajo `cron` a `ALERTAS_HORA`:00, sin intervención del usuario.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app import clock, config
from app.jobs.revision_diaria import ejecutar

log = logging.getLogger(__name__)

UN_DIA = 24 * 3600


def revision_programada(cfg: config.Config, reloj: clock.Reloj) -> None:
    """Trabajo programado: la revisión del día del `Reloj`. Un fallo se registra, no se propaga."""
    try:
        resultado = ejecutar(cfg, reloj.hoy())
        log.info("Revisión diaria: %s", resultado)
    except Exception:
        log.exception("La revisión diaria ha fallado")


def crear_planificador(cfg: config.Config, reloj: clock.Reloj) -> BackgroundScheduler:
    plan = BackgroundScheduler()
    plan.add_job(
        revision_programada,
        CronTrigger(hour=cfg.alertas_hora, minute=0),
        args=[cfg, reloj],
        id="revision_diaria",
        coalesce=True,  # varios disparos perdidos (equipo suspendido) se ejecutan una sola vez
        misfire_grace_time=UN_DIA,
    )
    return plan

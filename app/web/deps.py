"""Acceso tipado a lo que `crear_app` deja en `app.state`."""

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker

from app.clock import Reloj


def sesiones_de(request: Request) -> sessionmaker[Session]:
    sesiones: sessionmaker[Session] = request.app.state.sesiones
    return sesiones


def reloj_de(request: Request) -> Reloj:
    reloj: Reloj = request.app.state.reloj
    return reloj

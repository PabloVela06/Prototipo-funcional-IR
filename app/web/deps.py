"""Acceso tipado a lo que `crear_app` deja en `app.state`."""

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker


def sesiones_de(request: Request) -> sessionmaker[Session]:
    sesiones: sessionmaker[Session] = request.app.state.sesiones
    return sesiones

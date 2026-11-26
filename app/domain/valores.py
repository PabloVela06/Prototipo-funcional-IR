"""Lectura de valores escritos en los formularios, compartida por los subsistemas del dominio."""

import re


def entero(texto: str) -> int | None:
    """Un número entero (con signo opcional) o None si el texto no lo es."""
    t = texto.strip()
    return int(t) if re.fullmatch(r"-?[0-9]+", t) else None

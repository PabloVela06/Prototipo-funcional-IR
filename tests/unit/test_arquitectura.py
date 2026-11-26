"""Tests de arquitectura: comprueban por máquina las restricciones duras de CLAUDE.md que se pueden
verificar leyendo el código. Si cambias una de esas restricciones, cambia también su test.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
APP = RAIZ / "app"


def _py(carpeta: Path) -> list[Path]:
    return sorted(p for p in carpeta.rglob("*.py") if "__pycache__" not in p.parts)


def _rel(p: Path) -> str:
    return p.relative_to(RAIZ).as_posix()


def test_restriccion_4_hoy_solo_desde_el_reloj() -> None:
    """Restricción 4 de CLAUDE.md (ADR-003): nada de date.today() ni datetime.now() fuera de
    app/clock.py."""
    prohibido = re.compile(r"\b(date\.today|datetime\.now|datetime\.utcnow|datetime\.today)\s*\(")
    infractores = [
        f"{_rel(p)}:{n}"
        for p in _py(APP)
        if p.name != "clock.py"
        for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if prohibido.search(linea)
    ]
    assert not infractores, (
        f"Usa el Reloj (app/clock.py) en lugar de la fecha del sistema: {infractores}"
    )


def test_restriccion_3_el_dominio_no_depende_de_la_web() -> None:
    """Restricción 3 de CLAUDE.md: las reglas de negocio viven en app/domain/ y no dependen de la
    capa de presentación (FastAPI, Starlette, Jinja2, app.web)."""
    prohibido = re.compile(r"^\s*(from|import)\s+(fastapi|starlette|jinja2|app\.web)\b")
    infractores = [
        f"{_rel(p)}:{n}"
        for p in _py(APP / "domain")
        for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if prohibido.search(linea)
    ]
    assert not infractores, f"app/domain/ no puede importar la capa web: {infractores}"


def test_restriccion_6_colores_y_tipografia_solo_en_tokens() -> None:
    """Restricción 6 de CLAUDE.md: colores y tipografía solo en static/css/tokens.css."""
    color = re.compile(
        r"(color|background|border|fill|stroke|outline|shadow)[^;\"'{}]*"
        r"(#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\()",
        re.I,
    )
    fuente = re.compile(r"font-family\s*:", re.I)
    archivos = sorted((RAIZ / "templates").rglob("*.html")) + sorted(
        p for p in (RAIZ / "static" / "css").rglob("*.css") if p.name != "tokens.css"
    )
    infractores = [
        f"{_rel(p)}:{n}"
        for p in archivos
        for n, linea in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if color.search(linea) or fuente.search(linea)
    ]
    assert not infractores, f"Usa las variables de static/css/tokens.css: {infractores}"

"""Valida la estructura de PROGRESS.md (parte de `make check`).

Los hooks de inicio de sesión recortan PROGRESS.md por sus títulos. Si un título desaparece o el
comentario de cabecera queda sin cerrar, una sesión nueva deja de recibir el estado sin que nada
falle. Este script lo convierte en un error visible.
"""

import re
import sys
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "PROGRESS.md"
TITULOS = ["## Estado actual", "## Decisiones vigentes", "## Descartado", "## Historial"]
CAMPOS = ["**En curso:**", "**Estado del repo:**", "**Siguiente paso:**", "**Bloqueos:**"]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not ARCHIVO.exists():
        print("ERROR PROGRESS.md: no existe (créalo con la plantilla de los apuntes)")
        return 1
    texto = ARCHIVO.read_text(encoding="utf-8")
    errores: list[str] = []
    if texto.count("<!--") != texto.count("-->"):
        errores.append("hay un comentario <!-- sin cerrar: oculta el resto del archivo")
    lineas = [linea.rstrip("\r") for linea in texto.splitlines()]
    posiciones = []
    for titulo in TITULOS:
        if titulo not in lineas:
            errores.append(f"falta la línea de título '{titulo}'")
        else:
            posiciones.append(lineas.index(titulo))
    if posiciones != sorted(posiciones):
        errores.append(f"los títulos deben ir en este orden: {', '.join(TITULOS)}")
    if "## Estado actual" in lineas and "## Decisiones vigentes" in lineas:
        bloque = "\n".join(
            lineas[lineas.index("## Estado actual") : lineas.index("## Decisiones vigentes")]
        )
        errores += [f"'Estado actual' sin el campo {c}" for c in CAMPOS if c not in bloque]
    entradas = re.findall(r"^### \d{4}-\d{2}-\d{2}", texto, re.M)
    if not entradas:
        errores.append("el historial no tiene ninguna entrada '### AAAA-MM-DD …'")
    elif len(entradas) > 1:
        errores.append(
            f"el Historial tiene {len(entradas)} entradas y debe tener solo la última: "
            "ejecuta uv run python scripts/archivar_historial.py "
            "(mueve las demás a docs/historial.md)"
        )
    if errores:
        print("ERROR PROGRESS.md:")
        for e in errores:
            print(f"  - {e}")
        return 1
    print("PROGRESS.md OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
